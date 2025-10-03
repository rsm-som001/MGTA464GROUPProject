#!/usr/bin/env python3
# MSBA Case – All-in-one script (Q1–Q8)
# Runs end-to-end Snowflake steps with minimal Python; heavy work happens in SQL.
#
# Deliverable notes:
# - Code is annotated by assignment steps (Q1–Q8; with substeps like 1a–1d, 3a, 5a, 7a–7b).
# - Marketplace subscription to the NOAA datasets is a one-time manual UI step (before Q7).

# ==============================
# Required Snowflake environment
# ==============================
# export SNOWFLAKE_ACCOUNT="pandixv-mab06935"
# export SNOWFLAKE_USER="BEN26MA"
# export SNOWFLAKE_PWD="yourpassword"
# export SNOWFLAKE_ROLE="ACCOUNTADMIN"
# export SNOWFLAKE_WAREHOUSE="COMPUTE_WH"    # or MY_FIRST_WAREHOUSE
# export SNOWFLAKE_DATABASE="TESTDB"
# export SNOWFLAKE_SCHEMA="TESTSCHEMA"
#
# Optional toggles to run parts selectively (default ON):
# export RUN_PURCHASES=1
# export RUN_INVOICES=1
# export RUN_SUPPLIER_CASE=1
# export RUN_ZCTA_WEATHER=1
# export RUN_FINAL_JOIN=1
#
# Optional Postgres env (if you want to automate exporting supplier_case) – Q6 pre-req:
# export PGHOST=... PGUSER=... PGPASSWORD=... PGDATABASE=... [PGPORT=5432]
#
# Optional NOAA high-temp column override – Q7 nicety:
# export HIGH_TEMP_COL="DAILY_MAX_TEMPERATURE"
#
# Expected local data:
#   data/Monthly PO Data/*.csv         (41 CSVs)                   [Q1]
#   data/Supplier Transactions XML.xml (supplier invoices XML)      [Q3]
#   data/supplier_case.csv             (your Postgres export)       [Q6]
#   data/2021_Gaz_zcta_national.txt    (unzipped Census ZCTA file)  [Q7a]

import os
import glob
from pathlib import Path
import snowflake.connector as sf

# Optional .env loading (won’t fail if not installed)
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

# Optional: psycopg2 if you decide to automate Postgres export in Q6
try:
    import psycopg2  # noqa: F401
except Exception:
    psycopg2 = None

# ------------------------------
# Paths used across the script
# ------------------------------
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PURCHASES_DIRS = [DATA / "Monthly PO Data", DATA / "purchases"]  # Q1 convenience
PURCHASES_DIR = next((d for d in PURCHASES_DIRS if d.exists()), PURCHASES_DIRS[0])
XML_PATH = DATA / "Supplier Transactions XML.xml"  # Q3
PG_EXPORT_CSV = DATA / "supplier_case.csv"  # Q6
ZCTA_TXT = DATA / "2021_Gaz_zcta_national.txt"  # Q7a
ZCTA_ZIP_ALT = Path("/mnt/data/2021_Gaz_zcta_national.zip")  # Q7a convenience

# ------------------------------
# Part toggles (default ON)
# ------------------------------
RUN_PURCHASES = os.environ.get("RUN_PURCHASES", "1") == "1"  # Q1–Q2
RUN_INVOICES = os.environ.get("RUN_INVOICES", "1") == "1"  # Q3–Q5
RUN_SUPPLIER_CASE = os.environ.get("RUN_SUPPLIER_CASE", "1") == "1"  # Q6
RUN_ZCTA_WEATHER = os.environ.get("RUN_ZCTA_WEATHER", "1") == "1"  # Q7
RUN_FINAL_JOIN = os.environ.get("RUN_FINAL_JOIN", "1") == "1"  # Q8


# ===========================
# Common Snowflake utilities
# ===========================
def connect():
    required = [
        "SNOWFLAKE_USER",
        "SNOWFLAKE_PWD",
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_ROLE",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_DATABASE",
        "SNOWFLAKE_SCHEMA",
    ]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        raise ValueError(f"Missing required env vars: {', '.join(missing)}")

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


