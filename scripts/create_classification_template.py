
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CLEANING_REPORT = ROOT / "datasets/metadata/cleaning_report.csv"
DUPLICATE_REPORT = ROOT / "datasets/metadata/duplicate_report.csv"
OUTPUT_FILE = ROOT / "datasets/metadata/document_classification.csv"


def suggest_category(relative_path):
    path = relative_path.replace("/", "\\").lower()

    if "bidder_document" in path:
        return "BIDDER_DOCUMENT"

    if "buyer_atc_documents" in path:
        return "BUYER_TENDER_REQUIREMENT"

    if "government rules documents" in path:
        return "GOVERNMENT_RULE_OR_POLICY"

    if "tendering_method" in path:
        return "TENDERING_METHOD_REFERENCE"

    if "tender_document" in path:
        return "TENDER_DOCUMENT"

    if "cpp_portal" in path:
        return "NEEDS_CLASSIFICATION"

    return "NEEDS_REVIEW"


def main():
    if not CLEANING_REPORT.exists():
        print("ERROR: Cleaning report not found.")
        return

    duplicate_map = {}

    if DUPLICATE_REPORT.exists():
        with open(DUPLICATE_REPORT, "r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                duplicate_map[row["relative_path"].lower()] = (
                    row["duplicate_group"]
                )

    records = []

    with open(CLEANING_REPORT, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            if row["status"] == "FAILED":
                continue

            relative_path = row["source_file"]
            category = suggest_category(relative_path)

            records.append({
                "doc_id": f"DOC{len(records) + 1:05d}",
                "file_name": Path(relative_path).name,
                "relative_path": relative_path,
                "source_type": row["source_type"],
                "suggested_category": category,
                "final_category": "",
                "document_type": "",
                "lifecycle_stage": "",
                "language": "",
                "permission_status": "NOT_VERIFIED",
                "duplicate_group": duplicate_map.get(
                    relative_path.lower(), ""
                ),
                "classification_status": "PENDING_REVIEW",
                "reviewer_notes": ""
            })

    fields = list(records[0].keys()) if records else []

    with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)

    print("\n========== CLASSIFICATION SUMMARY ==========")
    print("Total documents:", len(records))
    print("Output:", OUTPUT_FILE)
    print("No original documents were changed.")


if __name__ == "__main__":
    main()
