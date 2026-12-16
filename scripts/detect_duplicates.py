
from pathlib import Path
import hashlib
import csv
from collections import defaultdict

# ==================================================
# 1. PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "raw"
    / "Procurement_Dataset"
)

METADATA_DIR = PROJECT_ROOT / "datasets" / "metadata"

INVENTORY_REPORT = (
    METADATA_DIR / "file_hash_inventory.csv"
)

DUPLICATE_REPORT = (
    METADATA_DIR / "duplicate_report.csv"
)

# Files smaller than this are still checked.
# Hash all files in the raw dataset.
CHUNK_SIZE = 1024 * 1024  # 1 MB


# ==================================================
# 2. GENERATE SHA-256 HASH
# ==================================================

def calculate_sha256(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        while True:

            chunk = file.read(CHUNK_SIZE)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


# ==================================================
# 3. SCAN ORIGINAL DATASET
# ==================================================

def scan_files():

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"Raw dataset folder not found: {RAW_DIR}"
        )

    print("\nScanning original dataset...")

    files = [
        path for path in RAW_DIR.rglob("*")
        if path.is_file()
    ]

    print("Total files found:", len(files))

    inventory = []

    failed = 0

    for index, file_path in enumerate(files, start=1):

        print(
            f"Checking {index}/{len(files)}: "
            f"{file_path.name}",
            flush=True
        )

        try:

            file_hash = calculate_sha256(file_path)

            relative_path = file_path.relative_to(RAW_DIR)

            inventory.append({
                "file_name": file_path.name,
                "relative_path": str(relative_path),
                "extension": file_path.suffix.lower(),
                "file_size_bytes": file_path.stat().st_size,
                "sha256": file_hash,
                "status": "SUCCESS"
            })

        except Exception as error:

            failed += 1

            inventory.append({
                "file_name": file_path.name,
                "relative_path": str(file_path),
                "extension": file_path.suffix.lower(),
                "file_size_bytes": "",
                "sha256": "",
                "status": f"FAILED: {error}"
            })

    return inventory, failed


# ==================================================
# 4. FIND DUPLICATE FILES
# ==================================================

def find_duplicates(inventory):

    hash_groups = defaultdict(list)

    for item in inventory:

        if item["status"] == "SUCCESS":

            hash_groups[item["sha256"]].append(item)

    duplicate_groups = []

    duplicate_group_number = 1

    for file_hash, items in hash_groups.items():

        if len(items) > 1:

            group_id = f"DUP_{duplicate_group_number:03d}"

            for item in items:

                duplicate_groups.append({
                    "duplicate_group": group_id,
                    "file_name": item["file_name"],
                    "relative_path": item["relative_path"],
                    "extension": item["extension"],
                    "file_size_bytes": item["file_size_bytes"],
                    "sha256": file_hash,
                    "number_of_copies": len(items)
                })

            duplicate_group_number += 1

    return duplicate_groups


# ==================================================
# 5. SAVE CSV REPORTS
# ==================================================

def save_reports(inventory, duplicates):

    METADATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save complete file inventory
    inventory_fields = [
        "file_name",
        "relative_path",
        "extension",
        "file_size_bytes",
        "sha256",
        "status"
    ]

    with open(
        INVENTORY_REPORT,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=inventory_fields
        )

        writer.writeheader()
        writer.writerows(inventory)

    # Save duplicate-only report
    duplicate_fields = [
        "duplicate_group",
        "file_name",
        "relative_path",
        "extension",
        "file_size_bytes",
        "sha256",
        "number_of_copies"
    ]

    with open(
        DUPLICATE_REPORT,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=duplicate_fields
        )

        writer.writeheader()
        writer.writerows(duplicates)


# ==================================================
# 6. MAIN PROGRAM
# ==================================================

def main():

    print("=" * 55)
    print("       PROCUREMENT DATA DUPLICATE DETECTION")
    print("=" * 55)

    inventory, failed = scan_files()

    duplicates = find_duplicates(inventory)

    save_reports(inventory, duplicates)

    # Calculate summary
    successful_files = sum(
        1 for item in inventory
        if item["status"] == "SUCCESS"
    )

    duplicate_groups = len({
        item["duplicate_group"]
        for item in duplicates
    })

    duplicate_file_count = len(duplicates)

    extra_copies = sum(
        item["number_of_copies"] - 1
        for item in duplicates
    )

    print("\n" + "=" * 55)
    print("          DUPLICATE DETECTION SUMMARY")
    print("=" * 55)

    print("Total files scanned:", len(inventory))
    print("Successfully hashed:", successful_files)
    print("Failed:", failed)
    print("Duplicate groups:", duplicate_groups)
    print("Files belonging to duplicate groups:", duplicate_file_count)
    print("Extra duplicate copies:", extra_copies)

    if duplicate_groups == 0:
        print("\nNo exact duplicates found.")

    print("\nComplete inventory:")
    print(INVENTORY_REPORT)

    print("\nDuplicate report:")
    print(DUPLICATE_REPORT)

    print("\nNo original files were deleted or modified.")

    print("\nDUPLICATE DETECTION COMPLETED!")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\nPROGRAM FAILED:", error)
