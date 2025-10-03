/* 1.  salesorderheader table and the DISTINCT keyword to find out how many customers have placed orders. In your output show the count and name this field "Number of Customers With Orders". Your output should return 1 row and the value should 663.*/

/*
SELECT count(DISTINCT customerid) AS NumberofCustomersWithOrders
FROM   salesorderheader
;
*/

/*2. Modify query 1 to show how many customers are associated with each salesperson. Include salespersonpersonid and the count in your output. Your output should return 10 rows.*/

/*
SELECT salespersonpersonid,  count(DISTINCT customerid) AS NumberofCustomersWithOrders
FROM   salesorderheader
GROUP BY salespersonpersonid;
*/

/* 3. Use the salesorderheader table and DISTINCT to only show unique customerid and shippinglocationid combinations. In your output show customerid and shippinglocationid. Your output should return 663 rows. */

/*
SELECT DISTINCT customerid, shippinglocationid
FROM salesorderheader
;
*/

/*  3.1  the same result using GROUP BY instead of DISTINCT.*/
/*
SELECT CustomerID, shippinglocationid
FROM salesorderheader
GROUP BY customerID, shippinglocationid;
*/

/* 4.Use the customer, location, and salesorderheader to show all customers shipping addresses. Note that the location table contains both shipping and billing addresses. The salesorderheader table is needed to determine if an address is a shipping address. In your output include customerid from the customer table, customername, streetaddressline1, streetaddressline2, city, state, and zip. Your results should return 663 rows.*/

/*
SELECT DISTINCT (s.shippinglocationid,l.locationid), c.customername, l.streetaddressline1, l.streetaddressline2, l.city, l.state, l.zip, c.customerid
FROM customer AS c
JOIN location AS l
ON c.customerid = l.customerid
JOIN salesorderheader AS s
ON c.customerid = s.customerid AND s.shippinglocationid = l.locationid
ORDER BY c.customerid
LIMIT 1000;
*/

/*
SELECT A.customername, B.streetaddressline1, B.streetaddressline2, B.city, B.state, B.zip
    FROM customer AS A
    JOIN Location AS B on A.customerid = B.customerid
    JOIN (
        SELECT DISTINCT sA.customerid, sA.shippinglocationid
        FROM salesorderheader sA
    ) AS C
    ON A.customerid = c.customerid AND B.locationid = C.shippinglocationid
    ORDER BY A.customerid;
*/

/* 5. How many customers are there in each customer category?
In your results show CustomerCategoryID, CustomerCategoryName, and a new field named NumberOfCustomers.  Create two separate solutions, one that only counts distinct customerIDs and one that counts all rows in each group. Compare the results and look at the ERD diagram - are the results the same? Based on the ERD diagram, are they guaranteed to be the same - why or why not? Why are they the same?*/
/*
SELECT A.CustomerCategoryID, A.CustomerCategoryName, count(B.customerid) AS NumberOfCustomers
FROM  customercategory as A
JOIN  customercategorymembership AS B
ON A.customercategoryid = B.customercategoryid
GROUP BY a.customercategoryid, a.customercategoryname
ORDER BY a.customercategoryid;

SELECT DISTINCT A.CustomerCategoryID, A.CustomerCategoryName, count(B.customerid) AS NumberOfCustomers
FROM  customercategory as A
JOIN  customercategorymembership AS B
ON A.customercategoryid = B.customercategoryid
GROUP BY a.customercategoryid, a.customercategoryname
ORDER BY a.customercategoryid;
*/


--Modify query 4 to only show customers in Kansas, Colorado, and Utah.  Use the IN operator in your WHERE statement.

SELECT A.customername, B.streetaddressline1, B.streetaddressline2, B.city, B.state, B.zip
    FROM customer AS A
    JOIN Location AS B on A.customerid = B.customerid
    JOIN (
        SELECT DISTINCT sA.customerid, sA.shippinglocationid
        FROM salesorderheader sA
    ) AS C
    ON A.customerid = c.customerid AND B.locationid = C.shippinglocationid
    WHERE B.state in ('Kansas', 'Colorado', 'Utah')
    ORDER BY A.customerid;


