
import csv
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CLEANED_FOLDER = ROOT / "datasets" / "cleaned_text"
OUTPUT_FOLDER = ROOT / "datasets" / "structured_data" / "documents"

CSV_OUTPUT = OUTPUT_FOLDER / "documents_metadata.csv"
JSONL_OUTPUT = OUTPUT_FOLDER / "documents_metadata.jsonl"


def calculate_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def suggest_category(relative_path):
    path = relative_path.lower().replace("\\", "/")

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



def suggest_document_type(filename):
    name = filename.lower()

    types = {
        "OFFICE_MEMORANDUM": ["om_", "office_memorandum"],
        "GENERAL_FINANCIAL_RULES": ["gfr"],
        "MANUAL_CONSULTANCY_SERVICES": ["mfpocs"],
        "MANUAL_NON_CONSULTANCY_SERVICES": ["mfponcs"],
        "WORKS_PROCUREMENT_MANUAL": ["works_manual"],
        "GOODS_PROCUREMENT_MANUAL": ["manual_goods"],
        "NOTICE_INVITING_TENDER": ["nit", "tendernotice"],
        "REQUEST_FOR_PROPOSAL": ["rfp"],
        "REQUEST_FOR_QUOTATION": ["rfq"],
        "EXPRESSION_OF_INTEREST": ["eoi"],
        "GENERAL_CONDITIONS_OF_CONTRACT": ["gcc"],
        "SPECIAL_CONDITIONS_OF_CONTRACT": ["scc"],
        "ADDITIONAL_TERMS_AND_CONDITIONS": ["atc"],
        "BILL_OF_QUANTITIES": ["boq"],
        "GEM_BID": ["gem-bidding", "gem_bid"],
        "ANNUAL_TURNOVER_CERTIFICATE": ["annual_turnover"],
    }

    for document_type, keywords in types.items():
        if any(keyword in name for keyword in keywords):
            return document_type

    return "UNCLASSIFIED"


def main():
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    if not CLEANED_FOLDER.exists():
        print("ERROR: Cleaned text folder not found.")
        return

    files = sorted(CLEANED_FOLDER.rglob("*.txt"))

    csv_records = []
    jsonl_records = []

    for index, file_path in enumerate(files, start=1):
        try:
            text = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            relative_path = file_path.relative_to(
                CLEANED_FOLDER
            ).as_posix()

            record = {
                "doc_id": f"DOC{index:05d}",
                "file_name": file_path.name,
                "relative_path": relative_path,
                "procurement_category": suggest_category(relative_path),
                "document_type": suggest_document_type(file_path.name),
                "file_format": file_path.suffix.lower(),
                "language": "NOT_VERIFIED",
                "character_count": len(text),
                "sha256": calculate_hash(text),
                "cleaned_text_path": str(
                    Path("datasets") / "cleaned_text" / relative_path
                ),
                "classification_status": "PENDING_REVIEW",
                "permission_status": "NOT_VERIFIED"
            }

            csv_records.append(record)
            jsonl_records.append(record)

        except Exception as error:
            print(f"ERROR: {file_path.name}: {error}")

    if not csv_records:
        print("No cleaned text files found.")
        return

    fieldnames = list(csv_records[0].keys())

    with open(
        CSV_OUTPUT, "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_records)

    with open(
        JSONL_OUTPUT, "w", encoding="utf-8"
    ) as file:
        for record in jsonl_records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("\n========== DOCUMENT METADATA SUMMARY ==========")
    print("Total documents:", len(csv_records))
    print("CSV file:", CSV_OUTPUT)
    print("JSONL file:", JSONL_OUTPUT)
    print("Metadata generation completed successfully!")


if __name__ == "__main__":
    main()
