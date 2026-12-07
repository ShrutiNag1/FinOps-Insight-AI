import os
import pandas as pd

df = pd.read_parquet("data/silver/cost_2026-11.parquet")
os.makedirs("data/gold", exist_ok=True)

dim_account = df[["cloud_vendor", "account_key", "account_id_raw", "account_name"]].drop_duplicates(
    subset=["cloud_vendor", "account_key"]
).copy()
dim_account["owner_id"] = "Unassigned"
dim_account["business_group"] = "Unallocated"

fact_cost = df[[
    "usage_month", "cloud_vendor", "account_key", "service_name",
    "cost_category", "amortized_cost", "source_system", "pulled_at_utc",
]].copy()

usage_only = fact_cost[fact_cost["cost_category"] == "Usage"]
spend_by_service = (
    usage_only.groupby(["cloud_vendor", "service_name"], as_index=False)["amortized_cost"]
    .sum()
    .sort_values("amortized_cost", ascending=False)
)

print("Cost rows:", len(fact_cost))
print("Total matches Silver:", abs(fact_cost["amortized_cost"].sum() - df["amortized_cost"].sum()) < 0.01)
print("Accounts in account table:", len(dim_account))
print("Account keys unique:", dim_account.duplicated(subset=["cloud_vendor", "account_key"]).sum() == 0)
print("Cost rows with no matching account:",
      int((~fact_cost.set_index(["cloud_vendor", "account_key"]).index.isin(
          dim_account.set_index(["cloud_vendor", "account_key"]).index)).sum()))
print("Total by cost category:")
print(fact_cost.groupby("cost_category")["amortized_cost"].sum().round(2).to_string())
print("Top 5 usage services by spend:")
print(spend_by_service.head(5)[["cloud_vendor", "service_name", "amortized_cost"]].to_string(index=False))

fact_cost.to_parquet("data/gold/fact_cost.parquet", index=False)
dim_account.to_parquet("data/gold/dim_account.parquet", index=False)
spend_by_service.to_parquet("data/gold/spend_by_service.parquet", index=False)
print("Saved Gold files")