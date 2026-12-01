import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from rank_bm25 import BM25Okapi


SAMPLE_PATH = Path(__file__).with_name("sample_knowledge.json")
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen2.5:3b"


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def load_documents():
    with SAMPLE_PATH.open(encoding="utf-8") as sample_file:
        documents = json.load(sample_file)

    if not isinstance(documents, list) or not documents:
        raise ValueError(f"Expected a non-empty list in {SAMPLE_PATH}")

    required_fields = {"id", "topic", "source", "text"}
    for index, document in enumerate(documents):
        if not isinstance(document, dict) or not required_fields.issubset(document):
            raise ValueError(f"Sample document {index} is missing required fields")

    return documents


def retrieve(question, documents, top_k=3):
    query_tokens = tokenize(question)
    if not query_tokens:
        return []

    corpus = [tokenize(document["text"]) for document in documents]
    search = BM25Okapi(corpus)
    scores = search.get_scores(query_tokens)
    ranked_indexes = sorted(
        range(len(documents)),
        key=lambda index: scores[index],
        reverse=True,
    )

    return [
        documents[index]
        for index in ranked_indexes[:top_k]
        if scores[index] > 0
    ]


def generate_answer(question, evidence, ollama_url, model):
    evidence_text = "\n\n".join(
        f"[{item['id']}] {item['text']}" for item in evidence
    )
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Answer using only the supplied synthetic evidence. "
                    "Cite evidence IDs in square brackets. If it is insufficient, "
                    "say so instead of guessing."
                ),
            },
            {
                "role": "user",
                "content": f"Question: {question}\n\nEvidence:\n{evidence_text}",
            },
        ],
    }
    request = urllib.request.Request(
        ollama_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not reach Ollama at {ollama_url}; start Ollama or use "
            "--retrieval-only. Details: {error}"
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Ollama returned invalid JSON: {error}") from error

    try:
        answer = result["message"]["content"]
    except (KeyError, TypeError) as error:
        raise RuntimeError("Ollama response did not contain message.content") from error

    if not isinstance(answer, str):
        raise RuntimeError("Ollama response message.content was not text")

    return answer


def answer_question(question, documents, args):
    evidence = retrieve(question, documents)
    if not evidence:
        print("No matching synthetic evidence found. Try a question about processes,")
        print("CPU scheduling, virtual memory, deadlock, or threads.")
        return 0

    print("\nRetrieved synthetic evidence:")
    for item in evidence:
        print(f"- [{item['id']}] {item['topic']} — {item['text']}")

    if args.retrieval_only:
        return 0

    answer = generate_answer(question, evidence, args.ollama_url, args.model)
    print("\nTutor answer:")
    print(answer)
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Try the tutor with an original synthetic knowledge base."
    )
    parser.add_argument(
        "question",
        nargs="?",
        help="Question to ask; omit it for interactive mode.",
    )
    parser.add_argument(
        "--retrieval-only",
        action="store_true",
        help="Show retrieved evidence without calling Ollama.",
    )
    parser.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()

    documents = load_documents()
    if args.question:
        try:
            return answer_question(args.question, documents, args)
        except RuntimeError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1

    print("Synthetic-data tutor demo. Type 'exit' to quit.")
    while True:
        question = input("\nAsk a question: ").strip()
        if question.lower() in {"exit", "quit"}:
            return 0
        if not question:
            continue
        try:
            answer_question(question, documents, args)
        except RuntimeError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1) from error
