#!/usr/bin/env python3
# MSBA Case – All-in-one script
# Runs end-to-end Snowflake steps with minimal Python; heavy work happens in SQL.
#
# Required Snowflake env:
#   export SNOWFLAKE_ACCOUNT="pandixv-mab06935"
#   export SNOWFLAKE_USER="BEN26MA"
#   export SNOWFLAKE_PWD="yourpassword"
#   export SNOWFLAKE_ROLE="ACCOUNTADMIN"
#   export SNOWFLAKE_WAREHOUSE="COMPUTE_WH"    # or MY_FIRST_WAREHOUSE
#   export SNOWFLAKE_DATABASE="TESTDB"
#   export SNOWFLAKE_SCHEMA="TESTSCHEMA"
#
# Optional toggles (default ON):
#   export RUN_PURCHASES=1
#   export RUN_INVOICES=1
#   export RUN_SUPPLIER_CASE=1
#   export RUN_ZCTA_WEATHER=1
#   export RUN_FINAL_JOIN=1
#
# Optional Postgres (only if you want the script to export supplier_case for you):
#   export PGHOST=... PGUSER=... PGPASSWORD=... PGDATABASE=... [PGPORT=5432]
#
# Optional NOAA high-temp column override:
#   export HIGH_TEMP_COL="DAILY_MAX_TEMPERATURE"
#
# Expected local data (relative to this file unless absolute paths given):
#   data/Monthly PO Data/*.csv         (41 CSVs)
#   data/Supplier Transactions XML.xml (supplier invoices XML)
#   data/supplier_case.csv             (your export from Postgres)
#   data/2021_Gaz_zcta_national.txt    (unzip the ZIP to this .txt)
#
# Notes:
# - NOAA Marketplace subscription is a one-time manual UI step.
# - Script is idempotent and safe to re-run.

import os, glob, zipfile
from pathlib import Path
import snowflake.connector as sf

# Optional: used only if you want the script to export supplier_case from Postgres
try:
    import psycopg2  # noqa: F401
except Exception:
    psycopg2 = None

# ---------- Paths ----------
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PURCHASES_DIRS = [DATA / "Monthly PO Data", DATA / "purchases"]
PURCHASES_DIR = next((d for d in PURCHASES_DIRS if d.exists()), PURCHASES_DIRS[0])
XML_PATH = DATA / "Supplier Transactions XML.xml"
PG_EXPORT_CSV = DATA / "supplier_case.csv"
ZCTA_TXT = DATA / "2021_Gaz_zcta_national.txt"
ZCTA_ZIP_ALT = Path("/mnt/data/2021_Gaz_zcta_national.zip")

# ---------- Toggles ----------
RUN_PURCHASES = os.environ.get("RUN_PURCHASES", "1") == "1"
RUN_INVOICES = os.environ.get("RUN_INVOICES", "1") == "1"
RUN_SUPPLIER_CASE = os.environ.get("RUN_SUPPLIER_CASE", "1") == "1"
RUN_ZCTA_WEATHER = os.environ.get("RUN_ZCTA_WEATHER", "1") == "1"
RUN_FINAL_JOIN = os.environ.get("RUN_FINAL_JOIN", "1") == "1"


# ---------- Snowflake helpers ----------
def connect():
    return sf.connect(
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PWD"],
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
    )


def run(conn, sql: str):
    with conn.cursor() as cs:
        cs.execute(sql)


def fetchall(conn, sql: str):
    with conn.cursor() as cs:
        cs.execute(sql)
        return cs.fetchall()


def ensure_context(conn):
    run(conn, f"USE WAREHOUSE {os.environ['SNOWFLAKE_WAREHOUSE']}")
    run(conn, f"USE DATABASE {os.environ['SNOWFLAKE_DATABASE']}")
    run(conn, f"USE SCHEMA {os.environ['SNOWFLAKE_SCHEMA']}")


