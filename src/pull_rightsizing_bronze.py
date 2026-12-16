import os
import json
import time
from datetime import datetime, timezone

import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("CLOUDABILITY_API_KEY")
if not api_key:
    raise SystemExit("API key not found. Check your .env file.")

base = "https://api.cloudability.com/v3/rightsizing"
endpoints = {
    "aws_ec2": "/aws/recommendations/ec2",
    "azure_compute": "/azure/recommendations/compute",
    "gcp_compute": "/gcp/recommendations/compute",
}
base_params = {"basis": "on-demand", "duration": "thirty-day"}
page_size = 100
max_attempts = 5

os.makedirs("data/bronze", exist_ok=True)


def get_with_retry(url, params):
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, params=params, auth=(api_key, ""), timeout=120)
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


for name, path in endpoints.items():
    url = base + path
    print(f"{name}:")

    full = get_with_retry(url, base_params)
    if full.status_code != 200:
        print(f"  Status {full.status_code}, skipped")
        continue
    items = full.json().get("result", [])
    print("  Resources (single call):", len(items))
    if not items:
        continue

    paged, offset = [], 0
    while True:
        params = dict(base_params, limit=page_size, offset=offset)
        response = get_with_retry(url, params)
        if response.status_code != 200:
            print(f"  Paged call failed with status {response.status_code}")
            break
        rows = response.json().get("result", [])
        paged.extend(rows)
        if len(rows) < page_size:
            break
        offset += page_size
        time.sleep(0.3)

    unique_single = len({i.get("resourceIdentifier") for i in items})
    unique_paged = len({i.get("resourceIdentifier") for i in paged})
    print("  Resources (paged):", len(paged))
    print("  Unique resources, single vs paged:", unique_single, unique_paged)

    ids = [str(i.get("vendorAccountId", "")) for i in items]
    print("  Account ID lengths:", sorted({len(x) for x in ids}))
    print("  Account IDs containing dashes:", sum("-" in x for x in ids))

    with_recs = [i for i in items if i.get("recommendations")]
    print("  Resources with at least one recommendation:", len(with_recs))
    if with_recs:
        recs = with_recs[0]["recommendations"]
        print("  Recommendations type:", type(recs).__name__)
        if isinstance(recs, list) and isinstance(recs[0], dict):
            print("  Recommendation fields:", list(recs[0].keys()))

    output = {
        "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
        "request": base_params,
        "rows": items,
    }
    out_path = f"data/bronze/rightsizing_{name}_raw.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f)
    print("  Saved", len(items), "resources to", out_path)