import json
import re
from pathlib import Path

CHAPTER_FILE = Path("data/processed/chapter_boundaries.json")
PDF_DATA_FILE = Path("data/processed/gate_wallah.json")
OUTPUT_FILE = Path("data/processed/chapter_registry.json")

with open(CHAPTER_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

with open(PDF_DATA_FILE, encoding="utf-8") as f:
    pages = json.load(f)

# Subject mapping based on inspected chapter boundaries
SUBJECTS = {
    1: "DBMS",
    2: "OS",
    3: "CN",
    4: "COA",
    5: "Programming_and_DSA",
    6: "Algorithms",
    7: "Compiler_Design",
    8: "TOC",
    9: "Digital_Logic",
    10: "Discrete_Mathematics"
}

registry = []

subject_number = 0
previous_chapter_number = None

for index, chapter in enumerate(chapters):

    chapter_number = chapter["chapter"]
    start_page = chapter["start_page"]

    # Detect when chapter numbering restarts
    if (
        previous_chapter_number is None
        or chapter_number <= previous_chapter_number
    ):
        subject_number += 1

    if subject_number not in SUBJECTS:
        raise ValueError(
            f"Unexpected subject number: {subject_number}"
        )

    subject = SUBJECTS[subject_number]

    # Next chapter determines the current chapter's end
    if index + 1 < len(chapters):
        end_page = chapters[index + 1]["start_page"] - 1
    else:
        end_page = len(pages)

    text = pages[start_page - 1]["text"]

    # Extract chapter title following the CHAPTER marker
    title_match = re.search(
        r"C\s*H\s*A\s*P\s*T\s*E\s*R"
        r"\s*\n?\s*\d+\s*\n\s*([^\n]+)",
        text,
        flags=re.IGNORECASE
    )

    chapter_title = (
        title_match.group(1).strip()
        if title_match
        else "Unknown"
    )

    chapter_id = f"{subject}_CH{chapter_number:02d}"

    registry.append({
        "chapter_id": chapter_id,
        "subject": subject,
        "chapter_number": chapter_number,
        "chapter_title": chapter_title,
        "start_page": start_page,
        "end_page": end_page,
        "source_pdf": "gate_wallah.pdf"
    })

    previous_chapter_number = chapter_number

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(registry, f, indent=2, ensure_ascii=False)

print("=" * 90)
print("GATE-RAG CHAPTER REGISTRY")
print("=" * 90)

for chapter in registry:
    print(
        f"{chapter['chapter_id']:35s} | "
        f"Pages {chapter['start_page']:3d}-"
        f"{chapter['end_page']:3d} | "
        f"{chapter['chapter_title']}"
    )

print("\nTotal subjects:", subject_number)
print("Total chapters:", len(registry))
print("Saved:", OUTPUT_FILE)