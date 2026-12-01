import json
from pathlib import Path

DATA_DIR = Path("data/processed")

files = [
    "gate_wallah.json",
    "filter1_volume2.json"
]

for filename in files:

    file_path = DATA_DIR / filename

    print("\n" + "=" * 60)
    print("FILE:", filename)
    print("=" * 60)

    with open(file_path, "r", encoding="utf-8") as f:
        pages = json.load(f)

    print("Total Pages:", len(pages))

    # Inspect first 10 pages
    for page in pages[:10]:

        text = page["text"]

        print("\n" + "-" * 50)
        print("PAGE:", page["page_number"])
        print("CHARACTERS:", len(text))
        print("-" * 50)

        print(text[:500])

print("\nInspection completed!")