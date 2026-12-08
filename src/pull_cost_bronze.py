import os
import json
import time
import calendar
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
page_size = 1000
months = ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
max_attempts = 5

os.makedirs("data/bronze", exist_ok=True)


def get_with_retry(params):
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, params=params, auth=(api_key, ""), timeout=120)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            print(f"  Connection problem (attempt {attempt} of {max_attempts}). Waiting before retry...")
            time.sleep(10 * attempt)
            continue
        if response.status_code in (429, 500, 502, 503, 504):
            print(f"  Server busy, status {response.status_code} (attempt {attempt} of {max_attempts}). Waiting...")
            time.sleep(10 * attempt)
            continue
        return response
    raise SystemExit("Gave up after repeated connection problems. Try again later or check VPN.")


for month in months:
    path = f"data/bronze/cost_{month}_raw.json"
    if os.path.exists(path):
        print(f"{month}: file already exists, skipping")
        continue

    print(f"{month}: starting")
    year = int(month[:4])
    month_number = int(month[5:])
    last_day = calendar.monthrange(year, month_number)[1]

    params = {
        "start_date": f"{month}-01",
        "end_date": f"{month}-{last_day:02d}",
        "dimensions": "vendor,vendor_account_identifier,vendor_account_name,service_name",
        "metrics": "total_amortized_cost",
        "limit": page_size,
        "offset": 0,
    }

    all_rows = []
    page_number = 0
    previous_first_row = None

    while True:
        response = get_with_retry(params)
        if response.status_code != 200:
            print("Month:", month, "Status code:", response.status_code)
            print("Error message:", response.text[:300])
            raise SystemExit("Stopped because of the error above.")

        rows = response.json().get("results", [])
        page_number += 1

        if rows and rows[0] == previous_first_row:
            raise SystemExit("Same page returned twice. The offset is being ignored.")
        previous_first_row = rows[0] if rows else None

        all_rows.extend(rows)

        if len(rows) < page_size:
            break
        if page_number >= 500:
            raise SystemExit("Stopped after 500 pages as a safety limit.")
        params["offset"] += page_size
        time.sleep(0.1)

    output = {
        "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
        "request": {k: v for k, v in params.items() if k != "offset"},
        "rows": all_rows,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f)

    print(f"{month}: {page_number} pages, {len(all_rows)} rows saved")