import json
import re
import sqlite3
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


DB_PATH = Path("data/gate_rag.db")
RETRIEVAL_DIR = Path("data/retrieval")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class ChunkHybridSearch:

    def __init__(self):
        print("Loading embedding model...")
        self.model = SentenceTransformer(MODEL_NAME)

        self.embeddings = np.load(
            RETRIEVAL_DIR / "chunk_embeddings.npy"
        )

        self.metadata = json.loads(
            (RETRIEVAL_DIR / "chunk_metadata.json").read_text(
                encoding="utf-8"
            )
        )

        self.chunks = json.loads(
            (RETRIEVAL_DIR / "retrieval_chunks.json").read_text(
                encoding="utf-8"
            )
        )

        if not (
            len(self.embeddings)
            == len(self.metadata)
            == len(self.chunks)
        ):
            raise ValueError("Chunk, metadata, and embedding counts differ.")

        for meta, chunk in zip(self.metadata, self.chunks):
            if meta["chunk_id"] != chunk["chunk_id"]:
                raise ValueError("Chunk metadata ordering mismatch.")

        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row

        self.create_fts_index()

        print(f"Loaded {len(self.chunks)} retrieval chunks.")

    def create_fts_index(self):
        self.conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts
            USING fts5(
                chunk_id UNINDEXED,
                question_id UNINDEXED,
                subject,
                text
            )
        """)

        # Rebuild the index to keep it synchronized with retrieval_chunks.json.
        self.conn.execute("DELETE FROM chunk_fts")

        self.conn.executemany("""
            INSERT INTO chunk_fts (
                chunk_id, question_id, subject, text
            )
            VALUES (?, ?, ?, ?)
        """, [
            (
                chunk["chunk_id"],
                chunk["question_id"],
                chunk["subject"],
                chunk["text"]
            )
            for chunk in self.chunks
        ])

        self.conn.commit()

    def semantic_search(self, query, top_k=50, subject=None):
        vector = self.model.encode(
            [query],
            normalize_embeddings=True
        )[0]

        scores = self.embeddings @ vector

        ranked = []

        for index, score in enumerate(scores):
            meta = self.metadata[index]

            if subject and meta["subject"].lower() != subject.lower():
                continue

            ranked.append((meta["chunk_id"], float(score)))

        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked[:top_k]

    def keyword_search(self, query, top_k=50, subject=None):
        tokens = re.findall(r"[A-Za-z0-9]+", query.lower())

        if not tokens:
            return []

        fts_query = " OR ".join(f'"{token}"' for token in tokens)

        sql = """
            SELECT chunk_id, bm25(chunk_fts) AS score
            FROM chunk_fts
            WHERE chunk_fts MATCH ?
        """

        params = [fts_query]

        if subject:
            sql += " AND subject = ?"
            params.append(subject)

        sql += " ORDER BY score LIMIT ?"
        params.append(top_k)

        rows = self.conn.execute(sql, params).fetchall()

        return [
            (row["chunk_id"], row["score"])
            for row in rows
        ]

    def search(self, query, top_k=5, subject=None):
        semantic = self.semantic_search(
            query, top_k=50, subject=subject
        )

        keyword = self.keyword_search(
            query, top_k=50, subject=subject
        )

        # Reciprocal Rank Fusion
        rrf_k = 60
        scores = {}

        for rank, (chunk_id, _) in enumerate(semantic, 1):
            scores[chunk_id] = (
                scores.get(chunk_id, 0)
                + 1 / (rrf_k + rank)
            )

        for rank, (chunk_id, _) in enumerate(keyword, 1):
            scores[chunk_id] = (
                scores.get(chunk_id, 0)
                + 1 / (rrf_k + rank)
            )

        chunk_map = {
            chunk["chunk_id"]: chunk
            for chunk in self.chunks
        }

        ranked_chunks = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # Keep the highest-scoring chunk per question.
        selected = {}

        for chunk_id, score in ranked_chunks:
            chunk = chunk_map[chunk_id]
            qid = chunk["question_id"]

            if qid not in selected:
                selected[qid] = {
                    "chunk": chunk,
                    "score": score
                }

            if len(selected) >= top_k:
                break

        results = []

        for qid, match in selected.items():
            row = self.conn.execute("""
                SELECT
                    q.question_id,
                    q.subject,
                    q.chapter,
                    q.year,
                    q.question_page,
                    q.raw_question_text,
                    a.raw_answer,
                    a.recommended_answer,
                    s.raw_solution_text,
                    s.solution_page_start,
                    r.verification_status
                FROM questions q
                JOIN answers a USING(question_id)
                JOIN solutions s USING(question_id)
                JOIN review_status r USING(question_id)
                WHERE q.question_id = ?
            """, (qid,)).fetchone()

            if row:
                result = dict(row)

                result["fusion_score"] = round(
                    match["score"], 6
                )

                result["matched_chunk_type"] = (
                    match["chunk"]["document_type"]
                )

                result["matched_chunk_text"] = (
                    match["chunk"]["text"]
                )

                result["matched_source_page"] = (
                    match["chunk"]["source_page"]
                )

                results.append(result)

        return results

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    engine = ChunkHybridSearch()

    try:
        while True:
            query = input(
                "\nEnter your GATE query (or 'exit'): "
            ).strip()

            if query.lower() == "exit":
                break

            if not query:
                continue

            results = engine.search(query, top_k=5)

            print("\nCHUNK HYBRID SEARCH RESULTS")
            print("=" * 70)

            for rank, result in enumerate(results, 1):
                print(f"\nRank: {rank}")
                print("ID:", result["question_id"])
                print("Subject:", result["subject"])
                print("Chapter:", result["chapter"])
                print("Fusion score:", result["fusion_score"])
                print("Matched type:", result["matched_chunk_type"])
                print("Source page:", result["matched_source_page"])

                print(
                    "\nMatched evidence:\n",
                    result["matched_chunk_text"][:700]
                )

                print(
                    "\nOriginal question:\n",
                    result["raw_question_text"][:500]
                )

                print(
                    "\nOriginal answer:",
                    result["raw_answer"]
                )

                print(
                    "\nVerification:",
                    result["verification_status"]
                )

                print("-" * 70)

    finally:
        engine.close()