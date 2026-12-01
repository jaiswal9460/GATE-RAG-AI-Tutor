import pymupdf
import json
from pathlib import Path

RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed/layout")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PDF_FILES = [
    "gate_wallah.pdf",
    "filter1_volume2.pdf"
]

for pdf_name in PDF_FILES:

    pdf_path = RAW_DIR / pdf_name

    print(f"\nProcessing: {pdf_name}")

    document = pymupdf.open(pdf_path)

    pages_data = []

    for page_index, page in enumerate(document):

        page_dict = page.get_text("dict")

        blocks_data = []

        for block in page_dict["blocks"]:

            if block["type"] != 0:
                continue

            lines_data = []

            for line in block.get("lines", []):

                spans_data = []

                for span in line.get("spans", []):

                    spans_data.append({
                        "text": span["text"],
                        "font": span["font"],
                        "size": span["size"],
                        "bbox": span["bbox"]
                    })

                lines_data.append({
                    "spans": spans_data
                })

            blocks_data.append({
                "bbox": block["bbox"],
                "lines": lines_data
            })

        pages_data.append({
            "page_number": page_index + 1,
            "width": page.rect.width,
            "height": page.rect.height,
            "text": page.get_text("text"),
            "image_count": len(page.get_images(full=True)),
            "blocks": blocks_data
        })

    output_path = OUTPUT_DIR / f"{pdf_path.stem}_layout.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            pages_data,
            f,
            ensure_ascii=False
        )

    print(f"Total pages: {len(document)}")
    print(f"Saved: {output_path}")

    document.close()

print("\nLayout extraction completed!")