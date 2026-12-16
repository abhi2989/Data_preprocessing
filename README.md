# Procurement SLM – Phase 1 Data Collector

This starter project downloads procurement documents from **explicit URLs you add** to `data/sources.csv`.

It does not crawl GeM automatically, bypass login/CAPTCHA, or evade access controls. Use only public direct document URLs that the source permits you to download and reuse. Check the portal's terms and each document's license before using it for model training.

## 1. Setup (Windows PowerShell)

```powershell
cd "C:\My projects\Procurement-SLM-Data-Collector"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Add document URLs

Open `data/sources.csv` in Excel or VS Code. Replace the example URL with a real, publicly accessible **direct file URL**.

Columns:
- `doc_id`: unique ID, e.g. `GEM-001`
- `doc_type`: `tender_notices`, `rfp`, `boq`, `technical_specs`, `contracts`, `bid_proposals`, or `other`
- `source`: e.g. `GeM`, `CPPP`, `WorldBank`
- `source_url`: direct URL to the file, not a search-results page
- `language`, `license`, `owner`, `jurisdiction`, `tender_id`: metadata

The example URL is deliberately a placeholder and will not download a real file.

## 3. Validate before downloading

```powershell
python scripts/collect_documents.py --dry-run
```

## 4. Download

```powershell
python scripts/collect_documents.py
```

Optional:
```powershell
python scripts/collect_documents.py --max-mb 30 --delay 2
```

## 5. Output

- `data/raw/<category>/`: downloaded original files
- `metadata/document_inventory.csv`: spreadsheet-friendly inventory
- `metadata/documents.jsonl`: one metadata record per line

The collector:
- accepts HTTP/HTTPS direct URLs only
- supports PDF, DOC, DOCX, XLS, XLSX, CSV, TXT and HTML
- limits file size (default 50 MB)
- records SHA-256 hashes and flags identical files
- writes failed-download reasons to the inventory
- uses a delay between requests

## Important limitations

Some GeM links may require a browser session, login, or portal interaction. This script intentionally does not automate those restricted flows. For such documents, use the portal's permitted manual download or an official API/bulk export if available, then record the source and license in the inventory. Do not put credentials, cookies, OTPs, or private bidder documents in this project.
