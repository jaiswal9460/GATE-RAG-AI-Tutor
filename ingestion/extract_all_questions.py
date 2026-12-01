import json
import re
from pathlib import Path

# ============================================================
# 1. FILE PATHS
# ============================================================

PAGES_FILE = Path("data/processed/gate_wallah.json")
CHAPTERS_FILE = Path("data/processed/chapter_registry.json")
SCAN_FILE = Path("data/processed/question_scan_report.json")

OUTPUT_FILE = Path("data/processed/all_questions.json")
ISSUES_FILE = Path("data/processed/extraction_issues.json")


# ============================================================
# 2. LOAD JSON FILES
# ============================================================

with open(PAGES_FILE, "r", encoding="utf-8") as f:
    pages = json.load(f)

with open(CHAPTERS_FILE, "r", encoding="utf-8") as f:
    chapters = json.load(f)

with open(SCAN_FILE, "r", encoding="utf-8") as f:
    scan_report = json.load(f)


# Create lookup dictionary for scanned chapters
scan_by_chapter = {
    chapter["chapter_id"]: chapter
    for chapter in scan_report
}


# ============================================================
# 3. REGEX PATTERNS
# ============================================================

# Detect question number and question type
#
# Examples:
# 1. [MCQ]
# 2. [NAT]
# 3. [MSQ]
# 19
# [NAT]
# 40. [MCQ

QUESTION_PATTERN = re.compile(
    r"(?m)^[ \t]*(\d{1,3})[ \t]*\.?[ \t]*\n?"
    r"[ \t]*\[(MCQ|MSQ|NAT)\]?"
)


# Detect GATE year and marks
#
# Examples:
# [GATE-2023 : 2M]
# [GATE-2016(set-1) : 1M]
# [GATE-2021-CS: 2M]
# [GATE-2018-: 2M]

GATE_PATTERN = re.compile(
    r"\[?\s*GATE\s*[-–]?\s*(20\d{2})"
    r"(?:\s*[-–]\s*(?:CS|IT|SET[-–]?\d+)"
    r"|\s*\(\s*SET[-–]?\d+\s*\))?"
    r"\s*[-:]*\s*(00|0|1|2)\s*M?\s*\]?",
    re.IGNORECASE
)


# Detect separator between questions and answer key
SEPARATOR_PATTERN = re.compile(
    r"❑\s*❑\s*❑"
)


# ============================================================
# 4. HELPER FUNCTION: FIND PDF PAGE
# ============================================================

def find_page(offset, page_offsets):

    page_number = None

    for start_offset, current_page in page_offsets:

        if start_offset <= offset:
            page_number = current_page
        else:
            break

    return page_number


# ============================================================
# 5. EXTRACT QUESTIONS
# ============================================================

all_questions = []
issues = []

print("=" * 90)
print("GATE WALLAH - FULL QUESTION EXTRACTION")
print("=" * 90)

