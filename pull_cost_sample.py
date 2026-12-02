import os
import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("CLOUDABILITY_API_KEY")

if not api_key:
    raise SystemExit("API key not found. Check your .env file.")

url = "https://api.cloudability.com/v3/reporting/cost/run"
params = {
    "start_date": "2026-11-01",
    "end_date": "2026-11-30",
    "dimensions": "vendor,vendor_account_identifier,vendor_account_name",
    "metrics": "total_amortized_cost",
    "limit": 10,
}

response = requests.get(url, params=params, auth=(api_key, ""), timeout=60)
print("Status code:", response.status_code)

if response.status_code == 200:
    body = response.json()
    print("Top-level fields:", list(body.keys()))
    rows = body.get("results", body.get("result", []))
    print("Rows returned:", len(rows))
    if rows:
        print("Column names:", list(rows[0].keys()))
        print("First 3 rows:")
        for row in rows[:3]:
            print(row)
else:
    print("Error message:", response.text[:500])