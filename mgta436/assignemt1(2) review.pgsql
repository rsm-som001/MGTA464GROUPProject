
--USING the orders and orderdetails tables, create a query taht displays all orders and the total dollar amount of each order(name this field OrderTotal). For example, if an order has a freight charge of $45( in the orders table) and two line items( in the orderDetails table) with the following informaiton: the the order total should be (Freight + unitprice * quantity*(1- Discount)) in the output show the order id form orders and the calculated field order total.

SELECT
    B.orderid,
    COALESCE(B.freight, 0)
    + COALESCE(SUM(B.freight + A.unitprice * A.quantity* (1- COALESCE(A.discount,0))),0) AS OrderTotal
FROM orders AS B
LEFT JOIN orderdetails AS A
ON A.orderid=B.orderid
GROUP BY B.orderid, B.freight
Order BY b.orderid;


--using the Orders and OrderDetails table, show ProductID and a calculated field named SumOfQuantitySoldInAug2023 that is defined as the total quantity sold for each product in August of 2023 include sales from August 2023 when calculating the sum of quantity for each product). Only show products with SumOfQuantitySoldInAug2023 greater than 100
SELECT
    A.Productid,
    sum(A.quantity) AS "SumOfQuantitySoldInAug2023"

FROM orderdetails AS A
JOIN orders AS B
ON A.orderid=B.orderid
WHERE (B.orderdate::date) >= Date '1997-08-01'
AND     (B.orderdate::date) < Date '1997-09-01'
GROUP BY A.productid
HAVING SUM(A.quantity) > 100
ORDER BY "SumOfQuantitySoldInAug2023" DESC, A.productid


--Using the OrderDetails and the Orders tables, create a query that shows the average order amount for each employee. In your output show the EmployeeID and a calculated field named AverageOrderAmount. This requires  calculating order totals by adding up all the line item totals for each order and then averaging these order totals for each employee. Line item total is defined as UnitPrice*Quantity*(1-Discount). You do not need to include freight  when calculating order totals.

--average order amount for employee
WITH order_Totals  AS(
        SELECT
            B.employeeid,
            COALESCE(SUM(B.freight + A.unitprice * A.quantity* (1- COALESCE(A.discount,0))),0) AS OrderTotal

        FROM Orderdetails AS A
        JOIN orders AS B
        ON A.orderid = B.orderid
        GROUP BY A.orderid, B.employeeid
)
SELECT employeeid, AVG(orderTotal) AS "AverageOrderAmount"
FROM order_Totals
GROUP BY employeeid
ORDER BY employeeid;


--CTE
WITH line_totals AS (
    --discounted line amount
    SELECT
    A.orderid,
    A.unitprice * A.quantity * (1 - COALESCE(A.discount, 0)) AS line_total
    FROM orderdetails AS A
),
    order_totals AS (
    --sum of lines (no freight)
    SELECT
    B.orderid,
    B.employeeid,
    SUM(lt.line_total)AS order_total
    FROM orders AS B
    JOIN line_totals AS lt
    ON lt.orderid = B.orderid
    GROUP BY B.orderid, B.employeeid
)
SELECT
    employeeid,
    AVG(order_total) AS "AverageOrderAmount"
FROM order_totals
GROUP BY employeeid
Order BY employeeid;
