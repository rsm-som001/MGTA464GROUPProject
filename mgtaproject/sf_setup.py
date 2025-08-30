# mgtaproject/sf_setup.py
import os
import snowflake.connector as sf

print("=== START sf_setup.py ===")

with sf.connect(
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PWD"],
    account=os.environ["SNOWFLAKE_ACCOUNT"],
    role=os.environ["SNOWFLAKE_ROLE"],
    warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],  # initial WH
) as conn:
    with conn.cursor() as cs:
        # STEP 1: Create and use a warehouse
        cs.execute("CREATE WAREHOUSE IF NOT EXISTS MY_FIRST_WAREHOUSE")
        print("Warehouse created/exists.")
        cs.execute("USE WAREHOUSE MY_FIRST_WAREHOUSE")
        print("Switched to MY_FIRST_WAREHOUSE.")

        # STEP 2: Create and use a database
        cs.execute("CREATE DATABASE IF NOT EXISTS TESTDB")
        print("Database created/exists.")
        cs.execute("USE DATABASE TESTDB")
        print("Switched to TESTDB.")

        # STEP 3: Create and use a schema
        cs.execute("CREATE SCHEMA IF NOT EXISTS TESTSCHEMA")
        print("Schema created/exists.")
        cs.execute("USE SCHEMA TESTSCHEMA")
        print("Switched to TESTSCHEMA.")

        # STEP 4: Create a table and insert rows
        cs.execute("CREATE OR REPLACE TABLE test_table(col1 INT, col2 STRING)")
        print("Table test_table created.")
        cs.execute(
            "INSERT INTO test_table VALUES (123,'test string1'), (456,'test string2')"
        )
        print("Inserted rows into test_table.")

        # STEP 5: Verify
        cs.execute("SELECT CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()")
        print("Session Info:", cs.fetchall())

        cs.execute("SELECT * FROM test_table ORDER BY col1")
        print("Table Rows:", cs.fetchall())

print("=== END sf_setup.py ===")
