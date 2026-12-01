import json
import re
from pathlib import Path

INPUT_FILE = Path("data/processed/gate_wallah.json")
OUTPUT_FILE = Path("data/processed/dbms_questions.json")

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    pages = json.load(f)

# First DBMS chapter: PDF pages 11–13
selected_pages = pages[10:13]

# Join text while preserving page boundaries
combined_text = ""
page_offsets = []

for page in selected_pages:
    page_offsets.append(
        (len(combined_text), page["page_number"])
    )
    combined_text += page["text"] + "\n"

# Match question number + question type + GATE year
pattern = re.compile(
    r"^[ \t]*(\d{1,3})\.[ \t\r\n]*"
    r"\[(MCQ|MSQ|NAT)\][ \t\r\n]*"
    r"\[GATE\s*-\s*(\d{4})\s*:\s*([12])M\]",
    re.IGNORECASE | re.MULTILINE
)

matches = list(pattern.finditer(combined_text))

questions = []

for i, match in enumerate(matches):

    start = match.end()

    if i + 1 < len(matches):
        end = matches[i + 1].start()
    else:
        end = len(combined_text)

    question_text = combined_text[start:end].strip()

    # Determine PDF page where the question starts
    question_page = None

    for offset, page_number in page_offsets:
        if offset <= match.start():
            question_page = page_number
        else:
            break

    question_number = int(match.group(1))
    question_type = match.group(2).upper()
    year = int(match.group(3))
    marks = int(match.group(4))

    questions.append({
        "question_id": f"GW_DBMS_CH1_Q{question_number}",
        "question_number": question_number,
        "year": year,
        "subject": "DBMS",
        "chapter": "Database Design and ER Model",
        "question_type": question_type,
        "marks": marks,
        "question_page": question_page,
        "raw_question_text": question_text,
        "correct_answer": None,
        "verification_status": "pending"
    })

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2, ensure_ascii=False)

print("Total questions extracted:", len(questions))

for q in questions:
    print(
        f"Q{q['question_number']} | "
        f"{q['question_type']} | "
        f"GATE {q['year']} | "
        f"Page {q['question_page']}"
    )

print("\nSaved:", OUTPUT_FILE)

detected_numbers = {
    int(match.group(1)) for match in matches
}

expected_numbers = set(range(1, 15))

missing_numbers = expected_numbers - detected_numbers

if missing_numbers:
    print("Missing questions:", sorted(missing_numbers))
else:
    print("All 14 question headers detected successfully!")