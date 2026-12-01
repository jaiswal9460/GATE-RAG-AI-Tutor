import json
import re
import sqlite3

JSON_PATH = "data/processed/gate_wallah.json"
DB_PATH = "data/questions.db"

with open(JSON_PATH, "r", encoding="utf-8") as f:
    pages = json.load(f)

# Pages containing detailed solutions
solution_pages = pages[13:17]  # PDF pages 14–17

# The answer-key list occupies the beginning of page 14.
# Detailed solutions begin at the SECOND occurrence of Q1.
page14 = solution_pages[0]["text"]

q1_pattern = re.compile(
    r"(?m)^[ \t]*1\.[ \t\r\n]*\(a\)"
)

q1_matches = list(q1_pattern.finditer(page14))

if len(q1_matches) < 2:
    raise ValueError(
        "Could not distinguish answer key from detailed solutions."
    )

# Skip answer key; start from detailed Q1
combined_text = page14[q1_matches[1].start():]

# Append pages 15, 16 and 17
for page in solution_pages[1:]:
    combined_text += "\n" + page["text"]

# Detect solution headings:
# 1. (a)
# 2. (19 to 19)
# 3. (b)
# etc.
solution_pattern = re.compile(
    r"(?m)^[ \t]*(\d{1,2})\."
    r"[ \t\r\n]*"
    r"\(([a-dA-D]|-?\d+\s+to\s+-?\d+)\)"
)

matches = list(solution_pattern.finditer(combined_text))

print("Solution headings detected:", len(matches))

solutions = {}

for i, match in enumerate(matches):

    question_number = int(match.group(1))

    start = match.end()

    if i + 1 < len(matches):
        end = matches[i + 1].start()
    else:
        end = len(combined_text)

    solution_text = combined_text[start:end].strip()

    # Remove recurring PDF headers
    solution_text = re.sub(
        r"GATE Wallah CS & IT Topic wise PYQs",
        "",
        solution_text
    )

    solution_text = re.sub(
        r"Database Management System|Database Design and ER Model",
        "",
        solution_text
    )

    # Remove printed page labels
    solution_text = re.sub(
        r"(?m)^\s*1\.[4-7]\s*$",
        "",
        solution_text
    )

    # Remove end-of-chapter symbol
    solution_text = solution_text.replace("❑❑❑", "").strip()

    solutions[question_number] = solution_text

# Validate all 14 solutions
expected = set(range(1, 15))
found = set(solutions.keys())

if found != expected or len(matches) != 14:
    raise ValueError(
        f"Expected 14 solutions, found {len(matches)} headings. "
        f"Missing: {sorted(expected - found)}"
    )

# Save extracted solutions for inspection
with open(
    "data/processed/dbms_solutions.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(solutions, f, indent=2, ensure_ascii=False)

print("Saved: data/processed/dbms_solutions.json")

# Update SQLite
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(questions)")
columns = {row[1] for row in cursor.fetchall()}

if "solution_text" not in columns:
    cursor.execute(
        "ALTER TABLE questions ADD COLUMN solution_text TEXT"
    )

if "solution_start_page" not in columns:
    cursor.execute(
        "ALTER TABLE questions ADD COLUMN solution_start_page INTEGER"
    )

if "solution_end_page" not in columns:
    cursor.execute(
        "ALTER TABLE questions ADD COLUMN solution_end_page INTEGER"
    )

# Known page mapping from inspected PDF
page_ranges = {
    1: (14, 14),
    2: (14, 14),
    3: (14, 14),
    4: (14, 14),
    5: (15, 15),
    6: (15, 15),
    7: (15, 15),
    8: (16, 16),
    9: (16, 16),
    10: (16, 16),
    11: (16, 17),
    12: (17, 17),
    13: (17, 17),
    14: (17, 17)
}

for number, solution in solutions.items():

    start_page, end_page = page_ranges[number]

    cursor.execute("""
        UPDATE questions
        SET solution_text = ?,
            solution_start_page = ?,
            solution_end_page = ?
        WHERE question_id = ?
    """, (
        solution,
        start_page,
        end_page,
        f"GW_DBMS_CH1_Q{number}"
    ))

conn.commit()
conn.close()

print("\nSuccessfully stored 14 solutions in SQLite!")

for number in sorted(solutions):
    print(
        f"Q{number}: {len(solutions[number])} characters"
    )