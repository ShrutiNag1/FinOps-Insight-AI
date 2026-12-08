import os
import glob
import json
import pandas as pd

files = sorted(glob.glob("data/bronze/cost_*_raw.json"))
if not files:
    raise SystemExit("No Bronze files found in data/bronze.")

frames = []
bronze_totals = {}

for path in files:
    with open(path, "r", encoding="utf-8") as f:
        bronze = json.load(f)
    month = bronze["request"]["start_date"][:7]
    part = pd.DataFrame(bronze["rows"])
    part["usage_month"] = month
    part["pulled_at_utc"] = bronze["pulled_at_utc"]
    bronze_totals[month] = round(pd.to_numeric(part["total_amortized_cost"]).sum(), 2)
    frames.append(part)

df = pd.concat(frames, ignore_index=True)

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

df["cost_category"] = "Usage"
df.loc[df["service_name"].str.contains("Commitment Expiration", case=False, na=False), "cost_category"] = "Commitment event"
df["source_system"] = "cloudability"

silver_totals = df.groupby("usage_month")["amortized_cost"].sum().round(2)
key_columns = ["usage_month", "cloud_vendor", "account_key", "service_name"]

print("Month by month:")
for month in sorted(bronze_totals):
    rows = int((df["usage_month"] == month).sum())
    ok = abs(bronze_totals[month] - silver_totals[month]) < 0.02
    print(f"  {month}: {rows} rows, total matches Bronze: {ok}")

print("Total rows:", len(df))
print("Duplicate rows on month + vendor + account + service:", int(df.duplicated(subset=key_columns).sum()))
print("Rows with Unspecified service:", int((df["service_name"] == "Unspecified").sum()))
print("Empty account keys:", int((df["account_key"] == "").sum()))
print("Commitment event rows by month:")
print(df[df["cost_category"] == "Commitment event"].groupby("usage_month").size().to_string())

os.makedirs("data/silver", exist_ok=True)
df.to_parquet("data/silver/cost_all.parquet", index=False)
print("Saved Silver file")