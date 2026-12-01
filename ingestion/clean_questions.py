import sqlite3
import re
import json

DB_PATH = "data/questions.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Add new columns if they don't already exist
cursor.execute("PRAGMA table_info(questions)")
existing_columns = {
    row[1] for row in cursor.fetchall()
}

if "clean_question" not in existing_columns:
    cursor.execute("""
        ALTER TABLE questions
        ADD COLUMN clean_question TEXT
    """)

if "requires_visual" not in existing_columns:
    cursor.execute("""
        ALTER TABLE questions
        ADD COLUMN requires_visual INTEGER DEFAULT 0
    """)

TOPIC_HEADINGS = [
    "Key Concepts",
    "Foreign Key Concepts",
    "ER Model Concept",
    "ER Model Concept and Conversion of ER Model to RDBMS"
]

def normalize_text(text):

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)

    # Remove standalone topic headings, including headings
    # split across multiple lines.
    text = re.sub(
        r"\nER Model Concept and Conversion of\s*\n?"
        r"ER Model to RDBMS\s*(?=\n|$)",
        "\n",
        text,
        flags=re.IGNORECASE
    )

    for heading in TOPIC_HEADINGS:
        text = re.sub(
            rf"(?m)^\s*{re.escape(heading)}\s*$",
            "",
            text,
            flags=re.IGNORECASE
        )

    text = text.replace("❑❑❑", "")

    return text.strip()

def extract_options(text):
    """Separate MCQ options from question statement."""

    # Match option labels at the beginning of a line.
    pattern = re.compile(
        r"(?m)^\s*\(([a-dA-D])\)\s*"
    )

    matches = list(pattern.finditer(text))

    if len(matches) != 4:
        return normalize_text(text), {}

    options = {}

    question_text = text[:matches[0].start()]

    for i, match in enumerate(matches):

        start = match.end()

        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(text)

        options[match.group(1).lower()] = normalize_text(
            text[start:end]
        )

    return normalize_text(question_text), options


cursor.execute("""
SELECT question_id, question_type, question_text
FROM questions
""")

questions = cursor.fetchall()


visual_question_numbers = {2, 6, 13, 14}

for question_id, question_type, raw_text in questions:

    if question_type == "MCQ":
        clean_question, options = extract_options(raw_text)
    else:
        clean_question = normalize_text(raw_text)
        options = {}

    question_number = int(question_id.split("_Q")[-1])

    requires_visual = int(
        question_number in visual_question_numbers
    )

    cursor.execute("""
        UPDATE questions
        SET clean_question = ?,
            options_json = ?,
            requires_visual = ?
        WHERE question_id = ?
    """, (
        clean_question,
        json.dumps(options, ensure_ascii=False),
        requires_visual,
        question_id
    ))

conn.commit()
    

   


print("Processed questions:", len(questions))

# Display Q1
cursor.execute("""
SELECT clean_question, options_json
FROM questions
WHERE question_id = 'GW_DBMS_CH1_Q1'
""")

row = cursor.fetchone()

print("\nCLEAN QUESTION:")
print(row[0])

print("\nOPTIONS:")
print(json.dumps(json.loads(row[1]), indent=2))

conn.close()