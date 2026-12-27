-- Aging de facturas abiertas a una fecha fija, separado por moneda
WITH abiertas AS (
    SELECT TransactionCurrency AS moneda,
           net_amount_signed AS monto,
           julianday('2026-12-26') - julianday(due_date) AS dias_vencida
    FROM stg_billing_document
    WHERE BillingDocumentClearingStatus = 'A'
),
tramos AS (
    SELECT moneda, monto,
           CASE
               WHEN dias_vencida IS NULL THEN '0. Sin vencimiento'
               WHEN dias_vencida <= 0   THEN '1. No vencida'
               WHEN dias_vencida <= 30  THEN '2. 1-30 dias'
               WHEN dias_vencida <= 90  THEN '3. 31-90 dias'
               WHEN dias_vencida <= 365 THEN '4. 91-365 dias'
               ELSE '5. Mas de 365 dias'
           END AS tramo
    FROM abiertas
)
SELECT moneda, tramo,
       COUNT(*) AS facturas,
       ROUND(SUM(monto), 2) AS monto,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY moneda), 1) AS pct_facturas
FROM tramos
GROUP BY moneda, tramo
ORDER BY moneda, tramo;




SELECT TransactionCurrency AS moneda,
       CASE
           WHEN julianday('2026-12-26') - julianday(billing_date) <= 90  THEN '1. 0-90 dias'
           WHEN julianday('2026-12-26') - julianday(billing_date) <= 365 THEN '2. 91-365 dias'
           ELSE '3. Mas de 365 dias'
       END AS antiguedad,
       COUNT(*) AS facturas,
       ROUND(SUM(net_amount_signed), 2) AS monto
FROM stg_billing_document
WHERE BillingDocumentClearingStatus = 'A'
GROUP BY 1, 2
ORDER BY 1, 2;