import json
import re
from pathlib import Path

PDF_DATA = "data/processed/gate_wallah.json"
CHAPTER_DATA = "data/processed/chapter_registry.json"

OUTPUT = Path("data/processed/question_scan_report.json")

with open(PDF_DATA, encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTER_DATA, encoding="utf-8") as f:
    chapters = json.load(f)

# Detect question headers:
# 1. [MCQ]
# 1.
# [MCQ]


QUESTION_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})[ \t]*\.?[ \t]*\n?"
    r"[ \t]*\[(MCQ|MSQ|NAT)\]?"
)

GATE_PATTERN = re.compile(
    r"\[?\s*GATE\s*[-–]?\s*(20\d{2})"
    r"(?:\s*[-–]\s*(?:CS|IT|SET[-–]?\d+)"
    r"|\s*\(\s*SET[-–]?\d+\s*\))?"
    r"\s*[-:]*\s*(00|0|1|2)\s*M?\s*\]?",
    re.IGNORECASE
)

report = []
total_candidates = 0

print("=" * 85)
print("GATE WALLAH — QUESTION SCAN")
print("=" * 85)

for chapter in chapters:

    candidates = []

    for page_number in range(
        chapter["start_page"],
        chapter["end_page"] + 1
    ):

        text = pages[page_number - 1]["text"]

        for match in QUESTION_PATTERN.finditer(text):

            question_number = int(match.group(1))
            question_type = match.group(2)

            # Search near the detected header
            nearby_text = text[match.end():match.end() + 180]

            gate_match = GATE_PATTERN.search(nearby_text)

            if not gate_match:
                continue

            year = int(gate_match.group(1))
            marks = int(gate_match.group(2))

            candidates.append({
                "question_number": question_number,
                "question_type": question_type,
                "year": year,
                "marks": marks,
                "page_number": page_number
            })

    # Remove duplicate question numbers within a chapter
    unique = {}

    for q in candidates:
        unique.setdefault(q["question_number"], q)

    questions = list(unique.values())

    total_candidates += len(questions)

    report.append({
        "chapter_id": chapter["chapter_id"],
        "chapter_title": chapter["chapter_title"],
        "subject": chapter["subject"],
        "start_page": chapter["start_page"],
        "end_page": chapter["end_page"],
        "question_count": len(questions),
        "questions": questions
    })

    print(
        f"{chapter['chapter_id']:35s} | "
        f"Questions: {len(questions):3d}"
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("\n" + "=" * 85)
print("Total chapters scanned:", len(chapters))
print("Total question candidates:", total_candidates)
print("Saved:", OUTPUT)