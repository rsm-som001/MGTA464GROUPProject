# MSBA Snowflake Case – One-File Runner

## Setup
1) Create `.env` (use `.env.example` as a template):
   SNOWFLAKE_ACCOUNT=...
   SNOWFLAKE_USER=...
   SNOWFLAKE_PWD=...
   SNOWFLAKE_ROLE=ACCOUNTADMIN
   SNOWFLAKE_WAREHOUSE=COMPUTE_WH
   SNOWFLAKE_DATABASE=TESTDB
   SNOWFLAKE_SCHEMA=TESTSCHEMA

2) Load env and run:
   set -a; source .env; set +a
   python mgtaproject/case_all_in_one.py

## Data layout
mgtaproject/data/
- Monthly PO Data/*.csv   (41 files)
- Supplier Transactions XML.xml
- supplier_case.csv       (exported from Postgres)
- 2021_Gaz_zcta_national.txt (for weather step)

## Notes
- All heavy lifting is via SQL executed from Python (per assignment).
- If NOAA marketplace tables aren’t visible, grant imported privileges:
  GRANT IMPORTED PRIVILEGES ON DATABASE WEATHER__ENVIRONMENT TO ROLE ACCOUNTADMIN;
