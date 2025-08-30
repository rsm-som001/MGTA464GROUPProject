# mgtaproject/sf_objects.py
import os
import snowflake.connector as sf

print("=== START sf_objects.py ===")

with sf.connect(
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PWD"],
    account=os.environ["SNOWFLAKE_ACCOUNT"],
    role=os.environ["SNOWFLAKE_ROLE"],
    warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],  # initial WH to get in
) as conn:
    with conn.cursor() as cs:
        # 1) CREATE WAREHOUSE (also becomes active for the session)
        cs.execute("CREATE WAREHOUSE IF NOT EXISTS MY_FIRST_WAREHOUSE")
        cs.execute("USE WAREHOUSE MY_FIRST_WAREHOUSE")
        print("Warehouse → MY_FIRST_WAREHOUSE")

        # 2) CREATE DATABASE (becomes active)
        cs.execute("CREATE DATABASE IF NOT EXISTS TESTDB")
        cs.execute("USE DATABASE TESTDB")
        print("Database → TESTDB")

        # 3) CREATE SCHEMA (becomes active)
        cs.execute("CREATE SCHEMA IF NOT EXISTS TESTSCHEMA")
        cs.execute("USE SCHEMA TESTSCHEMA")
        print("Schema → TESTSCHEMA")

        # 4) CREATE TABLE + INSERT DATA
        cs.execute("CREATE OR REPLACE TABLE test_table (col1 INTEGER, col2 STRING)")
        cs.execute("""
            INSERT INTO test_table(col1, col2)
            VALUES (123, 'test string1'), (456, 'test string2')
        """)
        print("Table test_table created and rows inserted.")

        # 5) SELECT (show first 2 rows exactly like the instructions)
        cs.execute("SELECT * FROM test_table")
        print("First 2 rows:", cs.fetchmany(2))

        # (Optional) show current context to verify quickly
        cs.execute("SELECT CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()")
        print("Context:", cs.fetchall())

print("=== END sf_objects.py ===")


######GROUP PROJECT
