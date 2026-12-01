import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = BASE_DIR / "data/processed/os_book.json"
REPORT_PATH = BASE_DIR / "data/processed/os_extraction_report.json"


def main():

    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        pages = json.load(f)

    empty_pages = []
    short_pages = []
    total_words = 0

    for page in pages:

        page_number = page["page_number"]
        text = page["text"].strip()

        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)

        total_words += word_count

        if word_count == 0:
            empty_pages.append(page_number)

        elif word_count < 30:
            short_pages.append({
                "page": page_number,
                "words": word_count,
                "preview": text[:150]
            })

    report = {
        "total_pages": len(pages),
        "total_words": total_words,
        "empty_pages": empty_pages,
        "short_pages": short_pages
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n========== OS EXTRACTION REPORT ==========")

    print("Total pages:", len(pages))
    print("Total words:", total_words)

    print("\nEmpty pages:", len(empty_pages))
    print("Page numbers:", empty_pages)

    print("\nShort pages (<30 words):", len(short_pages))

    print("\n========== SAMPLE TEXT ==========")

    # Print first 3 substantial pages
    shown = 0

    for page in pages:

        text = page["text"].strip()

        if len(text.split()) > 100:

            print(f"\nPDF PAGE {page['page_number']}")
            print("-" * 50)
            print(text[:1200])

            shown += 1

        if shown == 3:
            break

    print("\nReport saved to:", REPORT_PATH)


if __name__ == "__main__":
    main()