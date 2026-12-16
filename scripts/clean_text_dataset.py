"""Clean extracted/OCR text and rebuild metadata plus SLM JSONL outputs."""

import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = ROOT / "datasets" / "extracted_text"
OCR_DIR = ROOT / "datasets" / "ocr_text"
CLEANED_DIR = ROOT / "datasets" / "cleaned_text"
METADATA_DIR = ROOT / "datasets" / "metadata"
DOCUMENTS_DIR = ROOT / "datasets" / "structured_data" / "documents"
CLEANING_REPORT = METADATA_DIR / "cleaning_report.csv"
DOCUMENTS_CSV = DOCUMENTS_DIR / "documents_metadata.csv"
DOCUMENTS_JSONL = DOCUMENTS_DIR / "documents_metadata.jsonl"
TRAINING_JSONL = DOCUMENTS_DIR / "slm_training.jsonl"
MINIMUM_TEXT_CHARACTERS = 100
MINIMUM_TRAINING_CHUNK_CHARACTERS = 500
TARGET_CHUNK_CHARACTERS = 5000


def clean_text(text):
    """Apply conservative normalization while preserving page/table content."""
    original_characters = len(text)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\ufeff", "").replace("\u200b", "").replace("\u00ad", "")
    text = re.sub(r"[\u00a0\u202f\u2007]", " ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\f", "\n").replace("\u2028", "\n").replace("\u2029", "\n")
    text = "".join(
        char for char in text
        if char in ("\n", "\t") or unicodedata.category(char) not in ("Cc", "Cf")
    )
    lines = [line.rstrip(" \t") for line in text.split("\n")]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return {
        "text": text,
        "original_characters": original_characters,
        "cleaned_characters": len(text),
        "replacement_characters": text.count("\ufffd"),
    }


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def process_cleaning():
    with CLEANING_REPORT.open("r", encoding="utf-8-sig", newline="") as stream:
        previous_rows = list(csv.DictReader(stream))

    results = []
    for row in previous_rows:
        relative = Path(row["source_file"])
        source_root = OCR_DIR if row["source_type"] == "OCR" else EXTRACTED_DIR
        source_path = source_root / relative
        output_path = CLEANED_DIR / relative
        try:
            source = source_path.read_text(encoding="utf-8", errors="replace")
            cleaned = clean_text(source)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(cleaned["text"], encoding="utf-8", newline="\n")

            flags = []
            if cleaned["cleaned_characters"] < MINIMUM_TEXT_CHARACTERS:
                flags.append("TEXT_TOO_SHORT")
            if cleaned["replacement_characters"]:
                flags.append("REPLACEMENT_CHARACTERS")
            results.append({
                "source_file": row["source_file"],
                "source_type": row["source_type"],
                "status": "REVIEW_REQUIRED" if flags else "SUCCESS",
                "original_characters": cleaned["original_characters"],
                "cleaned_characters": cleaned["cleaned_characters"],
                "removed_characters": max(0, cleaned["original_characters"] - cleaned["cleaned_characters"]),
                "replacement_characters": cleaned["replacement_characters"],
                "review_required": bool(flags),
                "quality_flags": "|".join(flags),
                "output_file": output_path.relative_to(ROOT).as_posix(),
                "error": "",
            })
        except Exception as error:  # preserve a report row for any unreadable source
            results.append({
                "source_file": row["source_file"],
                "source_type": row["source_type"],
                "status": "FAILED",
                "original_characters": 0,
                "cleaned_characters": 0,
                "removed_characters": 0,
                "replacement_characters": 0,
                "review_required": True,
                "quality_flags": "SOURCE_MISSING_OR_UNREADABLE",
                "output_file": "",
                "error": str(error),
            })

    fields = [
        "source_file", "source_type", "status", "original_characters",
        "cleaned_characters", "removed_characters", "replacement_characters",
        "review_required", "quality_flags", "output_file", "error",
    ]
    with CLEANING_REPORT.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)
    return results


