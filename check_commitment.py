import pandas as pd

df = pd.read_parquet("data/silver/cost_2026-11.parquet")
mask = df["service_name"].str.contains("Commitment Expiration", case=False, na=False)
flagged = df[mask]

print("Rows with Commitment Expiration:", len(flagged))
print("Vendors involved:", sorted(flagged["cloud_vendor"].unique()))
print("Distinct accounts:", flagged["account_key"].nunique())
print("Total amount:", round(flagged["amortized_cost"].sum(), 2))
print("Largest single row:", round(flagged["amortized_cost"].max(), 2))
print("Total without these rows:", round(df.loc[~mask, "amortized_cost"].sum(), 2))
print(df.loc[~mask].groupby("cloud_vendor")["amortized_cost"].sum().round(2).to_string())