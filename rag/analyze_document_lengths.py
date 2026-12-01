import json
from collections import Counter
from pathlib import Path

from sentence_transformers import SentenceTransformer

INPUT_PATH = Path("data/retrieval/retrieval_documents.json")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

documents = json.loads(
    INPUT_PATH.read_text(encoding="utf-8")
)

print("Loading tokenizer...")
model = SentenceTransformer(MODEL_NAME)
tokenizer = model.tokenizer

max_tokens = model.max_seq_length

print("Model maximum sequence length:", max_tokens)

lengths = []
long_documents = []

for doc in documents:

    tokens = tokenizer(
        doc["text"],
        add_special_tokens=True,
        truncation=False
    )

    token_count = len(tokens["input_ids"])

    lengths.append(token_count)

    if token_count > max_tokens:
        long_documents.append({
            "document_id": doc["document_id"],
            "question_id": doc["question_id"],
            "document_type": doc["document_type"],
            "token_count": token_count
        })

print("\nDOCUMENT LENGTH REPORT")
print("=" * 60)

print("Total documents:", len(documents))
print("Maximum supported tokens:", max_tokens)
print("Maximum document tokens:", max(lengths))
print("Average document tokens:", round(sum(lengths) / len(lengths), 2))

print("Documents exceeding model limit:", len(long_documents))

print("\nLong documents by type:")
print(Counter(d["document_type"] for d in long_documents))

print("\nTop 10 longest documents:")

for item in sorted(
    long_documents,
    key=lambda x: x["token_count"],
    reverse=True
)[:10]:

    print(
        item["document_id"],
        "| Tokens:",
        item["token_count"]
    )

output = Path("data/retrieval/long_documents.json")

output.write_text(
    json.dumps(long_documents, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\nSaved:", output)