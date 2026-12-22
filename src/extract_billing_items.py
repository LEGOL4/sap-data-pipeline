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
PRIMER_MES, ULTIMO_MES = "2016-08", "2026-12"  # para una prueba, usa el mismo mes en ambos


def fetch(entity, filter_=None, expand=None, page_size=50, max_rows=None):
    rows, skip = [], 0
    while True:
        params = {"$top": page_size, "$skip": skip}
        if filter_:
            params["$filter"] = filter_
        if expand:
            params["$expand"] = expand
        r = requests.get(
            f"{BASE_URL}/{entity}",
            headers={"APIKey": API_KEY, "Accept": "application/json"},
            params=params,
            timeout=120,
        )
        if r.status_code == 429:
            time.sleep(5)
            continue
        r.raise_for_status()
        batch = r.json()["value"]
        rows.extend(batch)
        skip += page_size
        if len(batch) < page_size or (max_rows and len(rows) >= max_rows):
            break
    return rows[:max_rows] if max_rows else rows


def limpiar(df):
    df = df.drop(columns=[c for c in df.columns if c.startswith("@")])
    nested = [c for c in df.columns if df[c].apply(lambda x: isinstance(x, (dict, list))).any()]
    df = df.drop(columns=nested)
    for c in df.columns:
        if "Amount" in c or "Quantity" in c:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


if __name__ == "__main__":
    # Solo guardamos posiciones de las facturas que ya están en la muestra
    with sqlite3.connect("data/sap.db") as conn:
        facturas = set(pd.read_sql("SELECT BillingDocument FROM raw_billing_document", conn)["BillingDocument"])

    items = []
    for periodo in pd.period_range(PRIMER_MES, ULTIMO_MES, freq="M"):
        inicio, fin = periodo.start_time, (periodo + 1).start_time
        filtro = f"CreationDate ge {inicio:%Y-%m-%d} and CreationDate lt {fin:%Y-%m-%d}"
        rows = fetch("BillingDocument", filter_=filtro, expand="_Item", max_rows=MUESTRA_POR_MES)
        n = 0
        for cab in rows:
            if cab["BillingDocument"] not in facturas:
                continue
            for it in cab.get("_Item", []):
                items.append({"BillingDocument": cab["BillingDocument"], **it})
                n += 1
        print(periodo, len(rows), "facturas,", n, "posiciones")

    if not items:
        raise SystemExit("No llegaron posiciones: revisa que $expand=_Item funcione en el Try Out.")

    df = limpiar(pd.DataFrame(items))
    print(f"\nTotal: {len(df)} posiciones de {df['BillingDocument'].nunique()} facturas")

    os.makedirs("data", exist_ok=True)
    df.to_csv("data/billing_items_backup.csv", index=False)
    with sqlite3.connect("data/sap.db") as conn:
        df.to_sql("raw_billing_document_item", conn, if_exists="replace", index=False)
    print("Guardado en data/sap.db -> tabla raw_billing_document_item")