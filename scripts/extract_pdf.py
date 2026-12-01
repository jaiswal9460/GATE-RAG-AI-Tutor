import pymupdf
import json
from pathlib import Path

RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

pdf_files = [
    "gate_wallah.pdf",
    "filter1_volume2.pdf"
]

for pdf_name in pdf_files:

    pdf_path = RAW_DIR / pdf_name

    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        continue

    print(f"\nProcessing: {pdf_name}")

    document = pymupdf.open(pdf_path)

    pages = []

    for page_number, page in enumerate(document):

        text = page.get_text("text")

        pages.append({
            "source": pdf_name,
            "page_number": page_number + 1,
            "text": text
        })

    output_file = OUTPUT_DIR / f"{pdf_path.stem}.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=2, ensure_ascii=False)

    print(f"Total pages: {len(document)}")
    print(f"Saved: {output_file}")

    document.close()

print("\nPDF extraction completed!")