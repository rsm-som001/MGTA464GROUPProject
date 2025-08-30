# mgtaproject/sf_load_invoices_and_mv.py
from pathlib import Path
import os
import snowflake.connector as sf

ROOT = Path(__file__).resolve().parent
XML_LOCAL_PATH = ROOT / "data" / "Supplier Transactions XML.xml"  # local XML path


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


def fetchall(conn, sql):
    with conn.cursor() as cs:
        cs.execute(sql)
        return cs.fetchall()


def main():
    print("=== START sf_load_invoices_and_mv.py ===")
    with connect() as conn:
        # Context
        run(conn, f"USE WAREHOUSE {os.environ['SNOWFLAKE_WAREHOUSE']}")
        run(conn, f"USE DATABASE {os.environ['SNOWFLAKE_DATABASE']}")
        run(conn, f"USE SCHEMA {os.environ['SNOWFLAKE_SCHEMA']}")

        # 1) XML file format + stage + PUT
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
                f"PUT 'file://{XML_LOCAL_PATH.as_posix()}' @xml_stage OVERWRITE=TRUE AUTO_COMPRESS=TRUE"
            )
            print("PUT XML →", cs.fetchall()[:1])

        # Optional: see what landed
        print("Stage listing:", fetchall(conn, "LIST @xml_stage")[:3])

        # 2) Raw VARIANT table + simple COPY
        run(conn, "CREATE OR REPLACE TABLE supplier_invoices_raw (v VARIANT)")
        run(conn, "TRUNCATE TABLE supplier_invoices_raw")

        # Simple COPY statement - just load the raw XML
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
            "raw rows:",
            fetchall(conn, "SELECT COUNT(*) FROM supplier_invoices_raw")[0][0],
        )

        # 3) Extract rows from the $ array (which contains all the row data)
        run(
            conn,
            "CREATE OR REPLACE TABLE supplier_invoices_rows_raw (row_elem VARIANT)",
        )
        run(conn, "TRUNCATE TABLE supplier_invoices_rows_raw")

        # Extract each row from the $ array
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

        # 4) Create a simple pivot table first to see the structure
        run(
            conn,
            """
            CREATE OR REPLACE TABLE supplier_invoices_pivot AS
            SELECT
                row_elem,
                MAX(CASE WHEN f.value:"@"::STRING = 'SupplierTransactionID' THEN f.value:"$" END) AS SupplierTransactionID,
                MAX(CASE WHEN f.value:"@"::STRING = 'SupplierID' THEN f.value:"$" END) AS SupplierID,
                MAX(CASE WHEN f.value:"@"::STRING = 'PurchaseOrderID' THEN f.value:"$" END) AS PurchaseOrderID,
                MAX(CASE WHEN f.value:"@"::STRING = 'TransactionDate' THEN f.value:"$" END) AS TransactionDate,
                MAX(CASE WHEN f.value:"@"::STRING = 'AmountExcludingTax' THEN f.value:"$" END) AS AmountExcludingTax,
                MAX(CASE WHEN f.value:"@"::STRING = 'TransactionAmount' THEN f.value:"$" END) AS TransactionAmount,
                MAX(CASE WHEN f.value:"@"::STRING = 'TaxAmount' THEN f.value:"$" END) AS TaxAmount
            FROM supplier_invoices_rows_raw,
                 LATERAL FLATTEN(input => row_elem:"$") f
            GROUP BY row_elem
        """,
        )

        # 5) Now cast to proper types
        run(
            conn,
            """
            CREATE OR REPLACE TABLE supplier_invoices AS
            SELECT
                SupplierTransactionID::NUMBER AS SupplierTransactionID,
                SupplierID::NUMBER AS SupplierID,
                CASE WHEN PurchaseOrderID::STRING = '' THEN NULL
                     ELSE PurchaseOrderID::NUMBER END AS PurchaseOrderID,
                TRY_TO_DATE(TransactionDate::STRING) AS TransactionDate,
                AmountExcludingTax::NUMBER(18,2) AS AmountExcludingTax,
                TransactionAmount::NUMBER(18,2) AS TransactionAmount,
                TaxAmount::NUMBER(18,2) AS TaxAmount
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

        # 5) Join to purchases_poamount → final table
        # Note: Check if purchases_poamount table exists first
        try:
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
                    AND p.SupplierID = i.SupplierID
            """,
            )
            print(
                "PO+Invoice sample:",
                fetchall(
                    conn,
                    "SELECT * FROM purchase_orders_and_invoices ORDER BY PurchaseOrderID LIMIT 5",
                ),
            )
        except Exception as e:
            print(
                f"Warning: Could not create purchase_orders_and_invoices table. Error: {e}"
            )
            print("This might be because purchases_poamount table doesn't exist yet.")
            print("You'll need to run the purchases data loading script first.")

        print(
            "Context:",
            fetchall(
                conn, "SELECT CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()"
            ),
        )
    print("=== END sf_load_invoices_and_mv.py ===")


if __name__ == "__main__":
    main()
