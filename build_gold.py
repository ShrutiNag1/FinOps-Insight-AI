import os
import pandas as pd

df = pd.read_parquet("data/silver/cost_all.parquet")
os.makedirs("data/gold", exist_ok=True)

dim_account = (
    df.sort_values("usage_month")
    .drop_duplicates(subset=["cloud_vendor", "account_key"], keep="last")
    [["cloud_vendor", "account_key", "account_id_raw", "account_name"]]
    .copy()
)
dim_account["owner_id"] = "Unassigned"
dim_account["business_group"] = "Unallocated"

fact_cost = df[[
    "usage_month", "cloud_vendor", "account_key", "service_name",
    "cost_category", "amortized_cost", "source_system", "pulled_at_utc",
]].copy()

dim_account["account_uid"] = dim_account["cloud_vendor"] + "|" + dim_account["account_key"]
fact_cost["account_uid"] = fact_cost["cloud_vendor"] + "|" + fact_cost["account_key"]

usage_only = fact_cost[fact_cost["cost_category"] == "Usage"]
spend_by_service = (
    usage_only.groupby(["usage_month", "cloud_vendor", "service_name"], as_index=False)["amortized_cost"]
    .sum()
    .sort_values(["usage_month", "amortized_cost"], ascending=[True, False])
)

print("Cost rows:", len(fact_cost))
print("Total matches Silver:", abs(fact_cost["amortized_cost"].sum() - df["amortized_cost"].sum()) < 0.01)
print("Accounts in account table:", len(dim_account))
print("Account keys unique:", dim_account["account_uid"].is_unique)
print("Cost rows with no matching account:", int((~fact_cost["account_uid"].isin(dim_account["account_uid"])).sum()))
print("Usage cost by month:")
print(usage_only.groupby("usage_month")["amortized_cost"].sum().round(2).to_string())

fact_cost.to_parquet("data/gold/fact_cost.parquet", index=False)
dim_account.to_parquet("data/gold/dim_account.parquet", index=False)
spend_by_service.to_parquet("data/gold/spend_by_service.parquet", index=False)
print("Saved Gold files")