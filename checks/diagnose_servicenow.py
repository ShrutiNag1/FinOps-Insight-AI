import json

with open("data/bronze/servicenow_accounts_raw.json", "r", encoding="utf-8") as f:
    data = json.load(f)

rows = data["rows"]
print("Table pulled:", data["request"].get("table"))
print("File written at (UTC):", data["pulled_at_utc"])
print("Fields requested:", data["request"].get("fields"))
print("Rows:", len(rows))
print("Fields actually present in the first row:", sorted(rows[0].keys()))


def stored(cell):
    return cell.get("value") if isinstance(cell, dict) else cell


def shown(cell):
    return cell.get("display_value") if isinstance(cell, dict) else cell


print("\nPer requested field: present in rows / value filled / display filled / shape")
for field in data["request"].get("fields", []):
    present = sum(1 for r in rows if field in r)
    value_filled = sum(1 for r in rows if stored(r.get(field)) not in (None, ""))
    display_filled = sum(1 for r in rows if shown(r.get(field)) not in (None, ""))
    shape = type(rows[0].get(field)).__name__
    print(f"  {field}: {present} / {value_filled} / {display_filled} / {shape}")
