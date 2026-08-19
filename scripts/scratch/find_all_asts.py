import os
import json
import glob
import re

print("Searching for any json/ast files...")
for p in glob.glob("data/*"):
    print(f"{p} ({os.path.getsize(p):,} bytes)")

print("\nChecking detailed_curriculum.json for activity URLs or GCS links...")
with open("data/detailed_curriculum.json") as f:
    courses = json.load(f)

for idx, c in enumerate(courses, 1):
    c_title = c.get("title")
    sub_items = c.get("sub_items", [])
    print(f"[{idx:02d}] {c_title} ({len(sub_items)} sub_items)")
    for s in sub_items[:3]:
        print(f"    {s.get('sub_type')}: {s.get('sub_title')} -> {s.get('sub_url')}")
