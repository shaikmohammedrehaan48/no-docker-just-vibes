"""Configuration for the ETL pipeline."""

from dataclasses import dataclass


@dataclass
class APIConfig:
    """Settings for the free public API source."""
    base_url: str = "https://randomuser.me/api/"
    results: int = 50          # number of records to fetch per run
    timeout: int = 30          # request timeout in seconds
    retries: int = 3           # max retry attempts on failure
    backoff_factor: float = 1.0  # seconds to wait between retries


@dataclass
class StorageConfig:
    """Settings for where cleaned data is stored."""
    db_path: str = "etl_pipeline.db"
    table_name: str = "users"
    csv_path: str = "cleaned_users.csv"


@dataclass
class PipelineConfig:
    api: APIConfig = None
    storage: StorageConfig = None

    def __post_init__(self):
        if self.api is None:
            self.api = APIConfig()
        if self.storage is None:
            self.storage = StorageConfig()
