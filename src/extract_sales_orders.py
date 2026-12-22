import os
import re
import sqlite3
import time

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["SAP_API_KEY"]
BASE_URL = "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_SALES_ORDER_SRV"

COLUMNAS = [
    "SalesOrder", "SalesOrderType", "SalesOrganization", "DistributionChannel",
    "SoldToParty", "CreationDate", "LastChangeDate",
    "TotalNetAmount", "TransactionCurrency",
]
MUESTRA_POR_MES = 300


def fetch(entity, select=None, filter_=None, page_size=100, max_rows=None):
    """Descarga una entidad OData V2 con paginación, hasta max_rows filas."""
    rows, skip = [], 0
    while True:
        params = {"$top": page_size, "$skip": skip, "$format": "json"}
        if select:
            params["$select"] = ",".join(select)
        if filter_:
            params["$filter"] = filter_
        r = requests.get(
            f"{BASE_URL}/{entity}",
            headers={"APIKey": API_KEY, "Accept": "application/json"},
            params=params,
            timeout=60,
        )
        if r.status_code == 429:  # demasiadas peticiones: espera y reintenta
            time.sleep(5)
            continue
        r.raise_for_status()
        batch = r.json()["d"]["results"]
        rows.extend(batch)
        skip += page_size
        if len(batch) < page_size or (max_rows and len(rows) >= max_rows):
            break
    return rows[:max_rows] if max_rows else rows


def parse_sap_date(value):
    """OData V2 entrega fechas como '/Date(1700000000000)/'."""
    if isinstance(value, str):
        m = re.match(r"/Date\((\d+)\)/", value)
        if m:
            return pd.to_datetime(int(m.group(1)), unit="ms")
    return value


def to_dataframe(rows):
    df = pd.DataFrame(rows)
    nested = [c for c in df.columns if df[c].apply(lambda x: isinstance(x, dict)).any()]
    df = df.drop(columns=nested)
    return df.apply(lambda col: col.map(parse_sap_date))


if __name__ == "__main__":
    frames = []
    for periodo in pd.period_range("2016-01", "2026-12", freq="M"):
        inicio, fin = periodo.start_time, (periodo + 1).start_time
        filtro = (
            f"CreationDate ge datetime'{inicio:%Y-%m-%dT%H:%M:%S}' and "
            f"CreationDate lt datetime'{fin:%Y-%m-%dT%H:%M:%S}'"
        )
        rows = fetch("A_SalesOrder", select=COLUMNAS, filter_=filtro, max_rows=MUESTRA_POR_MES)
        print(periodo, len(rows))
        if rows:
            frames.append(to_dataframe(rows))

    orders = pd.concat(frames, ignore_index=True).drop_duplicates("SalesOrder")

    # Tipos limpios: fechas como texto ISO (formato estándar en SQLite) e importes como número
    for col in ["CreationDate", "LastChangeDate"]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    orders["TotalNetAmount"] = pd.to_numeric(orders["TotalNetAmount"], errors="coerce")

    print(f"\nTotal: {len(orders)} pedidos")

    os.makedirs("data", exist_ok=True)
    orders.to_csv("data/sales_orders_backup.csv", index=False)  # respaldo por si falla el guardado
    with sqlite3.connect("data/sap.db") as conn:
        orders.to_sql("raw_sales_order", conn, if_exists="replace", index=False)
    print("Guardado en data/sap.db -> tabla raw_sales_order")