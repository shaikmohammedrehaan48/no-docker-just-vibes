"""Load layer: store cleaned data into SQLite and CSV."""

import csv
import logging
import sqlite3
from typing import List, Dict, Any

from config import StorageConfig

logger = logging.getLogger(__name__)

# Canonical column order for the database table and CSV.
COLUMNS = [
    "gender", "name_title", "name_first", "name_last", "email", "phone",
    "cell", "location_street_number", "location_street_name", "location_city",
    "location_state", "location_country", "location_postcode",
    "location_coordinates_latitude", "location_coordinates_longitude",
    "location_timezone_offset", "location_timezone_description", "login_uuid",
    "login_username", "login_password", "login_salt", "login_md5", "login_sha1",
    "login_sha256", "dob_date", "dob_age", "registered_date",
    "registered_age", "id_name", "id_value", "picture_large",
    "picture_medium", "picture_thumbnail", "nat",
]


def _row_values(record: Dict[str, Any]) -> List[Any]:
    """Extract values from a record dict in canonical column order."""
    return [record.get(col, "") for col in COLUMNS]


def init_db(db_path: str, table_name: str) -> None:
    """Create the storage table if it does not already exist."""
    columns_sql = ", ".join(f'"{col}" TEXT' for col in COLUMNS)
    create_sql = f"""
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            {columns_sql},
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    with sqlite3.connect(db_path) as conn:
        conn.execute(create_sql)
        conn.commit()
    logger.info("Database table '%s' is ready at %s", table_name, db_path)


def load_to_sqlite(
    records: List[Dict[str, Any]],
    storage_config: StorageConfig,
) -> int:
    """Insert cleaned records into SQLite. Returns the number of rows inserted."""
    if not records:
        logger.warning("No records to load into SQLite.")
        return 0

    init_db(storage_config.db_path, storage_config.table_name)

    placeholders = ", ".join("?" for _ in COLUMNS)
    insert_sql = f"""
        INSERT INTO "{storage_config.table_name}" (
            {", ".join(f'"{col}"' for col in COLUMNS)}
        ) VALUES ({placeholders})
    """

    inserted = 0
    with sqlite3.connect(storage_config.db_path) as conn:
        conn.executemany(insert_sql, [_row_values(r) for r in records])
        conn.commit()
        inserted = conn.total_changes  # approx; safer to count below
    # exact count
    inserted = len(records)
    logger.info("Loaded %d record(s) into SQLite table '%s'", inserted, storage_config.table_name)
    return inserted


def load_to_csv(
    records: List[Dict[str, Any]],
    storage_config: StorageConfig,
) -> int:
    """Write cleaned records to a CSV file. Returns the number of rows written."""
    if not records:
        logger.warning("No records to write to CSV.")
        return 0

    with open(storage_config.csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow({col: record.get(col, "") for col in COLUMNS})

    logger.info("Wrote %d record(s) to CSV file '%s'", len(records), storage_config.csv_path)
    return len(records)


def load(
    records: List[Dict[str, Any]],
    storage_config: StorageConfig,
) -> Dict[str, int]:
    """Load records into both SQLite and CSV. Returns a summary dict."""
    sqlite_count = load_to_sqlite(records, storage_config)
    csv_count = load_to_csv(records, storage_config)
    return {"sqlite": sqlite_count, "csv": csv_count}
