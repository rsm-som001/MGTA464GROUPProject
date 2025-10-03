# Import necessary libraries
import snowflake.connector
import glob
import xml.etree.ElementTree as ET
from datetime import datetime
import psycopg2
import csv


# Connect to Snowflake
conn = snowflake.connector.connect(
    user="g1zhao", password="Zgxtayron829766", account="KOILCIT-XBB06026"
)
cs = conn.cursor()

cs.execute("USE DATABASE testdb")
cs.execute("USE WAREHOUSE my_first_warehouse")
cs.execute("USE SCHEMA PUBLIC")

# ===========================================================
# STEP 1 & 2: Load Purchase Orders (CSV) + Calculate POAmount
# ===========================================================
cs.execute("""
    CREATE OR REPLACE TABLE purchases_data (
        PurchaseOrderID INT,
        SupplierID INT,
        OrderDate STRING,
        DeliveryMethodID INT,
        ContactPersonID INT,
        ExpectedDeliveryDate STRING,
        SupplierReference STRING,
        IsOrderFinalized INT,
        Comments STRING,
        InternalComments STRING,
        LastEditedBy INT,
        LastEditedWhen STRING,
        PurchaseOrderLineID INT,
        StockItemID INT,
        OrderedOuters INT,
        Description STRING,
        ReceivedOuters INT,
        PackageTypeID INT,
        ExpectedUnitPricePerOuter FLOAT,
        LastReceiptDate STRING,
        IsOrderLineFinalized INT,
        Right_LastEditedBy INT,
        Right_LastEditedWhen STRING
    )
""")

# ---------------------------
# File format & stage
# ---------------------------
cs.execute("""
    CREATE OR REPLACE FILE FORMAT my_csv_format
    TYPE = 'CSV'
    FIELD_OPTIONALLY_ENCLOSED_BY='"'
    SKIP_HEADER=1
""")

cs.execute("CREATE OR REPLACE STAGE po_stage FILE_FORMAT = my_csv_format")

# -----------------------
# Upload CSVs into stage
# -----------------------
file_path = "/home/jovyan/MGTA464/ETL_project/data/Data/monthly_po_data/*.csv"
for file in glob.glob(file_path):
    put_cmd = f"PUT file://{file} @po_stage OVERWRITE=TRUE"
    print(f"Uploading {file} ...")
    cs.execute(put_cmd)

# ----------------------------
# Load data into staging table
# ----------------------------
cs.execute("""
    COPY INTO purchases_data
    FROM @po_stage
    FILE_FORMAT = (FORMAT_NAME = my_csv_format)
    ON_ERROR = 'CONTINUE'
""")

# -----------------------
# Add POAmount column
# -----------------------
cs.execute("""
    ALTER TABLE purchases_data ADD COLUMN POAmount FLOAT
""")

cs.execute("""
    UPDATE purchases_data
    SET POAmount = ReceivedOuters * ExpectedUnitPricePerOuter
""")

# -----------------------
# Create final clean TABLE
# -----------------------
cs.execute("""
    CREATE OR REPLACE TABLE purchases_with_poamount AS
    SELECT
        PurchaseOrderID,
        SupplierID,
        TRY_TO_DATE(OrderDate, 'MM/DD/YYYY') AS OrderDate,
        DeliveryMethodID,
        ContactPersonID,
        TRY_TO_DATE(ExpectedDeliveryDate, 'MM/DD/YYYY') AS ExpectedDeliveryDate,
        SupplierReference,
        IsOrderFinalized,
        Comments,
        InternalComments,
        LastEditedBy,
        TRY_TO_TIMESTAMP(LastEditedWhen, 'MM/DD/YYYY HH24:MI') AS LastEditedWhen,
        PurchaseOrderLineID,
        StockItemID,
        OrderedOuters,
        Description,
        ReceivedOuters,
        PackageTypeID,
        ExpectedUnitPricePerOuter,
        TRY_TO_DATE(LastReceiptDate, 'MM/DD/YYYY') AS LastReceiptDate,
        IsOrderLineFinalized,
        Right_LastEditedBy,
        TRY_TO_TIMESTAMP(Right_LastEditedWhen, 'MM/DD/YYYY HH24:MI') AS Right_LastEditedWhen,
        POAmount
    FROM purchases_data
""")

