import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_PATH = BASE_DIR / "data/retrieval/os_chunks.json"
EMBEDDINGS_PATH = BASE_DIR / "data/retrieval/os_embeddings.npy"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class OSBookSearch:

    def __init__(self):

        print("Loading OS textbook knowledge base...")

        with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
            self.chunks = json.load(f)

        self.embeddings = np.load(EMBEDDINGS_PATH)

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        if len(self.chunks) != len(self.embeddings):
            raise ValueError(
                "Chunk count and embedding count do not match."
            )

        print(f"Loaded {len(self.chunks)} OS chunks.")

    def search(self, query, top_k=5):

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True
        )[0]

        # Embeddings were normalized during generation.
        similarities = self.embeddings @ query_embedding

        top_k = min(top_k, len(self.chunks))

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []

        for index in top_indices:

            chunk = self.chunks[int(index)]

            results.append({
                "chunk_id": chunk["chunk_id"],
                "chapter": chunk["chapter_title"],
                "chapter_number": chunk["chapter_number"],
                "page": chunk["source_page"],
                "score": float(similarities[index]),
                "text": chunk["text"]
            })

        return results


def main():

    search_engine = OSBookSearch()

    print("\nOS Textbook Semantic Search")
    print("Type 'exit' to quit.\n")

    while True:

        query = input("Ask an OS question: ").strip()

        if query.lower() in ["exit", "quit"]:
            break

        if not query:
            continue

        results = search_engine.search(query, top_k=5)

        print("\n" + "=" * 65)

        for rank, result in enumerate(results, start=1):

            print(f"\nRESULT {rank}")
            print("-" * 50)

            print("Chapter:", result["chapter"])
            print("PDF Page:", result["page"])
            print("Similarity:", round(result["score"], 4))

            print("\nRetrieved Text:")
            print(result["text"][:800])

        print("\n" + "=" * 65)


if __name__ == "__main__":
    main()