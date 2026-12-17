"""Tests for src/clean_postings.py (CP-33)."""

import csv

from clean_postings import clean
from config import COLUMNS


def test_clean_keeps_standard_columns_and_drops_bad_rows(tmp_path):
    raw = tmp_path / "raw.csv"
    raw.write_text(
        "job_id,title,company_name,description,location,formatted_experience_level,normalized_salary,views\n"
        "1,Data Analyst,Acme,Use SQL daily,Seattle,Entry level,70000,5\n"
        "1,Data Analyst,Acme,Use SQL daily,Seattle,Entry level,70000,5\n"  # same id
        "2,Data Analyst,ACME,Use SQL daily,Remote,,,\n"  # same title, company and text
        "3,,Acme,No title here,Seattle,,,\n"
        "4,Chef,Diner,,Seattle,,,\n"
        "5,Chef,Diner,Cook  food,Seattle,,,\n",
        encoding="utf-8",
    )
    out = tmp_path / "clean.csv"
    stats = clean(raw, out)
    assert stats == {"read": 6, "no_title_or_description": 2, "duplicates": 2, "written": 2}
    with out.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert tuple(reader.fieldnames) == COLUMNS
        rows = list(reader)
    assert [r["posting_id"] for r in rows] == ["1", "5"]
    assert rows[0]["experience_level"] == "Entry level"
