
from pathlib import Path
import pymupdf

# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TESSERACT_EXE = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

TESSDATA = Path(
    r"C:\Program Files\Tesseract-OCR\tessdata"
)

# PDF selected for testing
PDF_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "raw"
    / "Procurement_Dataset"
    / "Government Rules Documents"
    / "Act_ and_Rules"
    / "GFRupdatedupto31012026.pdf"
)

# OCR output location
OUTPUT_DIR = PROJECT_ROOT / "datasets" / "extracted_text"

OUTPUT_FILE = OUTPUT_DIR / "ocr_test_output.txt"


# ==========================================
# 2. CHECK TESSERACT INSTALLATION
# ==========================================

def check_tesseract():

    print("\nChecking Tesseract installation...")

    if not TESSERACT_EXE.exists():
        raise FileNotFoundError(
            f"Tesseract not found: {TESSERACT_EXE}"
        )

    print("Tesseract executable: OK")

    if not (TESSDATA / "eng.traineddata").exists():
        raise FileNotFoundError(
            f"English language data not found: {TESSDATA}"
        )

    print("English language data: OK")


# ==========================================
# 3. OCR PROCESSING
# ==========================================

def run_ocr():

    check_tesseract()

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"\nPDF file not found:\n{PDF_PATH}\n"
            "Check the PDF_PATH in this script."
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nOpening PDF:", PDF_PATH.name)

    all_text = []

    with pymupdf.open(PDF_PATH) as document:

        total_pages = len(document)

        if total_pages == 0:
            raise ValueError("PDF contains no pages.")

        # Test maximum 5 pages
        pages_to_process = min(5, total_pages)

        print("Total PDF pages:", total_pages)
        print("Pages selected for OCR:", pages_to_process)

        # ----------------------------------
        # Process pages one by one
        # ----------------------------------

        for page_number in range(pages_to_process):

            print(
                f"\nProcessing page {page_number + 1} "
                f"of {pages_to_process}..."
            )

            page = document[page_number]

            # Normal text extraction
            normal_text = page.get_text("text")

            print(
                "Normal text characters:",
                len(normal_text)
            )

            # OCR extraction
            text_page = page.get_textpage_ocr(
                language="eng",
                dpi=200,
                full=True,
                tessdata=str(TESSDATA)
            )

            ocr_text = page.get_text(
                "text",
                textpage=text_page
            )

            print(
                "OCR extracted characters:",
                len(ocr_text)
            )

            all_text.append(
                f"\n--- Page {page_number + 1} ---\n"
                f"{ocr_text}"
            )

    # ======================================
    # 4. SAVE OCR OUTPUT
    # ======================================

    final_text = "\n".join(all_text)

    OUTPUT_FILE.write_text(
        final_text,
        encoding="utf-8"
    )

    # ======================================
    # 5. DISPLAY SUMMARY
    # ======================================

    print("\n" + "=" * 45)
    print("          OCR TEST SUMMARY")
    print("=" * 45)

    print("PDF:", PDF_PATH.name)
    print("Pages processed:", pages_to_process)
    print("Total extracted characters:", len(final_text))
    print("Output saved:", OUTPUT_FILE)

    print("\n" + "=" * 45)
    print("          OCR TEXT PREVIEW")
    print("=" * 45)

    print(final_text[:3000])

    print("\nOCR TEST COMPLETED SUCCESSFULLY!")


# ==========================================
# 6. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    try:
        run_ocr()

    except Exception as error:

        print("\n" + "=" * 45)
        print("OCR TEST FAILED")
        print("=" * 45)

        print("Error:", error)
