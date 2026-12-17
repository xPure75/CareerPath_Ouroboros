"""Load the app data once at startup (CP-71).

The files come from data/app/ (built by src/build_app_data.py, CP-88). Set
CAREERPATH_DATA_DIR to read another folder, for example the test fixture:

    CAREERPATH_DATA_DIR=tests/fixtures/app uvicorn api.main:app --reload
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path

from top_skills import DEFAULT_APP_DATA, RoleSkillCounts, load_role_skill_counts

REQUIRED_FILES = ("roles.csv", "skills.csv", "role_skill_counts.csv")


class AppDataError(RuntimeError):
    """data/app/ is missing or incomplete."""


@dataclass
class AppData:
    counts: RoleSkillCounts
    skills: list[dict]  # skill, category, postings; most asked for first

    @property
    def roles(self) -> list[dict]:
        return [
            {"role": r, "postings": n}
            for r, n in sorted(self.counts.roles.items(), key=lambda kv: (-kv[1], kv[0]))
        ]


def data_dir() -> Path:
    return Path(os.environ.get("CAREERPATH_DATA_DIR") or DEFAULT_APP_DATA)


def load_app_data(path: str | Path | None = None) -> AppData:
    path = Path(path) if path else data_dir()
    missing = [f for f in REQUIRED_FILES if not (path / f).exists()]
    if missing:
        raise AppDataError(
            f"{path} is missing {', '.join(missing)}. Build it with src/build_app_data.py "
            "(CP-88), or set CAREERPATH_DATA_DIR=tests/fixtures/app to use the sample data."
        )
    with (path / "skills.csv").open(encoding="utf-8", newline="") as f:
        skills = [
            {"skill": r["skill"], "category": r.get("category") or "", "postings": int(r["postings"])}
            for r in csv.DictReader(f)
        ]
    skills.sort(key=lambda s: (-s["postings"], s["skill"]))
    return AppData(counts=load_role_skill_counts(path), skills=skills)
