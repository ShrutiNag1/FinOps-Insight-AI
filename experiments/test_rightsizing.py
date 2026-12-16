import os
import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("CLOUDABILITY_API_KEY")
if not api_key:
    raise SystemExit("API key not found. Check your .env file.")

url = "https://api.cloudability.com/v3/rightsizing/aws/recommendations/ec2"

variants = {
    "1. no parameters": {},
    "2. basis only": {"basis": "on-demand"},
    "3. basis + duration ten-day": {"basis": "on-demand", "duration": "ten-day"},
    "4. basis + duration thirty-day": {"basis": "on-demand", "duration": "thirty-day"},
    "5. basis + duration + viewId 0": {"basis": "on-demand", "duration": "ten-day", "viewId": 0},
    "6. full example set": {
        "basis": "on-demand",
        "duration": "ten-day",
        "limit": 25,
        "offset": 0,
        "maxRecsPerResource": 1,
        "product": "ec2",
        "sort": "-recommendations.savings",
    },
}

for label, params in variants.items():
    response = requests.get(url, params=params, auth=(api_key, ""), timeout=60)
    print(f"{label}: status {response.status_code}")
    if response.status_code == 200:
        body = response.json()
        print("  Top-level fields:", list(body.keys()))
        items = body.get("result", body.get("results", []))
        print("  Items returned:", len(items))
        if items:
            print("  Item fields:", list(items[0].keys()))