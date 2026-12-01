import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_PATH = BASE_DIR / "data/retrieval/os_chunks.json"
EMBEDDINGS_PATH = BASE_DIR / "data/retrieval/os_embeddings.npy"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def main():

    with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    if not chunks:
        raise ValueError("No OS chunks found.")

    texts = [chunk["text"] for chunk in chunks]

    print("Loading embedding model:", MODEL_NAME)

    model = SentenceTransformer(MODEL_NAME, device="cpu")

    print("Total OS chunks:", len(texts))
    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    embeddings = embeddings.astype(np.float32)

    np.save(EMBEDDINGS_PATH, embeddings)

    print("\n========== EMBEDDINGS COMPLETED ==========")
    print("Embedding shape:", embeddings.shape)
    print("Saved to:", EMBEDDINGS_PATH)

    print("\nFirst chunk:")
    print("ID:", chunks[0]["chunk_id"])
    print("Chapter:", chunks[0]["chapter_title"])


if __name__ == "__main__":
    main()