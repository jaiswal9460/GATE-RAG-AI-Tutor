import json
import re
from pathlib import Path

INPUT_FILE = Path("data/processed/gate_wallah.json")
OUTPUT_FILE = Path("data/processed/dbms_answers.json")

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    pages = json.load(f)

# PDF page 14 contains the first chapter's answer key
text = pages[13]["text"]

# The answer key ends before the detailed explanation of Q1.
# Find the first sequence of answers 1–14.
pattern = re.compile(
    r"(?m)^[ \t]*(\d{1,2})\.[ \t\r\n]*"
    r"\(([a-dA-D]|-?\d+(?:\s+to\s+-?\d+)?)\)"
)

matches = list(pattern.finditer(text))

answers = {}

expected_number = 1

for match in matches:

    question_number = int(match.group(1))

    if question_number == expected_number:

        answers[str(question_number)] = match.group(2).strip()

        expected_number += 1

    if expected_number == 15:
        break

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(answers, f, indent=2)

print("Total answers extracted:", len(answers))
print(json.dumps(answers, indent=2))
print("\nSaved:", OUTPUT_FILE)