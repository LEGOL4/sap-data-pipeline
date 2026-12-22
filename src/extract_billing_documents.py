import os
import sqlite3
import time

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["SAP_API_KEY"]
BASE_URL = (
    "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata4/sap/"
    "api_billingdocument/srvd_a2x/sap/billingdocument/0001"
)
MUESTRA_POR_MES = 300


def fetch(entity, filter_=None, page_size=100, max_rows=None):
    """Descarga una entidad OData V4 con paginación, hasta max_rows filas."""
    rows, skip = [], 0
    while True:
        params = {"$top": page_size, "$skip": skip}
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
        batch = r.json()["value"]
        rows.extend(batch)
        skip += page_size
        if len(batch) < page_size or (max_rows and len(rows) >= max_rows):
            break
    return rows[:max_rows] if max_rows else rows


def to_dataframe(rows):
    df = pd.DataFrame(rows)
    # Quita metadatos (@odata.etag) y columnas anidadas (listas o diccionarios)
    df = df.drop(columns=[c for c in df.columns if c.startswith("@")])
    nested = [c for c in df.columns if df[c].apply(lambda x: isinstance(x, (dict, list))).any()]
    df = df.drop(columns=nested)
    # Los importes pueden llegar como texto: conviértelos a número
    for c in df.columns:
        if "Amount" in c:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


if __name__ == "__main__":
    frames = []
    for periodo in pd.period_range("2016-08", "2026-12", freq="M"):
        inicio, fin = periodo.start_time, (periodo + 1).start_time
        filtro = f"CreationDate ge {inicio:%Y-%m-%d} and CreationDate lt {fin:%Y-%m-%d}"
        rows = fetch("BillingDocument", filter_=filtro, max_rows=MUESTRA_POR_MES)
        print(periodo, len(rows))
        if rows:
            frames.append(to_dataframe(rows))

    billing = pd.concat(frames, ignore_index=True).drop_duplicates("BillingDocument")
    print(f"\nTotal: {len(billing)} facturas")

    os.makedirs("data", exist_ok=True)
    billing.to_csv("data/billing_documents_backup.csv", index=False)
    with sqlite3.connect("data/sap.db") as conn:
        billing.to_sql("raw_billing_document", conn, if_exists="replace", index=False)
    print("Guardado en data/sap.db -> tabla raw_billing_document")