--EXTRACT is used to get a component (or part) of a date/time value (almost like using a middle or substr function on a string). DATE_TRUNC truncates (cuts off) a date to a specified date/time level (almost like using a LEFT function on a string). For example, assume we have the following value 2021-01-08 11:08:45, then EXTRACT could for example be used to obtain just the minutes, i.e., 8, or just the day, i.e., 01, component. DATE_TRUNC could be used to get, for example, the year and the month, i.e., 2021-01 (it would return 2021-01-01 00:00:00), or the year, month, day, and hour, i.e., 2021-01-08 11:00:00.

--7  Using the purchaseorderheader table, show purchaseorderid and three columns showing dates. Two columns using EXTRACT to indicate the orderdate year, name this field "Year", and the orderdate month, name this field "Month".  One column using DATE_TRUNC to show both the Year and the Month, name field "Year and Month". Only include purchases from 2013 and 2014.


SELECT Extract(YEAR FROM orderdate) AS Year, Extract(MONTH FROM orderdate) AS Month, date_trunc('month',orderdate) AS YearAndMonth
FROM purchaseorderheader
WHERE Extract(YEAR FROM orderdate) IN (2013, 2014);


SELECT purchaseorderid,
        EXTRACT(year FROM orderdate) AS year,
        EXTRACT(month from orderdate) AS month,
        Date_trunc('month', orderdate) AS yearandmonth
FROM purchaseorderheader
WHERE EXTRACT(year FROM orderdate) IN (2013, 2014);


-- 8. Create a count of purchase orders (name this field NumberOfOrders) for each month in 2013 and 2014 (based on orderdate). Use the purchaseorderheader table. In addition to NumberOfOrders, include column(s) to show the year and month.  Create two solutions, one that uses EXTRACT (show a total of three columns in this solution) and one that uses DATA_TRUNC (show a total of two columns in this solution).

SELECT
    Extract(YEAR FROM orderdate) AS year,
    Extract(month FROM orderdate) AS month,
     count(*) AS NumberOfOrders
FROM purchaseorderheader
WHERE Extract(year from orderdate) IN (2013, 2014)
GROUP BY year, month
ORDER BY year, MONTH;

SELECT
    date_trunc('month', orderdate) AS OrderYearAndMonth,
    count(purchaseorderid) AS NumberOfOrders
FROM purchaseorderheader
WHERE date_trunc('month',orderdate) between '2013-01-01' and '2015-01-01'
GROUP BY OrderYearAndMonth
Order BY OrderYearAndMonth;

--9. Calculate for each supplier how long it takes on average to receive ordered items (only including orders that have actually been received). Name this field "Average Fulfillment Time (hours)". Also, determine how many orders have been placed and received with each supplier and how many unique items we order (and have received) from each supplier. Name these two fields "Number of Orders" and "Number of Unique Items".

SELECT
            A.supplierid, ROUND(Avg(Receivingdateseconds - orderdateSeconds)/3600, 2) AS AVERAGEFULLFILMENTTIMEHOUR,
            COUNT(DISTINCT A.purchaseorderid) AS numberoforders,
            COUNT(DISTINCT A.stockitemid) AS NUmberofunique

 FROM
 (SELECT sA.purchaseorderid, sB.stockitemid, EXTRACT(epoch FROM sA.orderdate) AS orderdateSeconds ,sA.supplierid
 FROM  purchaseorderheader AS sA
 JOIN purchaseorderline AS sB on sA.purchaseorderid = sB.purchaseorderid ) AS A
 INNER JOIN
 (SELECT sD.purchaseorderid, sD.stockitemid, avg(EXTRACT(epoch FROM sC.receivingdate)) AS Receivingdateseconds
 FROM  receivingreportheader AS sC
 JOIN receivingreportline AS sD on sC.receivingreportid = sD.receivingreportid
 GROUP BY sD.purchaseorderid, sD.stockitemid  ) AS B
 ON A.purchaseorderid = B.purchaseorderid AND A.stockitemid = B.stockitemid
 GROUP BY A.supplierid


