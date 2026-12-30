import os
import json
import time
from datetime import datetime, timezone

import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv(override=True)
base = os.getenv("SERVICENOW_URL", "").rstrip("/")
user = os.getenv("SERVICENOW_USER")
password = os.getenv("SERVICENOW_PASSWORD")
table = os.getenv("SERVICENOW_TABLE")
if not all([base, user, password, table]):
    raise SystemExit("A ServiceNow setting is missing in .env")

print("Using host:", base.split("//")[-1].split("/")[0])
print("Using table:", table)

fields = ["sys_id", "sys_updated_on", "u_use_pool", "u_sub_application_name",
          "u_application_name", "u_business_group", "u_business_unit",
          "u_budget_center", "u_department"]
page_size = 500
max_attempts = 5
url = f"{base}/api/now/table/{table}"
headers = {"Accept": "application/json"}


def get_with_retry(params):
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, params=params, headers=headers,
                                    auth=(user, password), timeout=120)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            print(f"  Connection problem (attempt {attempt} of {max_attempts}). Waiting...")
            time.sleep(10 * attempt)
            continue
        if response.status_code in (429, 500, 502, 503, 504):
            print(f"  Server busy, status {response.status_code}. Waiting...")
            time.sleep(10 * attempt)
            continue
        return response
    raise SystemExit("Gave up after repeated connection problems.")


def value_of(cell):
    if isinstance(cell, dict):
        return cell.get("display_value") or cell.get("value")
    return cell


rows, offset, pages = [], 0, 0
while True:
    params = {
        "sysparm_fields": ",".join(fields),
        "sysparm_display_value": "true",
        "sysparm_query": "ORDERBYsys_id",
        "sysparm_limit": page_size,
        "sysparm_offset": offset,
    }
    response = get_with_retry(params)
    if response.status_code != 200:
        print("Status code:", response.status_code)
        print("Error summary:", response.text[:200])
        raise SystemExit("Stopped because of the error above.")
    batch = response.json().get("result", [])
    pages += 1
    rows.extend(batch)
    if len(batch) < page_size:
        break
    if pages >= 500:
        raise SystemExit("Stopped after 500 pages as a safety limit.")
    offset += page_size
    time.sleep(0.3)

print("Pages:", pages, "| rows pulled:", len(rows))
print("Unique sys_id:", len({r.get("sys_id") for r in rows}), "of", len(rows))

rows_before = len(rows)
rows = [r for r in rows if str(value_of(r.get("u_sub_application_name")) or "").strip() != ""]
print("Rows pulled:", rows_before, "| rows with an account ID kept:", len(rows))

if not rows:
    raise SystemExit("No rows with an account ID. Nothing saved, so the previous file is untouched.")

print("Per field (kept rows): empty, distinct")
for f in fields:
    vals = [value_of(r.get(f)) for r in rows]
    empty = sum(1 for v in vals if v in (None, ""))
    print(f"  {f}: {empty} empty, {len({v for v in vals if v})} distinct")

os.makedirs("data/bronze", exist_ok=True)
output = {
    "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
    "request": {"table": table, "fields": fields, "display_value": "true",
                "filter": "rows with a Sub-Application (account) ID, applied in code"},
    "rows": rows,
}
with open("data/bronze/servicenow_accounts_raw.json", "w", encoding="utf-8") as f:
    json.dump(output, f)
print("Saved", len(rows), "rows to data/bronze/servicenow_accounts_raw.json")