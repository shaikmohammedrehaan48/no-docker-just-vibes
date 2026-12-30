"""Transform layer: clean and normalize raw API records."""

import logging
import re
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# Fields to drop after flattening because they are nested objects.
_DROP_NESTED = {"location", "login", "dob", "registered", "id", "picture"}


def _flatten_record(record: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """Recursively flatten a nested dict into dot-separated keys."""
    flat: Dict[str, Any] = {}
    for key, value in record.items():
        new_key = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            flat.update(_flatten_record(value, new_key))
        else:
            flat[new_key] = value
    return flat


def _clean_email(email: str) -> str:
    """Normalize an email address (strip whitespace, lowercase)."""
    if not email:
        return ""
    return email.strip().lower()


def _clean_phone(phone: str) -> str:
    """Keep only digits and a leading plus for phone numbers."""
    if not phone:
        return ""
    cleaned = re.sub(r"[^\d+]", "", phone)
    return cleaned


def _iso_date(date_str: str) -> str:
    """Return a date string trimmed to the date portion (YYYY-MM-DD)."""
    if not date_str:
        return ""
    # RandomUser returns ISO 8601 like "1985-04-12T12:34:56.789Z"
    return date_str.split("T")[0] if "T" in date_str else date_str


def clean_user(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clean a single raw user record.

    Steps:
      1. Flatten nested JSON into dot-separated columns.
      2. Drop the original nested objects.
      3. Normalize email, phone, and dates.
      4. Fill missing values with sensible defaults.
    """
    flat = _flatten_record(record)

    # Remove nested objects that were already flattened.
    for nested in _DROP_NESTED:
        flat.pop(nested, None)

    cleaned: Dict[str, Any] = {
        "gender": flat.get("gender") or "",
        "name_title": flat.get("name.title") or "",
        "name_first": flat.get("name.first") or "",
        "name_last": flat.get("name.last") or "",
        "email": _clean_email(flat.get("email")),
        "phone": _clean_phone(flat.get("phone")),
        "cell": _clean_phone(flat.get("cell")),
        "location_street_number": flat.get("location.street.number") or "",
        "location_street_name": flat.get("location.street.name") or "",
        "location_city": flat.get("location.city") or "",
        "location_state": flat.get("location.state") or "",
        "location_country": flat.get("location.country") or "",
        "location_postcode": flat.get("location.postcode") or "",
        "location_coordinates_latitude": flat.get("location.coordinates.latitude") or "",
        "location_coordinates_longitude": flat.get("location.coordinates.longitude") or "",
        "location_timezone_offset": flat.get("location.timezone.offset") or "",
        "location_timezone_description": flat.get("location.timezone.description") or "",
        "login_uuid": flat.get("login.uuid") or "",
        "login_username": flat.get("login.username") or "",
        "login_password": flat.get("login.password") or "",
        "login_salt": flat.get("login.salt") or "",
        "login_md5": flat.get("login.md5") or "",
        "login_sha1": flat.get("login.sha1") or "",
        "login_sha256": flat.get("login.sha256") or "",
        "dob_date": _iso_date(flat.get("dob.date")),
        "dob_age": flat.get("dob.age") if flat.get("dob.age") is not None else "",
        "registered_date": _iso_date(flat.get("registered.date")),
        "registered_age": flat.get("registered.age") if flat.get("registered.age") is not None else "",
        "id_name": flat.get("id.name") or "",
        "id_value": flat.get("id.value") or "",
        "picture_large": flat.get("picture.large") or "",
        "picture_medium": flat.get("picture.medium") or "",
        "picture_thumbnail": flat.get("picture.thumbnail") or "",
        "nat": flat.get("nat") or "",
    }

    return cleaned


def clean_users(raw_users: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Clean a list of raw user records and drop duplicates by email.

    Returns the cleaned, de-duplicated list.
    """
    logger.info("Starting transformation of %d record(s)", len(raw_users))

    cleaned: List[Dict[str, Any]] = []
    seen_emails = set()

    for record in raw_users:
        try:
            record = clean_user(record)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Skipping malformed record: %s", exc)
            continue

        email = record["email"]
        if email and email in seen_emails:
            logger.debug("Dropping duplicate email: %s", email)
            continue
        if email:
            seen_emails.add(email)

        cleaned.append(record)

    logger.info("Transformation complete: %d clean record(s)", len(cleaned))
    return cleaned
