import sqlite3

conn = sqlite3.connect("data/questions.db")
conn.row_factory = sqlite3.Row

cursor = conn.cursor()

cursor.execute("""
SELECT *
FROM questions
WHERE year = 2023
AND subject = 'DBMS'
""")

questions = cursor.fetchall()

for q in questions:
    print("\nQuestion ID:", q["question_id"])
    print("Year:", q["year"])
    print("Question:", q["question_text"])
    print("Correct Answer:", q["correct_answer"])
    print("Verification:", q["verification_status"])

conn.close()