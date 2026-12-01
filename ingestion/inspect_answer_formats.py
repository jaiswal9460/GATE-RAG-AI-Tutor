import json
from pathlib import Path

PAGES_FILE = Path("data/processed/gate_wallah.json")
CHAPTERS_FILE = Path("data/processed/chapter_registry.json")
BOUNDARIES_FILE = Path("data/processed/answer_boundaries.json")

with open(PAGES_FILE, encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTERS_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

with open(BOUNDARIES_FILE, encoding="utf-8") as f:
    boundaries = json.load(f)

chapter_map = {
    c["chapter_id"]: c
    for c in chapters
}

problem_chapters = [
    "DBMS_CH04",
    "OS_CH01",
    "COA_CH03",
    "Programming_and_DSA_CH03",
    "TOC_CH01",
    "TOC_CH02",
    "Digital_Logic_CH01",
    "Digital_Logic_CH03",
    "Digital_Logic_CH04"
]

for boundary in boundaries:

    chapter_id = boundary["chapter_id"]

    if chapter_id not in problem_chapters:
        continue

    chapter = chapter_map[chapter_id]

    combined_text = ""

    for page_number in range(
        chapter["start_page"],
        chapter["end_page"] + 1
    ):
        combined_text += pages[page_number - 1]["text"] + "\n"

    offset = boundary["answer_start_offset"]

    print("\n" + "=" * 85)
    print("CHAPTER:", chapter_id)
    print("EXPECTED:", boundary["expected_questions"])
    print("MATCHED:", boundary["matched_answers"])
    print("=" * 85)

    if offset is not None:

        start = max(0, offset - 300)
        end = min(len(combined_text), offset + 1200)

        print(combined_text[start:end])

    else:
        print("No boundary detected.")

        # Display the beginning of the chapter's final pages.
        final_pages = pages[
            max(0, chapter["end_page"] - 3):
            chapter["end_page"]
        ]

        for page in final_pages:
            print(
                "\nPDF PAGE:",
                page["page_number"]
            )
            print(page["text"][:2000])