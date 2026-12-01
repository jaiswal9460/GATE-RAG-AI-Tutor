import json
import sqlite3
from pathlib import Path

QUESTIONS_FILE = Path("data/processed/dbms_questions.json")
ANSWERS_FILE = Path("data/processed/dbms_answers.json")
DB_FILE = Path("data/questions.db")

with open(QUESTIONS_FILE, encoding="utf-8") as f:
    questions = json.load(f)

with open(ANSWERS_FILE, encoding="utf-8") as f:
    answers = json.load(f)

# Validate question numbering before saving
question_numbers = [q["question_number"] for q in questions]

if len(question_numbers) != 14 or set(question_numbers) != set(range(1, 15)):
    raise ValueError(
        f"Expected questions 1–14, found: {sorted(question_numbers)}"
    )

if set(answers.keys()) != {str(i) for i in range(1, 15)}:
    raise ValueError("Answer key is incomplete.")

DB_FILE.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
    question_id TEXT PRIMARY KEY,
    question_number INTEGER,
    year INTEGER,
    subject TEXT,
    chapter TEXT,
    question_type TEXT,
    marks INTEGER,
    question_text TEXT,
    correct_answer TEXT,
    question_page INTEGER,
    answer_page INTEGER,
    source_pdf TEXT,
    verification_status TEXT
)
""")

for q in questions:

    question_number = q["question_number"]
    answer = answers[str(question_number)]

    cursor.execute("""
    INSERT OR REPLACE INTO questions (
        question_id,
        question_number,
        year,
        subject,
        chapter,
        question_type,
        marks,
        question_text,
        correct_answer,
        question_page,
        answer_page,
        source_pdf,
        verification_status
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        q["question_id"],
        question_number,
        q["year"],
        q["subject"],
        q["chapter"],
        q["question_type"],
        q["marks"],
        q["raw_question_text"],
        answer,
        q["question_page"],
        14,
        "gate_wallah.pdf",
        "pending"
    ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM questions")
print("Total questions in database:", cursor.fetchone()[0])

cursor.execute("""
SELECT question_number, year, question_type, correct_answer
FROM questions
ORDER BY question_number
""")

for row in cursor.fetchall():
    print(row)

conn.close()

print("\nDatabase created successfully!")
print("Saved:", DB_FILE)