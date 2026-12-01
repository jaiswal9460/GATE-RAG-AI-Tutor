import json
import re

with open("data/processed/gate_wallah.json", encoding="utf-8") as f:
    pages = json.load(f)

with open("data/processed/question_scan_report.json", encoding="utf-8") as f:
    chapters = json.load(f)

for chapter in chapters:

    numbers = {
        q["question_number"]
        for q in chapter["questions"]
    }

    if not numbers:
        continue

    missing = sorted(
        set(range(1, max(numbers) + 1)) - numbers
    )

    if not missing:
        continue

    print("\n" + "=" * 85)
    print("CHAPTER:", chapter["chapter_id"])
    print("MISSING:", missing)
    print("=" * 85)

    for number in missing:

        print(f"\nSearching for question {number}...")

        # Match question number at the beginning of a line.
        pattern = re.compile(
            rf"(?m)^\s*{number}\s*\."
        )

        found = False

        for page_number in range(
            chapter["start_page"],
            chapter["end_page"] + 1
        ):

            text = pages[page_number - 1]["text"]

            for match in pattern.finditer(text):

                found = True

                start = max(0, match.start() - 100)
                end = min(len(text), match.end() + 300)

                print(f"\nPDF PAGE: {page_number}")
                print("-" * 50)
                print(text[start:end])
                print("-" * 50)

        if not found:
            print("No matching question number found.")