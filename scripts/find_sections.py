import json
import re
from pathlib import Path

DATA_DIR = Path("data/processed")

FILES = [
    "gate_wallah.json",
    "filter1_volume2.json"
]

PATTERNS = {
    "GATE Year": r"\b(?:GATE\s*(?:CSE|CS|IT)?\s*)?20(?:0[8-9]|1[0-9]|2[0-6])\b",
    "Answer Key": r"\banswer\s*keys?\b",
    "Solution": r"\bsolutions?\b",
    "Question": r"\bquestions?\b",
}

for filename in FILES:

    print("\n" + "=" * 70)
    print("FILE:", filename)
    print("=" * 70)

    with open(DATA_DIR / filename, encoding="utf-8") as f:
        pages = json.load(f)

    for label, pattern in PATTERNS.items():

        matching_pages = []

        for page in pages:

            if re.search(pattern, page["text"], re.IGNORECASE):
                matching_pages.append(page["page_number"])

        print(f"\n{label}")
        print("Total matching pages:", len(matching_pages))
        print("First 20 matching pages:", matching_pages[:20])

print("\nSection search completed!")