# -----------------------
# Drop staging table
# -----------------------
cs.execute("DROP TABLE IF EXISTS purchases_data")

# -----------------------
# Verify sample result
# -----------------------
cs.execute("SELECT COUNT(*) FROM purchases_with_poamount")  # Row count
print("Row count in purchases_with_poamount table:", cs.fetchone()[0])

cs.execute("""
    SELECT PurchaseOrderID, OrderDate, POAmount
    FROM purchases_with_poamount
    ORDER BY OrderDate ASC
    LIMIT 10
""")
print(cs.fetchall())


# ==================================================================
# STEP 3: Supplier Transactions (XML) with Date + Timestamp Cleaning
# ==================================================================
def clean_date(value):
    """Return None if empty or invalid date string (YYYY-MM-DD)."""
    if not value or value.strip() == "":
        return None
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return value
    except ValueError:
        return None


def clean_timestamp(value):
    """Return None if empty or invalid timestamp (YYYY-MM-DD HH:MI:SS)."""
    if not value or value.strip() == "":
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            datetime.strptime(
                value.split(".")[0], fmt.split(".")[0]
            )  # drop microseconds if needed
            return value
        except ValueError:
            continue
    return None


xml_path = "/home/jovyan/MGTA464/ETL_project/data/Data/Supplier Transactions XML.xml"
tree = ET.parse(xml_path)
root = tree.getroot()

rows = []
for row in root.findall("row"):
    transaction_date = clean_date(row.findtext("TransactionDate"))
    finalization_date = clean_date(row.findtext("FinalizationDate"))
    last_edited_when = clean_timestamp(row.findtext("LastEditedWhen"))

    # Skip row if transaction_date is invalid (per instructor)
    if transaction_date is None:
        print(f"Skipping row with invalid TransactionDate")
        continue

    rows.append(
        {
            "SupplierTransactionID": row.findtext("SupplierTransactionID"),
            "SupplierID": row.findtext("SupplierID"),
            "TransactionTypeID": row.findtext("TransactionTypeID"),
            "PurchaseOrderID": row.findtext("PurchaseOrderID") or None,
            "PaymentMethodID": row.findtext("PaymentMethodID"),
            "SupplierInvoiceNumber": row.findtext("SupplierInvoiceNumber"),
            "TransactionDate": transaction_date,
            "AmountExcludingTax": row.findtext("AmountExcludingTax"),
            "TaxAmount": row.findtext("TaxAmount"),
            "TransactionAmount": row.findtext("TransactionAmount"),
            "OutstandingBalance": row.findtext("OutstandingBalance"),
            "FinalizationDate": finalization_date,
            "IsFinalized": row.findtext("IsFinalized"),
            "LastEditedBy": row.findtext("LastEditedBy"),
            "LastEditedWhen": last_edited_when,
        }
    )

print(f"Parsed {len(rows)} valid supplier transactions")

# Create supplier_transactions table
cs.execute("""
    CREATE OR REPLACE TABLE supplier_transactions (
        SupplierTransactionID INT,
        SupplierID INT,
        TransactionTypeID INT,
        PurchaseOrderID INT,
        PaymentMethodID INT,
        SupplierInvoiceNumber STRING,
        TransactionDate DATE,
        AmountExcludingTax FLOAT,
        TaxAmount FLOAT,
        TransactionAmount FLOAT,
        OutstandingBalance FLOAT,
        FinalizationDate DATE,
        IsFinalized INT,
        LastEditedBy INT,
        LastEditedWhen TIMESTAMP
    )
""")

# Insert into Snowflake
insert_sql = """
    INSERT INTO supplier_transactions VALUES (
        %(SupplierTransactionID)s, %(SupplierID)s, %(TransactionTypeID)s,
        %(PurchaseOrderID)s, %(PaymentMethodID)s, %(SupplierInvoiceNumber)s,
        %(TransactionDate)s, %(AmountExcludingTax)s, %(TaxAmount)s,
        %(TransactionAmount)s, %(OutstandingBalance)s, %(FinalizationDate)s,
        %(IsFinalized)s, %(LastEditedBy)s, %(LastEditedWhen)s
    )
"""
cs.executemany(insert_sql, rows)

