import json
import re

with open("data/processed/gate_wallah.json", encoding="utf-8") as f:
    pages = json.load(f)

with open("data/processed/chapter_boundaries.json", encoding="utf-8") as f:
    chapters = json.load(f)

print("=" * 100)
print("GATE WALLAH — CHAPTER STRUCTURE")
print("=" * 100)

for index, chapter in enumerate(chapters):

    page_number = chapter["start_page"]
    chapter_number = chapter["chapter"]

    text = pages[page_number - 1]["text"]

    # Remove blank lines
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # Find the first question header
    question_start = None

    for i, line in enumerate(lines):
        if re.match(r"^\d+\.\s*(\[MCQ\]|\[MSQ\]|\[NAT\])?", line):
            if "[MCQ]" in line or "[MSQ]" in line or "[NAT]" in line:
                question_start = i
                break

    # Display initial lines for chapter identification
    preview = lines[:15]

    print(f"\n{'-' * 100}")
    print(
        f"Section ID: {index + 1:02d} | "
        f"Chapter: {chapter_number:02d} | "
        f"PDF Page: {page_number}"
    )

    print("Page preview:")

    for line in preview:
        print(" ", line)

print("\nTotal chapters:", len(chapters))