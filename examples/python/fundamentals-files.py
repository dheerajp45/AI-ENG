# Lesson: Python fundamentals, part 4 (files and JSON).
# json and os are part of the standard library. No install needed.
import json
import os

# A small expense list: a list of dictionaries.
expenses = [
    {"category": "food", "amount": 12.5},
    {"category": "travel", "amount": 30.0},
    {"category": "food", "amount": 7.5},
]

# The file name for this demo. The program deletes it at the end.
file_name = "fundamentals-expenses-demo.json"

# "w" means write mode. "with" closes the file for us at the end.
with open(file_name, "w", encoding="utf-8") as f:
    json.dump(expenses, f, indent=2)
print("saved to", file_name)

# "r" means read mode.
with open(file_name, "r", encoding="utf-8") as f:
    loaded = json.load(f)
print("loaded", len(loaded), "expenses")

# Add up the amount for each category in a dictionary.
totals = {}
for item in loaded:
    category = item["category"]
    # get() gives 0 when this category is not in totals yet.
    totals[category] = totals.get(category, 0) + item["amount"]

for category, total in totals.items():
    print(f"{category}: {total:.2f}")

# json.dumps turns a Python value into a JSON text string.
text = json.dumps({"ok": True, "count": 3})
print(text)

# Clean up: delete the demo file.
os.remove(file_name)
print("file removed:", not os.path.exists(file_name))
