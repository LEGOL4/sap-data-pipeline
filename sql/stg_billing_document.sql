DROP VIEW IF EXISTS stg_billing_document;

CREATE VIEW stg_billing_document AS
SELECT
    BillingDocument,
    BillingDocumentType,
    date(BillingDocumentDate) AS billing_date,
    SoldToParty,
    PayerParty,
    TransactionCurrency,
    CASE BillingDocumentType WHEN 'G2' THEN -TotalNetAmount ELSE TotalNetAmount END AS net_amount_signed,
    CustomerPaymentTerms,
    CASE CustomerPaymentTerms WHEN 'NT30' THEN 30 WHEN 'NT60' THEN 60 END AS payment_days,
    date(BillingDocumentDate,
         '+' || CASE CustomerPaymentTerms WHEN 'NT30' THEN 30 WHEN 'NT60' THEN 60 END || ' days') AS due_date,
    BillingDocumentClearingStatus,
    CompanyCode, FiscalYear, AccountingDocument
FROM raw_billing_document
WHERE BillingDocumentIsCancelled = 0
  AND BillingDocumentType IN ('F2', 'G2', 'L2');