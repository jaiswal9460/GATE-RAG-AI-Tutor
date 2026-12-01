import sqlite3
import json
from pathlib import Path

DB_PATH = "data/questions.db"
OUTPUT_PATH = Path("data/processed/rag_documents.json")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

cursor = conn.cursor()

cursor.execute("""
SELECT
    question_id,
    year,
    subject,
    chapter,
    question_type,
    clean_question,
    solution_text,
    question_page,
    solution_start_page,
    solution_end_page,
    verification_status,
    requires_visual
FROM questions
ORDER BY question_number
""")

rows = cursor.fetchall()

documents = []

for row in rows:

    question = row["clean_question"] or ""
    solution = row["solution_text"] or ""

    if not question.strip() or not solution.strip():
        continue

    document = {
        "id": row["question_id"],
        "text": (
            f"Subject: {row['subject']}\n"
            f"Topic: {row['chapter']}\n"
            f"GATE Year: {row['year']}\n"
            f"Question: {question}\n"
            f"Explanation: {solution}"
        ),
        "metadata": {
            "question_id": row["question_id"],
            "subject": row["subject"],
            "chapter": row["chapter"],
            "year": row["year"],
            "question_type": row["question_type"],
            "source_pdf": "gate_wallah.pdf",
            "question_page": row["question_page"],
            "solution_start_page": row["solution_start_page"],
            "solution_end_page": row["solution_end_page"],
            "verification_status": row["verification_status"],
            "requires_visual": bool(row["requires_visual"])
        }
    }

    documents.append(document)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(documents, f, indent=2, ensure_ascii=False)

print("Total RAG documents prepared:", len(documents))
print("Saved:", OUTPUT_PATH)

if documents:
    print("\nSample document:")
    print(json.dumps(documents[0], indent=2, ensure_ascii=False))

conn.close()