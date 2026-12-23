# DataTrust | Smart Data Quality & Integrity Platform

A full-stack web application for detecting, understanding and correcting data-quality issues in structured customer datasets. DataTrust combines a Python/Flask processing pipeline with an interactive JavaScript dashboard, SQLite reporting and CSV export.

**Business problem:** Inconsistent customer records, missing information and duplicate rows can undermine operational reporting and downstream decisions. DataTrust makes these issues visible before the data enters business workflows.

**Stack:** Python · Flask · Pandas · NumPy · SQLite · REST APIs · JavaScript · HTML/CSS · Chart.js · Leaflet · Gunicorn

## Demo

- Existing deployed application: [DataTrust on Render](https://datatrust-b3rg.onrender.com) (may need time to wake up; the portfolio update must be deployed separately).
- Use only fictional data in a public demo. The original design is preserved.
- Download or upload the included [synthetic sample](data/sample_customers.csv).

### Original dashboard screenshots

These screenshots show the previous UI with historical demonstration metrics, not the new synthetic sample's results.

![DataTrust dashboard](screenshots/dashboard.png)

![Data quality analysis](screenshots/analysis.png)

![Data quality insights](screenshots/insights.png)

## Features

- Upload CSV datasets and identify missing values and invalid email/phone formats.
- Detect duplicate customer records using normalized name and email.
- Calculate a transparent, weighted data-quality score and provide record-level issue suggestions.
- Standardize names, emails, phones and city fields; show a before/after preview.
- Visualize issue distribution, score, city distribution and supported geographic coordinates.
- Download cleaned CSV exports.
- Persist analysis summaries in SQLite; authorized local users may explicitly opt into storing records.

## Architecture

```mermaid
flowchart TD
    U[User selects CSV] --> F[Flask REST endpoints]
    F --> V[CSV parsing and validation]
    V --> D[Duplicate detection]
    D --> Q[Quality scoring and issues]
    Q --> DB[(SQLite summaries)]
    Q --> J[Structured JSON results]
    F --> C[Cleaning and standardization]
    C --> E[Session-scoped CSV export]
    C --> J
    J --> UI[JavaScript dashboard and charts]
    E --> UI
```

## Run locally

Tested with Python 3.12. Use Python 3.12 for the pinned dependencies.

```bash
git clone https://github.com/charvi94/DataTrust.git
cd DataTrust
python -m venv .venv
```

Activate your environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and select `data/sample_customers.csv`. Choose **Analyze Dataset**, then **Clean & Standardize Dataset** and download your export.

If PowerShell prevents activation, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe app.py` directly.

## API reference

| Method | Route | Purpose |
|---|---|---|
| GET | / | Dashboard |
| POST | /api/upload | Multipart CSV field `file`; returns validation, issues, duplicates, locations and score |
| POST | /api/clean | Multipart CSV field `file`; returns standardized data, preview and download token |
| GET | /api/download/{filename} | Download using the returned `download_token` within the same browser session |

The original JSON response shape is retained; cleaning now also returns a unique `download_token`. Errors return JSON (400 for invalid input, 413 for oversized requests, 404 for missing/unauthorized downloads). A cookie associates downloads with the originating session. No API secret is required for local operation.

## Verified synthetic sample

The bundled six-row file contains deliberately inconsistent fictional records and reserved .invalid email domains. The regression tests verify:

| Metric | Expected result |
|---|---:|
| Records | 6 |
| Missing cells | 2 |
| Invalid emails | 1 |
| Invalid phones | 1 |
| Duplicate rows (including originals) | 2 |
| Quality score | 73.33/100 |

Email checks validate syntax, not deliverability. Phone checks allow common separators and an optional Indian country code; they do not verify number ownership.

The score uses the original weighted penalty formula:

`score = max(0, 100 × (1 − (0.30 × missing_cells + 0.20 × invalid_emails + 0.20 × invalid_phones + 0.30 × duplicate_rows) / total_rows))`

Missing values count cells, so multiple missing columns can contribute multiple penalties. This is a configurable-in-principle heuristic with fixed code weights, not a universal accuracy metric. Duplicates are flagged rather than automatically deleted; cleaning preserves row count. Record-level missing-value details cover name, email, phone and city, while the total missing count covers all columns.

## Testing

```bash
python -m unittest discover -s tests -v
```

The suite uses a temporary SQLite database and export directory; it verifies validation, scoring, cleaning, API responses, download isolation, invalid requests and optional record persistence. It does not upload data to the live deployment.

The original diagnostic scripts remain available: `python test.py`, `python test_cleaner.py`, and `python db_test.py`.

## Privacy-conscious demo settings

- The API processes raw uploads without keeping a persistent original CSV; limits requests to 5 MB, 10,000 rows and 100 columns.
- SQLite stores aggregate metadata/issue counts by default with a generic filename rather than raw row contents. Set `DATATRUST_STORE_RECORDS=1` only for a controlled, authorized local environment.
- Cleaned exports use unique names and a session-bound download token. They expire after one hour and are removed on later cleaning/download requests; scheduled cleanup is not implemented.
- Formula-like textual values in export CSVs receive a leading apostrophe for spreadsheet safety; the preview is unchanged. Signed plain numeric strings are preserved.
- Debug mode is disabled by default. Generated files, local databases, raw CSVs and secrets are ignored by Git.
- This is a portfolio demo, not a production multi-tenant data platform. Do not submit real customer data. Production use needs authentication, access control, retention policy, rate limits and comprehensive data validation.

For a Render deployment, use build command `pip install -r requirements.txt` and start command `gunicorn app:app`. Set a strong persistent **DATATRUST_SECRET_KEY** in Render environment variables and **DATATRUST_SECURE_COOKIE=1** for HTTPS. Without a configured secret, a temporary process-specific value is generated; restarting or multiple workers can invalidate sessions. For multi-instance deployment, configure shared storage and a consistent secret. Optional local paths: `DATATRUST_DB_PATH` and `DATATRUST_CLEANED_DIR`.

## Project structure

```text
DataTrust/
├── app.py                    # Flask routes and orchestration
├── services/
│   ├── validator.py
│   ├── duplicate_detector.py
│   ├── quality_scorer.py
│   ├── cleaner.py
│   └── database.py
├── static/                   # Original CSS and JavaScript
├── templates/index.html
├── screenshots/              # Historical UI previews
├── data/sample_customers.csv  # Fictional example
├── tests/test_datatrust.py
├── test.py
├── test_cleaner.py
├── db_test.py
├── requirements.txt
├── README.md
└── LICENSE
```

## Further improvements

Introduce consistent schema contracts and configurable rule weights, extract route orchestration into smaller modules, add CI, and support authorized enterprise connectors with audit logging. No LLM or agent is used at runtime; validation is deterministic and explainable.

## License

See [LICENSE](LICENSE).
