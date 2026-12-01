import pymupdf
from pathlib import Path

PDF_PATH = Path("data/raw/gate_wallah.pdf")
OUTPUT_DIR = Path("data/processed/question_images")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Question number -> PDF page numbers
QUESTION_PAGES = {
    2: [11],
    6: [12],
    13: [13],
    14: [13]
}

document = pymupdf.open(PDF_PATH)

for question_number, pages in QUESTION_PAGES.items():

    for page_number in pages:

        page = document[page_number - 1]

        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(2, 2),
            alpha=False
        )

        output_path = (
            OUTPUT_DIR /
            f"Q{question_number}_page{page_number}.png"
        )

        pix.save(str(output_path))

        print("Saved:", output_path)

document.close()

print("\nQuestion images exported successfully!")