import json
from pathlib import Path

BASE = Path("data/processed")

manifest_path = BASE / "visual_solution_manifest.json"

manifest = json.loads(
    manifest_path.read_text(encoding="utf-8")
)

review = []

for item in manifest:
    review.append({
        "question_id": item["question_id"],
        "image_paths": item["image_paths"],
        "visual_content_type": "pending",
        "verified": False,
        "review_notes": ""
    })

output = BASE / "visual_solution_review.json"

output.write_text(
    json.dumps(review, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Total visual records:", len(review))
print("Saved:", output)