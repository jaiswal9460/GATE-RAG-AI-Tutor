import json
import re
from collections import Counter
from pathlib import Path

QUESTIONS_FILE = Path("data/processed/all_questions.json")
ANSWERS_FILE = Path("data/processed/all_answers.json")
REPORT_FILE = Path("data/processed/answer_validation_report.json")

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    questions = json.load(f)

with open(ANSWERS_FILE, encoding="utf-8") as f:
    answers = json.load(f)

question_map = {q["question_id"]: q for q in questions}

issues = []
answer_ids = [a["question_id"] for a in answers]

# Check duplicate answers
duplicates = [
    qid for qid, count in Counter(answer_ids).items()
    if count > 1
]

for qid in duplicates:
    issues.append({
        "question_id": qid,
        "issue": "Duplicate answer record"
    })

# Check missing answers
answer_id_set = set(answer_ids)

for question in questions:
    if question["question_id"] not in answer_id_set:
        issues.append({
            "question_id": question["question_id"],
            "issue": "Missing answer"
        })

# Validate answer formats
for answer in answers:
    qid = answer["question_id"]
    question = question_map.get(qid)

    if question is None:
        issues.append({
            "question_id": qid,
            "issue": "Answer has no matching question"
        })
        continue

    qtype = question["question_type"]
    raw = answer["raw_answer"].strip()

    if not raw:
        issues.append({
            "question_id": qid,
            "issue": "Empty answer"
        })
        continue

    # Some questions have special marking instructions.
    if raw.lower() == "marks to all":
        continue

    if qtype == "MCQ":
        if not re.fullmatch(r"[a-dA-D]", raw):
            issues.append({
                "question_id": qid,
                "question_type": qtype,
                "raw_answer": raw,
                "issue": "Unexpected MCQ answer format"
            })

    elif qtype == "MSQ":
        if not re.fullmatch(
            r"[a-dA-D](?:\s*,\s*[a-dA-D])*",
            raw
        ):
            issues.append({
                "question_id": qid,
                "question_type": qtype,
                "raw_answer": raw,
                "issue": "Unexpected MSQ answer format"
            })

    elif qtype == "NAT":
        # Accept numerical values and ranges.
        # Includes negative values and decimals.
        normalized = raw.replace("−", "-").replace("–", "-")

        numeric_pattern = (
            r"[+-]?\s*\d+(?:\.\d+)?"
            r"(?:\s+to\s+[+-]?\s*\d+(?:\.\d+)?)?"
        )

        if not re.fullmatch(
            numeric_pattern,
            normalized,
            re.IGNORECASE
        ):
            issues.append({
                "question_id": qid,
                "question_type": qtype,
                "raw_answer": raw,
                "issue": "Unexpected NAT answer format"
            })

    else:
        issues.append({
            "question_id": qid,
            "question_type": qtype,
            "issue": "Unknown question type"
        })

REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(REPORT_FILE, "w", encoding="utf-8") as f:
    json.dump(issues, f, indent=2, ensure_ascii=False)

print("=" * 65)
print("ANSWER VALIDATION REPORT")
print("=" * 65)

print("Total questions:", len(questions))
print("Total answers:", len(answers))
print("Duplicate answer IDs:", len(duplicates))
print("Total validation issues:", len(issues))

print("\nIssues by category:")

for issue, count in Counter(
    item["issue"] for item in issues
).items():
    print(f"  {issue}: {count}")

print("\nFirst 20 issues:")

for item in issues[:20]:
    print(item)

print("\nSaved report:", REPORT_FILE)