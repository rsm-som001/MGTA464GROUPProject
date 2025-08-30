# mgtaproject/snowflake_test.py
import os
import snowflake.connector as sf

print("=== START snowflake_test.py ===")

with sf.connect(
    user=os.environ["SNOWFLAKE_USER"],  # BEN26MA
    password=os.environ["SNOWFLAKE_PWD"],  # from export
    account=os.environ["SNOWFLAKE_ACCOUNT"],  # pandixv-mab06935
    role=os.environ["SNOWFLAKE_ROLE"],  # ACCOUNTADMIN
    warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],  # COMPUTE_WH
    database=os.environ["SNOWFLAKE_DATABASE"],  # TESTDB
    schema=os.environ["SNOWFLAKE_SCHEMA"],  # TESTSCHEMA
) as conn:
    # 1) Session info
    with conn.cursor() as cs:
        cs.execute("""
            SELECT CURRENT_VERSION(), CURRENT_USER(),
                   CURRENT_ROLE(), CURRENT_REGION(), CURRENT_WAREHOUSE()
        """)
        print("Session Info:", cs.fetchall())

    # 2) Ensure DB/Schema/Warehouse are set
    with conn.cursor() as cs:
        cs.execute("CREATE DATABASE IF NOT EXISTS TESTDB")
        cs.execute("CREATE SCHEMA IF NOT EXISTS TESTSCHEMA")
        cs.execute("USE DATABASE TESTDB")
        cs.execute("USE SCHEMA TESTSCHEMA")
        cs.execute(f"USE WAREHOUSE {os.environ['SNOWFLAKE_WAREHOUSE']}")

    # 3) Create table & insert rows
    with conn.cursor() as cs:
        cs.execute("CREATE OR REPLACE TABLE test_table (col1 INT, col2 STRING)")
        cs.execute("INSERT INTO test_table VALUES (1,'hello'), (2,'snowflake')")

    # 4) Read back data
    with conn.cursor() as cs:
        cs.execute("SELECT * FROM test_table ORDER BY col1")
        print("Table Rows:", cs.fetchall())

print("=== END snowflake_test.py ===")