# ---------- STEP 1–2: Purchases CSV ----------
def step_1_and_2_purchases(conn):
    print("\n=== STEP 1–2: Purchases CSV → purchases + purchases_poamount ===")
    files = sorted(glob.glob(str(PURCHASES_DIR / "*.csv")))
    if not files:
        print(f"[WARN] No CSVs found under: {PURCHASES_DIR}")
    else:
        run(
            conn,
            """
            CREATE OR REPLACE FILE FORMAT csv_fmt
              TYPE = CSV
              PARSE_HEADER = TRUE
              FIELD_DELIMITER = ','
              FIELD_OPTIONALLY_ENCLOSED_BY = '"'
              TRIM_SPACE = TRUE
              EMPTY_FIELD_AS_NULL = TRUE
              NULL_IF = ('', 'NULL')
              ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE
        """,
        )
        run(conn, "CREATE STAGE IF NOT EXISTS purchases_stage FILE_FORMAT = csv_fmt")
        with conn.cursor() as cs:
            for fp in files:
                uri = Path(fp).as_posix()
                cs.execute(
                    f"PUT 'file://{uri}' @purchases_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
                )
        print(f"PUT {len(files)} files → @purchases_stage")

    run(
        conn,
        """
        CREATE OR REPLACE TABLE purchases (
          PurchaseOrderID             NUMBER,
          SupplierID                  NUMBER,
          OrderDate                   DATE,
          ExpectedDeliveryDate        DATE,
          PurchaseOrderLineID         NUMBER,
          StockItemID                 NUMBER,
          OrderedOuters               NUMBER,
          Description                 STRING,
          ReceivedOuters              NUMBER,
          ExpectedUnitPricePerOuter   NUMBER(18,2),
          LastReceiptDate             DATE
        )
    """,
    )
    run(conn, "TRUNCATE TABLE purchases")

    with conn.cursor() as cs:
        cs.execute("""
            COPY INTO purchases
            FROM @purchases_stage
            FILE_FORMAT = (FORMAT_NAME = csv_fmt)
            MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
            ON_ERROR = 'CONTINUE'
            FORCE = TRUE
        """)
        print("COPY report (first 5 rows):", cs.fetchall()[:5])

    total = fetchall(conn, "SELECT COUNT(*) FROM purchases")[0][0]
    print("purchases rows:", total)

    run(
        conn,
        """
        CREATE OR REPLACE VIEW purchases_poamount AS
        SELECT
          PurchaseOrderID,
          SupplierID,
          SUM(NVL(ReceivedOuters,0) * NVL(ExpectedUnitPricePerOuter,0)) AS POAmount
        FROM purchases
        GROUP BY 1,2
    """,
    )
    print("purchases_poamount ready.")


