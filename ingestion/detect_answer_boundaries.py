import json
import re
from pathlib import Path

PAGES_FILE = Path("data/processed/gate_wallah.json")
CHAPTERS_FILE = Path("data/processed/chapter_registry.json")
SCAN_FILE = Path("data/processed/question_scan_report.json")

OUTPUT_FILE = Path("data/processed/answer_boundaries.json")

with open(PAGES_FILE, encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTERS_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

with open(SCAN_FILE, encoding="utf-8") as f:
    scans = json.load(f)

scan_map = {
    item["chapter_id"]: item
    for item in scans
}

ANSWER_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})[ \t]*\.[ \t\r\n]*"
    r"\(\s*"
    r"(?:[a-d](?:\s*,\s*[a-d])*|"
    r"[-+]?\d+(?:\.\d+)?"
    r"(?:\s+to\s+[-+]?\d+(?:\.\d+)?)?)"
    r"\s*\)",
    re.IGNORECASE
)

results = []

for chapter in chapters:

    chapter_id = chapter["chapter_id"]

    expected_count = len(scan_map[chapter_id]["questions"])

    combined_text = ""
    page_offsets = []

    for page_number in range(
        chapter["start_page"],
        chapter["end_page"] + 1
    ):
        page_offsets.append(
            (len(combined_text), page_number)
        )

        combined_text += pages[page_number - 1]["text"] + "\n"

    matches = list(ANSWER_PATTERN.finditer(combined_text))

    best_start = None
    best_count = 0

    # Look for an answer sequence beginning with question 1.
    for i, match in enumerate(matches):

        if int(match.group(1)) != 1:
            continue

        count = 1
        previous_number = 1

        for next_match in matches[i + 1:]:

            number = int(next_match.group(1))

            if number == previous_number + 1:
                count += 1
                previous_number = number

            else:
                break

        if count > best_count:
            best_count = count
            best_start = match.start()

    boundary_page = None

    if best_start is not None:
        for offset, page_number in page_offsets:
            if offset <= best_start:
                boundary_page = page_number
            else:
                break

    status = (
        "detected"
        if best_count >= min(5, expected_count)
        else "review"
    )

    results.append({
        "chapter_id": chapter_id,
        "expected_questions": expected_count,
        "matched_answers": best_count,
        "answer_start_offset": best_start,
        "answer_start_page": boundary_page,
        "status": status
    })

    print(
        f"{chapter_id:35s} | "
        f"Expected: {expected_count:3d} | "
        f"Matched: {best_count:3d} | "
        f"Status: {status}"
    )

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("\nSaved:", OUTPUT_FILE)

print(
    "Chapters requiring review:",
    sum(r["status"] == "review" for r in results)
)