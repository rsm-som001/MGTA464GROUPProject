--1b) create a view of salespersonpersonid, reportingYear, and salesinmillions. name the view AnnualSalesPersonSales. SalespersonID si salespersonpersonid, sales is calculated at the line item level as quantity*unitprice*(1+taxrate/100).  result should show SalesInmillions as total sales in millions for each slaes person each year rounded to three decimals. sort the result by SalespersonId and Year. Exclude sales from 2016 as the data does not contain transactions for entire year 2016
--25.2)




Drop view AnnualSalesPersonSales;


Create VIEW AnnualSalesPersonSales AS
    SELECT
     A.salespersonpersonid AS SalespersonID,
     EXTRACT( YEAR from A.orderdate) AS reportingyear,
     ROUND(sum(B.quantity*B.unitprice*(1+B.taxrate/100)/1000000)::numeric,3) AS SalesInMillions
     FROM salesorderheader AS A
     JOIN salesorderline AS B
     ON A.orderid = B.orderid
     WHERE EXTRACT( YEAR from A.orderdate) != 2016
     GROUP BY SalespersonID, reportingyear
     ORDER BY SalespersonID, reportingyear;

SELECT * FROM AnnualSalesPersonSales


--25.3)
--use aggregate function with overclause to add a column to the previous result that shows average annual salesperson sales(calculate the average across all salesperson and YEAR)in the results above,, 10 employees have sales in three years and the average sales across all years and all employees is 5.912million. This average should be included in a new filed named avearage soales in the result set and repeated for each row. Also include a filed that calculates the percentage difference between each employee's sales each month and average sales. name this field percentdiff.
--simple over() windowfunction after aggregate functioins

SELECT
      SalespersonID,
      reportingyear,
      avg(salesinmillions) over()  AS AverageSales,
      round((Salesinmillions -Avg(salesinmillions) over ())/ avg(salesInMillions) OVER () *100,2) AS PercentDiff
FROM AnnualSalesPersonSales

SELECT
    SalespersonID,
    reportingyear,
    SalesInMillions,
    AVG(SalesInMillions) OVER () AS AverageSales,
    ROUND(
        (SalesInMillions - AVG(SalesInMillions) OVER ())
        / AVG(SalesInMillions) OVER() * 100
        , 2) AS PercentDiff
FROM AnnualSalesPersonSales;



---25.5) Use the SELECT statement you created in the previous exercise and add another field that shows average annual sales. For example, the average sales in 2013 for the 10 employees is 5.397 million.  This average (and averages for the other years) should be included in a new field in the result set (the value 5.397 will be repeated 10 times since that the average is the same for all employees). Name this field Average Annual Sales. In your results also include the lag and row difference results but partition this by SalesPersonID. Order the results by SalesPersonID and year.


SELECT *,
    AVG(SalesInMillions) OVER (PARTITION BY salespersonid)
    AS AverageSales,
    lag(salesInMillions) OVER(PARTITION BY SalesPersonID)
    AS "Prior Sales",
    SalesInMillions-lag(SalesInMillions) OVER (PARTITION BY SalesPersonID) AS "Sales Diff"
FROM AnnualSalesPersonSales
ORDER BY Salespersonid, reportingyear;


--25.6)Exercise: Change the previous query by adding an ORDER BY clause inside each OVER clause.  For the average field, order each reporting year partition by SalesPersonID (since we are taking an average, the sorting of the rows within a given partition should not matter – but it does… we will look at this after we see the results). For the lag and difference fields, order each SalesPersonID partition by ReportingYear.
SELECT *,
    AVG(SalesInMillions) OVER (PARTITION BY reportingyear order by SalespersonID)
    AS AverageSales,
    LAG(salesInMillions) OVER(PARTITION BY SalesPersonID order by reportingyear)
    AS "Prior Sales",
    SalesInMillions - lag(SalesInMillions) OVER (PARTITION BY SalesPersonID order by reportingyear) AS "Sales Diff"
FROM AnnualSalesPersonSales
ORDER BY Salespersonid, reportingyear;

--25.8)
--Step 1
Drop VIEW AnnualSalesPersonSales;

CREATE VIEW MonthlySalesPersonSales AS

SELECT  A.salespersonpersonid AS SalespersonID,

        EXTRACT(year FROM A.OrderDate) AS ReportingYear,

        EXTRACT(month FROM A.OrderDate) AS ReportingMonth,

        DATE_TRUNC('month', A.OrderDate) AS TruncMonth,

        round(SUM(B.quantity*B.unitprice*(1+B.taxrate/100)/1000000)::numeric,3) AS SalesInMillions

    FROM salesorderheader AS A

    JOIN salesorderline AS B USING(OrderID)

    WHERE EXTRACT(year FROM A.OrderDate) <> 2016

    GROUP BY SalespersonID, ReportingYear, ReportingMonth,  DATE_TRUNC('month', A.OrderDate)

    ORDER BY SalespersonID, ReportingYear;

