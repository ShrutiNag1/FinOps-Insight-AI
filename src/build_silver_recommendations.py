import json
import pandas as pd

sources = {
    "AWS": "data/bronze/rightsizing_aws_ec2_raw.json",
    "Azure": "data/bronze/rightsizing_azure_compute_raw.json",
}

rows = []
no_default = {}

for vendor, path in sources.items():
    with open(path, "r", encoding="utf-8") as f:
        bronze = json.load(f)
    skipped = 0
    for item in bronze["rows"]:
        defaults = [r for r in (item.get("recommendations") or []) if r.get("defaultsOrder") == 1]
        if not defaults:
            skipped += 1
            continue
        rec = defaults[0]
        rows.append({
            "cloud_vendor": vendor,
            "service": item.get("service"),
            "resource_id": item.get("resourceIdentifier"),
            "account_id_raw": str(item.get("vendorAccountId", "")),
            "account_name": item.get("accountName"),
            "region": item.get("region"),
            "current_node_type": item.get("nodeType"),
            "current_spend": item.get("totalSpend"),
            "is_idle": item.get("idle"),
            "days_inactive": item.get("daysInactive"),
            "cpu_max": item.get("cpuMax"),
            "memory_max": item.get("memoryMax"),
            "action": rec.get("action"),
            "target_node_type": rec.get("nodeType"),
            "risk": rec.get("risk"),
            "savings": rec.get("savings"),
            "savings_pct": rec.get("savingsPct"),
            "lookback": bronze["request"]["duration"],
            "basis": bronze["request"]["basis"],
            "pulled_at_utc": bronze["pulled_at_utc"],
        })
    no_default[vendor] = (len(bronze["rows"]), skipped)

df = pd.DataFrame(rows)
for col in ["current_spend", "savings", "savings_pct", "cpu_max", "memory_max", "days_inactive"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["account_key"] = df["account_id_raw"].str.strip().str.lower()
df["account_uid"] = df["cloud_vendor"] + "|" + df["account_key"]

dim = pd.read_parquet("data/gold/dim_account.parquet")
df["account_matched"] = df["account_uid"].isin(dim["account_uid"])

print("Resources and resources without a default recommendation:", no_default)
print("Rows per vendor:")
print(df.groupby("cloud_vendor").size().to_string())
print("Duplicate resources:", int(df.duplicated(subset=["cloud_vendor", "resource_id"]).sum()))
print("Join to cost accounts, share matched:")
print(df.groupby("cloud_vendor")["account_matched"].mean().round(3).to_string())
print("Actions:")
print(df.groupby(["cloud_vendor", "action"]).size().to_string())
print("Savings above zero:", int((df["savings"] > 0).sum()),
      "| zero or negative:", int((df["savings"] <= 0).sum()),
      "| missing:", int(df["savings"].isna().sum()))
print("Savings total by vendor (unit not yet confirmed):")
print(df.groupby("cloud_vendor")["savings"].sum().round(2).to_string())

df.to_parquet("data/silver/recommendations.parquet", index=False)
print("Saved recommendations Silver file")