import json
import re
from pathlib import Path

FILE_PATH = Path("data/processed/gate_wallah.json")

with open(FILE_PATH, "r", encoding="utf-8") as f:
    pages = json.load(f)

print("\n" + "=" * 65)
print("DBMS CHAPTER INSPECTION")
print("=" * 65)

# Inspect the beginning of the DBMS chapter
for page in pages[10:16]:

    text = page["text"]

    print("\n" + "=" * 65)
    print("PDF PAGE:", page["page_number"])
    print("=" * 65)

    print(text[:3500])

    # Identify possible numbered items
    matches = re.findall(
        r"(?m)^\s*(\d{1,3})\s*[.)]\s*",
        text
    )

    print("\nPossible question/solution numbers:", matches)