# ---------- STEP 3–5: Invoices XML + Join ----------
def step_3_to_5_invoices_and_join(conn):
    print(
        "\n=== STEP 3–5: XML invoices → supplier_invoices → join to purchases_poamount ==="
    )
    if not XML_PATH.exists():
        raise FileNotFoundError(f"XML not found at {XML_PATH}")

    run(
        conn,
        """
        CREATE OR REPLACE FILE FORMAT xml_fmt
          TYPE = XML
          STRIP_OUTER_ELEMENT = FALSE
    """,
    )
    run(conn, "CREATE STAGE IF NOT EXISTS xml_stage FILE_FORMAT = xml_fmt")
    with conn.cursor() as cs:
        cs.execute(
            f"PUT 'file://{XML_PATH.as_posix()}' @xml_stage OVERWRITE=TRUE AUTO_COMPRESS=TRUE"
        )
        print("PUT XML:", cs.fetchall()[:1])
    print("Stage listing:", fetchall(conn, "LIST @xml_stage")[:3])

    run(conn, "CREATE OR REPLACE TABLE supplier_invoices_raw (v VARIANT)")
    run(conn, "TRUNCATE TABLE supplier_invoices_raw")
    run(
        conn,
        """
        COPY INTO supplier_invoices_raw
        FROM @xml_stage
        FILE_FORMAT = (TYPE = 'XML')
        ON_ERROR='CONTINUE'
    """,
    )
    print(
        "supplier_invoices_raw rows:",
        fetchall(conn, "SELECT COUNT(*) FROM supplier_invoices_raw")[0][0],
    )

    # Extract each <row> item from the top-level array v:"$"
    run(conn, "CREATE OR REPLACE TABLE supplier_invoices_rows_raw (row_elem VARIANT)")
    run(conn, "TRUNCATE TABLE supplier_invoices_rows_raw")
    run(
        conn,
        """
        INSERT INTO supplier_invoices_rows_raw
        SELECT f.value
        FROM supplier_invoices_raw,
             LATERAL FLATTEN(input => v:"$") f
    """,
    )
    print(
        "rows_raw count:",
        fetchall(conn, "SELECT COUNT(*) FROM supplier_invoices_rows_raw")[0][0],
    )

    # Pivot XML name/value pairs to columns, then cast
    run(
        conn,
        """
        CREATE OR REPLACE TABLE supplier_invoices_pivot AS
        SELECT
            row_elem,
            MAX(CASE WHEN f.value:"@"::STRING = 'SupplierTransactionID' THEN f.value:"$" END) AS SupplierTransactionID,
            MAX(CASE WHEN f.value:"@"::STRING = 'SupplierID'           THEN f.value:"$" END) AS SupplierID,
            MAX(CASE WHEN f.value:"@"::STRING = 'PurchaseOrderID'      THEN f.value:"$" END) AS PurchaseOrderID,
            MAX(CASE WHEN f.value:"@"::STRING = 'TransactionDate'      THEN f.value:"$" END) AS TransactionDate,
            MAX(CASE WHEN f.value:"@"::STRING = 'AmountExcludingTax'   THEN f.value:"$" END) AS AmountExcludingTax,
            MAX(CASE WHEN f.value:"@"::STRING = 'TransactionAmount'    THEN f.value:"$" END) AS TransactionAmount,
            MAX(CASE WHEN f.value:"@"::STRING = 'TaxAmount'            THEN f.value:"$" END) AS TaxAmount
        FROM supplier_invoices_rows_raw,
             LATERAL FLATTEN(input => row_elem:"$") f
        GROUP BY row_elem
    """,
    )
    run(
        conn,
        """
        CREATE OR REPLACE TABLE supplier_invoices AS
        SELECT
            SupplierTransactionID::NUMBER AS SupplierTransactionID,
            SupplierID::NUMBER AS SupplierID,
            CASE WHEN PurchaseOrderID::STRING = '' THEN NULL
                 ELSE PurchaseOrderID::NUMBER END  AS PurchaseOrderID,
            TRY_TO_DATE(TransactionDate::STRING)   AS TransactionDate,
            AmountExcludingTax::NUMBER(18,2)       AS AmountExcludingTax,
            TransactionAmount::NUMBER(18,2)        AS TransactionAmount,
            TaxAmount::NUMBER(18,2)                AS TaxAmount
        FROM supplier_invoices_pivot
        WHERE SupplierTransactionID IS NOT NULL
    """,
    )
    print(
        "invoices sample:",
        fetchall(
            conn,
            "SELECT * FROM supplier_invoices ORDER BY SupplierTransactionID LIMIT 5",
        ),
    )

    # Final PO+Invoice table (not MV; joins in MVs are restricted)
    run(
        conn,
        """
        CREATE OR REPLACE TABLE purchase_orders_and_invoices AS
        SELECT
          i.PurchaseOrderID,
          i.SupplierID,
          i.TransactionDate,
          p.POAmount,
          i.AmountExcludingTax,
          (i.AmountExcludingTax - p.POAmount) AS invoiced_vs_quoted
        FROM supplier_invoices i
        JOIN purchases_poamount p
          ON p.PurchaseOrderID = i.PurchaseOrderID
         AND p.SupplierID      = i.SupplierID
    """,
    )
    print(
        "PO+Invoice sample:",
        fetchall(
            conn,
            "SELECT * FROM purchase_orders_and_invoices ORDER BY PurchaseOrderID LIMIT 5",
        ),
    )


