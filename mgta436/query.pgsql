SELECT     OrderID, ProductName, Discount,ROUND(UnitPrice * Quantity *(1-Discount),2) AS LineItemTotal
FROM       OrderDetails
WHERE      (Discount >= 0.2  AND LineItemTotal > 500 AND LineItemTotal <= 1000)
        OR (Discount >= 0.15 AND Discount < 0.2       AND LineItemTotal > 1000)
ORDER BY   LineItemTotal DESC;
