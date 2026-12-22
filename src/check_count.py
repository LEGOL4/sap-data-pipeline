import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://sandbox.api.sap.com/s4hanacloud/sap/opu/odata/sap/API_SALES_ORDER_SRV"

r = requests.get(
    f"{BASE_URL}/A_SalesOrder",
    headers={"APIKey": os.environ["SAP_API_KEY"], "Accept": "application/json"},
    params={"$top": 1, "$inlinecount": "allpages", "$format": "json"},
    timeout=60,
)
r.raise_for_status()
print("Total en el sandbox:", r.json()["d"]["__count"])