# Verify XML parsing
cs.execute("SELECT COUNT(*) FROM supplier_transactions")
print("Row count in supplier_transactions:", cs.fetchone()[0])

cs.execute("""
    SELECT SupplierTransactionID, SupplierID, TransactionDate, LastEditedWhen, TransactionAmount
    FROM supplier_transactions
    ORDER BY TransactionDate ASC
    LIMIT 10
""")
print(cs.fetchall())


# Verify only invalid TransactionDate are skipped
def is_valid_date(value):
    """Check if value is a valid date in YYYY-MM-DD format."""
    if not value or value.strip() == "":
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


invalid_rows = []
for row in root.findall("row"):
    transaction_id = row.findtext("SupplierTransactionID")
    transaction_date = row.findtext("TransactionDate")
    if not is_valid_date(transaction_date):
        invalid_rows.append((transaction_id, transaction_date))

print(f"Found {len(invalid_rows)} invalid rows:", invalid_rows[:10])


# ==========================
# Step 4: Join PO + Invoices
# ==========================

# Try materialized view; fall back to table if not supported
try:
    cs.execute("""
        CREATE OR REPLACE MATERIALIZED VIEW po_invoices_initial_join AS
        SELECT
            p.PurchaseOrderID,
            p.PurchaseOrderLineID,
            p.SupplierID,
            p.OrderDate,
            p.POAmount,
            s.SupplierTransactionID,
            s.TransactionDate,
            s.AmountExcludingTax,
            (s.AmountExcludingTax - p.POAmount) AS invoiced_vs_quoted
        FROM purchases_with_poamount p
        INNER JOIN supplier_transactions s
            ON p.PurchaseOrderID = s.PurchaseOrderID
    """)
    print("✅ Created MATERIALIZED VIEW po_invoices_initial_join")
except Exception as e:
    print("⚠️ Materialized view not supported, creating TABLE instead:", e)
    cs.execute("""
        CREATE OR REPLACE TABLE po_invoices_initial_join AS
        SELECT
            p.PurchaseOrderID,
            p.PurchaseOrderLineID,
            p.SupplierID,
            p.OrderDate,
            p.POAmount,
            s.SupplierTransactionID,
            s.TransactionDate,
            s.AmountExcludingTax,
            (s.AmountExcludingTax - p.POAmount) AS invoiced_vs_quoted
        FROM purchases_with_poamount p
        INNER JOIN supplier_transactions s
            ON p.PurchaseOrderID = s.PurchaseOrderID
    """)
    print("✅ Created table po_invoices_initial_join")

# -----------------------
# Verify sample results
# -----------------------
cs.execute("SELECT COUNT(*) FROM po_invoices_initial_join")
print("Row count in po_invoices_initial_join:", cs.fetchone()[0])

cs.execute("""
    SELECT PurchaseOrderID, POAmount, AmountExcludingTax, invoiced_vs_quoted
    FROM po_invoices_initial_join
    ORDER BY OrderDate ASC
    LIMIT 10
""")
print(cs.fetchall())


# ===========================================
# Step 5: Create purchase_orders_and_invoices
# ===========================================
cs.execute("""
        CREATE OR REPLACE TABLE purchase_orders_and_invoices AS
        SELECT
            p.PurchaseOrderID,
            p.PurchaseOrderLineID,
            p.SupplierID,
            p.OrderDate,
            p.POAmount,
            s.SupplierTransactionID,
            s.TransactionDate,
            s.AmountExcludingTax,
            (s.AmountExcludingTax - p.POAmount) AS invoiced_vs_quoted
        FROM purchases_with_poamount p
        INNER JOIN supplier_transactions s
            ON p.PurchaseOrderID = s.PurchaseOrderID
    """)
print("✅ Created table purchase_orders_and_invoices")

# -----------------------
# Verify sample results
# -----------------------
cs.execute("SELECT COUNT(*) FROM purchase_orders_and_invoices")
print("Row count in purchase_orders_and_invoices:", cs.fetchone()[0])

cs.execute("""
    SELECT PurchaseOrderID, POAmount, AmountExcludingTax, invoiced_vs_quoted
    FROM purchase_orders_and_invoices
    ORDER BY OrderDate ASC
    LIMIT 10
""")
print(cs.fetchall())