--Filter
-- sum(quantity)FILTER(WHERE <condition>)
--10.a Before we use filter, create a query that show, for each year, the "Number of Open Orders" and "Number of open order lines in period", as two new fields. Also include a field that indicates the year (name this field "Year"). An open order is an order that has not yet been delivered. You can assume that if the order does not have an invoice (there is no invoice id in the order header), then it has not yet been delivered.

SELECT Count(DISTINCT A.Orderid) AS "Number of Open Orders", EXTRACT(YEAR from A.orderdate) AS year, count(1) AS "Number of open order lines in period"
FROM salesorderheader AS A
JOIN salesorderline AS B
ON A.orderID = B.orderID
WHERE A.invoiceID IS NULL
GROUP BY Year

--10.b Modify query 10.a to find only the number of orders rather than order lines. Also pivot the results to instead report the results in one row with four columns:
    “Number of open orders from 2013”,
    “Number of open orders from 2014”,
    “Number of open orders from 2015”, and
    “Number of open orders from 2016”.
  Create two solutions, one that uses FILTER and one that uses CASE WHEN.

SELECT
    Count(A.Orderid) FILTER(WHERE Extract(year from A.orderdate)=2013) AS “Numberofopenordersfrom2013”,

    Count(A.Orderid) FILTER(WHERE Extract(year from A.orderdate)=2014) AS “Numberofopenordersfrom2014”,

    Count(A.Orderid) FILTER(WHERE Extract(year from A.orderdate)=2015) AS “Numberofopenordersfrom2015”,

    Count(A.Orderid) FILTER(WHERE Extract(year from A.orderdate)=2016) AS “Numberofopenordersfrom2016”
FROM salesorderheader AS A
WHERE A.invoiceID IS NULL


SELECT
    COUNT(A.orderid) FILTER(WHERE year = 2013) AS “Numberofopenordersfrom2013”,
    COUNT(A.orderid) FILTER (WHERE year = 2014) AS “Numberofopenordersfrom2014”,
    COUNT(A.orderid) FILTER(WHERE year = 2015) AS “Numberofopenordersfrom2015”,
    COUNT(A.orderid) FILTER (WHERE year = 2016) AS “Numberofopenordersfrom2016”
FROM (SELECT OrderID, Invoiceid, EXTRACT(Year FROM orderdate) AS year FROM salesorderheader) AS A
 WHERE A.invoiceid IS NULL

--Now let's create a table with monthly sales where we each row is for a different year (and one column indicate which sum year it is) and the columns indicating months. Name the month columns "Jan Sales (in millions)", "Feb Sales (in millions)", etc. Show sales in millions (divide the sales total by 1M and round to two decimals (note that rounding to specific decimals only works for data type numeric - so you need to cast to numeric). Line item totals (sales) is calculated as quantity*unitprice*(1+taxrate/100)


SELECT
 A.salesYear,
 round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 1)::numeric,2)  AS "Jan Sales (in millions)",
  round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 2)::numeric,2)  AS "Jan Sales (in millions)",
   round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 3)::numeric,2)  AS "Jan Sales (in millions)",
    round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 4)::numeric,2)  AS "Jan Sales (in millions)",
     round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 5)::numeric,2)  AS "Jan Sales (in millions)",
      round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 6)::numeric,2)  AS "Jan Sales (in millions)",
       round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 7)::numeric,2)  AS "Jan Sales (in millions)",
        round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 8)::numeric,2)  AS "Jan Sales (in millions)",
         round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 9)::numeric,2)  AS "Jan Sales (in millions)",
          round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 10)::numeric,2)  AS "Jan Sales (in millions)",
           round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 11)::numeric,2)  AS "Jan Sales (in millions)",
            round(SUM(A.Sales) FILTER(WHERE A.SalesMonth = 12)::numeric,2)  AS "Jan Sales (in millions)"
FROM
  (  SELECT
        EXTRACT(YEAR FROM sA.orderdate) AS SalesYear,
        EXTRACT(MONTH FROM sA.orderdate) AS SalesMonth,
        sB.quantity*sB.unitprice*(1+sB.taxrate/100)/1000000 AS sales
    FROM salesorderheader AS sA
    INNER JOIN salesorderline AS sB
    ON sA.orderid= sB.orderid) A
GROUP BY Salesyear



