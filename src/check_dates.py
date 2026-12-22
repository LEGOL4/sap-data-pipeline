import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_SALES_ORDER_SRV"
HEADERS = {"APIKey": os.environ["SAP_API_KEY"], "Accept": "application/json"}


def get(params):
    r = requests.get(f"{BASE_URL}/A_SalesOrder", headers=HEADERS, params=params, timeout=60)
    r.raise_for_status()
    return r.json()["d"]


# 1) Pedido más reciente
ultimo = get({"$top": 1, "$orderby": "CreationDate desc", "$select": "SalesOrder,CreationDate", "$format": "json"})
print("Más reciente:", ultimo["results"][0])

# 2) Cantidad de pedidos por año
for year in range(2016, 2027):
    filtro = (
        f"CreationDate ge datetime'{year}-01-01T00:00:00' and "
        f"CreationDate lt datetime'{year + 1}-01-01T00:00:00'"
    )
    d = get({"$top": 1, "$inlinecount": "allpages", "$filter": filtro, "$select": "SalesOrder", "$format": "json"})
    print(year, d["__count"])