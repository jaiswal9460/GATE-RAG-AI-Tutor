import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_PATH = BASE_DIR / "data/processed/os_chapter_registry.json"

chapters = [
    (1, "Introduction", 31),
    (2, "Operating-System Structures", 85),
    (3, "Processes", 143),
    (4, "Threads & Concurrency", 216),
    (5, "CPU Scheduling", 266),
    (6, "Synchronization Tools", 332),
    (7, "Synchronization Examples", 375),
    (8, "Deadlocks", 415),
    (9, "Main Memory", 455),
    (10, "Virtual Memory", 501),
    (11, "Mass-Storage Structure", 573),
    (12, "I/O Systems", 617),
    (13, "File-System Interface", 659),
    (14, "File-System Implementation", 694),
    (15, "File-System Internals", 730),
    (16, "Security", 755),
    (17, "Protection", 803),
    (18, "Virtual Machines", 838),
    (19, "Networks and Distributed Systems", 871),
    (20, "The Linux System", 915),
    (21, "Windows 10", 963),
]

# Part-divider pages identified from PDF inspection.
part_dividers = {
    141, 330, 453, 571, 657, 753, 836, 913
}

registry = []

for i, (number, title, start_page) in enumerate(chapters):

    if i + 1 < len(chapters):
        next_start = chapters[i + 1][2]
    else:
        next_start = 1042  # Part Ten: Appendices

    end_page = next_start - 1

    # Remove trailing part-divider pages.
    while end_page in part_dividers:
        end_page -= 1

    registry.append({
        "chapter_id": f"OS_CH{number:02d}",
        "chapter_number": number,
        "chapter_title": title,
        "start_page": start_page,
        "end_page": end_page,
        "source": "operating_systems.pdf"
    })

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(registry, f, indent=2, ensure_ascii=False)

print("\nOS CHAPTER REGISTRY CREATED")
print("=" * 60)

for chapter in registry:
    print(
        f"{chapter['chapter_id']} | "
        f"{chapter['chapter_title']:<35} | "
        f"Pages {chapter['start_page']}-{chapter['end_page']}"
    )

print("\nTotal chapters:", len(registry))
print("Saved to:", OUTPUT_PATH)