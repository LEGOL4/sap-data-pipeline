import os
import sqlite3
import time

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["SAP_API_KEY"]
URL = "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_SALES_ORDER_SRV/A_SalesOrder"
LOTE = 40  # pedidos por llamada
COLUMNAS = ["SalesOrder", "SalesOrderType", "SoldToParty", "CreationDate",
            "TotalNetAmount", "TransactionCurrency"]


def pedir(filtro, intentos=4):
    for i in range(intentos):
        r = requests.get(
            URL,
            headers={"APIKey": API_KEY, "Accept": "application/json"},
            params={"$filter": filtro, "$select": ",".join(COLUMNAS),
                    "$top": LOTE, "$format": "json"},
            timeout=120,
        )
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (i + 1))
            continue
        r.raise_for_status()
        time.sleep(0.5)
        return r.json()["d"]["results"]
    raise SystemExit("El sandbox no responde. Vuelve a ejecutar más tarde.")


if __name__ == "__main__":
    with sqlite3.connect("data/sap.db") as conn:
        faltan = [f[0] for f in conn.execute("""
            SELECT DISTINCT i.SalesDocument
            FROM raw_billing_document_item i
            LEFT JOIN raw_sales_order o ON o.SalesOrder = i.SalesDocument
            WHERE COALESCE(i.SalesDocument, '') <> '' AND o.SalesOrder IS NULL
        """)]
    print(f"Pedidos por descargar: {len(faltan)}")

    filas = []
    for i in range(0, len(faltan), LOTE):
        filtro = " or ".join(f"SalesOrder eq '{n}'" for n in faltan[i:i + LOTE])
        filas.extend(pedir(filtro))
        print(f"{min(i + LOTE, len(faltan))}/{len(faltan)}")

    df = pd.DataFrame(filas, columns=COLUMNAS)
    milisegundos = df["CreationDate"].str.extract(r"(\d+)")[0].astype("float")
    df["CreationDate"] = pd.to_datetime(milisegundos, unit="ms").dt.strftime("%Y-%m-%d %H:%M:%S")
    df["TotalNetAmount"] = pd.to_numeric(df["TotalNetAmount"], errors="coerce")

    # Tabla aparte, para no alterar la muestra mensual de raw_sales_order
    with sqlite3.connect("data/sap.db") as conn:
        df.to_sql("raw_sales_order_linked", conn, if_exists="replace", index=False)
    print(f"Guardados {len(df)} pedidos en raw_sales_order_linked")
