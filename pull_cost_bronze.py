import os
import json
from datetime import datetime, timezone

import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("CLOUDABILITY_API_KEY")
if not api_key:
    raise SystemExit("API key not found. Check your .env file.")

url = "https://api.cloudability.com/v3/reporting/cost/run"
page_size = 250
params = {
    "start_date": "2026-11-01",
    "end_date": "2026-11-30",
    "dimensions": "vendor,vendor_account_identifier,vendor_account_name,service_name",
    "metrics": "total_amortized_cost",
    "limit": page_size,
    "offset": 0,
}

all_rows = []
page_number = 0
previous_first_row = None

while True:
    response = requests.get(url, params=params, auth=(api_key, ""), timeout=120)
    if response.status_code != 200:
        print("Status code:", response.status_code)
        print("Error message:", response.text[:300])
        raise SystemExit("Stopped because of the error above.")

    body = response.json()
    rows = body.get("results", [])
    page_number += 1

    if page_number == 1:
        pagination = body.get("pagination")
        if isinstance(pagination, dict):
            print("Pagination fields:", list(pagination.keys()))

    if rows and rows[0] == previous_first_row:
        raise SystemExit("Same page returned twice. The offset is being ignored.")
    previous_first_row = rows[0] if rows else None

    all_rows.extend(rows)
    print(f"Page {page_number}: got {len(rows)} rows, collected {len(all_rows)} so far")

    if len(rows) < page_size:
        break
    if page_number >= 500:
        raise SystemExit("Stopped after 500 pages as a safety limit.")
    params["offset"] += page_size

os.makedirs("data/bronze", exist_ok=True)
output = {
    "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
    "request": {k: v for k, v in params.items() if k != "offset"},
    "rows": all_rows,
}
path = "data/bronze/cost_2026-11_raw.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(output, f)

print("Saved", len(all_rows), "rows to", path)