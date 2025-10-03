--Regex

CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;

DROP TABLE IF EXISTS location;
CREATE TABLE location (
  id SERIAL PRIMARY KEY,
  streetaddressline1 TEXT,
  streetaddressline2 TEXT
);

INSERT INTO location (streetaddressline1, streetaddressline2) VALUES
-- clean / variants / typos / tricky
('123 Company HQ', '123 Main Street'),
('456 Office',     '123 Maine St'),           -- typo in street name: Maine vs Main
('Apartment',      '12 Elm Rd.'),             -- suffix with dot
('Warehouse',      '455 S 8th Avenue'),       -- long suffix
('Hub',            '455 South 8th Ave'),      -- direction word diff, suffix short
('Shop',           '789 Pine Road'),
('Yard',           '789 Pien Rd'),            -- typo: Pien vs Pine
('Kiosk',          '100 First St.'),
('Unit',           '100 1st Street'),         -- ordinal variant (1st vs First)
('Dock',           '88 Broadway'),            -- no suffix -> test invalid suffix
-- should be filtered out by PO Box rule (we filter on line1)
('PO Box 77',      '77 PO Box'),
('PO Box 999',     '123 Maple Ave');


DROP TABLE IF EXISTS StreetSuffixMapping;
CREATE TABLE StreetSuffixMapping (
  Written  TEXT PRIMARY KEY,
  Standard TEXT NOT NULL
);
INSERT INTO StreetSuffixMapping (Written, Standard) VALUES
('ST', 'ST'), ('ST.', 'ST'), ('Street', 'ST'),
('RD', 'RD'), ('RD.', 'RD'), ('Road', 'RD'),
('AVE','AVE'),('AVE.','AVE'),('Avenue','AVE');
-- Employee table already “validated/extracted”
DROP TABLE IF EXISTS Employee_Table;
CREATE TABLE Employee_Table (
  emp_id SERIAL PRIMARY KEY,
  streetnumber INT,
  streetname   TEXT,
  streetsuffix TEXT  -- standardized code: ST / RD / AVE / ...
);

INSERT INTO Employee_Table (streetnumber, streetname, streetsuffix) VALUES
(123, 'Main',  'ST'),
(12,  'Elm',   'RD'),
(455, '8th',   'AVE'),
(789, 'Pine',  'RD'),
(100, 'First', 'ST');
-- Note: no employee at "88 Broadway" (to test non-matching/invalid suffix)


WITH nopobox AS(


    SELECT streetaddressline1, streetaddressline2
    FROM location 
    WHERE LEFT(streetaddressline1, 6)<> 'PO Box'

--or    SELECT streetaddressline1, streetaddressline2 FROM location  WHERE streetaddressline1 NOT LIKE 'PO Box%'
),