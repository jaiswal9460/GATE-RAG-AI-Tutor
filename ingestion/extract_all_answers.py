import json
import re
from pathlib import Path

PAGES_FILE = Path("data/processed/gate_wallah.json")
CHAPTERS_FILE = Path("data/processed/chapter_registry.json")
QUESTIONS_FILE = Path("data/processed/all_questions.json")

OUTPUT_FILE = Path("data/processed/all_answers.json")
ISSUES_FILE = Path("data/processed/answer_extraction_issues.json")

with open(PAGES_FILE, encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTERS_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    questions = json.load(f)

questions_by_chapter = {}

for question in questions:
    questions_by_chapter.setdefault(
        question["chapter_id"], []
    ).append(question)

SEPARATOR_PATTERN = re.compile(r"❑\s*❑\s*❑")

ANSWER_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})\.[ \t]*\n?"
    r"[ \t]*\(([^()\n]{1,150})\)"
)


def get_chapter_text(chapter):
    combined_text = ""
    page_offsets = []

    for page_number in range(
        chapter["start_page"],
        chapter["end_page"] + 1
    ):
        page_offsets.append(
            (len(combined_text), page_number)
        )

        combined_text += (
            pages[page_number - 1]["text"] + "\n"
        )

    return combined_text, page_offsets


def find_page(position, page_offsets):
    page_number = None

    for offset, page in page_offsets:
        if offset <= position:
            page_number = page
        else:
            break

    return page_number


all_answers = []
issues = []

for chapter in chapters:

    chapter_id = chapter["chapter_id"]

    chapter_questions = questions_by_chapter.get(
        chapter_id, []
    )

    expected_numbers = {
        q["question_number"]
        for q in chapter_questions
    }

    expected_count = len(expected_numbers)

    combined_text, page_offsets = get_chapter_text(
        chapter
    )

    separators = list(
        SEPARATOR_PATTERN.finditer(combined_text)
    )

    if not separators:
        issues.append({
            "chapter_id": chapter_id,
            "issue": "No separator found"
        })
        continue

    # The first separator marks the end of questions.
    answer_start = separators[0].end()

    # Search only after the question section.
    answer_section = combined_text[answer_start:]

    matches = list(
        ANSWER_PATTERN.finditer(answer_section)
    )

    extracted = {}
    expected_next = 1

    for match in matches:

        question_number = int(match.group(1))

        raw_answer = match.group(2).strip()

        # Answer keys are numbered sequentially:
        # 1, 2, 3, ..., N.
        if question_number != expected_next:
            continue

        if question_number not in expected_numbers:
            continue

        absolute_position = (
            answer_start + match.start()
        )

        extracted[question_number] = {
            "question_number": question_number,
            "raw_answer": raw_answer,
            "answer_page": find_page(
                absolute_position,
                page_offsets
            )
        }

        expected_next += 1

        # Stop after collecting all expected answers.
        if len(extracted) == expected_count:
            break

    for question in chapter_questions:

        number = question["question_number"]

        if number not in extracted:
            issues.append({
                "chapter_id": chapter_id,
                "question_number": number,
                "issue": "Answer not found"
            })
            continue

        answer = extracted[number]

        all_answers.append({
            "question_id": question["question_id"],
            "chapter_id": chapter_id,
            "question_number": number,
            "question_type": question["question_type"],
            "raw_answer": answer["raw_answer"],
            "source_pdf": "gate_wallah.pdf",
            "answer_page": answer["answer_page"],
            "verification_status": "pending"
        })

    print(
        f"{chapter_id:35s} | "
        f"Expected: {expected_count:3d} | "
        f"Extracted: {len(extracted):3d}"
    )


OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(
        all_answers,
        f,
        indent=2,
        ensure_ascii=False
    )

with open(ISSUES_FILE, "w", encoding="utf-8") as f:
    json.dump(
        issues,
        f,
        indent=2,
        ensure_ascii=False
    )

print("\n" + "=" * 70)
print("FINAL ANSWER EXTRACTION REPORT")
print("=" * 70)

print("Total chapters:", len(chapters))
print("Total questions:", len(questions))
print("Total answers extracted:", len(all_answers))
print("Missing answers:", len(issues))

print("\nSaved answers:", OUTPUT_FILE)
print("Saved issues:", ISSUES_FILE)