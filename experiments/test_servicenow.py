import os
import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
base = os.getenv("SERVICENOW_URL", "").rstrip("/")
user = os.getenv("SERVICENOW_USER")
password = os.getenv("SERVICENOW_PASSWORD")
table = os.getenv("SERVICENOW_TABLE")

if not all([base, user, password, table]):
    raise SystemExit("A ServiceNow setting is missing in .env")

url = f"{base}/api/now/table/{table}"
params = {"sysparm_limit": 1}
headers = {"Accept": "application/json"}

response = requests.get(url, params=params, headers=headers, auth=(user, password), timeout=60)
print("Status code:", response.status_code)

if response.status_code == 200:
    items = response.json().get("result", [])
    print("Records returned:", len(items))
    if items:
        print("Field names:", list(items[0].keys()))
else:
    print("Error summary:", response.text[:200])