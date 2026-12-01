import json
from pathlib import Path
from collections import Counter

from sentence_transformers import SentenceTransformer


INPUT_PATH = Path("data/retrieval/retrieval_documents.json")
OUTPUT_PATH = Path("data/retrieval/retrieval_chunks.json")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 200
CHUNK_OVERLAP = 40


print("Loading tokenizer...")

model = SentenceTransformer(MODEL_NAME)
tokenizer = model.tokenizer

max_tokens = model.max_seq_length

if CHUNK_SIZE > max_tokens:
    raise ValueError(
        f"Chunk size {CHUNK_SIZE} exceeds model limit {max_tokens}"
    )

documents = json.loads(
    INPUT_PATH.read_text(encoding="utf-8")
)

chunks = []


def split_into_chunks(document):

    text = document["text"]

    # Tokenize without special tokens.
    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False,
        truncation=False
    )

    # Reserve space for special tokens.
    special_tokens = tokenizer.num_special_tokens_to_add(
        pair=False
    )

    content_limit = CHUNK_SIZE - special_tokens

    if content_limit <= CHUNK_OVERLAP:
        raise ValueError("Invalid chunk configuration.")

    result = []

    start = 0
    chunk_number = 1

    while start < len(token_ids):

        end = min(
            start + content_limit,
            len(token_ids)
        )

        chunk_ids = token_ids[start:end]

        chunk_text = tokenizer.decode(
            chunk_ids,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False
        )

        result.append({
            "chunk_id": (
                f"{document['document_id']}_CHUNK{chunk_number}"
            ),
            "document_id": document["document_id"],
            "question_id": document["question_id"],
            "document_type": document["document_type"],
            "subject": document["subject"],
            "chapter": document["chapter"],
            "chapter_id": document["chapter_id"],
            "year": document["year"],
            "source_page": document["source_page"],
            "verification_status": document["verification_status"],
            "chunk_number": chunk_number,
            "token_start": start,
            "token_end": end,
            "text": chunk_text
        })

        if end == len(token_ids):
            break

        start = end - CHUNK_OVERLAP
        chunk_number += 1

    return result


for document in documents:
    chunks.extend(
        split_into_chunks(document)
    )


# Verify that no chunk exceeds the model's token limit.
# This checks the actual text that will be embedded.
long_chunks = []

for chunk in chunks:

    token_count = len(
        tokenizer.encode(
            chunk["text"],
            add_special_tokens=True,
            truncation=False
        )
    )

    chunk["token_count"] = token_count

    if token_count > max_tokens:
        long_chunks.append(
            (chunk["chunk_id"], token_count)
        )


if long_chunks:
    raise ValueError(
        f"Found {len(long_chunks)} oversized chunks: "
        f"{long_chunks[:5]}"
    )


OUTPUT_PATH.write_text(
    json.dumps(
        chunks,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)


print("\nCHUNKING REPORT")
print("=" * 60)

print("Original documents:", len(documents))
print("Total chunks:", len(chunks))

print("\nChunks by type:")
print(Counter(c["document_type"] for c in chunks))

print("\nMaximum chunk tokens:", max(c["token_count"] for c in chunks))

print("Chunks exceeding model limit:", len(long_chunks))

print("\nSaved:", OUTPUT_PATH)