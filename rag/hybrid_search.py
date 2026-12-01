import json
import re
import sqlite3
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


DB_PATH = Path("data/gate_rag.db")
EMBEDDING_DIR = Path("data/embeddings")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class GATEHybridSearch:

    def __init__(self):
        print("Loading embedding model...")

        self.model = SentenceTransformer(MODEL_NAME)

        self.embeddings = np.load(
            EMBEDDING_DIR / "question_embeddings.npy"
        )

        self.metadata = json.loads(
            (EMBEDDING_DIR / "metadata.json").read_text(
                encoding="utf-8"
            )
        )

        if len(self.embeddings) != len(self.metadata):
            raise ValueError("Embedding count mismatch.")

        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row

        self.create_fts_index()

        print(f"Loaded {len(self.metadata)} questions.")

    def create_fts_index(self):
        """Create a searchable keyword index."""

        self.conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS question_fts
            USING fts5(
                question_id UNINDEXED,
                subject,
                chapter,
                question_text,
                solution_text
            )
        """)

        count = self.conn.execute(
            "SELECT COUNT(*) FROM question_fts"
        ).fetchone()[0]

        total = self.conn.execute(
            "SELECT COUNT(*) FROM questions"
        ).fetchone()[0]

        if count != total:
            print("Building keyword index...")

            self.conn.execute("DELETE FROM question_fts")

            self.conn.execute("""
                INSERT INTO question_fts (
                    question_id,
                    subject,
                    chapter,
                    question_text,
                    solution_text
                )
                SELECT
                    q.question_id,
                    q.subject,
                    q.chapter,
                    q.raw_question_text,
                    s.raw_solution_text
                FROM questions q
                JOIN solutions s USING(question_id)
            """)

            self.conn.commit()

    def semantic_search(self, query, top_k=20, subject=None):

        query_vector = self.model.encode(
            [query],
            normalize_embeddings=True
        )[0]

        scores = self.embeddings @ query_vector

        results = []

        for index, score in enumerate(scores):

            item = self.metadata[index]

            if subject and item["subject"].lower() != subject.lower():
                continue

            results.append((
                item["question_id"],
                float(score)
            ))

        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]

    def keyword_search(self, query, top_k=20, subject=None):
        """Search exact technical terms using SQLite FTS5."""

        tokens = re.findall(r"[A-Za-z0-9]+", query.lower())

        if not tokens:
            return []

        # OR provides reasonable recall for natural-language queries.
        fts_query = " OR ".join(f'"{token}"' for token in tokens)

        sql = """
            SELECT question_id, bm25(question_fts) AS score
            FROM question_fts
            WHERE question_fts MATCH ?
        """

        params = [fts_query]

        if subject:
            sql += " AND subject = ?"
            params.append(subject)

        sql += " ORDER BY score LIMIT ?"
        params.append(top_k)

        rows = self.conn.execute(sql, params).fetchall()

        return [
            (row["question_id"], row["score"])
            for row in rows
        ]

    def hybrid_search(self, query, top_k=5, subject=None):

        semantic = self.semantic_search(
            query,
            top_k=30,
            subject=subject
        )

        keyword = self.keyword_search(
            query,
            top_k=30,
            subject=subject
        )

        # Reciprocal Rank Fusion (RRF)
        # This combines rankings without assuming that
        # cosine similarity and BM25 have comparable scales.
        k = 60
        combined = {}

        for rank, (qid, _) in enumerate(semantic, start=1):
            combined[qid] = combined.get(qid, 0) + 1 / (k + rank)

        for rank, (qid, _) in enumerate(keyword, start=1):
            combined[qid] = combined.get(qid, 0) + 1 / (k + rank)

        ranked = sorted(
            combined.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]

        results = []

        for qid, score in ranked:

            row = self.conn.execute("""
                SELECT
                    q.question_id,
                    q.subject,
                    q.chapter,
                    q.year,
                    q.raw_question_text,
                    a.raw_answer,
                    a.recommended_answer,
                    s.raw_solution_text,
                    r.verification_status
                FROM questions q
                JOIN answers a USING(question_id)
                JOIN solutions s USING(question_id)
                JOIN review_status r USING(question_id)
                WHERE q.question_id = ?
            """, (qid,)).fetchone()

            if row:
                result = dict(row)
                result["fusion_score"] = round(score, 6)
                results.append(result)

        return results

    def close(self):
        self.conn.close()


if __name__ == "__main__":

    engine = GATEHybridSearch()

    try:
        while True:

            query = input(
                "\nEnter your GATE question (or 'exit'): "
            ).strip()

            if query.lower() == "exit":
                break

            if not query:
                continue

            results = engine.hybrid_search(
                query,
                top_k=5
            )

            print("\nHYBRID SEARCH RESULTS")
            print("=" * 70)

            for rank, result in enumerate(results, 1):

                print(f"\nRank: {rank}")
                print("Fusion score:", result["fusion_score"])
                print("ID:", result["question_id"])
                print("Subject:", result["subject"])
                print("Chapter:", result["chapter"])
                print("Year:", result["year"])

                print(
                    "\nQuestion:\n",
                    result["raw_question_text"][:600]
                )

                print(
                    "\nOriginal answer:",
                    result["raw_answer"]
                )

                print(
                    "\nSolution:\n",
                    result["raw_solution_text"][:600]
                )

                print(
                    "\nVerification:",
                    result["verification_status"]
                )

                print("-" * 70)

    finally:
        engine.close()