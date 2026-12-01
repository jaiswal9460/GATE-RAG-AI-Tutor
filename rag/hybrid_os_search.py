import json
import re
import numpy as np

from pathlib import Path
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_PATH = (
    BASE_DIR / "data/retrieval/os_chunks_classified.json"
)

EMBEDDINGS_PATH = (
    BASE_DIR / "data/retrieval/os_embeddings.npy"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


# ============================================================
# 2. HYBRID OS SEARCH ENGINE
# ============================================================

class HybridOSSearch:

    def __init__(self):

        print("\nLoading OS textbook hybrid search...")

        # Load classified textbook chunks
        with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
            self.chunks = json.load(f)

        # Load existing embeddings
        self.embeddings = np.load(EMBEDDINGS_PATH)

        # Validate chunk and embedding counts
        if len(self.chunks) != len(self.embeddings):
            raise ValueError(
                "Chunk count and embedding count do not match."
            )

        # Load embedding model
        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        # Prepare BM25 corpus
        self.tokenized_corpus = [
            self.tokenize(chunk["text"])
            for chunk in self.chunks
        ]

        self.bm25 = BM25Okapi(
            self.tokenized_corpus
        )

        print("OS hybrid search loaded successfully!")
        print("Total OS chunks:", len(self.chunks))
        print("Embedding shape:", self.embeddings.shape)

    # ========================================================
    # 3. TOKENIZATION
    # ========================================================

    @staticmethod
    def tokenize(text):

        return re.findall(
            r"[a-z0-9]+",
            text.lower()
        )

    # ========================================================
    # 4. HYBRID SEARCH
    # ========================================================

    def search(self, query, top_k=5, mode="concept"):

        if mode not in {"concept", "exercise", "all"}:
            raise ValueError(
                "mode must be 'concept', 'exercise', or 'all'"
            )

        if not query.strip() or top_k <= 0:
            return []

        # ----------------------------------------------------
        # A. SEMANTIC SEARCH
        # ----------------------------------------------------

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True
        )[0]

        semantic_scores = (
            self.embeddings @ query_embedding
        )

        semantic_ranking = np.argsort(
            semantic_scores
        )[::-1]

        # ----------------------------------------------------
        # B. BM25 KEYWORD SEARCH
        # ----------------------------------------------------

        query_tokens = self.tokenize(query)

        bm25_scores = self.bm25.get_scores(
            query_tokens
        )

        bm25_ranking = np.argsort(
            bm25_scores
        )[::-1]

        # ----------------------------------------------------
        # C. RECIPROCAL RANK FUSION
        # ----------------------------------------------------

        RRF_K = 60
        CANDIDATE_COUNT = 100

        rrf_scores = {}

        # Semantic ranking contribution
        for rank, index in enumerate(
            semantic_ranking[:CANDIDATE_COUNT],
            start=1
        ):

            index = int(index)

            rrf_scores[index] = (
                rrf_scores.get(index, 0)
                + 1 / (RRF_K + rank)
            )

        # BM25 ranking contribution
        for rank, index in enumerate(
            bm25_ranking[:CANDIDATE_COUNT],
            start=1
        ):

            index = int(index)

            rrf_scores[index] = (
                rrf_scores.get(index, 0)
                + 1 / (RRF_K + rank)
            )

        # ----------------------------------------------------
        # D. CONTENT-TYPE PREFERENCE
        # ----------------------------------------------------

        adjusted_scores = {}

        for index, score in rrf_scores.items():

            chunk_type = self.chunks[index].get(
                "content_type",
                "unknown"
            )

            multiplier = 1.0

            # Concept explanation mode
            if mode == "concept":

                if chunk_type == "concept":
                    multiplier = 1.15

                elif chunk_type == "summary":
                    multiplier = 1.05

                elif chunk_type == "exercise":
                    multiplier = 0.85

            # Practice exercise mode
            elif mode == "exercise":

                if chunk_type == "exercise":
                    multiplier = 1.20

                elif chunk_type == "concept":
                    multiplier = 0.85

            # All mode: no preference
            elif mode == "all":
                multiplier = 1.0

            adjusted_scores[index] = (
                score * multiplier
            )

        # ----------------------------------------------------
        # E. FINAL RANKING
        # ----------------------------------------------------

        ranked = sorted(
            adjusted_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        # ----------------------------------------------------
        # F. PAGE-AWARE DEDUPLICATION
        # ----------------------------------------------------

        results = []
        seen_pages = set()

        for index, score in ranked:

            chunk = self.chunks[index]
            if mode == "concept" and chunk.get("content_type") == "exercise" in {
                "exercise",
                "reference"
            }:
                 continue

            page_key = (
                chunk["source_pdf"],
                chunk["source_page"]
            )

            # Skip additional chunks from the same PDF page
            if page_key in seen_pages:
                continue

            seen_pages.add(page_key)

            results.append({

                "chunk_id": chunk["chunk_id"],

                "source_type": "textbook",

                "source_pdf": chunk["source_pdf"],

                "subject": "Operating Systems",

                "chapter_id": chunk["chapter_id"],

                "chapter_number": chunk["chapter_number"],

                "chapter": chunk["chapter_title"],

                "page": chunk["source_page"],

                "content_type": chunk.get(
                    "content_type",
                    "unknown"
                ),

                "rrf_score": float(score),

                "semantic_similarity": float(
                    semantic_scores[index]
                ),

                "bm25_score": float(
                    bm25_scores[index]
                ),

                "text": chunk["text"]

            })

            # Stop once enough unique pages are collected
            if len(results) >= top_k:
                break

        return results


# ============================================================
# 5. INTERACTIVE SEARCH
# ============================================================

def main():

    search_engine = HybridOSSearch()

    print("\n" + "=" * 65)
    print("       GATE-RAG AI TUTOR: OS TEXTBOOK SEARCH")
    print("=" * 65)

    print("\nAvailable search modes:")
    print("1. Concept  - Textbook explanations")
    print("2. Exercise - Practice questions")
    print("3. All      - All textbook content")

    mode_choice = input(
        "\nSelect mode (1/2/3) [default: 1]: "
    ).strip()

    mode_mapping = {
        "1": "concept",
        "2": "exercise",
        "3": "all"
    }

    mode = mode_mapping.get(
        mode_choice or "1",
        "concept"
    )

    print(f"\nSelected mode: {mode}")
    print("Type 'exit' to quit.\n")

    # --------------------------------------------------------
    # SEARCH LOOP
    # --------------------------------------------------------

    while True:

        query = input(
            "\nAsk an OS question: "
        ).strip()

        if query.lower() in ["exit", "quit"]:
            print("\nExiting OS search.")
            break

        if not query:
            continue

        results = search_engine.search(
            query=query,
            top_k=5,
            mode=mode
        )

        print("\n" + "=" * 65)

        print("QUERY:", query)
        print("SEARCH MODE:", mode)

        print("=" * 65)

        if not results:
            print("No results found.")
            continue

        for rank, result in enumerate(
            results,
            start=1
        ):

            print(f"\nRESULT {rank}")
            print("-" * 50)

            print(
                "Chunk ID:",
                result["chunk_id"]
            )

            print(
                "Chapter:",
                result["chapter"]
            )

            print(
                "PDF Page:",
                result["page"]
            )

            print(
                "Content Type:",
                result["content_type"]
            )

            print(
                "RRF Score:",
                round(result["rrf_score"], 5)
            )

            print(
                "Semantic Similarity:",
                round(
                    result["semantic_similarity"],
                    4
                )
            )

            print(
                "BM25 Score:",
                round(result["bm25_score"], 4)
            )

            print("\nRetrieved Text:")
            print(result["text"][:1200])

        print("\n" + "=" * 65)


# ============================================================
# 6. ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()