--Step 2


SELECT  SalesPersonID, ReportingYear, ReportingMonth,

        round(AVG(SalesInMillions) OVER()::numeric,3) AS "Average Annual Sales",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID)::numeric,3) AS "PARTITION",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingYear, ReportingMonth)::numeric,3) AS "P, OB",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingYear, ReportingMonth ROWS UNBOUNDED PRECEDING)::numeric,3) AS "P, OB, RUP",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingYear, ReportingMonth ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)::numeric,3) AS "P, OB, RBUPCR",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingYear, ReportingMonth ROWS 3 PRECEDING)::numeric,3) AS "P, OB, R3P",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingYear, ReportingMonth ROWS 3 PRECEDING EXCLUDE CURRENT ROW)::numeric,3) AS "P, OB, R3P, ECR",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY TruncMonth RANGE INTERVAL '3 months' PRECEDING)::numeric,3) AS "P, OB, Ra3IP",

        round(AVG(SalesInMillions) OVER(PARTITION BY SalesPersonID ORDER BY ReportingMonth RANGE 3 PRECEDING)::numeric, 3) AS "P, OB, Ra3IntP"

    FROM MonthlySalesPersonSales

    WHERE reportingmonth <> 10 AND ReportingYear = 2013

    ORDER BY SalesPersonID, ReportingYear, ReportingMonth;



--25.10) Create a query that shows information about monthly customer payments for different customer categories. In your output show CustomerCategoryName (from the CustomerCategory table), TruncatedMonth based on PaymentDate (from the Payment table), and the fields below based on PaymentAmount (from the Payment Table). Exclude transactions from 2016 in your analysis.  Use named windows when two or more fields have (or can have) them same window definition:
WITH MonthlyCustomerCategoryPayments AS (


    SELECT  CustomerCategoryName ,
            date_trunc('MONTH', paymentdate) AS Date,
            SUM(-paymentamount)   AS monthly_payment
    FROM payment AS A
    JOIN customercategorymembership    AS B USING(customerid)
    JOIN customercategory AS   C  USING(customercategoryid)
    WHERE EXTRACT (Year FROM paymentDate)<>2016
    GROUP BY CustomerCategoryName, date_trunc('MONTH', paymentdate)
    ORDER BY CustomerCategoryName,Date
)
    SELECT CustomerCategoryName, Date
    FROM MonthlyCustomerCategoryPayments

-- 25.11) Cumulative total for each year and customer category "Running Total - Annual”


WITH MonthlyCustomerCategoryPayments AS (


    SELECT  CustomerCategoryName ,
            date_trunc('MONTH', paymentdate) AS Date,
            extract(year FROM paymentdate) AS  yr,
            SUM(-paymentamount)   AS monthly_payment
    FROM payment AS A
    JOIN customercategorymembership    AS B USING(customerid)
    JOIN customercategory AS   C  USING(customercategoryid)
    WHERE EXTRACT (Year FROM paymentDate)<>2016
    GROUP BY CustomerCategoryName, date_trunc('MONTH', paymentdate)
    ORDER BY CustomerCategoryName,Date
)

    SELECT customercategoryname,
           monthly_payment,
           SUM(monthly_payment) OVER year_cat AS running_total_annual
    FROM MonthlyCustomerCategoryPayments
    WINDOW
    year_cat AS (PARTITION BY customercategoryname, yr
    ORDER BY Date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
    ORDER BY customercategoryname, yr, Date


---
WITH MonthlyCustomerCategoryPayments AS (


    SELECT  CustomerCategoryName ,
            date_trunc('MONTH', paymentdate) AS Date,
            SUM(-paymentamount)   AS monthly_payment
    FROM payment AS A
    JOIN customercategorymembership    AS B USING(customerid)
    JOIN customercategory AS   C  USING(customercategoryid)
    WHERE EXTRACT (Year FROM paymentDate)<>2016
    GROUP BY CustomerCategoryName, date_trunc('MONTH', paymentdate)
    ORDER BY CustomerCategoryName,Date
)
    SELECT
        CustomerCategoryName,
        Date,
        SUM(monthly_payment)
        OVER(PARTITION BY customercategoryname, date_trunc('year', Date) ORDER BY Date)

    FROM MonthlyCustomerCategoryPayments


--  25.12) Percentage difference between current month and the first month in the year for each customer category "Percent change from beginning of year" (the first month does not necessarily have to be January if this data is missing)
--Cumulative total for each quarter and customer category, name this field "Running Total - Quarterly")
WITH MonthlyCustomerCategoryPayments AS (
  SELECT
    c.customercategoryname,
    date_trunc('month', a.paymentdate)::date AS date,
    SUM(-a.paymentamount) AS monthly_payment
  FROM payment a
  JOIN customercategorymembership b USING (customerid)
  JOIN customercategory c USING (customercategoryid)
  WHERE EXTRACT(year FROM a.paymentdate) <> 2016
  GROUP BY c.customercategoryname, date_trunc('month', a.paymentdate)
)
SELECT
  customercategoryname,
  date,
  monthly_payment,
  -- Running Total - Annual (per category, per year)
  SUM(monthly_payment) OVER w_year AS "Running Total - Annual",
  -- Percent change vs first month of that year/category
  (monthly_payment - FIRST_VALUE(monthly_payment) OVER w_year)
    / NULLIF(FIRST_VALUE(monthly_payment) OVER w_year, 0) AS "Pct vs First Month",
  -- Running Total - Quarterly (per category, per quarter)
  SUM(monthly_payment) OVER w_quarter AS "Running Total - Quarterly"