---13 OFFSET AND LIMIT We have already been introduced to LIMIT, which can be used to define how many rows to return. Limit is often used when working with large dataset and the query is being built (to reduce execution times), when only a sample of the output needs to be examined, or when we are only interested in seeing the top or bottom of the results (also requires ORDER BY).OFFSET is used in the same part of the SELECT statement as LIMIT and is used to specify a a certain number of rows to skip before returning the result set, e.g., ORDER BY sales_total DESC OFFSET 20 LIMIT 10 can be used to return the 21st through 30th rows with the largest sales_total.

--Exercise: use the payment table and show the 6th through the 15th largest customer payments. Note that customer payments are listed as negative numbers (in your results show them as positive numbers). In your output include customerid and paymentamount. Your output should contain 10 rows.

SELECT customerid, -paymentamount AS paymentamount
 From payment
 order by -paymentamount DESC
 LIMIT 10 offset 5;


--15 Create a query that shows the difference between each customer’s total orders and total payments. Only show customers in 'Kansas', 'Colorado' and 'Utah' and only show the customers with the 6th through the 15th largest differences. Note that some customers have the parent organization pay for their orders (the customerid of the organization paying for the order is given in the default-bill-to-customerid of the salesorderheader table). To accurately compare orders to payments, therefore add these organizations' orders to their parent organization (and only include organizations in your analysis that have both payments and orders). Also, if a bill-to-customer has made at least one more order but has not made any payments (there are no such customers in the database, but if there were, your code should still work), then consider payment amount to be 0 for this customer. Consider building the query in the following steps.

SELECT A.customerid,
       SUM(A.totalorders) AS totalorders,
       SUM(B.totalpayments) AS totalpayments,
        SUM(A.totalorders) - SUM(B.totalpayments) AS difference
        FROM  payment as B
        JOIN salesorderheader AS A ON A.customerid= B.customerid
        WHERE A.shippinglocationid IN (SELECT locationid FROM location WHERE state IN ('Kansas', 'Colorado', 'Utah'))
        GROUP BY A.customerid
        HAVING SUM(A.totalorders) - SUM(B.totalpayments) > 0
        ORDER BY difference DESC
        LIMIT 10 OFFSET 5;

--15.1
SELECT customerid, SUM(-paymentamount) AS total_customer_payment
  FROM payment
  GROUP BY customerid
  ORDER BY total_customer_payment ASC OFFSET 5 LIMIT 10;



SELECT defaultbilltocustomerid, sum(quantity*unitprice*(1+taxrate/100)) AS TotalOrders
FROM salesorderheader AS A
JOIN salesorderline AS B   ON A.orderid=B.orderid
JOIN customer AS C         ON A.customerid=C.customerid
GROUP BY defaultbilltocustomerid ;

--15.2 Using the code from step 1 and the code from the previous query that calculated total payments for each customer, calculate the difference between total orders and total payments for each bill-to-customer.
SELECT B.customerid, A.TotalOrders- B.total_customer_payment AS Net, A.totalOrders, B.total_customer_payment
  FROM(
    SELECT defaultbilltocustomerid, sum(quantity*unitprice*(1+taxrate/100)) AS TotalOrders
        FROM salesorderheader AS A
        JOIN salesorderline AS B   ON A.orderid=B.orderid
        JOIN customer AS C         ON A.customerid=C.customerid
        GROUP BY defaultbilltocustomerid) A
  JOIN (
    SELECT customerid, SUM(-paymentamount) AS total_customer_payment
      FROM payment
      GROUP BY customerid) AS B
  ON A.defaultbilltocustomerid = B.customerid


--16 CTE rewrite question 6

SELECT A.customername,
        B.streetaddressline1,
        B.streetaddressline2,
        B.city, B.state, B.zip
FROM customer AS A
    JOIN Location AS B
    ON A.customerid = B.customerid
    JOIN
    (
        SELECT
            DISTINCT sA.customerid, sA.shippinglocationid
        FROM salesorderheader sA
    ) AS C
    ON A.customerid = c.customerid AND B.locationid = C.shippinglocationid
    WHERE B.state in ('Kansas', 'Colorado', 'Utah')
    ORDER BY A.customerid;


