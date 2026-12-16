
from pathlib import Path
import csv
import pymupdf
import traceback

# ==================================================
# 1. PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "datasets" / "raw" / "Procurement_Dataset"

QUALITY_REPORT = (
    PROJECT_ROOT
    / "datasets"
    / "metadata"
    / "pdf_quality_report.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "datasets" / "ocr_text"

OCR_REPORT = (
    PROJECT_ROOT
    / "datasets"
    / "metadata"
    / "ocr_report.csv"
)

TESSERACT_EXE = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

TESSDATA = Path(
    r"C:\Program Files\Tesseract-OCR\tessdata"
)

# Process PDFs with fewer than this many characters
MINIMUM_CHARACTERS = 100

# English OCR for now
OCR_LANGUAGE = "eng"

# OCR resolution
OCR_DPI = 200


# ==================================================
# 2. CHECK INSTALLATION AND INPUTS
# ==================================================

def check_setup():

    print("\nChecking OCR setup...")

    if not TESSERACT_EXE.exists():
        raise FileNotFoundError(
            f"Tesseract not found: {TESSERACT_EXE}"
        )

    if not (TESSDATA / "eng.traineddata").exists():
        raise FileNotFoundError(
            f"English OCR data not found: {TESSDATA}"
        )

    if not QUALITY_REPORT.exists():
        raise FileNotFoundError(
            f"Quality report not found: {QUALITY_REPORT}"
        )

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"Raw dataset folder not found: {RAW_DIR}"
        )

    print("Tesseract: OK")
    print("English language data: OK")
    print("PDF quality report: OK")
    print("Raw dataset folder: OK")


# ==================================================
# 3. FIND THE PDF FILE
# ==================================================

def find_pdf(source_value):

    source_path = Path(source_value)

    # If report contains an existing absolute path
    if source_path.is_absolute() and source_path.exists():
        return source_path

    # Try relative path under raw dataset
    candidate = RAW_DIR / source_path

    if candidate.exists():
        return candidate

    # Try finding by filename
    matches = list(RAW_DIR.rglob(source_path.name))

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        print(
            f"WARNING: Multiple PDFs found for {source_path.name}"
        )
        return None

    return None


# ==================================================
# 4. LOAD PDF QUALITY REPORT
# ==================================================

def load_pdfs_for_ocr():

    print("\nReading PDF quality report...")

    with open(
        QUALITY_REPORT,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("Quality report has no column headers.")

        print("Report columns:", reader.fieldnames)

        rows = list(reader)

    pdfs_to_process = []

    for row in rows:

        # Locate the source file column
        source_value = None

        for column in [
    "file",
    "source_file",
    "file_path",
    "pdf_path",
    "filename",
    "file_name"
]:
            if row.get(column):
                source_value = row[column]
                break

        if not source_value:
            continue

        # Locate character count column
        character_value = None

        for column in [
            "total_characters",
            "total_chars",
            "characters",
            "char_count"
        ]:
            if row.get(column) not in (None, ""):
                character_value = row[column]
                break

        if character_value is None:
            continue

        try:
            character_count = int(float(character_value))
        except (ValueError, TypeError):
            continue

        if character_count < MINIMUM_CHARACTERS:

            pdf_path = find_pdf(source_value)

            if pdf_path is None:
                print("PDF not found:", source_value)
                continue

            pdfs_to_process.append({
                "source_file": source_value,
                "pdf_path": pdf_path,
                "original_characters": character_count
            })

    return pdfs_to_process


# ==================================================
# 5. PROCESS ONE PDF USING OCR
# ==================================================

def process_pdf(pdf_info):

    pdf_path = pdf_info["pdf_path"]

    relative_path = pdf_path.relative_to(RAW_DIR)

    output_path = (
        OUTPUT_DIR
        / relative_path.parent
        / f"{relative_path.stem}.txt"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    all_text = []

    print("\n" + "=" * 55)
    print("Processing:", pdf_path.name)
    print("=" * 55)

    with pymupdf.open(pdf_path) as document:

        total_pages = len(document)

        if total_pages == 0:
            raise ValueError("PDF contains no pages.")

        for page_number, page in enumerate(document):

            print(
                f"Page {page_number + 1}/{total_pages}",
                flush=True
            )

            text_page = page.get_textpage_ocr(
                language=OCR_LANGUAGE,
                dpi=OCR_DPI,
                full=True,
                tessdata=str(TESSDATA)
            )

            page_text = page.get_text(
                "text",
                textpage=text_page
            )

            all_text.append(
                f"\n--- Page {page_number + 1} ---\n"
                f"{page_text}"
            )

    final_text = "\n".join(all_text)

    output_path.write_text(
        final_text,
        encoding="utf-8"
    )

    return {
        "source_file": str(relative_path),
        "status": "SUCCESS",
        "pages_processed": total_pages,
        "original_characters": pdf_info["original_characters"],
        "ocr_characters": len(final_text),
        "output_file": str(output_path.relative_to(PROJECT_ROOT)),
        "error": ""
    }


# ==================================================
# 6. SAVE OCR REPORT
# ==================================================

def save_report(results):

    OCR_REPORT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "source_file",
        "status",
        "pages_processed",
        "original_characters",
        "ocr_characters",
        "output_file",
        "error"
    ]

    with open(
        OCR_REPORT,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)


# ==================================================
# 7. MAIN PROGRAM
# ==================================================

def main():

    check_setup()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    pdfs = load_pdfs_for_ocr()

    print("\n" + "=" * 55)
    print("PDFs SELECTED FOR OCR:", len(pdfs))
    print("=" * 55)

    if not pdfs:
        print("No matching PDFs found.")
        print("Check the quality report column names and file paths.")
        return

    results = []

    successful = 0
    failed = 0

    for index, pdf_info in enumerate(pdfs, start=1):

        print(f"\nFILE {index}/{len(pdfs)}")

        try:
            result = process_pdf(pdf_info)
            successful += 1

        except Exception as error:

            failed += 1

            result = {
                "source_file": str(pdf_info["source_file"]),
                "status": "FAILED",
                "pages_processed": 0,
                "original_characters": pdf_info["original_characters"],
                "ocr_characters": 0,
                "output_file": "",
                "error": str(error)
            }

            print("OCR FAILED:", error)

        results.append(result)

        # Save progress after every PDF
        save_report(results)

    print("\n" + "=" * 55)
    print("             OCR FINAL SUMMARY")
    print("=" * 55)

    print("Total PDFs selected:", len(pdfs))
    print("Successful:", successful)
    print("Failed:", failed)

    print("\nOCR output folder:", OUTPUT_DIR)
    print("OCR report:", OCR_REPORT)

    print("\nOCR PROCESSING FINISHED!")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print("\nPROGRAM ERROR:", error)
        traceback.print_exc()