for chapter in chapters:

    chapter_id = chapter["chapter_id"]
    subject = chapter["subject"]
    chapter_title = chapter["chapter_title"]

    start_page = chapter["start_page"]
    end_page = chapter["end_page"]

    # --------------------------------------------------------
    # Get expected questions from previous scan
    # --------------------------------------------------------

    scanned = scan_by_chapter[chapter_id]["questions"]

    expected = {
        (q["question_number"], q["page_number"]): q
        for q in scanned
    }

    # --------------------------------------------------------
    # Combine all pages of current chapter
    # --------------------------------------------------------

    combined_text = ""
    page_offsets = []

    for page_number in range(start_page, end_page + 1):

        page_offsets.append(
            (len(combined_text), page_number)
        )

        combined_text += (
            pages[page_number - 1]["text"] + "\n"
        )

    # --------------------------------------------------------
    # Detect question/answer separator
    # --------------------------------------------------------

    separators = list(
        SEPARATOR_PATTERN.finditer(combined_text)
    )

    # --------------------------------------------------------
    # Detect question headers
    # --------------------------------------------------------

    candidates = []
    seen = set()

    for match in QUESTION_PATTERN.finditer(combined_text):

        nearby = combined_text[
            match.end():match.end() + 180
        ]

        gate_match = GATE_PATTERN.search(nearby)

        if not gate_match:
            continue

        question_number = int(match.group(1))
        question_type = match.group(2).upper()

        question_page = find_page(
            match.start(),
            page_offsets
        )

        question_key = (
            question_number,
            question_page
        )

        # Accept only headers found in the previous scan
        if question_key not in expected:
            continue

        if question_key in seen:
            continue

        seen.add(question_key)

        candidates.append({
            "number": question_number,
            "type": question_type,
            "year": int(gate_match.group(1)),
            "marks": int(gate_match.group(2)),
            "page": question_page,
            "header_start": match.start(),
            "body_start": match.end() + gate_match.end()
        })

    # Sort questions by their position in the chapter
    candidates.sort(
        key=lambda x: x["header_start"]
    )

    # --------------------------------------------------------
    # Find the separator after the final question header
    # --------------------------------------------------------

    chapter_boundary = None

    if candidates:

        last_header_position = candidates[-1]["header_start"]

        for separator in separators:

            if separator.start() > last_header_position:
                chapter_boundary = separator.start()
                break

    if chapter_boundary is None:

        issues.append({
            "chapter_id": chapter_id,
            "issue": "Question/answer separator not detected"
        })

    # --------------------------------------------------------
    # Extract each question body
    # --------------------------------------------------------

    for i, candidate in enumerate(candidates):

        body_start = candidate["body_start"]

        # For normal questions, stop at next question header
        if i + 1 < len(candidates):

            body_end = candidates[i + 1]["header_start"]

        # For final question, stop at chapter separator
        else:

            if chapter_boundary is not None:
                body_end = chapter_boundary
            else:
                body_end = len(combined_text)

        # Prevent invalid extraction ranges
        if body_end <= body_start:

            issues.append({
                "chapter_id": chapter_id,
                "question_number": candidate["number"],
                "issue": "Invalid question text boundary"
            })

            continue

        question_text = combined_text[
            body_start:body_end
        ].strip()

        question_number = candidate["number"]

        question_id = (
            f"GW_{chapter_id}_Q{question_number}"
        )

        # ----------------------------------------------------
        # Validate extracted text
        # ----------------------------------------------------

        if not question_text:

            issues.append({
                "chapter_id": chapter_id,
                "question_number": question_number,
                "issue": "Empty question text"
            })

        if len(question_text) > 5000:

            issues.append({
                "chapter_id": chapter_id,
                "question_number": question_number,
                "issue": "Unusually long question",
                "length": len(question_text)
            })

        if SEPARATOR_PATTERN.search(question_text):

            issues.append({
                "chapter_id": chapter_id,
                "question_number": question_number,
                "issue": "Separator found inside question text"
            })

        # ----------------------------------------------------
        # Save question record
        # ----------------------------------------------------

        all_questions.append({
            "question_id": question_id,
            "question_number": question_number,
            "year": candidate["year"],
            "subject": subject,
            "chapter": chapter_title,
            "chapter_id": chapter_id,
            "question_type": candidate["type"],
            "marks": candidate["marks"],
            "source_pdf": "gate_wallah.pdf",
            "question_page": candidate["page"],
            "raw_question_text": question_text,
            "correct_answer": None,
            "verification_status": "pending"
        })

    # --------------------------------------------------------
    # Validate chapter question count
    # --------------------------------------------------------

    expected_count = len(scanned)
    extracted_count = len(candidates)

    if extracted_count != expected_count:

        issues.append({
            "chapter_id": chapter_id,
            "issue": "Question count mismatch",
            "expected": expected_count,
            "extracted": extracted_count
        })

    print(
        f"{chapter_id:35s} | "
        f"Expected: {expected_count:3d} | "
        f"Extracted: {extracted_count:3d} | "
        f"Boundary: {'YES' if chapter_boundary is not None else 'NO'}"
    )


# ============================================================
# 6. SAVE EXTRACTED QUESTIONS
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    json.dump(
        all_questions,
        f,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# 7. SAVE EXTRACTION ISSUES
# ============================================================

with open(ISSUES_FILE, "w", encoding="utf-8") as f:

    json.dump(
        issues,
        f,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# 8. FINAL VALIDATION REPORT
# ============================================================

long_questions = [
    q for q in all_questions
    if len(q["raw_question_text"]) > 5000
]

empty_questions = [
    q for q in all_questions
    if not q["raw_question_text"].strip()
]

separator_leaks = [
    q for q in all_questions
    if SEPARATOR_PATTERN.search(q["raw_question_text"])
]

question_ids = [
    q["question_id"]
    for q in all_questions
]

duplicate_ids = len(question_ids) - len(set(question_ids))

print("\n" + "=" * 90)
print("FINAL EXTRACTION REPORT")
print("=" * 90)

print("Total chapters:", len(chapters))
print("Total questions extracted:", len(all_questions))
print("Empty questions:", len(empty_questions))
print("Very long questions (>5000 chars):", len(long_questions))
print("Questions containing separator:", len(separator_leaks))
print("Duplicate question IDs:", duplicate_ids)
print("Total extraction issues:", len(issues))

print("\nVery long questions:")

for q in long_questions:

    print(
        q["question_id"],
        len(q["raw_question_text"])
    )

print("\nSaved questions:", OUTPUT_FILE)
print("Saved issues:", ISSUES_FILE)

print("\nExtraction completed.")