# ---------- STEP 6: supplier_case CSV (from Postgres export you created) ----------
def step_6_supplier_case(conn):
    print("\n=== STEP 6: supplier_case from Postgres → CSV → Snowflake ===")
    if not PG_EXPORT_CSV.exists():
        print(f"[SKIP] supplier_case CSV not found at {PG_EXPORT_CSV}")
        print("       Export it (you already did via VSCode) and re-run this step.")
        return

    # Named CSV format + stage + PUT
    run(
        conn,
        """
            CREATE OR REPLACE FILE FORMAT supplier_case_csv_fmt
            TYPE = CSV
            PARSE_HEADER = TRUE
            FIELD_DELIMITER = ','
            FIELD_OPTIONALLY_ENCLOSED_BY = '"'
            TRIM_SPACE = TRUE
            EMPTY_FIELD_AS_NULL = TRUE
            NULL_IF = ('', 'NULL')

    """,
    )
    run(
        conn,
        "CREATE STAGE IF NOT EXISTS supplier_case_stage FILE_FORMAT = supplier_case_csv_fmt",
    )
    with conn.cursor() as cs:
        cs.execute(
            f"PUT 'file://{PG_EXPORT_CSV.as_posix()}' @supplier_case_stage OVERWRITE=TRUE AUTO_COMPRESS=TRUE"
        )
        print("PUT supplier_case CSV:", cs.fetchall()[:1])

    # Create the table to match your CSV header exactly (types chosen to be safe)
    run(conn, "DROP TABLE IF EXISTS supplier_case")
    run(
        conn,
        """
        CREATE TABLE supplier_case (
          supplierid NUMBER,
          suppliername STRING,
          suppliercategoryid NUMBER,
          primarycontactpersonid NUMBER,
          alternatecontactpersonid NUMBER,
          deliverymethodid NUMBER,
          postalcityid NUMBER,
          supplierreference STRING,
          bankaccountname STRING,
          bankaccountbranch STRING,
          bankaccountcode STRING,
          bankaccountnumber STRING,
          bankinternationalcode STRING,
          paymentdays NUMBER,
          internalcomments STRING,
          phonenumber STRING,
          faxnumber STRING,
          websiteurl STRING,
          deliveryaddressline1 STRING,
          deliveryaddressline2 STRING,
          deliverypostalcode STRING,
          deliverylocation STRING,
          postaladdressline1 STRING,
          postaladdressline2 STRING,
          postalpostalcode STRING,
          lasteditedby NUMBER,
          validfrom STRING,
          validto STRING
        )
    """,
    )

    # COPY using header-name matching (no inline PARSE_HEADER — we use FORMAT_NAME)
    run(
        conn,
        """
        COPY INTO supplier_case
        FROM @supplier_case_stage
        FILE_FORMAT = (FORMAT_NAME = supplier_case_csv_fmt)
        MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
        ON_ERROR = 'CONTINUE'
        FORCE = TRUE
    """,
    )

    print(
        "supplier_case rows:",
        fetchall(conn, "SELECT COUNT(*) FROM supplier_case")[0][0],
    )
    print(
        "supplier_case sample:",
        fetchall(
            conn,
            "SELECT supplierid, suppliername, postalpostalcode FROM supplier_case ORDER BY supplierid LIMIT 5",
        ),
    )


# ---------- STEP 7: ZCTA + NOAA Weather ----------
def ensure_zcta_txt():
    if ZCTA_TXT.exists():
        return
    if ZCTA_ZIP_ALT.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(ZCTA_ZIP_ALT, "r") as z:
            for name in z.namelist():
                if name.endswith(".txt"):
                    z.extract(name, DATA)
                    (DATA / name).rename(ZCTA_TXT)
                    print("Unzipped ZCTA to:", ZCTA_TXT)
                    return


