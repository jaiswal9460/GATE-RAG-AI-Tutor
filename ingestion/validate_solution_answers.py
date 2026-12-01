import json
import re
from pathlib import Path
from decimal import Decimal, InvalidOperation
from collections import Counter

BASE = Path("data/processed")

ANSWERS_FILE = BASE / "all_answers.json"
SOLUTIONS_FILE = BASE / "all_solutions.json"

OUTPUT_FILE = BASE / "solution_answer_validation.json"

answers = json.loads(
    ANSWERS_FILE.read_text(encoding="utf-8")
)

solutions = json.loads(
    SOLUTIONS_FILE.read_text(encoding="utf-8")
)

answer_map = {
    a["question_id"]: a
    for a in answers
}


def normalize_text(value):
    value = value.lower().strip()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r",\s*or\s*", " or ", value)
    return value


def parse_decimal(value):
    try:
        return Decimal(value.strip())
    except InvalidOperation:
        return None


def numeric_equivalent(key, heading):
    """
    Supports:
      12 to 12 vs 12
      8.2 to 8.3 vs 8.25
      3 to 3 vs 3.0

    Does not silently remove units or reinterpret answers.
    """

    range_match = re.fullmatch(
        r"\s*(-?\d+(?:\.\d+)?)\s+to\s+"
        r"(-?\d+(?:\.\d+)?)\s*",
        key,
        flags=re.IGNORECASE
    )

    if range_match:
        lower = parse_decimal(range_match.group(1))
        upper = parse_decimal(range_match.group(2))
        value = parse_decimal(heading)

        if None not in (lower, upper, value):
            return lower <= value <= upper

    key_value = parse_decimal(key)
    heading_value = parse_decimal(heading)

    if key_value is not None and heading_value is not None:
        return key_value == heading_value

    return False


results = []

for solution in solutions:
    qid = solution["question_id"]

    answer = answer_map.get(qid)

    if answer is None:
        status = "missing_answer"
        key = None

    else:
        key = answer["raw_answer"]
        heading = solution["solution_heading_answer"]

        if normalize_text(key) == normalize_text(heading):
            status = "exact_match"

        elif numeric_equivalent(key, heading):
            status = "numeric_equivalent"

        else:
            status = "needs_review"

    results.append({
        "question_id": qid,
        "answer_key": key,
        "solution_heading": solution[
            "solution_heading_answer"
        ],
        "validation_status": status,
        "verification_status": "pending"
    })


OUTPUT_FILE.write_text(
    json.dumps(
        results,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

counts = Counter(
    r["validation_status"]
    for r in results
)

print("=" * 65)
print("SOLUTION-ANSWER VALIDATION REPORT")
print("=" * 65)

print("Total records:", len(results))

for status, count in counts.items():
    print(f"{status}: {count}")

print("\nRecords requiring review:")

for record in results:
    if record["validation_status"] == "needs_review":
        print(
            record["question_id"],
            "| KEY:", record["answer_key"],
            "| SOLUTION:", record["solution_heading"]
        )

print("\nSaved:", OUTPUT_FILE)