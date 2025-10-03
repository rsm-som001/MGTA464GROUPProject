--Question 1 — Top customers by 1997 revenue (incl. freight)
SELECT B.CustomerID, SUM(A.UnitPrice * A.Quantity * (1 - A.Discount)+ B.freight)::numeric AS TotalRevenue1997
FROM orderdetails AS A
JOIN orders AS B
ON A.orderid = B.orderid
GROUP BY B.customerid,b.orderdate
WHERE B.orderdate >= Date '1997-01-01' AND B.orderdate < Date '1998-01-01'
LIMIT 5;



WITH order_totals AS (
    SELECT
        A.orderid,
        B.customerid,
        SUM(A.unitprice*A.quantity*(1- COALESCE(A.discount,0))) AS line_total,
        B.freight
    FROM ORDERS AS B
    JOIN orderdetails AS A ON A.orderid=B.orderid
    WHERE B.orderdate >= '1997-01-01'
    AND B.orderdate < '1998-01-01'
    GROUP BY A.orderid, B.customerid, B.freight)

SELECT
    customerid,
    SUM(line_total + COALESCE(freight,0)) AS TotalRevenue1997
FROM order_totals
GROUP BY customerid
ORDER BY TotalRevenue1997 DESC, customerid ASC
LIMIT 5;



--chat version for 1

WITH order_totals AS (
  SELECT
    o.orderid,
    o.customerid,
    SUM(od.unitprice * od.quantity * (1 - COALESCE(od.discount, 0))) AS lines_total,
    COALESCE(o.freight, 0) AS freight
  FROM orders AS o
  JOIN orderdetails AS od ON od.orderid = o.orderid
  WHERE o.orderdate >= '1997-01-01'

  GROUP BY o.orderid, o.customerid, o.freight
)
SELECT
  customerid,
  SUM(lines_total + freight) AS TotalRevenue1997
FROM order_totals
GROUP BY customerid
ORDER BY TotalRevenue1997 DESC, customerid ASC
LIMIT 5;


--questions 2
--Create a view named vw_product_sales_1997 that returns, for each ProductID and each calendar month of 1997, the total quantity sold.


CREATE VIEW vw_product_sales_1997 AS
    SELECT
        A.productid,
        (Date_trunc('month', B.orderdate::timestamp)::date) AS SalesMonth,
        SUM(A.quantity) AS TotalQuantity
    FROM orderdetails AS A
    JOIN orders AS B
    ON A.orderid=B.orderid
    WHERE B.orderdate >= '1997-01-01' AND B.orderdate < '1998-01-01'
    GROUP BY A.productid, date_trunc('month',(B.orderdate::timestamp))::date;
SELECT productid, TotalQuantity
FROM vw_product_sales_1997
WHERE SalesMonth = DATE '1997-08-01'
ORDER BY TotalQuantity DESC, productid ASC
LIMIT 10;


--question3 Using the Employees table (Northwind), write a self-join that lists each employee and their manager.
/*
DROP TABLE IF EXISTS employees CASCADE;

CREATE TABLE employees (
  employeeid  integer PRIMARY KEY,
  firstname   text NOT NULL,
  lastname    text NOT NULL,
  title       text,
  reportsto   integer REFERENCES employees(employeeid) ON DELETE SET NULL
);

INSERT INTO employees (employeeid, firstname, lastname, title, reportsto) VALUES
  (2, 'Andrew',  'Fuller',     'Vice President, Sales', NULL),
  (5, 'Steven',  'Buchanan',   'Sales Manager',          2),
  (1, 'Nancy',   'Davolio',    'Sales Representative',   5),
  (3, 'Janet',   'Leverling',  'Sales Representative',   5),
  (4, 'Margaret','Peacock',    'Sales Representative',   5),
  (6, 'Michael', 'Suyama',     'Sales Representative',   5),
  (7, 'Robert',  'King',       'Sales Representative',   5),
  (8, 'Laura',   'Callahan',   'Inside Sales Coordinator', 2),
  (9, 'Anne',    'Dodsworth',  'Sales Representative',   5);
; */


SELECT
  e.employeeid,
  e.firstname || ' ' || e.lastname AS employeename,
  m.employeeid AS managerid,
  m.firstname || ' ' || m.lastname AS managername
FROM employees e
JOIN employees m
  ON e.reportsto = m.employeeid
ORDER BY managername ASC, employeename ASC;


----CTE

