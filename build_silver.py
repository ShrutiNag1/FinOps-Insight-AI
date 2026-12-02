import os
import json
import pandas as pd

with open("data/bronze/cost_2026-11_raw.json", "r", encoding="utf-8") as f:
    bronze = json.load(f)

df = pd.DataFrame(bronze["rows"])
bronze_total = round(pd.to_numeric(df["total_amortized_cost"]).sum(), 2)

df = df.rename(columns={
    "vendor": "cloud_vendor",
    "vendor_account_identifier": "account_id_raw",
    "vendor_account_name": "account_name",
    "total_amortized_cost": "amortized_cost",
})

df["amortized_cost"] = pd.to_numeric(df["amortized_cost"])
df["service_name"] = df["service_name"].replace("(not set)", "Unspecified")
df["cloud_vendor"] = df["cloud_vendor"].replace({"Amazon": "AWS"})

df["account_key"] = df["account_id_raw"].str.strip().str.lower()
is_aws = df["cloud_vendor"] == "AWS"
df.loc[is_aws, "account_key"] = df.loc[is_aws, "account_key"].str.replace("-", "", regex=False)

df["usage_month"] = "2026-11"
df["cost_category"] = "Usage"
df.loc[df["service_name"].str.contains("Commitment Expiration", case=False, na=False), "cost_category"] = "Commitment event"
df["source_system"] = "cloudability"
df["pulled_at_utc"] = bronze["pulled_at_utc"]

silver_total = round(df["amortized_cost"].sum(), 2)
key_columns = ["cloud_vendor", "account_key", "service_name"]

print("Rows:", len(df))
print("Total matches Bronze:", abs(bronze_total - silver_total) < 0.01)
print("Duplicate rows on vendor + account + service:", int(df.duplicated(subset=key_columns).sum()))
print("Rows with Unspecified service:", int((df["service_name"] == "Unspecified").sum()))
print("Empty account keys:", int((df["account_key"] == "").sum()))

os.makedirs("data/silver", exist_ok=True)
df.to_parquet("data/silver/cost_2026-11.parquet", index=False)
print("Saved Silver file")