import sqlite3
import json

conn = sqlite3.connect("data/questions.db")
cursor = conn.cursor()

cursor.execute("""
SELECT
    question_number,
    question_type,
    clean_question,
    options_json
FROM questions
ORDER BY question_number
""")

for number, qtype, question, options_json in cursor.fetchall():

    options = json.loads(options_json or "{}")

    print("\n" + "=" * 60)
    print(f"QUESTION {number} | {qtype}")
    print("=" * 60)

    print("Question:", question[:200])

    print("Options found:", len(options))

    for key, value in options.items():
        print(f"({key}) {value[:100]}")

conn.close()