# ===========================================================
# STEP 6: Connect to Postgres and export supplier_case to CSV
# ===========================================================
pg_conn = psycopg2.connect(
    dbname="rsm-docker", user="jovyan", host="127.0.0.1", port="8765"
)

pg_cursor = pg_conn.cursor()

# Get schema info
pg_cursor.execute("""
    SELECT column_name, data_type
    FROM information_schema.columns
    WHERE table_name = 'supplier_case'
    ORDER BY ordinal_position
""")
schema_info = pg_cursor.fetchall()

# Map Postgres types → Snowflake
type_mapping = {
    "integer": "INT",
    "bigint": "BIGINT",
    "numeric": "FLOAT",
    "real": "FLOAT",
    "double precision": "FLOAT",
    "character varying": "STRING",
    "text": "STRING",
    "date": "DATE",
    "timestamp without time zone": "TIMESTAMP",
    "timestamp with time zone": "TIMESTAMP",
}

snowflake_cols = []
for col, pg_type in schema_info:
    sf_type = type_mapping.get(pg_type, "STRING")  # fallback to STRING
    snowflake_cols.append(f'"{col}" {sf_type}')

# Export table to CSV
pg_cursor.execute("SELECT * FROM supplier_case")
colnames = [desc[0] for desc in pg_cursor.description]

