
from pathlib import Path
import fitz
import csv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PDF_DIR = PROJECT_ROOT / "datasets" / "raw" / "Procurement_Dataset"
REPORT = PROJECT_ROOT / "datasets" / "metadata" / "pdf_quality_report.csv"

with REPORT.open(encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))

print("\n========== PDF IMAGE INSPECTION ==========\n")

for row in rows[:10]:

    pdf_path = PDF_DIR / row["file"]

    if not pdf_path.exists():
        print(f"[NOT FOUND] {row['file']}")
        continue

    try:
        with fitz.open(pdf_path) as doc:

            total_images = 0
            pages_with_images = 0

            for page in doc:

                images = page.get_images(full=True)

                if images:
                    pages_with_images += 1
                    total_images += len(images)

            print(f"File: {pdf_path.name}")
            print(f"Pages: {len(doc)}")
            print(f"Pages with images: {pages_with_images}")
            print(f"Total embedded images: {total_images}")

            if total_images > 0:
                print("Result: Images detected; possible scanned PDF.")
            else:
                print("Result: No embedded images detected; investigate PDF encoding.")

            print("-" * 60)

    except Exception as error:
        print(f"[ERROR] {pdf_path.name}: {error}")
