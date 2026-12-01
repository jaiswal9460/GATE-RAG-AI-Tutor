import json
import re
from pathlib import Path
from collections import Counter

BASE = Path("data/processed")

PAGES_FILE = BASE / "gate_wallah.json"
CHAPTERS_FILE = BASE / "chapter_registry.json"
QUESTIONS_FILE = BASE / "all_questions.json"
ANSWERS_FILE = BASE / "all_answers.json"

OUTPUT_FILE = BASE / "all_solutions.json"
ISSUES_FILE = BASE / "solution_extraction_issues.json"

with open(PAGES_FILE, encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTERS_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    questions = json.load(f)

with open(ANSWERS_FILE, encoding="utf-8") as f:
    answers = json.load(f)

questions_by_chapter = {}

for question in questions:
    questions_by_chapter.setdefault(
        question["chapter_id"], []
    ).append(question)

answer_map = {
    answer["question_id"]: answer
    for answer in answers
}

SEPARATOR_PATTERN = re.compile(r"❑\s*❑\s*❑")

# Numbered answer/solution heading:
# 1. (a)
# 1.
# (a)

HEADING_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})\.{1,2}[ \t]*\n?"
    r"[ \t]*\(([^()\n]{1,150})\)"
)


# Some solutions may have no parenthesized answer.
NUMBER_ONLY_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})\.[ \t]*(?:\n|$)"
)


def get_chapter_text(chapter):
    combined = ""
    offsets = []

    for page_number in range(
        chapter["start_page"],
        chapter["end_page"] + 1
    ):
        offsets.append((len(combined), page_number))
        combined += pages[page_number - 1]["text"] + "\n"

    return combined, offsets


def find_page(position, offsets):
    page = None

    for offset, page_number in offsets:
        if offset <= position:
            page = page_number
        else:
            break

    return page


def find_solution_start(text, question_count):
    """
    Identify the beginning of the solution section.

    The first numbered sequence is the answer key.
    The second sequence beginning at Q1 is the solutions.
    """

    separators = list(SEPARATOR_PATTERN.finditer(text))

    if not separators:
        return None, "No question separator"

    search_start = separators[0].end()

    matches = list(
        HEADING_PATTERN.finditer(text, search_start)
    )

    q1_matches = [
        match for match in matches
        if int(match.group(1)) == 1
    ]

    if len(q1_matches) < 2:
        return None, "Second Q1 heading not found"

    return q1_matches[1].start(), None


def extract_chapter_solutions(
    chapter,
    chapter_questions
):
    chapter_id = chapter["chapter_id"]

    text, offsets = get_chapter_text(chapter)

    issues = []
    extracted = []

    question_count = len(chapter_questions)

    solution_start, error = find_solution_start(
        text, question_count
    )

    if error:
        issues.append({
            "chapter_id": chapter_id,
            "issue": error
        })
        return extracted, issues

    separators = list(
        SEPARATOR_PATTERN.finditer(text)
    )

    # Use the first separator after the solution start
    # as the end of the solution section.
    solution_end = len(text)

    for separator in separators:
        if separator.start() > solution_start:
            solution_end = separator.start()
            break

    solution_text = text[
        solution_start:solution_end
    ]

    matches = list(
        HEADING_PATTERN.finditer(solution_text)
    )

    headings = []
    expected_next = 1

    for match in matches:
        number = int(match.group(1))
        if(chapter_id == "Programming_and_DSA_CH07" and expected_next == 13 and number == 3):
           number = 13
           
        if number != expected_next:
          continue

        headings.append({
            "number": number,
            "start": match.start(),
            "body_start": match.end(),
            "heading_answer": match.group(2).strip()
        })

        expected_next += 1

        if expected_next > question_count:
            break

    question_map = {
        q["question_number"]: q
        for q in chapter_questions
    }

    for index, heading in enumerate(headings):
        number = heading["number"]

        if index + 1 < len(headings):
            body_end = headings[index + 1]["start"]
        else:
            body_end = len(solution_text)

        body = solution_text[
            heading["body_start"]:body_end
        ].strip()

        question = question_map.get(number)

        if question is None:
            issues.append({
                "chapter_id": chapter_id,
                "question_number": number,
                "issue": "Solution has no matching question"
            })
            continue

        absolute_start = (
            solution_start + heading["start"]
        )

        absolute_end = (
            solution_start + body_end
        )

        solution_record = {
            "question_id": question["question_id"],
            "chapter_id": chapter_id,
            "question_number": number,
            "source_pdf": "gate_wallah.pdf",
            "solution_page_start": find_page(
                absolute_start, offsets
            ),
            "solution_page_end": find_page(
                max(absolute_start, absolute_end - 1),
                offsets
            ),
            "solution_heading_answer": heading[
                "heading_answer"
            ],
            "raw_solution_text": body,
            "verification_status": "pending"
        }

        extracted.append(solution_record)

        if not body:
            issues.append({
                "chapter_id": chapter_id,
                "question_number": number,
                "issue": "Empty solution"
            })

        if len(body) > 10000:
            issues.append({
                "chapter_id": chapter_id,
                "question_number": number,
                "issue": "Unusually long solution",
                "length": len(body)
            })

        # Compare answer-key text with solution heading.
        answer = answer_map.get(question["question_id"])

        if answer:
            key_answer = re.sub(
                r"\s+", "",
                answer["raw_answer"].lower()
            )

            solution_answer = re.sub(
                r"\s+", "",
                heading["heading_answer"].lower()
            )

            if key_answer != solution_answer:
                issues.append({
                    "chapter_id": chapter_id,
                    "question_number": number,
                    "issue": "Answer key and solution heading differ",
                    "answer_key": answer["raw_answer"],
                    "solution_heading": heading[
                        "heading_answer"
                    ]
                })

    extracted_numbers = {
        item["question_number"]
        for item in extracted
    }

    for question in chapter_questions:
        if question["question_number"] not in extracted_numbers:
            issues.append({
                "chapter_id": chapter_id,
                "question_number": question["question_number"],
                "issue": "Solution not extracted"
            })

    return extracted, issues


all_solutions = []
all_issues = []

for chapter in chapters:
    chapter_id = chapter["chapter_id"]

    chapter_questions = questions_by_chapter.get(
        chapter_id, []
    )

    solutions, issues = extract_chapter_solutions(
        chapter,
        chapter_questions
    )

    all_solutions.extend(solutions)
    all_issues.extend(issues)

    print(
        f"{chapter_id:35s} | "
        f"Expected: {len(chapter_questions):3d} | "
        f"Extracted: {len(solutions):3d} | "
        f"Issues: {len(issues):3d}"
    )


OUTPUT_FILE.write_text(
    json.dumps(
        all_solutions,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

ISSUES_FILE.write_text(
    json.dumps(
        all_issues,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

solution_ids = [
    item["question_id"]
    for item in all_solutions
]

duplicate_count = (
    len(solution_ids) - len(set(solution_ids))
)

print("\n" + "=" * 75)
print("FINAL SOLUTION EXTRACTION REPORT")
print("=" * 75)

print("Total chapters:", len(chapters))
print("Total questions:", len(questions))
print("Total solutions extracted:", len(all_solutions))
print("Duplicate solution IDs:", duplicate_count)
print("Total issues:", len(all_issues))

print("\nIssues by category:")

for issue, count in Counter(
    item["issue"] for item in all_issues
).items():
    print(f"  {issue}: {count}")

print("\nSaved solutions:", OUTPUT_FILE)
print("Saved issues:", ISSUES_FILE)