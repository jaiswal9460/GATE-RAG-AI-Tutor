import json
from pathlib import Path

QUESTIONS_FILE = Path("data/processed/all_questions.json")
ANSWERS_FILE = Path("data/processed/all_answers.json")
ISSUES_FILE = Path("data/processed/answer_validation_report.json")
OUTPUT_FILE = Path("data/processed/answer_issues_review.txt")

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    questions = json.load(f)

with open(ANSWERS_FILE, encoding="utf-8") as f:
    answers = json.load(f)

with open(ISSUES_FILE, encoding="utf-8") as f:
    issues = json.load(f)

question_map = {
    q["question_id"]: q
    for q in questions
}

answer_map = {
    a["question_id"]: a
    for a in answers
}

lines = []

for index, issue in enumerate(issues, start=1):

    qid = issue["question_id"]

    question = question_map.get(qid)
    answer = answer_map.get(qid)

    if not question or not answer:
        continue

    lines.append("=" * 80)
    lines.append(f"ISSUE {index}")
    lines.append("=" * 80)

    lines.append(f"Question ID: {qid}")
    lines.append(f"Subject: {question['subject']}")
    lines.append(f"Chapter: {question['chapter']}")
    lines.append(f"Year: {question['year']}")
    lines.append(f"Question page: {question['question_page']}")
    lines.append(f"Answer page: {answer['answer_page']}")
    lines.append(f"Extracted type: {question['question_type']}")
    lines.append(f"Answer: {answer['raw_answer']}")
    lines.append(f"Issue: {issue['issue']}")

    lines.append("\nQUESTION TEXT:\n")
    lines.append(question["raw_question_text"])

    lines.append("\n")

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE.write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print("=" * 65)
print("ANSWER ISSUE INSPECTION")
print("=" * 65)

print("Total issues:", len(issues))
print("Review file:", OUTPUT_FILE)

print("\nQuestion IDs requiring review:")

for issue in issues:
    print(issue["question_id"])