# ===========================================
# Q1–Q2 Purchases CSV → table + POAmount view
#   1a–1d: staging with FILE FORMAT + PUT via glob + COPY INTO + typed DDL
#   2: POAmount = SUM(ReceivedOuters * ExpectedUnitPricePerOuter)
# ===========================================
def step_1_and_2_purchases(conn):
    print("\n=== Q1–Q2: Purchases CSV → purchases + purchases_poamount ===")
    files = sorted(glob.glob(str(PURCHASES_DIR / "*.csv")))
    if not files:
        print(f"[WARN] No CSVs under: {PURCHASES_DIR}")
    else:
        run(
            conn,
            """
            CREATE OR REPLACE FILE FORMAT csv_fmt
              TYPE=CSV PARSE_HEADER=TRUE FIELD_DELIMITER=',' FIELD_OPTIONALLY_ENCLOSED_BY='"'
              TRIM_SPACE=TRUE EMPTY_FIELD_AS_NULL=TRUE NULL_IF=('', 'NULL')
              ERROR_ON_COLUMN_COUNT_MISMATCH=FALSE
        """,
        )
        run(conn, "CREATE STAGE IF NOT EXISTS purchases_stage FILE_FORMAT = csv_fmt")
        with conn.cursor() as cs:
            for fp in files:
                cs.execute(
                    f"PUT 'file://{Path(fp).as_posix()}' @purchases_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
                )
        print(f"PUT {len(files)} files → @purchases_stage")

    run(
        conn,
        """
        CREATE OR REPLACE TABLE purchases (
          PurchaseOrderID           NUMBER,
          SupplierID                NUMBER,
          OrderDate                 DATE,
          ExpectedDeliveryDate      DATE,
          PurchaseOrderLineID       NUMBER,
          StockItemID               NUMBER,
          OrderedOuters             NUMBER,
          Description               STRING,
          ReceivedOuters            NUMBER,
          ExpectedUnitPricePerOuter NUMBER(18,2),
          LastReceiptDate           DATE
        )
    """,
    )
    run(conn, "TRUNCATE TABLE purchases")

    with conn.cursor() as cs:
        cs.execute("""
            COPY INTO purchases
            FROM @purchases_stage
            FILE_FORMAT=(FORMAT_NAME=csv_fmt)
            MATCH_BY_COLUMN_NAME=CASE_INSENSITIVE
            ON_ERROR='CONTINUE' FORCE=TRUE
        """)
        print("COPY report (first 5 rows):", cs.fetchall()[:5])

    total = fetchall(conn, "SELECT COUNT(*) FROM purchases")[0][0]
    print("purchases rows:", total)

    run(
        conn,
        """
        CREATE OR REPLACE VIEW purchases_poamount AS
        SELECT
          PurchaseOrderID, SupplierID,
          SUM(NVL(ReceivedOuters,0)*NVL(ExpectedUnitPricePerOuter,0)) AS POAmount
        FROM purchases
        GROUP BY 1,2
    """,
    )
    print("purchases_poamount ready.")


