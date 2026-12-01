import json
from pathlib import Path
import pymupdf

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

PDF_PATH = BASE_DIR / "data/raw/operating_systems.pdf"
OUTPUT_PATH = BASE_DIR / "data/processed/os_book.json"


def extract_os_book():

    if not PDF_PATH.exists():
        print(f"ERROR: PDF not found: {PDF_PATH}")
        return

    pages = []

    with pymupdf.open(PDF_PATH) as pdf:

        total_pages = len(pdf)
        print(f"Total PDF pages: {total_pages}")

        for page_index, page in enumerate(pdf):

            text = page.get_text("text")

            pages.append({
                "page_number": page_index + 1,
                "text": text.strip()
            })

            if (page_index + 1) % 50 == 0:
                print(f"Processed {page_index + 1}/{total_pages} pages")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            pages,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\nExtraction completed!")
    print(f"Total pages extracted: {len(pages)}")
    print(f"Saved to: {OUTPUT_PATH}")

    empty_pages = sum(
        1 for page in pages if not page["text"]
    )

    print(f"Pages without extracted text: {empty_pages}")


if __name__ == "__main__":
    extract_os_book()