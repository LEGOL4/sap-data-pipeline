import sqlite3
import pandas as pd

TABLAS = ["stg_billing_document", "stg_order_to_bill", "raw_sales_order_monthly_count"]

with sqlite3.connect("data/sap.db") as conn:
    for tabla in TABLAS:
        df = pd.read_sql(f"SELECT * FROM {tabla}", conn)
        df.to_csv(f"data/{tabla}.csv", index=False)
        print(tabla, len(df))