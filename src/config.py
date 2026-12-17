"""Shared paths and column mapping for the LinkedIn job postings dataset (CP-78)."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Only clean_postings.py reads RAW_POSTINGS; all other scripts default to DEFAULT_POSTINGS.
RAW_POSTINGS = REPO_ROOT / "data" / "raw" / "linkedin_job_postings_2023-2024.csv"
DEFAULT_POSTINGS = REPO_ROOT / "data" / "processed" / "clean_postings.csv"

# Raw LinkedIn column name -> internal column name used across src/
COLUMN_MAP: dict[str, str] = {
    "job_id": "posting_id",
    "title": "job_title",
    "formatted_experience_level": "experience_level",
}

# Standard columns kept from the LinkedIn dataset
COLUMNS: tuple[str, ...] = (
    "posting_id",
    "job_title",
    "experience_level",
    "description",
    "company_name",
    "location",
    "normalized_salary",
)


def normalize_row(row: dict[str, str]) -> dict[str, str]:
    """Return a copy of ``row`` with LinkedIn column names mapped to internal names."""
    out = dict(row)
    for raw_col, std_col in COLUMN_MAP.items():
        if std_col not in out and raw_col in out:
            out[std_col] = out.pop(raw_col)
    return out
