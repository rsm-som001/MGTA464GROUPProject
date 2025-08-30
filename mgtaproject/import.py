import os
import snowflake.connector

conn = snowflake.connector.connect(
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PASSWORD"],
    account=os.environ["SNOWFLAKE_ACCOUNT"],
    warehouse="COMPUTE_WH",
    role="ACCOUNTADMIN",
    autocommit=True,
)

with conn.cursor() as cs:
    cs.execute("CREATE DATABASE IF NOT EXISTS TESTDB_DEMO")
    print("✅ Database created!")
conn.close()
