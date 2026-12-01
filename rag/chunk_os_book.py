import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

BOOK_PATH = BASE_DIR / "data/processed/os_book.json"
REGISTRY_PATH = BASE_DIR / "data/processed/os_chapter_registry.json"
OUTPUT_PATH = BASE_DIR / "data/retrieval/os_chunks.json"

CHUNK_SIZE = 180
CHUNK_OVERLAP = 40


def clean_text(text):
    # Join words broken by PDF line wrapping.
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)

    # Normalize whitespace.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def split_into_chunks(text):
    words = text.split()

    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(words), step):
        chunk_words = words[start:start + CHUNK_SIZE]

        if not chunk_words:
            break

        chunks.append(" ".join(chunk_words))

        if start + CHUNK_SIZE >= len(words):
            break

    return chunks


def find_chapter(page_number, registry):
    for chapter in registry:
        if chapter["start_page"] <= page_number <= chapter["end_page"]:
            return chapter

    return None


def main():
    with open(BOOK_PATH, "r", encoding="utf-8") as f:
        pages = json.load(f)

    with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
        registry = json.load(f)

    all_chunks = []

    for page in pages:
        page_number = page["page_number"]
        chapter = find_chapter(page_number, registry)

        # Skip preface, contents, part dividers, and appendices.
        if chapter is None:
            continue

        text = clean_text(page["text"])

        if not text:
            continue

        page_chunks = split_into_chunks(text)

        for index, chunk_text in enumerate(page_chunks):
            all_chunks.append({
                "chunk_id": f"OS_{page_number:04d}_{index:03d}",
                "source_type": "textbook",
                "source_pdf": "operating_systems.pdf",
                "subject": "Operating Systems",
                "chapter_id": chapter["chapter_id"],
                "chapter_number": chapter["chapter_number"],
                "chapter_title": chapter["chapter_title"],
                "source_page": page_number,
                "chunk_number": index,
                "text": chunk_text,
                "word_count": len(chunk_text.split())
            })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, indent=2, ensure_ascii=False)

    print("\n========== OS CHUNKING COMPLETED ==========")
    print("Total chunks:", len(all_chunks))
    print("Output:", OUTPUT_PATH)

    print("\n========== SAMPLE CHUNK ==========")

    if all_chunks:
        sample = all_chunks[0]

        print("Chunk ID:", sample["chunk_id"])
        print("Chapter:", sample["chapter_title"])
        print("PDF Page:", sample["source_page"])
        print("Words:", sample["word_count"])
        print("\nText:\n", sample["text"][:1000])


if __name__ == "__main__":
    main()