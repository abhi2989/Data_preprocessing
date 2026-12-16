
from pathlib import Path
import unicodedata
import re
import csv

# ==================================================
# 1. PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

EXTRACTED_DIR = PROJECT_ROOT / "datasets" / "extracted_text"
OCR_DIR = PROJECT_ROOT / "datasets" / "ocr_text"
CLEANED_DIR = PROJECT_ROOT / "datasets" / "cleaned_text"
METADATA_DIR = PROJECT_ROOT / "datasets" / "metadata"
CLEANING_REPORT = METADATA_DIR / "cleaning_report.csv"
MINIMUM_CHARACTERS = 100


# ==================================================
# 2. CLEAN TEXT
# ==================================================

def clean_text(text):

    original_characters = len(text)

    # Normalize Unicode characters
    text = unicodedata.normalize("NFC", text)

    # Remove BOM and zero-width spaces
    text = text.replace("\ufeff", "")
    text = text.replace("\u200b", "")

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Convert form feed to newline
    text = text.replace("\f", "\n")

    # Remove control characters except newline and tab
    cleaned_characters = []

    for char in text:

        if char in ("\n", "\t"):
            cleaned_characters.append(char)

        elif unicodedata.category(char) == "Cc":
            continue

        else:
            cleaned_characters.append(char)

    text = "".join(cleaned_characters)

    # Remove trailing spaces from each line
    lines = [
        line.rstrip()
        for line in text.split("\n")
    ]

    text = "\n".join(lines)

    # Reduce excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove unnecessary outer spaces
    text = text.strip()

    final_characters = len(text)

    removed_characters = max(
        0,
        original_characters - final_characters
    )

    replacement_characters = text.count("\ufffd")

    return (
        text,
        original_characters,
        final_characters,
        removed_characters,
        replacement_characters
    )


# ==================================================
# 3. COLLECT TEXT FILES
# ==================================================

def collect_text_files():

    print("\nFinding extracted and OCR text files...")

    extracted_files = {}

    ocr_files = {}

    if EXTRACTED_DIR.exists():

        for file_path in EXTRACTED_DIR.rglob("*.txt"):

            # Ignore the earlier manual OCR test output
            if file_path.name == "ocr_test_output.txt":
                continue

            relative_path = file_path.relative_to(EXTRACTED_DIR)

            extracted_files[relative_path] = file_path

    if OCR_DIR.exists():

        for file_path in OCR_DIR.rglob("*.txt"):

            relative_path = file_path.relative_to(OCR_DIR)

            ocr_files[relative_path] = file_path

    # Merge both sources.
    # OCR takes priority when the same relative path exists.

    all_relative_paths = set(extracted_files) | set(ocr_files)

    selected_files = []

    for relative_path in sorted(
        all_relative_paths,
        key=lambda path: str(path).lower()
    ):

        if relative_path in ocr_files:

            selected_files.append({
                "relative_path": relative_path,
                "source_path": ocr_files[relative_path],
                "source_type": "OCR"
            })

        else:

            selected_files.append({
                "relative_path": relative_path,
                "source_path": extracted_files[relative_path],
                "source_type": "NORMAL_EXTRACTION"
            })

    print("Normal extracted files:", len(extracted_files))
    print("OCR files:", len(ocr_files))
    print("Unique documents selected:", len(selected_files))

    return selected_files


# ==================================================
# 4. PROCESS ONE TEXT FILE
# ==================================================

def process_file(file_info):

    relative_path = file_info["relative_path"]
    source_path = file_info["source_path"]
    source_type = file_info["source_type"]

    output_path = CLEANED_DIR / relative_path

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    original_text = source_path.read_text(
        encoding="utf-8",
        errors="replace"
    )

    (
        cleaned_text,
        original_characters,
        final_characters,
        removed_characters,
        replacement_characters
    ) = clean_text(original_text)
    output_path.write_text(
        cleaned_text,
        encoding="utf-8"
    )
    review_required = (
        final_characters < MINIMUM_CHARACTERS
        or replacement_characters > 0
    )
    if review_required:
        status = "REVIEW_REQUIRED"
    else:
        status = "SUCCESS"
    return {
        "source_file": str(relative_path),
        "source_type": source_type,
        "status": status,
        "original_characters": original_characters,
        "cleaned_characters": final_characters,
        "removed_characters": removed_characters,
        "replacement_characters": replacement_characters,
        "review_required": review_required,
        "output_file": str(output_path.relative_to(PROJECT_ROOT)),
        "error": ""
    }


# ==================================================
# 5. SAVE CLEANING REPORT
# ==================================================

def save_report(results):

    METADATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "source_file",
        "source_type",
        "status",
        "original_characters",
        "cleaned_characters",
        "removed_characters",
        "replacement_characters",
        "review_required",
        "output_file",
        "error"
    ]

    with open(
        CLEANING_REPORT,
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
# 6. MAIN PROGRAM
# ==================================================

def main():

    print("=" * 55)
    print("       PROCUREMENT DATA CLEANING")
    print("=" * 55)

    if not EXTRACTED_DIR.exists():
        raise FileNotFoundError(
            f"Extracted text folder not found: {EXTRACTED_DIR}"
        )

    CLEANED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    selected_files = collect_text_files()

    if not selected_files:
        print("\nNo text files found.")
        return

    results = []

    successful = 0
    review_required = 0
    failed = 0

    for index, file_info in enumerate(
        selected_files,
        start=1
    ):

        print(
            f"\nProcessing {index}/{len(selected_files)}: "
            f"{file_info['relative_path']}"
        )

        try:

            result = process_file(file_info)

            if result["review_required"]:
                review_required += 1
            else:
                successful += 1

            print("Source:", result["source_type"])
            print("Status:", result["status"])
            print(
                "Characters:",
                result["original_characters"],
                "->",
                result["cleaned_characters"]
            )

        except Exception as error:

            failed += 1

            result = {
                "source_file": str(file_info["relative_path"]),
                "source_type": file_info["source_type"],
                "status": "FAILED",
                "original_characters": 0,
                "cleaned_characters": 0,
                "removed_characters": 0,
                "replacement_characters": 0,
                "review_required": True,
                "output_file": "",
                "error": str(error)
            }

            print("ERROR:", error)

        results.append(result)

        # Save progress after every file
        save_report(results)

    # ==============================================
    # FINAL SUMMARY
    # ==============================================

    print("\n" + "=" * 55)
    print("             CLEANING SUMMARY")
    print("=" * 55)

    print("Total documents:", len(selected_files))
    print("Successful:", successful)
    print("Review required:", review_required)
    print("Failed:", failed)

    print("\nCleaned data folder:")
    print(CLEANED_DIR)

    print("\nCleaning report:")
    print(CLEANING_REPORT)

    print("\nDATA CLEANING COMPLETED!")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\nPROGRAM FAILED:", error)
