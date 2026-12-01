import json
import fitz
from pathlib import Path

BASE = Path("data/processed")
PDF_PATH = Path("data/raw/gate_wallah.pdf")
OUTPUT_DIR = Path("data/processed/visual_solutions")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

solutions = json.loads(
    (BASE / "all_solutions.json").read_text(encoding="utf-8")
)

empty_solutions = [
    s for s in solutions
    if not s["raw_solution_text"].strip()
]

pdf = fitz.open(PDF_PATH)

manifest = []

for solution in empty_solutions:
    qid = solution["question_id"]

    start_page = solution["solution_page_start"]
    end_page = solution["solution_page_end"]

    image_paths = []

    for page_number in range(start_page, end_page + 1):
        page = pdf[page_number - 1]

        pix = page.get_pixmap(
            matrix=fitz.Matrix(2, 2),
            alpha=False
        )

        output_path = OUTPUT_DIR / (
            f"{qid}_page_{page_number}.png"
        )

        pix.save(str(output_path))
        image_paths.append(str(output_path))

    manifest.append({
        "question_id": qid,
        "source_pdf": "gate_wallah.pdf",
        "solution_pages": [start_page, end_page],
        "image_paths": image_paths,
        "verification_status": "needs_visual_review"
    })

pdf.close()

manifest_path = BASE / "visual_solution_manifest.json"

manifest_path.write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Empty solutions:", len(empty_solutions))
print("Visual records:", len(manifest))
print("Saved:", manifest_path)