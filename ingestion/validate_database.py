import sqlite3
import json

DB_PATH = "data/questions.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

cursor = conn.cursor()

cursor.execute("""
SELECT
    question_number,
    question_type,
    clean_question,
    options_json,
    correct_answer,
    solution_text,
    requires_visual,
    verification_status
FROM questions
ORDER BY question_number
""")

questions = cursor.fetchall()

print("=" * 65)
print("GATE-RAG QUESTION BANK VALIDATION")
print("=" * 65)

issues = []

for q in questions:

    number = q["question_number"]
    qtype = q["question_type"]

    options = json.loads(q["options_json"] or "{}")

    problems = []

    if not q["clean_question"]:
        problems.append("Missing question")

    if not q["correct_answer"]:
        problems.append("Missing answer")

    if not q["solution_text"]:
        problems.append("Missing solution")

    if qtype == "MCQ" and len(options) != 4:
        problems.append("Invalid MCQ options")

    if q["requires_visual"]:
        problems.append("Visual verification required")

    if q["verification_status"] != "verified":
        problems.append("Not manually verified")

    if problems:
        issues.append(number)

    print(
        f"Q{number:02d} | "
        f"{qtype:3s} | "
        f"Options: {len(options)} | "
        f"Answer: {str(q['correct_answer']):8s} | "
        f"Solution: {'YES' if q['solution_text'] else 'NO':3s} | "
        f"Issues: {', '.join(problems) if problems else 'None'}"
    )

print("\n" + "=" * 65)
print("Total questions:", len(questions))
print("Questions needing review:", len(issues))
print("Question numbers:", issues)

conn.close()