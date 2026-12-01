import pymupdf
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

PDF_PATH = BASE_DIR / "data/raw/operating_systems.pdf"


def inspect_chapters():

    with pymupdf.open(PDF_PATH) as pdf:

        print("\n========== POSSIBLE CHAPTER HEADINGS ==========\n")

        for page_index, page in enumerate(pdf):

            blocks = page.get_text("dict")["blocks"]

            large_text = []

            for block in blocks:

                if "lines" not in block:
                    continue

                for line in block["lines"]:

                    for span in line["spans"]:

                        text = span["text"].strip()
                        font_size = span["size"]

                        # Candidate large-font headings
                        if font_size >= 16 and len(text) >= 3:
                            large_text.append(text)

            if large_text:

                print(f"\nPDF Page: {page_index + 1}")

                for text in large_text[:8]:
                    print(" ", text)


if __name__ == "__main__":
    inspect_chapters()