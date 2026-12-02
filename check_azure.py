import pandas as pd

df = pd.read_parquet("data/gold/fact_cost.parquet")
az = df[df["cloud_vendor"] == "Azure"]

print("Azure total:", round(az["amortized_cost"].sum(), 2))
print("Azure rows:", len(az))

neg = az[az["amortized_cost"] < 0]
print("Negative rows:", len(neg), "total:", round(neg["amortized_cost"].sum(), 2))

unspec = az[az["service_name"] == "Unspecified"]
print("Unspecified service rows:", len(unspec), "total:", round(unspec["amortized_cost"].sum(), 2))

print("Top 10 Azure services:")
print(az.groupby("service_name")["amortized_cost"].sum().sort_values(ascending=False).head(10).round(2).to_string())