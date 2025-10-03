--a Show all customers and their total payments. Include customers that have not made any payments and show a 0 for these customers (see discussion below). In your results include CustomerID, CustomerName, and each customer’s total payments (name this field PaymentTotal)

SELECT A.CustomerID, A.CustomerName, Count(B.paymentid) AS PaymentTotal
FROM Customer AS A
JOIN Payment AS B
ON A.customerid = B.customerid
GROUP BY A.customerid, A.customername
ORDER BY PaymentTotal;


--b Notice that payments are recorded as negative values in the system. Also, notice that a large number of customers have not made any payments. This is because their parent company pays for all their orders. The company that pays for the orders is indicated by the DefaultBillToCustomerID in the customer table. Adjust query (1a) to only include customers that pay their own invoices. Also adjust the paymentamount to show payments as positive numbers and then order by the paymentamount starting with the highest payment amount.


SELECT A.CustomerID, A.CustomerName, COALESCE(SUM(-B.paymentamount),0) AS PaymentTotal
FROM Customer AS A
LEFT JOIN Payment AS B
ON A.customerid = B.customerid
WHERE B.customerid = A.defaultbilltocustomerid
GROUP BY A.customerid
ORDER BY PaymentTotal;

--c Adjust query (1b) to display the payments in 1000s, change the name of this field to "PaymentTotal (in thousands)", and round this number to 1 decimal. Note that in postgresql you can only round numeric values to a specific decimal. In the result set PaymentTotal is a double and you therefore need to cast (change the data type) the sum to numeric. This is done by adding ::numeric after the value


SELECT A.CustomerID, A.CustomerName, ROUND(COALESCE(SUM(-B.paymentamount::numeric),0) /1000,1) AS "PaymentTotal(in thousands)"
FROM Customer AS A
LEFT JOIN Payment AS B
ON A.customerid = B.customerid
WHERE B.customerid = A.defaultbilltocustomerid
GROUP BY A.customerid
ORDER BY "PaymentTotal(in thousands)";


--d show total sales in each city (note that two cities in different states can have the same name but that we want to treat these cities as distinct cities) and only include cities with sales in the results. The sales amount for each order line is calculated as quantity*unitprice*(1+taxrate/100). Display the following fields: City, State, and total sales in each city, name this field SalesTotal (in thousands). Format "SalesTotal (in thousands)" similarly to "PaymentTotal (in thousands)" in (1c) and sort by "SalesTotal (in thousands)" in ascending order.


SELECT
A.City, A.State, ROUND((SUM(C.quantity*c.unitprice*(1+c.taxrate/100.0))/1000)::numeric,1) AS "SalesTotal (in thousands)"
FROM Location AS A
JOIN salesorderheader AS B
ON b.customerid = a.customerid
JOIN salesorderline   AS C
ON c.orderid = b.orderid
GROUP BY A.City, A.State
ORDER BY "SalesTotal (in thousands)" ASC;


--e. show totalsales and total amount invoiced for each inventory item. only want info about inventory items that have been sold at least once(inventory item list in salesorderline table)



SELECT 
  A.stockitemid,
  round((salestotal/1000)::numeric,1) AS "SalesTotal(in thousands)",
  round((COALESCE(invoiceTotal,0)/1000)::numeric,1) AS "InvoiceTotal(in thousands)"

FROM 

    (SELECT 
        sA.stockitemid, sum(sA.quantity*sA.unitprice*(1+sA.taxrate/100)) AS SalesTotal
    FROM salesorderline AS sA
    GROUP BY sA.stockitemid )      AS A

LEFT JOIN 

    (SELECT 
        sB.stockitemid, sum(sB.quantity*sB.unitprice*(1+sB.taxrate/100)) AS InvoiceTotal
    FROM invoiceline AS sB
    GROUP BY sB.stockitemid)        AS B


ON  A.stockitemid = B.stockitemid
ORDER BY "SalesTotal(in thousands)";


--CTE
WITH sales AS(
    SELECT
      sA.stockitemid, sum(sA.quantity*sA.unitprice*(1+sA.taxrate/100)) AS SalesTotal
    FROM salesorderline AS sA
    GROUP BY sA.stockitemid 
),

    invoice AS (
    SELECT 
       sB.stockitemid, sum(sB.quantity*sB.unitprice*(1+sB.taxrate/100)) AS InvoiceTotal
    FROM invoiceline AS sB
    GROUP BY sB.stockitemid

    )
SELECT
  A.stockitemid,
  round((A.salestotal/1000)::numeric,1) AS "SalesTotal(in thousands)",
  round((COALESCE(B.invoiceTotal,0)/1000)::numeric,1) AS "InvoiceTotal(in thousands)"
FROM sales AS A
LEFT JOIN invoice AS B
  ON A.stockitemid = B.stockitemid
ORDER BY "SalesTotal(in thousands)"


--f   Adjust (1e) to only show rows where the absolute difference between SalesTotal and InvoiceTotal is greater than 0.1 (assume that null values for invoice total means 0)