def refresh_document_metadata():
    with DOCUMENTS_CSV.open("r", encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream))
        fields = list(records[0].keys()) if records else []

    for record in records:
        cleaned_path = CLEANED_DIR / Path(record["relative_path"])
        if not cleaned_path.exists():
            continue
        content = cleaned_path.read_text(encoding="utf-8", errors="replace")
        record["character_count"] = str(len(content))
        record["sha256"] = sha256(content)

    with DOCUMENTS_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    with DOCUMENTS_JSONL.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return records


def make_chunks(text):
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks = []
    current = ""
    for paragraph in paragraphs:
        if len(paragraph) > TARGET_CHUNK_CHARACTERS:
            if current.strip():
                chunks.append(current.strip())
            current = ""
            chunks.extend(
                paragraph[pos:pos + TARGET_CHUNK_CHARACTERS].strip()
                for pos in range(0, len(paragraph), TARGET_CHUNK_CHARACTERS)
            )
        elif current and len(current) + len(paragraph) + 2 > TARGET_CHUNK_CHARACTERS:
            chunks.append(current.strip())
            current = paragraph
        else:
            current += ("\n\n" if current else "") + paragraph
    if current.strip():
        chunks.append(current.strip())
    return [chunk for chunk in chunks if len(chunk) >= MINIMUM_TRAINING_CHUNK_CHARACTERS]


def rebuild_training_jsonl(records):
    seen_hashes = set()
    counts = {"excluded_bidder": 0, "excluded_short_or_empty": 0, "duplicate_documents": 0, "documents": 0, "chunks": 0}
    with TRAINING_JSONL.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            if record["procurement_category"] == "BIDDER_DOCUMENT":
                counts["excluded_bidder"] += 1
                continue
            cleaned_path = CLEANED_DIR / Path(record["relative_path"])
            if not cleaned_path.exists():
                counts["excluded_short_or_empty"] += 1
                continue
            text = cleaned_path.read_text(encoding="utf-8", errors="replace").strip()
            if len(text) < MINIMUM_TRAINING_CHUNK_CHARACTERS:
                counts["excluded_short_or_empty"] += 1
                continue
            digest = sha256(text)
            if digest in seen_hashes:
                counts["duplicate_documents"] += 1
                continue
            seen_hashes.add(digest)
            chunks = make_chunks(text)
            for index, chunk in enumerate(chunks):
                example = {
                    "text": chunk,
                    "metadata": {
                        "doc_id": record["doc_id"],
                        "file_name": record["file_name"],
                        "relative_path": record["relative_path"],
                        "procurement_category": record["procurement_category"],
                        "document_type": record["document_type"],
                        "chunk_index": index,
                        "chunk_count": len(chunks),
                        "source_sha256": digest,
                        "permission_status": record["permission_status"],
                        "classification_status": record["classification_status"],
                        "review_required": record["permission_status"] != "VERIFIED" or record["classification_status"] != "VERIFIED",
                    },
                }
                output.write(json.dumps(example, ensure_ascii=False) + "\n")
                counts["chunks"] += 1
            counts["documents"] += 1
    return counts


def main():
    results = process_cleaning()
    records = refresh_document_metadata()
    training_counts = rebuild_training_jsonl(records)
    print(json.dumps({
        "cleaning": {
            "processed": len(results),
            "success": sum(row["status"] == "SUCCESS" for row in results),
            "review_required": sum(row["status"] == "REVIEW_REQUIRED" for row in results),
            "failed": sum(row["status"] == "FAILED" for row in results),
            "flagged_files": [
                {"file": row["source_file"], "flags": row["quality_flags"], "replacement_characters": row["replacement_characters"]}
                for row in results if row["quality_flags"]
            ],
        },
        "training_jsonl": training_counts,
        "output": str(TRAINING_JSONL),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
