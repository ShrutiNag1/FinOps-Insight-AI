import json

path = "data/bronze/cost_2026-11_raw.json"
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

rows = data["rows"]
print("Rows in file:", len(rows))
print("Column names:", list(rows[0].keys()))

for column in rows[0].keys():
    if column == "total_amortized_cost":
        continue
    distinct = len({row.get(column) for row in rows})
    not_set = sum(1 for row in rows if row.get(column) in ("(not set)", "", None))
    print(f"{column}: {distinct} distinct values, {not_set} rows not set")