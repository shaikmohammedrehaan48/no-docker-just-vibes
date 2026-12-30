"""Main ETL pipeline orchestration."""

import logging
import sys
from typing import Dict, Any

from config import PipelineConfig
from extract import fetch_users
from transform import clean_users
from load import load

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger("etl_pipeline")


def run_pipeline(config: PipelineConfig = None) -> Dict[str, Any]:
    """
    Run the full ETL pipeline:
      1. Extract raw records from the free API.
      2. Transform / clean the records.
      3. Load the cleaned records into SQLite and CSV.

    Returns a summary dictionary with counts at each stage.
    """
    if config is None:
        config = PipelineConfig()

    logger.info("===== ETL Pipeline starting =====")

    # 1. Extract
    raw_users = fetch_users(config.api)

    # 2. Transform
    clean_records = clean_users(raw_users)

    # 3. Load
    summary = load(clean_records, config.storage)

    result = {
        "extracted": len(raw_users),
        "cleaned": len(clean_records),
        "loaded_sqlite": summary["sqlite"],
        "loaded_csv": summary["csv"],
    }

    logger.info("===== ETL Pipeline complete =====")
    logger.info("Summary: %s", result)
    return result


if __name__ == "__main__":
    run_pipeline()
