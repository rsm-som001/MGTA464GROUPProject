# mgtaproject/sf_load_purchases.py
import os, glob
from pathlib import Path
import snowflake.connector as sf

# ——— paths (handles either "Monthly PO Data" or "purchases") ———
ROOT = Path(__file__).resolve().parent
CANDIDATE_DIRS = [
    ROOT / "data" / "Monthly PO Data",
    ROOT / "data" / "purchases",
]
PURCHASES_DIR = next((d for d in CANDIDATE_DIRS if d.exists()), CANDIDATE_DIRS[0])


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


def run(conn, sql):
    with conn.cursor() as cs:
        cs.execute(sql)


def fetch1(conn, sql):
    with conn.cursor() as cs:
        cs.execute(sql)
        return cs.fetchone()


def put_all(conn):
    files = sorted(glob.glob(str(PURCHASES_DIR / "*.csv")))
    if not files:
        print(f"[WARN] no CSV files found in: {PURCHASES_DIR}")
        return
    with conn.cursor() as cs:
        cs.execute("CREATE OR REPLACE STAGE purchases_stage FILE_FORMAT=csv_fmt")
        for fp in files:
            # wrap the file URI in quotes to handle spaces in paths
            uri = Path(fp).as_posix()
            cs.execute(
                f"PUT 'file://{uri}' @purchases_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
            )
            print("PUT →", fp)


def main():
    print("=== START sf_load_purchases.py ===")
    print("Loading from:", PURCHASES_DIR)

    with connect() as conn:
        # 1) File format (CSV with header names parsed)
        run(
            conn,
            """
            CREATE OR REPLACE FILE FORMAT csv_fmt
            TYPE = CSV
            PARSE_HEADER = TRUE
            FIELD_DELIMITER = ','
            FIELD_OPTIONALLY_ENCLOSED_BY = '"'
            NULL_IF = ('', 'NULL')
            TRIM_SPACE = TRUE
            EMPTY_FIELD_AS_NULL = TRUE
            ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE
        """,
        )

        print("file format csv_fmt ready.")

        # 2) Stage + PUT files
        put_all(conn)

        # 3) Target table (keep only useful columns; others in files are ignored)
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
        print("table purchases ready.")
        run(conn, "TRUNCATE TABLE purchases")

        # 4) COPY using header-name matching (PARSE_HEADER=TRUE) and force reload
        with conn.cursor() as cs:
            cs.execute("""
                COPY INTO purchases
                FROM @purchases_stage
                FILE_FORMAT = (FORMAT_NAME = csv_fmt)
                MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
                ON_ERROR = 'CONTINUE'
                FORCE = TRUE
            """)
            # show a few rows of the COPY report (file, rows_loaded, errors, etc.)
            print("COPY result (first 5):", cs.fetchall()[:5])

        # get total rows after copy
        total = fetch1(conn, "SELECT COUNT(*) FROM purchases")[0]
        print("rows loaded into purchases:", total)

        # quick peek
        print(
            "sample row:",
            fetch1(conn, "SELECT * FROM purchases ORDER BY OrderDate LIMIT 1"),
        )

        # 5) Create POAmount view (for next steps)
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
        print("view purchases_poamount created.")

        # quick peek
        print(
            "sample row:",
            fetch1(conn, "SELECT * FROM purchases ORDER BY OrderDate LIMIT 1"),
        )

    print("=== END sf_load_purchases.py ===")


if __name__ == "__main__":
    main()