csv_file = "/home/jovyan/MGTA464/ETL_project/data/Data/supplier_case.csv"
with open(csv_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(colnames)
    for row in pg_cursor.fetchall():
        writer.writerow(row)

pg_cursor.close()
pg_conn.close()

print(f"Exported supplier_case with {len(colnames)} columns to CSV")

# --------------------------------------------
# Create Snowflake table with mapped datatypes
# --------------------------------------------
columns_sql = ", ".join(snowflake_cols)
create_sql = f"CREATE OR REPLACE TABLE supplier_case ({columns_sql})"
cs.execute(create_sql)

# ---------------------------------
# Stage CSV and load into Snowflake
# ---------------------------------
cs.execute("""
    CREATE OR REPLACE FILE FORMAT supplier_csv_format
    TYPE = 'CSV' SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"'
""")
cs.execute("CREATE OR REPLACE STAGE supplier_stage FILE_FORMAT = supplier_csv_format")

# PUT file into stage
put_cmd = f"PUT file://{csv_file} @supplier_stage OVERWRITE=TRUE"
cs.execute(put_cmd)

# COPY into Snowflake
cs.execute("""
    COPY INTO supplier_case
    FROM @supplier_stage
    FILE_FORMAT = (FORMAT_NAME = supplier_csv_format)
    ON_ERROR = 'CONTINUE'
""")

print("Loaded supplier_case into Snowflake with correct datatypes")

# -----------------------
# Verify sample results
# -----------------------
cs.execute("SELECT COUNT(*) FROM supplier_case")
print("Row count in supplier_case table:", cs.fetchone()[0])

cs.execute("SELECT * FROM supplier_case LIMIT 3")
print("Sample rows:", cs.fetchall())


# =======================================
# 7: Create ZCTA table and load data file
# =======================================
cs.execute("""
    CREATE OR REPLACE TABLE zcta_zipcodes (
        GEOID STRING,
        POPULATION INT,
        HOUSING_UNITS INT,
        LAND_AREA FLOAT,
        WATER_AREA FLOAT,
        INTPTLAT FLOAT,
        INTPTLONG FLOAT
    )
""")

cs.execute("""
    CREATE OR REPLACE FILE FORMAT zcta_txt_format
    TYPE='CSV' FIELD_DELIMITER='\t' FIELD_OPTIONALLY_ENCLOSED_BY='"' SKIP_HEADER=1
""")

cs.execute("CREATE OR REPLACE STAGE zcta_stage FILE_FORMAT=zcta_txt_format")

zcta_path = "/home/jovyan/MGTA464/ETL_project/data/Data/2021_Gaz_zcta_national.txt"
cs.execute(f"PUT file://{zcta_path} @zcta_stage OVERWRITE=TRUE")
cs.execute(
    "COPY INTO zcta_zipcodes FROM @zcta_stage FILE_FORMAT=(FORMAT_NAME=zcta_txt_format)"
)

print("ZCTA loaded.")

# --------------------------------------------------
# Supplier ZIP → lat/long (normalize to 5 digits)
# --------------------------------------------------
cs.execute("""
    CREATE OR REPLACE TABLE supplier_zip_latlong AS
    SELECT DISTINCT
        LPAD(SUBSTR(TO_VARCHAR("postalpostalcode"),1,5), 5, '0') AS zipcode,
        z.INTPTLAT AS lat,
        z.INTPTLONG AS lon
    FROM SUPPLIER_CASE
    JOIN zcta_zipcodes z
        ON LPAD(SUBSTR(TO_VARCHAR("postalpostalcode"),1,5), 5, '0') = LPAD(z.GEOID, 5, '0')
    WHERE "postalpostalcode" IS NOT NULL;
""")
print("supplier_zip_latlong built.")

# -----------------------------------------------------------------------------
# Nearest station per ZIP (use NOAA_WEATHER_STATION_ID, LATITUDE, LONGITUDE)
# -----------------------------------------------------------------------------
cs.execute("""
    CREATE OR REPLACE TABLE supplier_zip_station AS
    SELECT zipcode, NOAA_WEATHER_STATION_ID
    FROM (
      SELECT
          sz.zipcode,
          ws.NOAA_WEATHER_STATION_ID,
          ROW_NUMBER() OVER (
            PARTITION BY sz.zipcode
            ORDER BY 2 * 6371 * ASIN(SQRT(
              POWER(SIN(RADIANS((sz.lat - ws.LATITUDE)/2)), 2) +
              COS(RADIANS(sz.lat)) * COS(RADIANS(ws.LATITUDE)) *
              POWER(SIN(RADIANS((sz.lon - ws.LONGITUDE)/2)), 2)
            ))
          ) AS rn
      FROM supplier_zip_latlong sz
      CROSS JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_STATION_INDEX ws
    )
    WHERE rn = 1
""")
print("supplier_zip_station (nearest station) built.")

# ----------------------------
# Table with daily high temps (handle column name variant)
cs.execute("""
    CREATE OR REPLACE TABLE supplier_zip_code_weather AS
    SELECT
        ss.zipcode,
        wm.DATE AS date,
        wm.VALUE AS high_temperature
    FROM supplier_zip_station ss
    JOIN WEATHER__ENVIRONMENT.CYBERSYN.NOAA_WEATHER_METRICS_TIMESERIES wm
      ON wm.NOAA_WEATHER_STATION_ID = ss.NOAA_WEATHER_STATION_ID
    WHERE wm.VARIABLE = 'maximum_temperature'
""")
print(
    "✅ Created TABLE supplier_zip_code_weather (using VARIABLE='maximum_temperature')"
)

# Quick sanity check ---------------------------------------------------------------------
cs.execute("""
    SELECT COUNT(DISTINCT zipcode) FROM supplier_zip_code_weather
""")
print(cs.fetchall())


# =======================================================
# Step 8: Join purchase_orders_and_invoices, supplier_case, supplier_zip_code_weather
# =======================================================
cs.execute("""
    CREATE OR REPLACE TABLE final_supplier_orders_weather AS
    SELECT
        poi.PURCHASEORDERID,
        poi.SUPPLIERID,
        sc."suppliername" AS suppliername,   -- <-- fixed here
        sc."postalpostalcode" AS zipcode,
        poi.TRANSACTIONDATE,
        poi.ORDERDATE,
        poi.POAMOUNT,
        poi.AMOUNTEXCLUDINGTAX,
        poi.INVOICED_VS_QUOTED,
        w.high_temperature
    FROM PURCHASE_ORDERS_AND_INVOICES poi
    JOIN SUPPLIER_CASE sc
        ON poi.SUPPLIERID = sc."supplierid"
    JOIN supplier_zip_code_weather w
        ON LPAD(TO_VARCHAR(sc."postalpostalcode"), 5, '0') = w.zipcode
        AND poi.TRANSACTIONDATE = w.date;
""")

print("✅ Final table 'final_supplier_orders_weather' created successfully.")

# -----------------------
# Optional verification
# -----------------------
cs.execute("SELECT COUNT(*) FROM final_supplier_orders_weather")
print("Row count:", cs.fetchone())

cs.execute("SELECT * FROM final_supplier_orders_weather LIMIT 10")
print("Sample rows:", cs.fetchall())

cs.close()
conn.close()
