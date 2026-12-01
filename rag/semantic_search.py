import json
import sqlite3
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


DB_PATH = "data/gate_rag.db"
EMBEDDING_DIR = Path("data/embeddings")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class GATESemanticSearch:

    def __init__(self):
        print("Loading embedding model...")

        self.model = SentenceTransformer(MODEL_NAME)

        self.embeddings = np.load(
            EMBEDDING_DIR / "question_embeddings.npy"
        )

        with open(
            EMBEDDING_DIR / "metadata.json",
            "r",
            encoding="utf-8"
        ) as f:
            self.metadata = json.load(f)

        if len(self.embeddings) != len(self.metadata):
            raise ValueError(
                "Embedding and metadata counts do not match."
            )

        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row

        print(f"Loaded {len(self.metadata)} GATE questions.")

    def search(self, query, top_k=5, subject=None):

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True
        )[0]

        # Embeddings are normalized, so dot product
        # is equivalent to cosine similarity.
        scores = self.embeddings @ query_embedding

        candidates = []

        for i, score in enumerate(scores):

            item = self.metadata[i]

            if subject is not None:
                if item["subject"].lower() != subject.lower():
                    continue

            candidates.append((i, float(score)))

        candidates.sort(
            key=lambda x: x[1],
            reverse=True
        )

        results = []

        for index, score in candidates[:top_k]:

            qid = self.metadata[index]["question_id"]

            row = self.conn.execute("""
                SELECT
                    q.question_id,
                    q.subject,
                    q.chapter,
                    q.year,
                    q.question_type,
                    q.marks,
                    q.question_page,
                    q.raw_question_text,
                    a.raw_answer,
                    a.recommended_answer,
                    s.raw_solution_text,
                    r.verification_status,
                    r.grading_enabled
                FROM questions q
                JOIN answers a USING(question_id)
                JOIN solutions s USING(question_id)
                JOIN review_status r USING(question_id)
                WHERE q.question_id = ?
            """, (qid,)).fetchone()

            if row is None:
                raise ValueError(
                    f"Missing database record: {qid}"
                )

            result = dict(row)
            result["similarity_score"] = round(score, 4)

            results.append(result)

        return results

    def close(self):
        self.conn.close()


if __name__ == "__main__":

    search_engine = GATESemanticSearch()

    try:
        while True:

            query = input(
                "\nEnter your GATE question "
                "(or 'exit'): "
            ).strip()

            if query.lower() == "exit":
                break

            if not query:
                continue

            results = search_engine.search(
                query,
                top_k=5
            )

            print("\nTOP MATCHING QUESTIONS")
            print("=" * 70)

            for rank, result in enumerate(results, 1):

                print(f"\nRank: {rank}")
                print(
                    "Similarity:",
                    result["similarity_score"]
                )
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

                if result["recommended_answer"]:
                    print(
                        "Reviewed answer:",
                        result["recommended_answer"]
                    )

                print(
                    "\nSolution:\n",
                    result["raw_solution_text"][:800]
                )

                print(
                    "\nVerification:",
                    result["verification_status"]
                )

                print("-" * 70)

    finally:
        search_engine.close()