def detect_high_temp_column(conn):
    override = os.environ.get("HIGH_TEMP_COL")
    if override:
        return override
    try:
        rows = fetchall(
            conn,
            "SHOW COLUMNS IN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES",
        )
        names = [r[1] for r in rows if len(r) > 1]
        cands = (
            [n for n in names if "TEMP" in n.upper() and "MAX" in n.upper()]
            or [n for n in names if "TMAX" in n.upper()]
            or [n for n in names if "HIGH" in n.upper() and "TEMP" in n.upper()]
        )
        return cands[0] if cands else "DAILY_MAX_TEMPERATURE"
    except Exception:
        return "DAILY_MAX_TEMPERATURE"


def step_7_weather(conn):
    print("\n=== STEP 7: ZCTA + NOAA weather (Marketplace subscription required) ===")
    ensure_zcta_txt()
    if not ZCTA_TXT.exists():
        print(f"[SKIP] ZCTA TXT not found at {ZCTA_TXT}. Put it there and rerun.")
        return

    run(
        conn,
        """
        CREATE OR REPLACE FILE FORMAT tsv_fmt
          TYPE = CSV
          PARSE_HEADER = TRUE
          FIELD_DELIMITER = '\t'
          FIELD_OPTIONALLY_ENCLOSED_BY = '"'
          TRIM_SPACE = TRUE
          EMPTY_FIELD_AS_NULL = TRUE
          NULL_IF = ('', 'NULL')
    """,
    )
    run(conn, "CREATE STAGE IF NOT EXISTS zcta_stage FILE_FORMAT = tsv_fmt")
    with conn.cursor() as cs:
        cs.execute(
            f"PUT 'file://{ZCTA_TXT.as_posix()}' @zcta_stage OVERWRITE=TRUE AUTO_COMPRESS=TRUE"
        )
        print("PUT ZCTA TXT:", cs.fetchall()[:1])

    run(conn, "DROP TABLE IF EXISTS zcta")
    run(
        conn,
        """
        CREATE TABLE zcta (
          GEOID STRING,
          INTPTLAT FLOAT,
          INTPTLONG FLOAT
        )
    """,
    )
    run(
        conn,
        """
        COPY INTO zcta
        FROM @zcta_stage
        FILE_FORMAT=(FORMAT_NAME=tsv_fmt)
        MATCH_BY_COLUMN_NAME=CASE_INSENSITIVE
        ON_ERROR='CONTINUE'
    """,
    )
    print("zcta sample:", fetchall(conn, "SELECT * FROM zcta LIMIT 5"))

    # Unique supplier ZIPs → centroids
    run(conn, "DROP TABLE IF EXISTS supplier_zips")
    run(
        conn,
        """
        CREATE TABLE supplier_zips AS
        SELECT DISTINCT LPAD(PostalPostalCode::STRING, 5, '0') AS ZIP
        FROM supplier_case
        WHERE PostalPostalCode IS NOT NULL
    """,
    )
    run(conn, "DROP TABLE IF EXISTS supplier_zip_centroids")
    run(
        conn,
        """
        CREATE TABLE supplier_zip_centroids AS
        SELECT s.ZIP, z.INTPTLAT AS lat, z.INTPTLONG AS lon
        FROM supplier_zips s
        JOIN zcta z ON z.GEOID = s.ZIP
    """,
    )
    print(
        "centroids sample:",
        fetchall(conn, "SELECT * FROM supplier_zip_centroids LIMIT 5"),
    )

    # Nearest station per ZIP using Haversine distance
    run(conn, "DROP TABLE IF EXISTS supplier_nearest_station")
    run(
        conn,
        """
        CREATE TABLE supplier_nearest_station AS
        WITH pairs AS (
          SELECT
            c.ZIP,
            s.STATION_ID,
            s.LATITUDE  AS s_lat,
            s.LONGITUDE AS s_lon,
            c.lat       AS z_lat,
            c.lon       AS z_lon,
            2 * 6371 * ASIN(
              SQRT(
                POWER(SIN(RADIANS((s.LATITUDE  - c.lat)/2)), 2) +
                COS(RADIANS(c.lat)) * COS(RADIANS(s.LATITUDE)) *
                POWER(SIN(RADIANS((s.LONGITUDE - c.lon)/2)), 2)
              )
            ) AS km
          FROM supplier_zip_centroids c
          JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_STATION_INDEX s
        )
        SELECT ZIP, STATION_ID, km
        FROM (
          SELECT *, ROW_NUMBER() OVER (PARTITION BY ZIP ORDER BY km) AS rn
          FROM pairs
        )
        WHERE rn = 1
    """,
    )
    print(
        "nearest station sample:",
        fetchall(
            conn,
            "SELECT ZIP, STATION_ID, km FROM supplier_nearest_station ORDER BY km LIMIT 5",
        ),
    )

    high_col = detect_high_temp_column(conn)
    print("Using high-temp column:", high_col)

    run(conn, "DROP TABLE IF EXISTS supplier_zip_code_weather")
    run(
        conn,
        f"""
        CREATE TABLE supplier_zip_code_weather AS
        SELECT
          n.ZIP,
          t.OBSERVATION_DATE::DATE AS DATE,
          t.{high_col}             AS HIGH_TEMP
        FROM supplier_nearest_station n
        JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES t
          ON t.STATION_ID = n.STATION_ID
        WHERE t.{high_col} IS NOT NULL
    """,
    )
    print(
        "weather sample:",
        fetchall(conn, "SELECT * FROM supplier_zip_code_weather ORDER BY DATE LIMIT 5"),
    )


