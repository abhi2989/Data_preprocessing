
from pathlib import Path
import pymupdf
import pandas as pd
import xml.etree.ElementTree as ET
import csv
import traceback

# Project folders
PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_ROOT / "datasets" / "raw" / "Procurement_Dataset"
OUTPUT_DIR = PROJECT_ROOT / "datasets" / "extracted_text"
REPORT_DIR = PROJECT_ROOT / "datasets" / "metadata"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_EXTENSIONS = {".pdf", ".xls", ".xlsx", ".xml"}

report = []


def extract_pdf(file_path):
    """Extract text from a PDF file."""
    text_parts = []

    with pymupdf.open(file_path) as document:
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text("text")
            text_parts.append(
                f"\n--- Page {page_number} ---\n{page_text}"
            )

    return "\n".join(text_parts)


def extract_excel(file_path):
    """Extract data from Excel files."""
    sheets = pd.read_excel(
        file_path,
        sheet_name=None,
        header=None
    )

    text_parts = []

    for sheet_name, dataframe in sheets.items():
        text_parts.append(f"\n--- Sheet: {sheet_name} ---\n")

        dataframe = dataframe.astype("string").fillna("")
        text_parts.append(
            dataframe.to_string(index=False, header=False)
        )

    return "\n".join(text_parts)


def extract_xml(file_path):
    """Extract readable text from XML files."""
    tree = ET.parse(file_path)
    root = tree.getroot()

    lines = []

    for element in root.iter():
        tag = element.tag.split("}")[-1]
        value = (element.text or "").strip()

        if value:
            lines.append(f"{tag}: {value}")

        for key, attribute_value in element.attrib.items():
            lines.append(f"{tag}.{key}: {attribute_value}")

    return "\n".join(lines)


def process_file(file_path):
    """Process one document and save its extracted text."""

    extension = file_path.suffix.lower()

    try:
        if extension == ".pdf":
            extracted_text = extract_pdf(file_path)

        elif extension in {".xls", ".xlsx"}:
            extracted_text = extract_excel(file_path)

        elif extension == ".xml":
            extracted_text = extract_xml(file_path)

        else:
            return

        # Preserve original folder structure in output
        relative_path = file_path.relative_to(INPUT_DIR)
        output_file = (OUTPUT_DIR / relative_path).with_suffix(".txt")

        output_file.parent.mkdir(parents=True, exist_ok=True)

        output_file.write_text(
            extracted_text,
            encoding="utf-8"
        )

        report.append({
            "source_file": str(relative_path),
            "status": "SUCCESS",
            "characters": len(extracted_text),
            "output_file": str(output_file.relative_to(OUTPUT_DIR)),
            "error": ""
        })

        print(f"[SUCCESS] {relative_path} | {len(extracted_text)} characters")

    except Exception as error:
        report.append({
            "source_file": str(file_path.relative_to(INPUT_DIR)),
            "status": "FAILED",
            "characters": 0,
            "output_file": "",
            "error": str(error)
        })

        print(f"[FAILED] {file_path.name}: {error}")


def main():
    if not INPUT_DIR.exists():
        print(f"Input folder not found: {INPUT_DIR}")
        print("Please extract Procurement_Dataset.zip into:")
        print(INPUT_DIR)
        return

    files = [
        path for path in INPUT_DIR.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    print(f"Found {len(files)} supported documents.")
    print("Starting text extraction...\n")

    for file_path in files:
        process_file(file_path)

    report_file = REPORT_DIR / "extraction_report.csv"

    with report_file.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source_file",
                "status",
                "characters",
                "output_file",
                "error"
            ]
        )

        writer.writeheader()
        writer.writerows(report)

    successful = sum(
        item["status"] == "SUCCESS" for item in report
    )

    failed = sum(
        item["status"] == "FAILED" for item in report
    )

    print("\n========== EXTRACTION SUMMARY ==========")
    print(f"Total files: {len(files)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Report: {report_file}")


if __name__ == "__main__":
    main()
