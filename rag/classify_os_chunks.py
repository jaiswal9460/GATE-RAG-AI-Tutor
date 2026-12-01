import json
import re
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

BOOK_PATH = BASE_DIR / "data/processed/os_book.json"
CHUNKS_PATH = BASE_DIR / "data/retrieval/os_chunks.json"
OUTPUT_PATH = BASE_DIR / "data/retrieval/os_chunks_classified.json"
REGISTRY_PATH = BASE_DIR / "data/processed/os_chapter_registry.json"


def has_heading(text, heading):
    return bool(
        re.search(
            rf"(?im)^\s*{re.escape(heading)}\s*$",
            text
        )
    )


def classify_page(text):
    """
    Identify the dominant content type on a PDF page.
    """

    # Additional exercise pages often contain EX-n markers.
    if re.search(r"\bEX-\d+\b", text):
        return "exercise"

    if has_heading(text, "Programming Projects"):
        return "exercise"

    if has_heading(text, "Programming Problems"):
        return "exercise"

    if has_heading(text, "Practice Exercises"):
        return "exercise"

    if has_heading(text, "Exercises"):
        return "exercise"

    if has_heading(text, "Further Reading"):
        return "reference"

    if has_heading(text, "Bibliography"):
        return "reference"

    if re.search(
        r"(?m)^\s*\d+\.\d+\s*$\n\s*Summary\s*$",
        text
    ):
        return "summary"

    return "concept"


def main():

    with open(BOOK_PATH, encoding="utf-8") as f:
        pages = json.load(f)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)

    with open(REGISTRY_PATH, encoding="utf-8") as f:
        registry = json.load(f)

    page_types = {}

    # Classify all extracted PDF pages.
    for page in pages:
        page_number = page["page_number"]

        page_types[page_number] = classify_page(
            page["text"]
        )

    counts = Counter()

    # Transfer page labels to existing chunks.
    for chunk in chunks:

        page_number = chunk["source_page"]

        content_type = page_types.get(
            page_number,
            "concept"
        )

        chunk["content_type"] = content_type

        counts[content_type] += 1

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(
            chunks,
            f,
            indent=2,
            ensure_ascii=False
        )

    print("\n========== CLASSIFICATION RESULTS ==========")

    for content_type, count in sorted(counts.items()):
        print(f"{content_type}: {count}")

    print("\nTotal chunks:", len(chunks))
    print("Saved to:", OUTPUT_PATH)

    print("\n========== CHAPTER 9 VALIDATION ==========")

    for page_number in range(488, 500):

        print(
            f"PDF Page {page_number}: "
            f"{page_types.get(page_number, 'unknown')}"
        )

    print("\n========== PREVIOUSLY INCORRECT CHUNKS ==========")

    for chunk in chunks:

        if chunk["chunk_id"] in {
            "OS_0495_001",
            "OS_0555_002"
        }:

            print(
                chunk["chunk_id"],
                "->",
                chunk["content_type"]
            )


if __name__ == "__main__":
    main()