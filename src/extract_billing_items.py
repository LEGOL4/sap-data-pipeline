import os
import sqlite3
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.environ["SAP_API_KEY"]
BASE_URL = (
    "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata4/sap/"
    "api_billingdocument/srvd_a2x/sap/billingdocument/0001"
)
MUESTRA_POR_MES = 100          # reducido para no cargar el sandbox
PRIMER_MES, ULTIMO_MES = "2016-08", "2026-12"
PAGE_SIZE = 25                 # el $expand es pesado: páginas chicas
PAUSA = 0.5                    # segundos entre llamadas
MAX_FALLOS_SEGUIDOS = 3
CARPETA = Path("data/billing_items")


def get_con_reintentos(url, params, intentos=4):
    """Reintenta ante 429, errores 5xx y fallos de conexión."""
    for i in range(intentos):
        espera = 10 * (i + 1)
        try:
            r = requests.get(
                url,
                headers={"APIKey": API_KEY, "Accept": "application/json"},
                params=params,
                timeout=120,
            )
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            print(f"   Sin conexión, intento {i + 1}/{intentos}, espero {espera}s")
            time.sleep(espera)
            continue
        if r.status_code == 429 or r.status_code >= 500:
            print(f"   HTTP {r.status_code}, intento {i + 1}/{intentos}, espero {espera}s")
            time.sleep(espera)
            continue
        r.raise_for_status()
        time.sleep(PAUSA)
        return r
    raise RuntimeError(f"El servidor siguió fallando tras {intentos} intentos")


def fetch(entity, filter_=None, expand=None, max_rows=None):
    rows, skip = [], 0
    while True:
        params = {"$top": PAGE_SIZE, "$skip": skip}
        if filter_:
            params["$filter"] = filter_
        if expand:
            params["$expand"] = expand
        batch = get_con_reintentos(f"{BASE_URL}/{entity}", params).json()["value"]
        rows.extend(batch)
        skip += PAGE_SIZE
        if len(batch) < PAGE_SIZE or (max_rows and len(rows) >= max_rows):
            break
    return rows[:max_rows] if max_rows else rows


def limpiar(df):
    """Quita metadatos y columnas anidadas."""
    df = df.drop(columns=[c for c in df.columns if c.startswith("@")])
    nested = [c for c in df.columns if df[c].apply(lambda x: isinstance(x, (dict, list))).any()]
    return df.drop(columns=nested)


if __name__ == "__main__":
    CARPETA.mkdir(parents=True, exist_ok=True)

    # Prueba rápida antes de empezar
    try:
        get_con_reintentos(f"{BASE_URL}/BillingDocument", {"$top": 1}, intentos=2)
    except Exception as e:
        raise SystemExit(f"El sandbox no responde ({type(e).__name__}). Prueba más tarde.")

    # Solo posiciones de facturas que ya están en la muestra
    with sqlite3.connect("data/sap.db") as conn:
        facturas = set(pd.read_sql("SELECT BillingDocument FROM raw_billing_document", conn)["BillingDocument"])

    omitidos, fallos_seguidos = [], 0
    for periodo in pd.period_range(PRIMER_MES, ULTIMO_MES, freq="M"):
        archivo = CARPETA / f"{periodo}.csv"
        if archivo.exists():
            print(periodo, "ya descargado, se omite")
            continue

        inicio, fin = periodo.start_time, (periodo + 1).start_time
        filtro = f"CreationDate ge {inicio:%Y-%m-%d} and CreationDate lt {fin:%Y-%m-%d}"
        try:
            rows = fetch("BillingDocument", filter_=filtro, expand="_Item", max_rows=MUESTRA_POR_MES)
        except Exception as e:
            print(periodo, "FALLÓ:", type(e).__name__)
            omitidos.append(str(periodo))
            fallos_seguidos += 1
            if fallos_seguidos >= MAX_FALLOS_SEGUIDOS:
                raise SystemExit("El sandbox dejó de responder. Vuelve a ejecutar luego: continúa donde quedó.")
            continue
        fallos_seguidos = 0

        items = [
            {"BillingDocument": cab["BillingDocument"], **it}
            for cab in rows if cab["BillingDocument"] in facturas
            for it in cab.get("_Item", [])
        ]
        print(periodo, len(rows), "facturas,", len(items), "posiciones")
        salida = limpiar(pd.DataFrame(items)) if items else pd.DataFrame()
        salida.to_csv(archivo, index=False)

    dfs = [pd.read_csv(a, dtype=str) for a in sorted(CARPETA.glob("*.csv")) if a.stat().st_size > 5]
    if not dfs:
        raise SystemExit("No hay posiciones descargadas.")

    df = pd.concat(dfs, ignore_index=True)
    for c in df.columns:
        if "Amount" in c or "Quantity" in c:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    print(f"\nTotal: {len(df)} posiciones de {df['BillingDocument'].nunique()} facturas")

    with sqlite3.connect("data/sap.db") as conn:
        df.to_sql("raw_billing_document_item", conn, if_exists="replace", index=False)
    print("Guardado en data/sap.db -> tabla raw_billing_document_item")

    if omitidos:
        print("Meses que fallaron:", ", ".join(omitidos), "- vuelve a ejecutar para reintentarlos.")