WITH managers AS (
  SELECT
    e.employeeid      AS managerid,
        e.firstname || ' ' || e.lastname AS managername
  FROM employees AS e
),
subs AS (
  SELECT
    e.employeeid      AS employeeid,
    e.firstname || ' ' || e.lastname AS employeename,
    e.reportsto       AS managerid
  FROM employees AS e
  WHERE e.reportsto IS NOT NULL
)
SELECT
s.employeeid, s.employeename, m.managerid, m.managername
FROM subs s
JOIN managers m
  ON s.managerid = m.managerid
ORDER BY
 managername asc, employeename asc

--Anti-join” with a correlated subquery List customers who placed no orders in 1997.

SELECT
  c.customerid,
  c.companyname
FROM customers c
WHERE NOT EXISTS (
  SELECT 1
  FROM orders o
  WHERE o.customerid = c.customerid
    AND (o.orderdate::timestamp)::date >= DATE '1997-01-01'
    AND (o.orderdate::timestamp)::date <  DATE '1998-01-01'
)
ORDER BY c.companyname ASC;

--customer with no orders
SELECT c.customerid, c.companyname
FROM customers as c
WHERE NOT EXISTS (
    SELECT 1
    FROM orders AS o
    WHERE o.customerid = c.customerid
)
--find all products that were never ordered in 1997
SELECT
  p.productid,
  p.productname
FROM products p
WHERE NOT EXISTS (
  SELECT *
  FROM orderdetails od
  JOIN orders o
    ON o.orderid = od.orderid
  WHERE od.productid = p.productid                      -- correlate to outer product
    AND (o.orderdate::timestamp)::date >= DATE '1997-01-01'
    AND (o.orderdate::timestamp)::date <  DATE '1998-01-01'
)
ORDER BY p.productname ASC;


SELECT p.productid,p.productname
FROM products AS p
JOIN orderdetails AS od
ON  p.productid=od.productid
JOIN orders AS o
ON o.orderid=od.orderid
----subquery
SELECT B.orderid,B.customerid,(B.orderdate::timestamp)::date AS orderdate,
(
    SELECT COUNT(*)
    FROM orderdetails AS A
    WHERE A.orderid=B.orderid

)   AS LineItemCount
FROM orders AS B
WHERE (B.orderdate::timestamp)::date >= DATE '1997-01-01'
  AND (B.orderdate::timestamp)::date <  DATE '1998-01-01'
ORDER BY orderdate ASC, B.orderid ASC;

--WHERE
WITH per_order AS(

    SELECT
        B.orderid,B.customerid,(B.orderdate::timestamp)::date AS orderdate,
        SUM(A.UnitPrice * A.Quantity * (1 - COALESCE(A.Discount,0))) AS ordertotal
    FROM orderdetails AS A
    JOIN orders       AS B
    ON A.orderid = B.orderid
    GROUP BY B.orderid, B.customerid, (B.orderdate::timestamp)::date
)

SELECT
    P.orderid,
    P.customerid,
    P.orderdate,
    P.ordertotal
FROM per_order AS P
WHERE

    p.orderdate <  DATE '1998-01-01'
  AND   p.ordertotal >
        (SELECT AVG(ordertotal) FROM per_order)
ORDER BY p.ordertotal DESC;



--Having sub

WITH per_customer AS (

SELECT
    customerid,
    COUNT(*) AS ordercount1997
FROM ORDERS AS B
WHERE (B.orderdate::timestamp)::date >= DATE '1997-01-01',
AND (B2.orderdate::timestamp)::date <  DATE '1998-01-01'
GROUP BY B.customerid



)
SELECT
C.customerid,C.ordercount1997
FROM per_customer AS C
HAVING C.ordercount1997 >
(
        SELECT AVG(cust_cnt)
(
        FROM B2.customerid, COUNT(*) AS cust_cnt
        WHERE (B2.orderdate::timestamp)::date >= DATE '1997-01-01'
        AND (B2.orderdate::timestamp)::date <  DATE '1998-01-01'
        GROUP BY B2.customerid
)
x

)

ORDER BY C.ordercount1997 DESC, C.customerid ASC;


SELECT employeeid, customerid, COUNT(*) AS orders
FROM orders
GROUP BY employeeid, customerid;


--cte
WITH order_totals AS (
    SELECT
        o.orderid,
        SUM(od.unitprice * od.quantity * (1 - od.discount)) AS ordertotal
    FROM orders o
    JOIN orderdetails od ON od.orderid = o.orderid
    GROUP BY o.orderid
),
big_orders AS (
    SELECT orderid, ordertotal
    FROM order_totals
    WHERE ordertotal > 1000
)
SELECT *
FROM big_orders
ORDER BY ordertotal DESC;
