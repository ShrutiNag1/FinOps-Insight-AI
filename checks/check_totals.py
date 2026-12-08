import json
from collections import defaultdict
from decimal import Decimal

path = "data/bronze/cost_2026-11_raw.json"
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

totals = defaultdict(Decimal)
counts = defaultdict(int)
negative_rows = 0

for row in data["rows"]:
    amount = Decimal(row["total_amortized_cost"])
    totals[row["vendor"]] += amount
    counts[row["vendor"]] += 1
    if amount < 0:
        negative_rows += 1

for vendor in sorted(totals):
    print(f"{vendor}: {counts[vendor]} rows, total {totals[vendor]:,.2f}")

print(f"All vendors: total {sum(totals.values()):,.2f}")
print("Rows with negative cost (credits, refunds):", negative_rows)