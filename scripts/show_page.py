import json
import sys
from pathlib import Path

if len(sys.argv) != 3:
    print("Usage: python scripts/show_page.py <filename> <page>")
    sys.exit(1)

filename = sys.argv[1]
page_number = int(sys.argv[2])

file_path = Path("data/processed") / filename

with open(file_path, encoding="utf-8") as f:
    pages = json.load(f)

if not 1 <= page_number <= len(pages):
    print("Invalid page number")
    sys.exit(1)

page = pages[page_number - 1]

print(f"\nFILE: {filename}")
print(f"PAGE: {page_number}")
print("=" * 70)

print(page["text"])