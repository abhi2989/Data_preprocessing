
from pathlib import Path
import fitz
import csv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PDF_DIR = PROJECT_ROOT / "datasets" / "raw" / "Procurement_Dataset"
REPORT_DIR = PROJECT_ROOT / "datasets" / "metadata"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

results = []

for pdf_file in PDF_DIR.rglob("*.pdf"):

    try:
        with fitz.open(pdf_file) as doc:

            total_chars = 0
            page_details = []

            for page_number, page in enumerate(doc, start=1):
                text = page.get_text("text")
                char_count = len(text.strip())

                total_chars += char_count

                page_details.append(
                    f"Page {page_number}: {char_count} chars"
                )

            if total_chars < 500:
                results.append({
                    "file": str(pdf_file.relative_to(PDF_DIR)),
                    "pages": len(doc),
                    "total_characters": total_chars,
                    "page_details": " | ".join(page_details),
                    "status": "REVIEW"
                })

                print(
                    f"[REVIEW] {pdf_file.name} | "
                    f"{len(doc)} pages | {total_chars} characters"
                )

    except Exception as error:

        results.append({
            "file": str(pdf_file.relative_to(PDF_DIR)),
            "pages": 0,
            "total_characters": 0,
            "page_details": "",
            "status": f"ERROR: {error}"
        })

report_file = REPORT_DIR / "pdf_quality_report.csv"

with report_file.open(
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "file",
            "pages",
            "total_characters",
            "page_details",
            "status"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("\n========== PDF QUALITY SUMMARY ==========")
print(f"PDFs requiring review: {len(results)}")
print(f"Report saved: {report_file}")
