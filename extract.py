"""Extract layer: fetch raw data from a free public API."""

import time
import logging
from typing import List, Dict, Any

import requests

from config import APIConfig

logger = logging.getLogger(__name__)


def fetch_users(api_config: APIConfig) -> List[Dict[str, Any]]:
    """
    Fetch user records from the free RandomUser API.

    Implements a simple retry loop with linear backoff so transient
    network errors don't break the pipeline.
    """
    params = {"results": api_config.results}
    last_error = None

    for attempt in range(1, api_config.retries + 1):
        try:
            logger.info(
                "Fetching %d user(s) from %s (attempt %d/%d)",
                api_config.results,
                api_config.base_url,
                attempt,
                api_config.retries,
            )
            response = requests.get(
                api_config.base_url,
                params=params,
                timeout=api_config.timeout,
            )
            response.raise_for_status()
            payload = response.json()

            users = payload.get("results", [])
            if not users:
                raise ValueError("API returned an empty results list")

            logger.info("Successfully extracted %d record(s)", len(users))
            return users

        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            logger.warning("Attempt %d failed: %s", attempt, exc)
            if attempt < api_config.retries:
                sleep_for = api_config.backoff_factor * attempt
                logger.info("Retrying in %.1f second(s)...", sleep_for)
                time.sleep(sleep_for)

    logger.error("All %d fetch attempts failed.", api_config.retries)
    raise RuntimeError(f"Failed to extract data after {api_config.retries} attempts") from last_error
