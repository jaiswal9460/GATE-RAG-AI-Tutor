import json
from pathlib import Path

BASE = Path("data/processed")

questions = json.loads(
    (BASE / "all_questions.json").read_text(encoding="utf-8")
)

solutions = json.loads(
    (BASE / "all_solutions.json").read_text(encoding="utf-8")
)

question_map = {
    q["question_id"]: q for q in questions
}

empty_solutions = [
    s for s in solutions
    if not s["raw_solution_text"].strip()
]

print("=" * 75)
print("EMPTY SOLUTION INSPECTION")
print("=" * 75)

for s in empty_solutions:
    q = question_map[s["question_id"]]

    print("\n" + "=" * 75)
    print("Question ID:", s["question_id"])
    print("Subject:", q["subject"])
    print("Chapter:", q["chapter"])
    print("Question page:", q["question_page"])
    print(
        "Solution pages:",
        s["solution_page_start"],
        "-",
        s["solution_page_end"]
    )

    print("\nQUESTION:")
    print(q["raw_question_text"][:500])

    print("\nSolution heading answer:")
    print(s["solution_heading_answer"])

    print("\nStatus: NEEDS SOURCE PDF INSPECTION")

print("\nTotal empty solutions:", len(empty_solutions))