# ---------- STEP 8: Final join ----------
def step_8_final_join(conn):
    print("\n=== STEP 8: Final join (PO+Invoice + supplier_case + weather) ===")
    run(
        conn,
        """
        CREATE OR REPLACE TABLE final_purchase_weather AS
        SELECT
          poi.PurchaseOrderID,
          poi.SupplierID,
          poi.TransactionDate,
          poi.POAmount,
          poi.AmountExcludingTax,
          poi.invoiced_vs_quoted,
          sc.PostalPostalCode AS ZIP,
          w.DATE              AS WeatherDate,
          w.HIGH_TEMP
        FROM purchase_orders_and_invoices poi
        JOIN supplier_case sc
          ON sc.SupplierID = poi.SupplierID
        JOIN supplier_zip_code_weather w
          ON w.ZIP = LPAD(sc.PostalPostalCode::STRING,5,'0')
         AND w.DATE = poi.TransactionDate
    """,
    )
    print(
        "final rows:",
        fetchall(conn, "SELECT COUNT(*) FROM final_purchase_weather")[0][0],
    )
    print(
        "final sample:",
        fetchall(
            conn,
            "SELECT * FROM final_purchase_weather ORDER BY PurchaseOrderID LIMIT 10",
        ),
    )


# ---------- Main ----------
def main():
    print("=== START case_all_in_one.py ===")
    with connect() as conn:
        ensure_context(conn)

        if RUN_PURCHASES:
            step_1_and_2_purchases(conn)
        if RUN_INVOICES:
            step_3_to_5_invoices_and_join(conn)
        if RUN_SUPPLIER_CASE:
            step_6_supplier_case(conn)
        if RUN_ZCTA_WEATHER:
            step_7_weather(conn)
        if RUN_FINAL_JOIN:
            step_8_final_join(conn)

        ctx = fetchall(
            conn, "SELECT CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()"
        )
        print("Context:", ctx)
    print("=== END case_all_in_one.py ===")


if __name__ == "__main__":
    main()
