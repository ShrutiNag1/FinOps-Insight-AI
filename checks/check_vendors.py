import pandas as pd

df = pd.read_parquet("data/gold/fact_cost.parquet")

print("Totals by vendor and category:")
print(df.groupby(["cloud_vendor", "cost_category"])["amortized_cost"].sum().round(2).to_string())

aws = df[(df["cloud_vendor"] == "AWS") & (df["cost_category"] == "Usage")]
print("AWS services in usage data:", aws["service_name"].nunique())
print("Top 5 AWS services:")
print(aws.groupby("service_name")["amortized_cost"].sum().sort_values(ascending=False).head(5).round(2).to_string())