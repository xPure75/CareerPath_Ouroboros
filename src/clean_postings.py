"""Clean the raw LinkedIn postings into data/processed/clean_postings.csv.

CP-33. Written with Claude Code (via Matthew) as a starting point.
Keeps the standard columns (config.COLUMNS), drops postings with no title or
description, and removes duplicates (same id, or same title, company and
description).

Run from the repo root:

    python src/clean_postings.py
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from config import COLUMNS, DEFAULT_POSTINGS, RAW_POSTINGS, normalize_row

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))  # descriptions can be very long


def clean(raw: Path, out: Path) -> dict:
    seen_ids, seen_text = set(), set()
    stats = {"read": 0, "no_title_or_description": 0, "duplicates": 0, "written": 0}
    out.parent.mkdir(parents=True, exist_ok=True)
    with raw.open(encoding="utf-8", newline="") as fin, out.open("w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=list(COLUMNS))
        writer.writeheader()
        for row in csv.DictReader(fin):
            stats["read"] += 1
            row = normalize_row(row)
            rec = {c: " ".join((row.get(c) or "").split()) if c != "description" else (row.get(c) or "").strip() for c in COLUMNS}
            if not rec["job_title"] or not rec["description"]:
                stats["no_title_or_description"] += 1
                continue
            text_key = (rec["job_title"].casefold(), rec["company_name"].casefold(), rec["description"])
            if rec["posting_id"] in seen_ids or text_key in seen_text:
                stats["duplicates"] += 1
                continue
            seen_ids.add(rec["posting_id"])
            seen_text.add(text_key)
            writer.writerow(rec)
            stats["written"] += 1
    return stats


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", type=Path, default=RAW_POSTINGS)
    p.add_argument("--out", type=Path, default=DEFAULT_POSTINGS)
    a = p.parse_args(argv)
    s = clean(a.raw, a.out)
    print(", ".join(f"{k}: {v}" for k, v in s.items()))


if __name__ == "__main__":
    main()
