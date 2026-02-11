import json
import sys

path = r"d:\Projects\CraftConnect\data\missions\mission_ab043c23\mission_report.json"
try:
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        print(json.dumps(data, indent=2))
except Exception as e:
    print(f"Error: {e}")
