import json
import numpy as np

from pathlib import Path
from sentence_transformers import SentenceTransformer


INPUT_PATH = Path("data/retrieval/retrieval_chunks.json")

OUTPUT_DIR = Path("data/retrieval")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_PATH = OUTPUT_DIR / "chunk_embeddings.npy"
METADATA_PATH = OUTPUT_DIR / "chunk_metadata.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def main():

    print("Loading retrieval chunks...")

    chunks = json.loads(
        INPUT_PATH.read_text(encoding="utf-8")
    )

    if not chunks:
        raise ValueError("No retrieval chunks found.")

    print("Total chunks:", len(chunks))

    texts = [chunk["text"] for chunk in chunks]

    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Generating chunk embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=16,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    if embeddings.shape[0] != len(chunks):
        raise ValueError("Embedding count mismatch.")

    if embeddings.shape[1] != 384:
        raise ValueError(
            f"Unexpected embedding dimension: {embeddings.shape[1]}"
        )

    metadata = []

    for chunk in chunks:
        metadata.append({
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "question_id": chunk["question_id"],
            "document_type": chunk["document_type"],
            "subject": chunk["subject"],
            "chapter": chunk["chapter"],
            "chunk_number": chunk["chunk_number"],
            "source_page": chunk["source_page"],
            "verification_status": chunk["verification_status"]
        })

    np.save(EMBEDDING_PATH, embeddings)

    METADATA_PATH.write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nCHUNK EMBEDDING REPORT")
    print("=" * 60)

    print("Total chunks:", len(chunks))
    print("Embedding shape:", embeddings.shape)
    print("Embedding model:", MODEL_NAME)

    print("\nSaved files:")
    print(EMBEDDING_PATH)
    print(METADATA_PATH)


if __name__ == "__main__":
    main()