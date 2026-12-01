import json

INPUT_FILE = "data/processed/question_scan_report.json"

with open(INPUT_FILE, encoding="utf-8") as f:
    chapters = json.load(f)

print("=" * 90)
print("QUESTION SEQUENCE VALIDATION")
print("=" * 90)

total_missing = 0
total_chapters_with_issues = 0

for chapter in chapters:

    numbers = sorted(
        q["question_number"]
        for q in chapter["questions"]
    )

    if not numbers:
        print(f"{chapter['chapter_id']}: NO QUESTIONS DETECTED")
        total_chapters_with_issues += 1
        continue

    expected = set(range(1, max(numbers) + 1))
    actual = set(numbers)

    missing = sorted(expected - actual)

    if missing:
        total_missing += len(missing)
        total_chapters_with_issues += 1

        print(f"\nChapter: {chapter['chapter_id']}")
        print("Detected:", len(numbers))
        print("Maximum question number:", max(numbers))
        print("Missing question numbers:", missing)

print("\n" + "=" * 90)
print("Chapters checked:", len(chapters))
print("Chapters with issues:", total_chapters_with_issues)
print("Missing question numbers:", total_missing)

if total_missing == 0 and total_chapters_with_issues == 0:
    print("\nPASS: No numbering gaps detected.")
else:
    print("\nREVIEW REQUIRED: Some question numbers may be missing.")