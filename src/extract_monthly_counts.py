import os
import sqlite3
import time

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["SAP_API_KEY"]
BASE_URL = "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_SALES_ORDER_SRV"


def count_orders(inicio, fin):
    """Pregunta a la API cuántos pedidos hay en un rango, sin descargarlos."""
    filtro = (
        f"CreationDate ge datetime'{inicio:%Y-%m-%dT%H:%M:%S}' and "
        f"CreationDate lt datetime'{fin:%Y-%m-%dT%H:%M:%S}'"
    )
    while True:
        r = requests.get(
            f"{BASE_URL}/A_SalesOrder",
            headers={"APIKey": API_KEY, "Accept": "application/json"},
            params={"$top": 1, "$inlinecount": "allpages", "$filter": filtro,
                    "$select": "SalesOrder", "$format": "json"},
            timeout=60,
        )
        if r.status_code == 429:
            time.sleep(5)
            continue
        r.raise_for_status()
        return int(r.json()["d"]["__count"])


if __name__ == "__main__":
    filas = []
    for periodo in pd.period_range("2016-01", "2026-12", freq="M"):
        n = count_orders(periodo.start_time, (periodo + 1).start_time)
        filas.append({"mes": str(periodo), "pedidos": n})
        print(periodo, n)

    df = pd.DataFrame(filas)
    print(f"\nTotal: {df['pedidos'].sum()} pedidos")

    os.makedirs("data", exist_ok=True)
    with sqlite3.connect("data/sap.db") as conn:
        df.to_sql("raw_sales_order_monthly_count", conn, if_exists="replace", index=False)
    print("Guardado en data/sap.db -> tabla raw_sales_order_monthly_count")