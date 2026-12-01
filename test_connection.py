import os
import truststore
truststore.inject_into_ssl()

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("CLOUDABILITY_API_KEY")

if not api_key:
    raise SystemExit("API key not found. Check your .env file.")

url = "https://api.cloudability.com/v3/views"
response = requests.get(url, auth=(api_key, ""), timeout=30)

print("Status code:", response.status_code)