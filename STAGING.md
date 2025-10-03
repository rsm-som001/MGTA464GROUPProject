mgtaproject/
  case_all_in_one.py
  data/
    Monthly PO Data/        # 41 CSVs: 2019-1.csv ... 2022-5.csv
    Supplier Transactions XML.xml
    supplier_case.csv       # exported from Postgres (Step 6)
    2021_Gaz_zcta_national.txt  # ZCTA centroid TSV (unzipped)

    -- Purchases CSVs
CREATE OR REPLACE FILE FORMAT csv_fmt
  TYPE = CSV
  PARSE_HEADER = TRUE
  FIELD_DELIMITER = ','
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  TRIM_SPACE = TRUE
  EMPTY_FIELD_AS_NULL = TRUE
  NULL_IF = ('', 'NULL')
  ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE;

-- XML invoices
CREATE OR REPLACE FILE FORMAT xml_fmt
  TYPE = XML
  STRIP_OUTER_ELEMENT = FALSE;

-- supplier_case CSV
CREATE OR REPLACE FILE FORMAT sc_csv_fmt
  TYPE = CSV
  PARSE_HEADER = TRUE
  FIELD_DELIMITER = ','
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  TRIM_SPACE = TRUE
  EMPTY_FIELD_AS_NULL = TRUE
  NULL_IF = ('', 'NULL');

-- ZCTA TSV
CREATE OR REPLACE FILE FORMAT tsv_fmt
  TYPE = CSV
  PARSE_HEADER = TRUE
  FIELD_DELIMITER = '\t'
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  TRIM_SPACE = TRUE
  EMPTY_FIELD_AS_NULL = TRUE
  NULL_IF = ('', 'NULL');

  CREATE STAGE IF NOT EXISTS purchases_stage   FILE_FORMAT = csv_fmt;
CREATE STAGE IF NOT EXISTS xml_stage         FILE_FORMAT = xml_fmt;
CREATE STAGE IF NOT EXISTS sc_stage          FILE_FORMAT = sc_csv_fmt;
CREATE STAGE IF NOT EXISTS zcta_stage        FILE_FORMAT = tsv_fmt;

-- Purchases (quote paths because of spaces)
PUT 'file:///.../mgtaproject/data/Monthly PO Data/*.csv'
  @purchases_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE;

-- XML invoices
PUT 'file:///.../mgtaproject/data/Supplier Transactions XML.xml'
  @xml_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE;

-- supplier_case CSV
PUT 'file:///.../mgtaproject/data/supplier_case.csv'
  @sc_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE;

-- ZCTA TSV
PUT 'file:///.../mgtaproject/data/2021_Gaz_zcta_national.txt'
  @zcta_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE;