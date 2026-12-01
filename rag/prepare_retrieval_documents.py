import json
import re
import sqlite3
from pathlib import Path

DB_PATH = Path("data/gate_rag.db")
OUTPUT_DIR = Path("data/retrieval")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(text):
    """
    Remove common PDF extraction artifacts.

    Original database text is never modified.
    """

    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove known publisher headers
    text = re.sub(
        r"GATE\s+Wallah\s+CS\s*&\s*IT\s+Topic\s+wise\s+PYQs",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Remove standalone PDF page labels such as 2.43
    # Only when they appear on their own line.
    text = re.sub(
        r"(?m)^\s*\d{1,2}\.\d{1,3}\s*$",
        "",
        text
    )

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Normalize repeated spaces
    text = re.sub(r"[ \t]{2,}", " ", text)

    return text.strip()


conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT
        q.question_id,
        q.subject,
        q.chapter,
        q.chapter_id,
        q.year,
        q.question_page,
        q.raw_question_text,
        s.raw_solution_text,
        s.solution_page_start,
        s.solution_page_end,
        r.verification_status
    FROM questions q
    JOIN solutions s USING(question_id)
    JOIN review_status r USING(question_id)
    ORDER BY q.question_id
""").fetchall()

conn.close()

documents = []

for row in rows:

    question_text = clean_text(
        row["raw_question_text"]
    )

    solution_text = clean_text(
        row["raw_solution_text"]
    )

    # Document 1: Question
    if question_text:

        documents.append({
            "document_id": f"{row['question_id']}_QUESTION",
            "question_id": row["question_id"],
            "document_type": "question",
            "subject": row["subject"],
            "chapter": row["chapter"],
            "chapter_id": row["chapter_id"],
            "year": row["year"],
            "source_page": row["question_page"],
            "verification_status": row["verification_status"],
            "text": (
                f"Subject: {row['subject']}\n"
                f"Chapter: {row['chapter']}\n"
                f"GATE Question:\n{question_text}"
            )
        })

    # Document 2: Solution
    if solution_text:

        documents.append({
            "document_id": f"{row['question_id']}_SOLUTION",
            "question_id": row["question_id"],
            "document_type": "solution",
            "subject": row["subject"],
            "chapter": row["chapter"],
            "chapter_id": row["chapter_id"],
            "year": row["year"],
            "source_page": row["solution_page_start"],
            "verification_status": row["verification_status"],
            "text": (
                f"Subject: {row['subject']}\n"
                f"Chapter: {row['chapter']}\n"
                f"GATE Solution:\n{solution_text}"
            )
        })


output_path = OUTPUT_DIR / "retrieval_documents.json"

output_path.write_text(
    json.dumps(
        documents,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

question_count = sum(
    d["document_type"] == "question"
    for d in documents
)

solution_count = sum(
    d["document_type"] == "solution"
    for d in documents
)

print("\nRETRIEVAL DOCUMENT REPORT")
print("=" * 60)
print("Questions:", question_count)
print("Solutions:", solution_count)
print("Total documents:", len(documents))
print("Saved:", output_path)