import json
import sqlite3
from pathlib import Path
from collections import Counter

BASE = Path("data/processed")
DB_PATH = Path("data/gate_rag.db")


def load_json(filename, required=True):
    path = BASE / filename

    if not path.exists():
        if required:
            raise FileNotFoundError(path)
        return []

    return json.loads(path.read_text(encoding="utf-8"))


questions = load_json("all_questions.json")
answers = load_json("all_answers.json")
solutions = load_json("all_solutions.json")

answer_reviews = load_json(
    "answer_review_status.json", required=False
)

manual_reviews = load_json(
    "manual_answer_review.json", required=False
)

visual_manifest = load_json(
    "visual_solution_manifest.json", required=False
)

visual_reviews = load_json(
    "visual_solution_review.json", required=False
)

solution_validation = load_json(
    "solution_answer_validation.json", required=False
)


def make_map(records):
    result = {}

    for record in records:
        qid = record["question_id"]

        if qid in result:
            raise ValueError(f"Duplicate question ID: {qid}")

        result[qid] = record

    return result


question_map = make_map(questions)
answer_map = make_map(answers)
solution_map = make_map(solutions)

answer_review_map = make_map(answer_reviews)
manual_review_map = make_map(manual_reviews)
visual_manifest_map = make_map(visual_manifest)
visual_review_map = make_map(visual_reviews)
solution_validation_map = make_map(solution_validation)


# Validate mappings before modifying the database.
question_ids = set(question_map)

if set(answer_map) != question_ids:
    raise ValueError(
        "Question and answer IDs do not match."
    )

if set(solution_map) != question_ids:
    raise ValueError(
        "Question and solution IDs do not match."
    )

print("Validated question-answer-solution mappings:", len(question_ids))


DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Build into a temporary database first.
# Replace the target only after successful completion.
TEMP_DB = DB_PATH.with_suffix(".building.db")

if TEMP_DB.exists():
    TEMP_DB.unlink()

conn = sqlite3.connect(TEMP_DB)

try:
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
    CREATE TABLE questions (
        question_id TEXT PRIMARY KEY,
        question_number INTEGER,
        subject TEXT,
        chapter TEXT,
        chapter_id TEXT,
        year INTEGER,
        question_type TEXT,
        marks INTEGER,
        source_pdf TEXT,
        question_page INTEGER,
        raw_question_text TEXT NOT NULL
    );

    CREATE TABLE answers (
        question_id TEXT PRIMARY KEY,
        raw_answer TEXT,
        recommended_answer TEXT,
        answer_format_status TEXT,
        answer_solution_status TEXT,
        FOREIGN KEY(question_id)
            REFERENCES questions(question_id)
    );

    CREATE TABLE solutions (
        question_id TEXT PRIMARY KEY,
        solution_heading_answer TEXT,
        raw_solution_text TEXT,
        solution_page_start INTEGER,
        solution_page_end INTEGER,
        source_pdf TEXT,
        FOREIGN KEY(question_id)
            REFERENCES questions(question_id)
    );

    CREATE TABLE visual_references (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id TEXT NOT NULL,
        image_path TEXT NOT NULL,
        visual_content_type TEXT,
        verified INTEGER DEFAULT 0,
        review_notes TEXT,
        FOREIGN KEY(question_id)
            REFERENCES questions(question_id)
    );

    CREATE TABLE review_status (
        question_id TEXT PRIMARY KEY,
        verification_status TEXT,
        grading_enabled INTEGER DEFAULT 0,
        review_note TEXT,
        FOREIGN KEY(question_id)
            REFERENCES questions(question_id)
    );

    CREATE INDEX idx_questions_subject
        ON questions(subject);

    CREATE INDEX idx_questions_chapter
        ON questions(chapter_id);

    CREATE INDEX idx_questions_year
        ON questions(year);
    """)

    for qid, q in question_map.items():
        a = answer_map[qid]
        s = solution_map[qid]

        answer_review = answer_review_map.get(qid, {})
        manual = manual_review_map.get(qid, {})
        visual_review = visual_review_map.get(qid, {})
        validation = solution_validation_map.get(qid, {})

        conn.execute("""
            INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            qid,
            q.get("question_number"),
            q.get("subject"),
            q.get("chapter"),
            q.get("chapter_id"),
            q.get("year"),
            q.get("question_type"),
            q.get("marks"),
            q.get("source_pdf"),
            q.get("question_page"),
            q.get("raw_question_text", "")
        ))

        conn.execute("""
            INSERT INTO answers VALUES (?, ?, ?, ?, ?)
        """, (
            qid,
            a.get("raw_answer"),
            manual.get("recommended_answer"),
            answer_review.get("validation_status", "pending"),
            validation.get("validation_status", "pending")
        ))

        conn.execute("""
            INSERT INTO solutions VALUES (?, ?, ?, ?, ?, ?)
        """, (
            qid,
            s.get("solution_heading_answer"),
            s.get("raw_solution_text", ""),
            s.get("solution_page_start"),
            s.get("solution_page_end"),
            s.get("source_pdf")
        ))

        status = manual.get(
            "verification_status",
            "pending"
        )

        grading_enabled = bool(
            manual.get("grading_enabled", False)
        )

        notes = manual.get("review_note", "")

        # Prevent grading when the answer format is flagged.
        if answer_review.get("validation_status") == "needs_review":
            grading_enabled = False
            notes += " | Answer format requires review."

        # Prevent grading when answer and solution disagree,
        # unless there is an explicit independently checked override.
        if validation.get("validation_status") == "needs_review":
            if manual.get("verification_status") != "independently_checked":
                grading_enabled = False

        if not s.get("raw_solution_text", "").strip():
            notes += " | Empty text explanation; visual review required."

        conn.execute("""
            INSERT INTO review_status VALUES (?, ?, ?, ?)
        """, (
            qid,
            status,
            int(grading_enabled),
            notes.strip(" |")
        ))

        visual = visual_manifest_map.get(qid)

        if visual:
            for image_path in visual.get("image_paths", []):
                conn.execute("""
                    INSERT INTO visual_references
                    (
                        question_id,
                        image_path,
                        visual_content_type,
                        verified,
                        review_notes
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    qid,
                    image_path,
                    visual_review.get(
                        "visual_content_type", "pending"
                    ),
                    int(visual_review.get("verified", False)),
                    visual_review.get("review_notes", "")
                ))

    conn.commit()

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if integrity != "ok":
        raise RuntimeError(f"Database integrity failed: {integrity}")

    print("\nDATABASE BUILD REPORT")
    print("=" * 60)

    for table in [
        "questions",
        "answers",
        "solutions",
        "visual_references",
        "review_status"
    ]:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table:20s}: {count}")

    enabled = conn.execute("""
        SELECT COUNT(*)
        FROM review_status
        WHERE grading_enabled = 1
    """).fetchone()[0]

    print("Grading enabled:", enabled)

finally:
    conn.close()

TEMP_DB.replace(DB_PATH)

print("\nSaved database:", DB_PATH)