import sqlite3
import json
import numpy as np

from pathlib import Path
from sentence_transformers import SentenceTransformer

DB_PATH = "data/gate_rag.db"
OUTPUT_DIR = Path("data/embeddings")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT
        q.question_id,
        q.subject,
        q.chapter,
        q.raw_question_text,
        s.raw_solution_text
    FROM questions q
    JOIN solutions s USING(question_id)
    ORDER BY q.question_id
""").fetchall()

conn.close()

documents = []
metadata = []

for row in rows:
    question_text = row["raw_question_text"] or ""
    solution_text = row["raw_solution_text"] or ""

    # Keep each GATE question as one retrieval unit.
    # Include the explanation when available.
    document = (
        f"Subject: {row['subject']}\n"
        f"Chapter: {row['chapter']}\n"
        f"Question: {question_text}\n"
        f"Solution: {solution_text}"
    )

    documents.append(document)

    metadata.append({
        "question_id": row["question_id"],
        "subject": row["subject"],
        "chapter": row["chapter"]
    })

print("Total documents:", len(documents))

print("Generating embeddings...")

embeddings = model.encode(
    documents,
    batch_size=16,
    show_progress_bar=True,
    normalize_embeddings=True
)

embeddings = np.asarray(
    embeddings,
    dtype=np.float32
)

np.save(
    OUTPUT_DIR / "question_embeddings.npy",
    embeddings
)

with open(
    OUTPUT_DIR / "metadata.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metadata,
        f,
        indent=2,
        ensure_ascii=False
    )

print("\nEMBEDDING REPORT")
print("=" * 60)

print("Documents:", len(documents))
print("Embedding shape:", embeddings.shape)
print("Model:", MODEL_NAME)

print("\nSaved:")
print(OUTPUT_DIR / "question_embeddings.npy")
print(OUTPUT_DIR / "metadata.json")