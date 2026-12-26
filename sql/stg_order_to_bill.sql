DROP VIEW IF EXISTS stg_order_to_bill;

CREATE VIEW stg_order_to_bill AS
WITH pedidos AS (
    SELECT SalesOrder, CreationDate FROM raw_sales_order
    UNION
    SELECT SalesOrder, CreationDate FROM raw_sales_order_linked
),
enlaces AS (
    SELECT DISTINCT BillingDocument, SalesDocument
    FROM raw_billing_document_item
    WHERE COALESCE(SalesDocument, '') <> ''
)
SELECT e.SalesDocument AS sales_order,
       f.BillingDocument AS billing_document,
       date(p.CreationDate) AS order_date,
       f.billing_date,
       CAST(julianday(f.billing_date) - julianday(date(p.CreationDate)) AS INTEGER) AS days_to_bill
FROM enlaces e
JOIN stg_billing_document f ON f.BillingDocument = e.BillingDocument
JOIN pedidos p ON p.SalesOrder = e.SalesDocument
WHERE f.BillingDocumentType = 'F2';
