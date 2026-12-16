
import csv
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPORT_FILE = PROJECT_ROOT / "datasets" / "metadata" / "duplicate_report.csv"
OUTPUT_FILE = PROJECT_ROOT / "datasets" / "metadata" / "duplicate_review_decisions.csv"

rows = []

with open(REPORT_FILE, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        path = Path(row["relative_path"])

        # Keep the copy in Act_and_Rules for government rules.
        if "Government Rules Documents" in str(path):
            if "Act_ and_Rules" in str(path):
                decision = "KEEP"
            else:
                decision = "REVIEW_BEFORE_MOVE"

        # Keep original GeM filenames without (1).
        elif "(1)" in path.name:
            decision = "REVIEW_BEFORE_MOVE"

        else:
            decision = "KEEP"

        rows.append({
            "duplicate_group": row["duplicate_group"],
            "file_name": row["file_name"],
            "relative_path": row["relative_path"],
            "decision": decision
        })

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=[
            "duplicate_group",
            "file_name",
            "relative_path",
            "decision"
        ]
    )

    writer.writeheader()
    writer.writerows(rows)

print("DUPLICATE REVIEW REPORT CREATED")
print(f"Total duplicate entries: {len(rows)}")
print(f"Report location: {OUTPUT_FILE}")
print("No original files were deleted or moved.")
