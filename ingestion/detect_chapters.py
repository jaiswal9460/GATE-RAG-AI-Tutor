import json
import re

INPUT_FILE = "data/processed/gate_wallah.json"

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    pages = json.load(f)

chapter_pattern = re.compile(
    r"C\s*H\s*A\s*P\s*T\s*E\s*R\s*\n?\s*(\d+)",
    re.IGNORECASE
)

chapters = []

for page in pages:

    text = page["text"]

    match = chapter_pattern.search(text)

    if match:
        chapter_number = int(match.group(1))

        chapters.append({
            "chapter": chapter_number,
            "start_page": page["page_number"]
        })

print("Total chapter markers detected:", len(chapters))

for chapter in chapters:
    print(
        f"Chapter {chapter['chapter']:02d} "
        f"starts at PDF page {chapter['start_page']}"
    )

with open(
    "data/processed/chapter_boundaries.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(chapters, f, indent=2)

print("\nSaved: data/processed/chapter_boundaries.json")