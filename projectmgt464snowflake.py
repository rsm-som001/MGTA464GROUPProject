import os, snowflake.connector

conn = snowflake.connector.connect(
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PASSWORD"],
    host="pandixv-mab06935.us-west-2.aws.snowflakecomputing.com",  # ← exact host
    warehouse="COMPUTE_WH",
    role="ACCOUNTADMIN",
    autocommit=True,
)