FROM MonthlyCustomerCategoryPayments
WINDOW
  w_year AS (
    PARTITION BY customercategoryname, date_trunc('year', date)
    ORDER BY date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ),
  w_quarter AS (
    PARTITION BY customercategoryname, date_trunc('quarter', date)
    ORDER BY date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  )
ORDER BY customercategoryname, date;




--·     25.13) 3-month total for each customer category. If one (two) month is missing, then the total payments should be calculate based on two (one) months. Name this field "3-Month Total Payments"

--·     3-month average payments for each customer category name. If one (two) month is missing then the average should be calculated based on two months (one month). Name this field "Average Monthly Payments (3-Month Moving Average)".
WITH MonthlyCustomerCategoryPayments AS (
  SELECT
      c.customercategoryname,
      date_trunc('month', a.paymentdate)::date AS month,
      SUM(-a.paymentamount) AS monthly_payment
  FROM payment a
  JOIN customercategorymembership b USING (customerid)
  JOIN customercategory c USING (customercategoryid)
  WHERE EXTRACT(year FROM a.paymentdate) <> 2016
  GROUP BY c.customercategoryname, date_trunc('month', a.paymentdate)
)
SELECT
    customercategoryname,
    month AS truncatedmonth,
    monthly_payment,
    SUM(monthly_payment) OVER w3m AS "3-Month Total Payments",
    ROUND(AVG(monthly_payment) OVER w3m :: numeric, 2)
      AS "Average Monthly Payments (3-Month Moving Average)"
FROM MonthlyCustomerCategoryPayments
WINDOW
    w3m AS (
        PARTITION BY customercategoryname
        ORDER BY month
        RANGE BETWEEN INTERVAL '2 months' PRECEDING AND CURRENT ROW
    )
ORDER BY customercategoryname, month;
----

WITH MonthlyCustomerCategoryPayments AS (
  SELECT
    c.customercategoryname,
    date_trunc('month', a.paymentdate)::date AS date,
    SUM(-a.paymentamount) AS monthly_payment
  FROM payment a
  JOIN customercategorymembership b USING (customerid)
  JOIN customercategory c USING (customercategoryid)
  WHERE EXTRACT(year FROM a.paymentdate) <> 2016
  GROUP BY c.customercategoryname, date_trunc('month', a.paymentdate)
)
SELECT
  customercategoryname,
  date,
  monthly_payment,
  -- Running Total - Annual (per category, per year)
  SUM(monthly_payment) OVER w_year AS "Running Total - Annual",
  -- Percent change vs first month of that year/category
  (monthly_payment - FIRST_VALUE(monthly_payment) OVER w_year)
    / NULLIF(FIRST_VALUE(monthly_payment) OVER w_year, 0) AS "Pct vs First Month",
  -- Running Total - Quarterly (per category, per quarter)
  SUM(monthly_payment) OVER w_quarter AS "Running Total - Quarterly"
FROM MonthlyCustomerCategoryPayments
WINDOW
  w_year AS (
    PARTITION BY customercategoryname, date_trunc('year', date)
    ORDER BY date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ),
  w_quarter AS (
    PARTITION BY customercategoryname, date_trunc('quarter', date)
    ORDER BY date
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ),


