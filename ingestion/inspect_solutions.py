import json

FILE_PATH = "data/processed/gate_wallah.json"

with open(FILE_PATH, "r", encoding="utf-8") as f:
    pages = json.load(f)

# PDF pages containing the answer key and explanations
START_PAGE = 14
END_PAGE = 18

for page_number in range(START_PAGE, END_PAGE + 1):

    page = pages[page_number - 1]

    print("\n" + "=" * 80)
    print(f"PDF PAGE {page_number}")
    print("=" * 80)

    print(page["text"])