# =======================================================
# Q3–Q5 Invoices XML → shred → join → invoiced_vs_quoted
#   3a: COPY XML to VARIANT, FLATTEN, pivot to columns
#   4 : Inner join to purchases_poamount
#   5 : invoiced_vs_quoted = AmountExcludingTax - POAmount
#   5a: Saved as TABLE (MV not used due to join restrictions)
# =======================================================
def step_3_to_5_invoices_and_join(conn):
    print(
        "\n=== Q3–Q5: XML invoices → supplier_invoices → join to purchases_poamount ==="
    )
    if not XML_PATH.exists():
        raise FileNotFoundError(f"XML not found at {XML_PATH}")

    run(
        conn, "CREATE OR REPLACE FILE FORMAT xml_fmt TYPE=XML STRIP_OUTER_ELEMENT=FALSE"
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
        FROM @xml_stage FILE_FORMAT=(TYPE='XML') ON_ERROR='CONTINUE'
    """,
    )
    print(
        "supplier_invoices_raw rows:",
        fetchall(conn, "SELECT COUNT(*) FROM supplier_invoices_raw")[0][0],
    )

    run(conn, "CREATE OR REPLACE TABLE supplier_invoices_rows_raw (row_elem VARIANT)")
    run(conn, "TRUNCATE TABLE supplier_invoices_rows_raw")
    run(
        conn,
        """
        INSERT INTO supplier_invoices_rows_raw
        SELECT f.value
        FROM supplier_invoices_raw, LATERAL FLATTEN(input => v:"$") f
    """,
    )
    print(
        "rows_raw count:",
        fetchall(conn, "SELECT COUNT(*) FROM supplier_invoices_rows_raw")[0][0],
    )

    run(
        conn,
        """
        CREATE OR REPLACE TABLE supplier_invoices_pivot AS
        SELECT
          row_elem,
          MAX(CASE WHEN f.value:"@"::STRING='SupplierTransactionID' THEN f.value:"$" END) AS SupplierTransactionID,
          MAX(CASE WHEN f.value:"@"::STRING='SupplierID'           THEN f.value:"$" END) AS SupplierID,
          MAX(CASE WHEN f.value:"@"::STRING='PurchaseOrderID'      THEN f.value:"$" END) AS PurchaseOrderID,
          MAX(CASE WHEN f.value:"@"::STRING='TransactionDate'      THEN f.value:"$" END) AS TransactionDate,
          MAX(CASE WHEN f.value:"@"::STRING='AmountExcludingTax'   THEN f.value:"$" END) AS AmountExcludingTax,
          MAX(CASE WHEN f.value:"@"::STRING='TransactionAmount'    THEN f.value:"$" END) AS TransactionAmount,
          MAX(CASE WHEN f.value:"@"::STRING='TaxAmount'            THEN f.value:"$" END) AS TaxAmount
        FROM supplier_invoices_rows_raw, LATERAL FLATTEN(input => row_elem:"$") f
        GROUP BY row_elem
    """,
    )
    run(
        conn,
        """
        CREATE OR REPLACE TABLE supplier_invoices AS
        SELECT
          SupplierTransactionID::NUMBER AS SupplierTransactionID,
          SupplierID::NUMBER            AS SupplierID,
          CASE WHEN PurchaseOrderID::STRING='' THEN NULL ELSE PurchaseOrderID::NUMBER END AS PurchaseOrderID,
          TRY_TO_DATE(TransactionDate::STRING) AS TransactionDate,
          AmountExcludingTax::NUMBER(18,2)     AS AmountExcludingTax,
          TransactionAmount::NUMBER(18,2)      AS TransactionAmount,
          TaxAmount::NUMBER(18,2)              AS TaxAmount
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

    run(
        conn,
        """
        CREATE OR REPLACE TABLE purchase_orders_and_invoices AS
        SELECT
          i.PurchaseOrderID, i.SupplierID, i.TransactionDate,
          p.POAmount, i.AmountExcludingTax,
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


# =======================================================
# Q6 supplier_case from Postgres (exported CSV) → stage → table
#   6a: (Optional) use psycopg2 to export to CSV on disk
#   6b: COPY INTO using header-name matching; typed table
# =======================================================
def step_6_supplier_case(conn):
    print("\n=== Q6: supplier_case from Postgres → CSV → Snowflake ===")
    if not PG_EXPORT_CSV.exists():
        print(
            f"[SKIP] supplier_case CSV not found at {PG_EXPORT_CSV}  (export it, then re-run)"
        )
        return

    run(
        conn,
        """
        CREATE OR REPLACE FILE FORMAT supplier_case_csv_fmt
        TYPE=CSV PARSE_HEADER=TRUE FIELD_DELIMITER=',' FIELD_OPTIONALLY_ENCLOSED_BY='"'
        TRIM_SPACE=TRUE EMPTY_FIELD_AS_NULL=TRUE NULL_IF=('', 'NULL')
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

    run(conn, "DROP TABLE IF EXISTS supplier_case")
    run(
        conn,
        """
        CREATE TABLE supplier_case (
          supplierid NUMBER, suppliername STRING, suppliercategoryid NUMBER,
          primarycontactpersonid NUMBER, alternatecontactpersonid NUMBER,
          deliverymethodid NUMBER, postalcityid NUMBER, supplierreference STRING,
          bankaccountname STRING, bankaccountbranch STRING, bankaccountcode STRING,
          bankaccountnumber STRING, bankinternationalcode STRING, paymentdays NUMBER,
          internalcomments STRING, phonenumber STRING, faxnumber STRING, websiteurl STRING,
          deliveryaddressline1 STRING, deliveryaddressline2 STRING, deliverypostalcode STRING,
          deliverylocation STRING, postaladdressline1 STRING, postaladdressline2 STRING,
          postalpostalcode STRING, lasteditedby NUMBER, validfrom STRING, validto STRING
        )
    """,
    )
    run(
        conn,
        """
        COPY INTO supplier_case
        FROM @supplier_case_stage
        FILE_FORMAT=(FORMAT_NAME=supplier_case_csv_fmt)
        MATCH_BY_COLUMN_NAME=CASE_INSENSITIVE
        ON_ERROR='CONTINUE' FORCE=TRUE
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


# =======================================================
# Q7 NOAA Marketplace + ZCTA → nearest station → ZIP weather
#   Pre-req: subscribe to:
#     WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES
#     WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_STATION_INDEX
#   7a: Load ZCTA (GEOID, INTPTLAT, INTPTLONG)
#   7b: Build supplier_zip_code_weather (ZIP, DATE, HIGH_TEMP)
# =======================================================


def q_ident(name: str) -> str:
    """Safely quote a Snowflake identifier (handles spaces/special chars)."""
    return '"' + name.replace('"', '""') + '"'


def list_columns(conn, fq_table: str):
    """Return column names using DESC TABLE (name is at index 0)."""
    rows = fetchall(conn, f"DESC TABLE {fq_table}")
    return [r[0] for r in rows if len(r) > 0 and isinstance(r[0], str)]


def detect_station_keys(conn):
    """
    Detect the station key column names for BOTH datasets.
    If detection fails on your account, set env overrides:
      STATION_KEY_INDEX, STATION_KEY_TIMESERIES
    """
    idx_env = os.environ.get("STATION_KEY_INDEX")
    ts_env = os.environ.get("STATION_KEY_TIMESERIES")
    if idx_env and ts_env:
        print("Using env overrides for station keys:", idx_env, ts_env)
        return idx_env, ts_env

    idx_cols = list_columns(
        conn, "WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_STATION_INDEX"
    )
    ts_cols = list_columns(
        conn, "WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES"
    )

    print("Station Index columns:", idx_cols)
    print("Timeseries columns:", ts_cols)

    preferred = [
        "STATION_ID",
        "STATION",
        "STATION_IDENTIFIER",
        "STATION_CODE",
        "GHCND_STATION_ID",
        "GHCND_ID",
        "WBAN_ID",
        "WEATHER_STATION_ID",
    ]

    def pick(cols):
        for c in preferred:
            if c in cols:
                return c
        # any column containing STATION
        cands = [c for c in cols if "STATION" in c.upper()]
        if cands:
            return cands[0]
        # any *_ID as a last resort
        cands = [c for c in cols if c.upper().endswith("_ID")]
        return cands[0] if cands else None

    idx_key = pick(idx_cols)
    ts_key = pick(ts_cols)
    if not idx_key or not ts_key:
        raise RuntimeError(
            "Could not detect station keys.\n"
            f"Station Index cols: {idx_cols}\n"
            f"Timeseries cols: {ts_cols}\n"
            "Set env vars STATION_KEY_INDEX and STATION_KEY_TIMESERIES to override."
        )
    print("Detected station keys ⇒ StationIndex:", idx_key, "| TimeSeries:", ts_key)
    return idx_key, ts_key


def detect_high_temp_column(conn):
    """Pick a daily high-temperature column, or use HIGH_TEMP_COL if provided."""
    override = os.environ.get("HIGH_TEMP_COL")
    if override:
        return override
    try:
        cols = list_columns(
            conn, "WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES"
        )
        print(
            "Available temperature columns:",
            [c for c in cols if "TEMP" in c.upper() or "TMAX" in c.upper()],
        )
        up = [c.upper() for c in cols]
        # preference order - try multiple patterns
        for rule in [
            lambda xs: [c for c in xs if "TMAX" in c],
            lambda xs: [c for c in xs if "TEMP" in c and "MAX" in c],
            lambda xs: [c for c in xs if "HIGH" in c and "TEMP" in c],
            lambda xs: [c for c in xs if "TEMPERATURE" in c and "MAX" in c],
            lambda xs: [c for c in xs if "TEMP" in c],  # any temp column as fallback
        ]:
            hit = rule(up)
            if hit:
                found_col = cols[up.index(hit[0])]
                print(f"Selected temperature column: {found_col}")
                return found_col
        # Log a warning and use a fallback column name
        print(
            "[WARN] No valid temperature column found. Using fallback: DAILY_MAX_TEMPERATURE"
        )
        return "DAILY_MAX_TEMPERATURE"
    except Exception as e:
        print(f"Error detecting temperature column: {e}")
        # Log an error and use a fallback column name
        print(
            "[ERROR] Could not find any valid temperature column. Using fallback: DAILY_MAX_TEMPERATURE"
        )
        return "DAILY_MAX_TEMPERATURE"


# =======================================================
# Q7 NOAA Marketplace + ZCTA → nearest station → ZIP weather
# =======================================================
# --- Detect a usable DATE expression from the NOAA timeseries table ---
def detect_timeseries_date_expr(conn):
    """
    Returns (date_expr_sql, chosen_column_name) for the Cybersyn NOAA timeseries.
    It inspects column names & types and builds a safe CAST/TRY_TO_DATE as needed.
    """
    rows = fetchall(
        conn, "DESC TABLE WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES"
    )
    cols = [(r[0], r[1]) for r in rows if len(r) > 1 and isinstance(r[0], str)]
    if not cols:
        # Absolute fallback
        return "CURRENT_DATE()", "<current_date>"

    # preference by name
    preferred_names = [
        "OBSERVATION_DATE",
        "DATE",
        "DAY",
        "MEASUREMENT_DATE",
        "VALID_DATE",
        "OBS_DATE",
        "DATE_VALID",
    ]
    name_to_dtype = {name: dtype for name, dtype in cols}
    upper_map = {name.upper(): name for name, _ in cols}

    def build_expr(col_name, dtype):
        u = (dtype or "").upper()
        q = q_ident(col_name)
        if "DATE" in u:
            return f"t.{q}"
        if "TIMESTAMP" in u or "TIME" in u:
            return f"CAST(t.{q} AS DATE)"
        return f"TRY_TO_DATE(t.{q})"

    # try preferred names (case-insensitive)
    for pref in preferred_names:
        if pref in upper_map:
            name = upper_map[pref]
            return build_expr(name, name_to_dtype.get(name)), name

    # try by type first (DATE/TIMESTAMP)
    for name, dtype in cols:
        u = (dtype or "").upper()
        if "DATE" in u or "TIMESTAMP" in u or "TIME" in u:
            return build_expr(name, dtype), name

    # try any name containing DATE/DAY
    for name, dtype in cols:
        if "DATE" in name.upper() or "DAY" in name.upper():
            return build_expr(name, dtype), name

    # final fallback: first column, try to cast
    name, dtype = cols[0]
    return build_expr(name, dtype), name


# --- Q7 helper: ensure ZCTA TXT exists (unzips alternate ZIP if present) ---
def ensure_zcta_txt():
    """
    Make sure data/2021_Gaz_zcta_national.txt exists.
    If only a ZIP is available at /mnt/data/2021_Gaz_zcta_national.zip,
    unzip the first .txt inside it into DATA and rename to the expected path.
    """
    try:
        if ZCTA_TXT.exists():
            return
        if ZCTA_ZIP_ALT.exists():
            DATA.mkdir(parents=True, exist_ok=True)
            import zipfile as _zf  # local alias to avoid shadowing

            with _zf.ZipFile(ZCTA_ZIP_ALT, "r") as z:
                # pick the first .txt in the archive
                txt_members = [n for n in z.namelist() if n.lower().endswith(".txt")]
                if not txt_members:
                    print(f"[WARN] No .txt found inside {ZCTA_ZIP_ALT}")
                    return
                member = txt_members[0]
                z.extract(member, DATA)
                extracted = DATA / member
                # if the txt landed in a subfolder, move it to the expected path
                extracted.parent.mkdir(parents=True, exist_ok=True)
                extracted.rename(ZCTA_TXT)
                print("Unzipped ZCTA to:", ZCTA_TXT)
        # If neither TXT nor ZIP exists, step_7_weather will print a SKIP message.
    except Exception as e:
        print(f"[WARN] ensure_zcta_txt failed: {e}")


def step_7_weather(conn):
    print("\n=== Q7: ZCTA + NOAA weather (Marketplace subscription required) ===")
    ensure_zcta_txt()
    if not ZCTA_TXT.exists():
        print(f"[SKIP] ZCTA TXT not found at {ZCTA_TXT}. Put it there and rerun. (7a)")
        return

    # 7a) Stage + file format for the ZCTA TSV
    run(
        conn,
        """
        CREATE OR REPLACE FILE FORMAT tsv_fmt
          TYPE=CSV PARSE_HEADER=TRUE FIELD_DELIMITER='\t' FIELD_OPTIONALLY_ENCLOSED_BY='"'
          TRIM_SPACE=TRUE EMPTY_FIELD_AS_NULL=TRUE NULL_IF=('', 'NULL')
        """,
    )
    run(conn, "CREATE STAGE IF NOT EXISTS zcta_stage FILE_FORMAT = tsv_fmt")
    with conn.cursor() as cs:
        cs.execute(
            f"PUT 'file://{ZCTA_TXT.as_posix()}' @zcta_stage OVERWRITE=TRUE AUTO_COMPRESS=TRUE"
        )
        print("PUT ZCTA TXT:", cs.fetchall()[:1])

    # 7a) Robust load: select needed columns directly from the staged file
    # 2021 Gaz ZCTA columns: $1=GEOID, $8=INTPTLAT, $9=INTPTLONG
    run(conn, "DROP TABLE IF EXISTS zcta")
    run(
        conn,
        """
        CREATE TABLE zcta AS
        SELECT
          $1::STRING         AS GEOID,
          TRY_TO_DOUBLE($8)  AS INTPTLAT,
          TRY_TO_DOUBLE($9)  AS INTPTLONG
        FROM @zcta_stage (FILE_FORMAT => tsv_fmt)
        WHERE $1 IS NOT NULL
        """,
    )
    print("zcta row count:", fetchall(conn, "SELECT COUNT(*) FROM zcta")[0][0])
    print("zcta sample:", fetchall(conn, "SELECT * FROM zcta LIMIT 5"))

    # 7b) Supplier ZIPs → centroids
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

    # 7b) Nearest station per ZIP (CROSS JOIN + Haversine)
    run(conn, "DROP TABLE IF EXISTS supplier_nearest_station")
    idx_key, ts_key = detect_station_keys(conn)  # e.g., NOAA_WEATHER_STATION_ID in both
    q_idx, q_ts = q_ident(idx_key), q_ident(ts_key)

    run(
        conn,
        f"""
        CREATE TABLE supplier_nearest_station AS
        WITH pairs AS (
          SELECT
            c.ZIP,
            s.{q_idx} AS STATION_ID,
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
          CROSS JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_STATION_INDEX s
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

    # 7b) Build daily ZIP weather from normalized time-series:
    # - DATE/DATETIME live in columns like DATE or DATETIME → detect and cast
    # - temperature value is in VALUE
    # - choose rows where VARIABLE or VARIABLE_NAME indicate daily max temperature
    date_expr, date_col = detect_timeseries_date_expr(conn)
    print("Using timeseries date column:", date_col)

    run(conn, "DROP TABLE IF EXISTS supplier_zip_code_weather")
    run(
        conn,
        f"""
        CREATE TABLE supplier_zip_code_weather AS
        SELECT
          n.ZIP,
          {date_expr}               AS DATE,
          /* Single value per ZIP x DATE: if multiple match, take the max */
          MAX(t.VALUE)              AS HIGH_TEMP
        FROM supplier_nearest_station n
        JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES t
          ON t.{q_ts} = n.STATION_ID
        WHERE t.VALUE IS NOT NULL
          AND (
                 UPPER(t.VARIABLE) IN ('TMAX','DAILY_MAX_TEMPERATURE','MAX_TEMP','TMAX_DAILY')
              OR (UPPER(t.VARIABLE_NAME) LIKE '%MAX%' AND UPPER(t.VARIABLE_NAME) LIKE '%TEMP%')
          )
        GROUP BY n.ZIP, {date_expr}
        """,
    )
    print(
        "weather sample:",
        fetchall(
            conn, "SELECT * FROM supplier_zip_code_weather ORDER BY DATE, ZIP LIMIT 5"
        ),
    )


# ===========================================
# Q8 Final join (PO+Invoice + supplier + weather)
# Only include transactions with matching temperature readings
# ===========================================
def step_8_final_join(conn):
    print("\n=== Q8: Final join (PO+Invoice + supplier_case + weather) ===")
    run(
        conn,
        """
        CREATE OR REPLACE TABLE final_purchase_weather AS
        SELECT
          poi.PurchaseOrderID, poi.SupplierID, poi.TransactionDate,
          poi.POAmount, poi.AmountExcludingTax, poi.invoiced_vs_quoted,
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


# ================
# Orchestrator
# ================
def main():
    print("=== START case_all_in_one.py ===")
    with connect() as conn:
        ensure_context(conn)

        if RUN_PURCHASES:
            step_1_and_2_purchases(conn)  # Q1–Q2
        if RUN_INVOICES:
            step_3_to_5_invoices_and_join(conn)  # Q3–Q5
        if RUN_SUPPLIER_CASE:
            step_6_supplier_case(conn)  # Q6
        if RUN_ZCTA_WEATHER:
            step_7_weather(conn)  # Q7
        if RUN_FINAL_JOIN:
            step_8_final_join(conn)  # Q8

        ctx = fetchall(
            conn, "SELECT CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()"
        )
        print("Context:", ctx)
    print("=== END case_all_in_one.py ===")


if __name__ == "__main__":
    main()