ORDER BY customercategoryname, date;




--String FUNCTIONS
/*
LEFT(Str, n), RIGHT(Str, n), Substring(Str, start, length)
POSITION(substr IN str) STRPOS(Str, Substr)
LENGTH(str), TRIM/LTRIM/RTRIM/ REPLACE(Str,FROM, TO)
case helpers: upper/ lower/initcap
OCncatenation: || or concat
REVERSE(str) rightside searching without regex
SPLIT_PART(Str, delimiter, field_index)(handy alternative)

pattern matching
Like/ ILIKE with %(0+ chars) and _(single Char)
SIMILAR TO
*/

--26.1) REMOVE Addresses with PO Boxes
    --filterout rows where streetaddressline1 begins with po Boxes.
    --keyidea: Prefix check. since we are checking at position 1, LEFT(col,n) ='Po Boxes' OR Col LIKE 'PO Boxes%' both work

WITH NotPOBox AS(
    SELECT *
    FROM location
    WHERE streetaddressline1 NOT LIKE 'PO Boxes%'
)
SELECT * FROM NotPoBox;

--26.2)StreetNumberExtraction,Goal is from streetaddressline2 pull: StreetNumber = first token(before first space); assume it's numeric text RightOfStreetNumber = everything after that space
--keyidea: find first space with POSITION('' IN col); then SUBSTRING.
--SUBSTRING( String, start_position, length)
SELECT *
FROM location
LIMIT 100

WITH NotPoBox AS (
        SELECT streetaddressline2
    FROM location
    WHERE LEFT(streetaddressline1, 6) NOT LIKE 'PO Box%'
),
StreetNumberExtraction AS (
    SELECT streetaddressline2,
           SUBSTRING(streetaddressline2, 1, POSITION(' ' IN streetaddressline2)-1) AS StreetNumber,
           SUBSTRING(streetaddressline2, POSITION(' ' IN streetaddressline2)+1) AS RightOfStreetNumber
    FROM NotPoBox
)
SELECT *
FROM StreetNumberExtraction;


--26.3) Validate Street Number. GOAL:keep StreetNumber only if it contains DIGITS ONLY; else set to NULL. SIMILAR TO '[0-9]+'

WITH
    NotPoBox AS(
        SELECT
        streetaddressline2
        FROM location
        WHERE LEFT(streetaddressline1, 6) NOT LIKE 'PO Box%'
),
    StreetNumberExtraction AS (
    SELECT streetaddressline2,
           SUBSTRING(streetaddressline2, 1, POSITION(' ' IN streetaddressline2)-1) AS StreetNumber,
           SUBSTRING(streetaddressline2, POSITION(' ' IN streetaddressline2)+1) AS RightOfStreetNumber
    FROM NotPoBox
),
    StreetNumberCheck AS(
        SELECT*,

        CASE
        WHEN StreetNumber SIMILAR TO '[0-9]+' THEN StreetNumber
        ELSE NULL
      END AS ValidStreetNumber
      FROM StreetNumberExtraction
    )
    SELECT ValidStreetNumber AS StreetNumber, RightOfStreetNumber
    FROM StreetNumberCheck;


--26.4) Extract Street Suffix Goal: StreetSuffix = last word of RightOfStreetNumber. Key idea: There’s no “search from right” function; use REVERSE and POSITION: ~Reverse the string ~Take LEFT up to first space ~Reverse back


WITH
    NotPoBox AS(
        SELECT
        streetaddressline2
        FROM location
        WHERE LEFT(streetaddressline1, 6) NOT LIKE 'PO Box%'
),
    StreetNumberExtraction AS (
    SELECT streetaddressline2,
           SUBSTRING(streetaddressline2, 1, POSITION(' ' IN streetaddressline2)-1) AS StreetNumber,
           SUBSTRING(streetaddressline2, POSITION(' ' IN streetaddressline2)+1) AS RightOfStreetNumber
    FROM NotPoBox
),
    StreetNumberCheck AS(
        SELECT*,

        CASE
        WHEN StreetNumber SIMILAR TO '[0-9]+' THEN StreetNumber
        ELSE NULL
      END AS ValidStreetNumber
      FROM StreetNumberExtraction
    ),
    StreetSuffixExtraction AS (
  SELECT
    *,
    (string_to_array(btrim(RightOfStreetNumber), ' '))[
      array_length(string_to_array(btrim(RightOfStreetNumber), ' '), 1)
    ] AS StreetSuffix
  FROM StreetNumberCheck
)
    SELECT *
    FROM StreetSuffixExtraction;
