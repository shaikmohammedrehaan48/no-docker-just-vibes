# RandomUser ETL Pipeline

![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![requests >= 2.31.0](https://img.shields.io/badge/requests-%E2%89%A52.31.0-0F172A?style=flat-square)
![Storage: SQLite & CSV](https://img.shields.io/badge/storage-SQLite%20%26%20CSV-059669?style=flat-square)
![AI-Assisted](https://img.shields.io/badge/built%20with-AI%20assistance-6D28D9?style=flat-square)

A small, dependency-light Python ETL pipeline that pulls synthetic user profiles from the free [RandomUser API](https://randomuser.me/api/), flattens and normalizes the nested JSON into a 34-column schema, and writes the result to both a SQLite database and a UTF-8 CSV file.

Only `requests` is installed outside the Python standard library — storage, CSV export, dataclasses, regex cleaning, and logging all rely on built-in modules.

![RandomUser ETL Pipeline workflow diagram](docs/workflow.png)

---

## Why It's Structured This Way

- **One module per concern:** `extract.py`, `transform.py`, and `load.py` stay small and easy to swap independently; `config.py` holds defaults via dataclasses and `pipeline.py` wires them together.
- **Minimal dependencies:** `requests` handles HTTP. Everything else uses `sqlite3`, `csv`, `logging`, `dataclasses`, `re`, and `time`.
- **Resilient fetch loop:** Transient network errors or empty API payloads retry automatically with linear backoff (`backoff_factor * attempt`).
- **Defensive cleaning:** A single malformed record logs a warning and is skipped instead of crashing the rest of the batch.
- **Dual outputs:** SQLite keeps run history across executions (append), while CSV provides a clean snapshot of the latest run (overwrite).

---

## Screenshots & Actual Output

### 1. Pipeline Run

Structured logs streamed to `stdout` across extract, transform, and dual-sink load stages, finishing with a stage summary dictionary.

![Terminal output running python pipeline.py](docs/terminal-run.png)

> *Captured from a live run against `randomuser.me/api/` with output paths redirected to a temporary directory. Default paths write to `./etl_pipeline.db` and `./cleaned_users.csv`.*

### 2. SQLite Storage (`etl_pipeline.db`)

Querying the local SQLite database after three 50-record runs shows 150 rows stored across timestamped batches, 150 distinct emails, and flat queryable columns.

![SQLite query output inspecting etl_pipeline.db](docs/sqlite-preview.png)

### 3. Cleaned CSV Export (`cleaned_users.csv`)

UTF-8 CSV output from the latest 50-row batch. Non-Latin scripts (Persian/Arabic) and European diacritics stay intact, emails are lowercased and trimmed, phone numbers keep only digits and `+`, and ISO timestamps are shortened to `YYYY-MM-DD`.

![Preview table of cleaned_users.csv](docs/csv-preview.png)

### 4. Dataset Profile

Summary charts computed directly from the 150 synthetic records in `etl_pipeline.db` (21 countries, ages 25–82 with mean 53.3, 78 male / 72 female). Note that `id_name` and `id_value` are populated for 77.3% of records because RandomUser omits national ID fields for certain countries.

![Dataset profile charts from etl_pipeline.db](docs/data-profile.png)

---

## Project Layout

```text
randomuser-etl-pipeline/
├── config.py           # APIConfig, StorageConfig, and PipelineConfig dataclasses
├── extract.py          # Fetches JSON from RandomUser API with retry/backoff
├── transform.py        # Flattens nested dicts, normalizes fields, deduplicates batch
├── load.py             # Creates SQLite table, appends rows, exports UTF-8 CSV
├── pipeline.py         # Orchestrates extract -> transform -> load + logging
├── requirements.txt    # requests>=2.31.0
├── docs/               # Workflow diagram and output screenshots
│   ├── workflow.png
│   ├── terminal-run.png
│   ├── sqlite-preview.png
│   ├── csv-preview.png
│   └── data-profile.png
├── .gitignore          # Excludes .venv, bytecode, logs, and generated .db/.csv files
└── README.md
```

Runtime outputs (`etl_pipeline.db` and `cleaned_users.csv`) are generated locally when you run the pipeline and are excluded from version control via `.gitignore`.

---

## Quick Start

**Requirements:** Python 3.8+ and internet access to `https://randomuser.me/api/` (no API key required).

1. Clone the repository:

```bash
git clone https://github.com/shaikmohammedrehaan48/randomuser-etl-pipeline.git
cd randomuser-etl-pipeline
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows (PowerShell/CMD)
```

3. Install the single dependency:

```bash
pip install -r requirements.txt
```

4. Run the pipeline:

```bash
python pipeline.py
```

Running `pipeline.py` creates or appends to `etl_pipeline.db` (table `users`) and writes `cleaned_users.csv` in the project directory.

---

## How Each Stage Works

### Extract — `extract.py`
- Sends `GET https://randomuser.me/api/?results=50` via `requests.get()` with a configurable timeout.
- Validates HTTP status with `response.raise_for_status()` and checks that `payload["results"]` is non-empty.
- On `requests.RequestException` or `ValueError`, waits `backoff_factor * attempt` seconds (1s, then 2s by default) and retries up to `APIConfig.retries` times before raising `RuntimeError`.

### Transform — `transform.py`
- Recursively flattens nested JSON objects (`name`, `location`, `login`, `dob`, `registered`, `id`, `picture`) into dot-separated keys.
- Normalizes `email` (strip + lowercase), `phone` / `cell` (keep digits and `+` via regex `[^\d+]`), and `dob_date` / `registered_date` (ISO 8601 trimmed to `YYYY-MM-DD`).
- Maps each record into 34 canonical columns, replacing missing values with `""` while preserving numeric `0` values for `dob_age` and `registered_age`.
- Drops duplicate records within the current batch based on non-empty email address. Malformed records log a warning and are skipped.

### Load — `load.py`
- **`load_to_sqlite()`:** Ensures the `users` table exists (`id INTEGER PRIMARY KEY AUTOINCREMENT`, 34 `TEXT` columns, and `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP` — **36 columns total**), then bulk-inserts with parameterized `executemany()`. Rows are appended on every run.
- **`load_to_csv()`:** Writes the 34 canonical columns in fixed order using `csv.DictWriter` with UTF-8 encoding and a header row. Overwrites the CSV with the latest batch.

---

## Configuration

All defaults live in [config.py](config.py). You can edit them directly or pass a custom `PipelineConfig` object into `run_pipeline(config)`.

| Config Class | Field | Default | Description |
| :--- | :--- | :--- | :--- |
| `APIConfig` | `base_url` | `"https://randomuser.me/api/"` | Source API endpoint |
| `APIConfig` | `results` | `50` | Number of user records requested per run |
| `APIConfig` | `timeout` | `30` | HTTP request timeout in seconds |
| `APIConfig` | `retries` | `3` | Maximum attempts before raising `RuntimeError` |
| `APIConfig` | `backoff_factor` | `1.0` | Linear backoff multiplier in seconds (`factor * attempt`) |
| `StorageConfig` | `db_path` | `"etl_pipeline.db"` | Output SQLite database path |
| `StorageConfig` | `table_name` | `"users"` | Target SQLite table name |
| `StorageConfig` | `csv_path` | `"cleaned_users.csv"` | Output CSV file path |

Programmatic example:

```python
from config import APIConfig, PipelineConfig, StorageConfig
from pipeline import run_pipeline

cfg = PipelineConfig(
    api=APIConfig(results=25, retries=4),
    storage=StorageConfig(db_path="demo.db", csv_path="demo_users.csv"),
)
summary = run_pipeline(cfg)
print(summary)
```

---

## Inspecting the Output

Using the `sqlite3` CLI:

```bash
sqlite3 -header -column etl_pipeline.db \
  "SELECT name_first, name_last, email, location_country, dob_age FROM users LIMIT 5;"
```

Using Python:

```python
import sqlite3

with sqlite3.connect("etl_pipeline.db") as conn:
    rows = conn.execute(
        "SELECT name_first, name_last, email, location_city FROM users LIMIT 5"
    ).fetchall()

for row in rows:
    print(row)
```

For quick spreadsheet inspection, open `cleaned_users.csv` in Excel, Google Sheets, or any UTF-8-capable editor.

---

## Known Limitations & Potential Improvements

- **Per-batch deduplication only:** Emails are deduplicated inside each run in `transform.py`, and the `users` table does not enforce a `UNIQUE` constraint on `email`. Repeated runs append all cleaned rows to SQLite. Adding `UNIQUE(email)` with `INSERT OR IGNORE` / upsert logic would make runs idempotent.
- **All data columns stored as `TEXT`:** Ages, street numbers, and coordinates are stored as `TEXT` in SQLite for schema simplicity, so numeric filtering requires `CAST(...)` in SQL.
- **No CLI flags yet:** Runtime settings are changed in `config.py` or passed through `PipelineConfig` in Python rather than via `argparse` flags.
- **No automated test suite yet:** Adding `pytest` tests for `_flatten_record`, field normalizers, and mocked retry handling in `fetch_users()` would make changes safer.
- **Adapting to another API:** Update `fetch_users()` in `extract.py`, remap fields in `clean_user()` inside `transform.py`, and keep `COLUMNS` in `load.py` aligned.

---

## Synthetic Data Note

All user records returned by `https://randomuser.me/api/` — including names, addresses, emails, phone numbers, login passwords, hashes, and ID fields — are **synthetic placeholder profiles** generated for testing and learning. No real personal data is collected or stored.

---

## Built With AI Assistance

This project was built with **AI assistance** across code scaffolding, documentation, and the generated workflow diagram and dataset profile visuals. The pipeline was run and verified directly against the live RandomUser API, the SQLite and CSV outputs were inspected locally, and the repository contents were reviewed and cleaned before publishing.
