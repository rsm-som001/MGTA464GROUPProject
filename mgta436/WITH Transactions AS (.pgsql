WITH Transactions AS (
    --invoice totals
    SELECT 
    A.billtocustomerid AS CustomerID,
    A.invoicedate AS TransactionDate,
    ROUND(SUM((B.quantity::numeric)*(B.unitprice::numeric)*(1+B.taxrate::numeric/100)),1) AS TransactionAmount,
    'Invoice' AS Transactiontype
    FROM invoiceheader AS A 
    JOIN invoiceline   AS B       
    ON 
    A.invoiceid = B.invoiceid
    WHERE A.invoicedate BETWEEN '2013-01-01' AND '2013-05-31'
    GROUP BY A.billtocustomerid, A.invoicedate

UNION ALL 

    --payments 
    SELECT
    C.CustomerID AS CustomerID,
    C.paymentdate AS TransactionDate,
    ROUND(C.paymentamount::numeric,1)*-1 AS TransactionAmount,
    'Payment' AS Transactiontype 
    FROM Payment AS C 
    WHERE C.paymentdate BETWEEN '2013-01-01' AND '2013-05-31'

)
  --Final SELECT(stacked result)
SELECT CustomerID, TransactionDate, TransactionAmount, TransactionType
FROM Transactions 
ORDER BY CustomerID, TransactionDate, TransactionAmount;