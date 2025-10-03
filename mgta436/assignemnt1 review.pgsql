
--12 Using the Order Details and Orders tables (note that you need to join these tables - when you decide which fields to use in the join it might help to first figure out how you would manually related records in the two tables – and ERD diagram might also be helpful) create a query that shows GrossLineItemTotal calculated as UnitPrice*Quantity. When working with joins, note that JOIN and INNER JOIN means the same thing. ▪ Display the following fields: OrderID, CustomerID, ProductName, Discount, and calculated GrossLineItemTotal. ▪ Check your results.... there should be 2157 records and order 10248 should have GrossLineItemTotal of 168.

SELECT A.orderid, B.customerid, A.productname, A.discount,
 A.UnitPrice* A.Quantity AS GrossLineItemTotal
FROM orderdetails AS A
JOIN orders AS B
ON A.orderid = B.orderid ;

--13  Using the Order Details and Orders tables create a query that shows all order line items with high discounts (greater than or equal to 20%) AND high GrossLineItemTotal (greater than $1000) calculated as UnitPrice*Quantity


SELECT
        A.orderid,
        B.customerid,
        A.productname,
        A.discount,
        A.UnitPrice* A.Quantity AS GrossLineItemTotal

FROM orderdetails AS A
JOIN orders AS B
ON A.orderid = B.orderid
WHERE A.Discount >= 0.2 AND A.UnitPrice* A.Quantity > 1000;

--14 Using the Order Details table, create a query that displays all OrderID, Discount, and a calculated field LineItemTotal calculated as UnitPrice*Quantity*(1-Discount).

SELECT orderid, Discount, COALESCE(UnitPrice*Quantity*(1-Discount)) AS LineItemTotal
FROM orderdetails;

--15 Using the Order Details table, create a query that displays all orders grouped by OrderID that sums the calculated field LineItemTotal and averages the discount for each order. You need an aggregate query for this (you add GROUP BY field after the FROM clause and change the SELECT statement to use aggregate functions, e.g., sum(), avg(), min(), max(), on the selected fields not included in the GROUP BY.

SELECT
    OrderID,
        round(avg(discount),2)AS SumOfLineItemTotla,
    ROUND(AVG(discount),2) As AverageDiscount
FROM orderdetails
GROUP BY OrderID



CREATE VIEW OrderDetailSum AS
SELECT
    OrderID,
    ROUND(SUM(discount), 2) AS SumOfLineItemTotal,
    ROUND(AVG(discount), 2) AS AverageDiscount
FROM orderdetails
GROUP BY OrderID
--SELECT * FROM OrderDetailSum LIMIT 10;


SELECT
B.OrderID, B.CustomerID, B.ShipName, B.Freight, A.LineitemTotal,
round(A.lineitemTotal+ B.freight,2)AS OrderTotal
FROM orders AS B
JOIN orderdetails AS A ON A.orderid= B.orderid
ORDER BY Ordertotal DESC
LIMIT 8