WITH customerswithorder
    AS (
    SELECT DISTINCT sA.customerid, sA.shippinglocationid
    FROM salesorderheader AS sA
  )
    SELECT A.customername, B.streetaddressline1, B.streetaddressline2, B.city, B.state, B.zip
    FROM customer AS A
    JOIN Location AS B
    ON A.customerid = B.customerid
    INNER JOIN customerswithorder AS C
    ON A.customerid = c.customerid AND B.locationid = C.shippinglocationid
    WHERE B.state in ('Kansas', 'Colorado', 'Utah')
    ORDER BY A.customerid;







--17 CTE rewirte 15 code
--NONCTE VERSION
SELECT
    A.customerid,
    A.TotalOrders - COALESCE(B.total_customer_payment,0) AS Net,
    A.TotalOrders,
    COALESCE(B.total_customer_payment, 0) AS total_customer_payment
FROM(
    SELECT
    sC.defaultbilltocustomerid AS customerid,
    sD.state,
    SUM(sB.quantity* sB.unitprice *(1+sB.taxrate/100.00)) AS TotalOrders
    FROM salesorderheader AS sA
    JOIN salesorderline   AS sB ON sA.orderid = sB.orderid
    JOIN customer         AS sC ON sA.customerid = sC.customerid
    JOIN location         AS sD ON sC.defaultbilltocustomerid = sD.customerid
    WHERE sD.state IN ('Kansas', 'Colorado', 'Utah')
    GROUP BY sC.defaultbilltocustomerid, sD.state
) AS A
LEFT JOIN (
    SELECT customerid, SUM(-paymentamount) AS total_customer_payment
    FROM payment
    GROUP BY customerid
) AS B
  ON A.customerid = B.customerid
ORDER BY Net DESC
OFFSET 5 LIMIT 10;





--CTE
WITH
    Customer_Order_Sums AS (
    SELECT sC.defaultbilltocustomerid, sD.state, sum(quantity*unitprice*(1+taxrate/100)) AS TotalOrders
        FROM salesorderheader AS sA
        JOIN salesorderline AS sB   ON sA.orderid= sB.orderid
        JOIN customer AS sC         ON sA.customerid= sC.customerid
        JOIN location AS sD ON sC.defaultbilltocustomerid = sD.customerid
        WHERE sD.state IN ('Kansas', 'Colorado', 'Utah')
        GROUP BY sC.defaultbilltocustomerid, sD.state
    ),
    Cusotmer_Payment_Sums AS (

    SELECT customerid, SUM(-paymentamount) AS total_customer_payment
        FROM payment
        GROUP BY customerid
    )
SELECT B.customerid, A.TotalOrders- B.total_customer_payment AS Net, A.totalOrders, B.total_customer_payment
    FROM Customer_Order_Sums AS A
    LEFT JOIN Cusotmer_Payment_Sums AS B
    ON A.defaultbilltocustomerid = B.customerid
    ORDER BY Net DESC OFFSET 5 LIMIT 10;

--UNION VERSION
SELECT
    t.customerid,
    SUM(t.orders)-SUM(t.payments) AS Net,
    SUM(t.orders)                 AS TotalOrders,
    SUM(t.payments)               AS total_customer_payment
FROM (
    --part 1:orders
    SELECT
      sC.defaultbilltocustomerid  AS customerid,
      SUM(sB.quantity * sB.unitprice * (1 + sB.taxrate/100.00)) AS orders,
      0 AS payments
    FROM salesorderheader AS sA
    JOIN salesorderline   AS sB ON sA.orderid = sB.orderid
    JOIN customer         AS sC ON sA.customerid = sC.customerid
    JOIN location         AS sD ON sC.defaultbilltocustomerid = sD.customerid
    WHERE sD.state IN ('Kansas', 'Colorado', 'Utah')
    GROUP BY sC.defaultbilltocustomerid

    UNION ALL

    --part 2:payments
    SELECT
      p.customerid,
      0 AS orders,
      SUM(-p.paymentamount) AS payments
    FROM payment AS p
    GROUP BY p.customerid
)   AS t
GROUP BY t.customerid
ORDER BY Net DESC
OFFSET 5 LIMIT 10;
