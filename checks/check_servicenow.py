import json
import re
import pandas as pd

with open("data/bronze/servicenow_accounts_raw.json", "r", encoding="utf-8") as f:
    rows = json.load(f)["rows"]


def text_of(cell):
    if isinstance(cell, dict):
        shown = cell.get("display_value")
        return shown if shown not in (None, "") else cell.get("value")
    return cell


def looks_like_internal_id(s):
    return isinstance(s, str) and re.fullmatch(r"[0-9a-f]{32}", s) is not None


def normalize(v):
    s = "" if v is None else str(v).strip().lower()
    if re.fullmatch(r"\d{4}-\d{4}-\d{4}", s):
        s = s.replace("-", "")
    return s


df = pd.DataFrame({
    "account_key": [normalize(text_of(r.get("u_sub_application_name"))) for r in rows],
    "business_group": [text_of(r.get("u_business_group")) for r in rows],
})
df["bg_is_internal_id"] = df["business_group"].map(looks_like_internal_id)

first = rows[0].get("u_business_group")
print("Business Group cell shape:", sorted(first.keys()) if isinstance(first, dict) else type(first).__name__)
print("ServiceNow rows:", len(df))
print("Rows with an account ID:", int((df["account_key"] != "").sum()))
print("Distinct account IDs:", df.loc[df["account_key"] != "", "account_key"].nunique())
print("Business Group values that look like internal IDs:", int(df["bg_is_internal_id"].sum()), "of", len(df))

cost = pd.read_parquet("data/silver/cost_all.parquet")
cost_keys = set(cost["account_key"])
usage = cost[cost["cost_category"] == "Usage"].groupby("account_key")["amortized_cost"].sum()

hit = df["account_key"].isin(cost_keys)
matched = df[hit]
print("\nRows matching a cost account:", int(hit.sum()))
print("Distinct cost accounts matched:", matched["account_key"].nunique(), "of", len(cost_keys))
print("Share of usage cost covered:", round(usage[usage.index.isin(set(matched["account_key"]))].sum() / usage.sum(), 3))

vu = cost[cost["cost_category"] == "Usage"].copy()
vu["covered_cost"] = vu["amortized_cost"].where(vu["account_key"].isin(set(matched["account_key"])), 0)
by_vendor = vu.groupby("cloud_vendor")[["covered_cost", "amortized_cost"]].sum()
print("Share of usage cost covered, by vendor:")
print((by_vendor["covered_cost"] / by_vendor["amortized_cost"]).round(3).to_string())

per_account = matched.groupby("account_key")["business_group"].nunique()
print("Accounts with more than one Business Group:", int((per_account > 1).sum()))
if len(matched):
    print("Rows per matched account, max:", int(matched.groupby("account_key").size().max()))
    print("Matched rows with an empty Business Group:",
          int(matched["business_group"].isna().sum() + (matched["business_group"] == "").sum()))