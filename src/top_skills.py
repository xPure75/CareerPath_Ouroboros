"""Top skills by role (CP-22).

``top_skills(role)`` returns the skills employers ask for most for one role,
ranked by the share of the role's postings that mention them. It reads the
per-role counts in data/app/ (built by src/build_app_data.py, CP-88):

    roles.csv              role, postings
    role_skill_counts.csv  role, skill, postings, share

Rules:
- Ranked by share, highest first. Ties share a rank (1, 2, 2, 4) and are listed
  alphabetically.
- At most ``n`` skills (default 10). If skills tie for the last place, the list
  still stops at ``n``.
- A role that is in roles.csv but has no skill rows returns an empty list (CP-44).
- A role that is not in roles.csv raises UnknownRoleError.
- Role names match without regard to case or extra spaces.

Run from the repo root:

    python src/top_skills.py "Data Analyst"
    python src/top_skills.py "Data Analyst" --n 5 --data tests/fixtures/app
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
from pathlib import Path

from config import REPO_ROOT

DEFAULT_APP_DATA = REPO_ROOT / "data" / "app"
DEFAULT_N = 10


class UnknownRoleError(KeyError):
    """The role is not in roles.csv."""

    def __str__(self) -> str:  # KeyError would print the repr with quotes
        return f"Unknown role: {self.args[0]}"


def _key(role: str) -> str:
    return " ".join(role.split()).casefold()


@dataclass
class RoleSkillCounts:
    """Postings per role and per (role, skill), as read from data/app/."""

    roles: dict[str, int]  # role -> postings
    categories: dict[str, str] = field(default_factory=dict)  # skill -> category
    skills: dict[str, list[dict]] = field(default_factory=dict)  # role -> skill rows
    _names: dict[str, str] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self._names = {_key(r): r for r in self.roles}

    def resolve(self, role: str) -> str:
        """The role's name as written in roles.csv, or UnknownRoleError."""
        try:
            return self._names[_key(role or "")]
        except KeyError:
            raise UnknownRoleError(role) from None


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_role_skill_counts(data_dir: str | Path = DEFAULT_APP_DATA) -> RoleSkillCounts:
    data_dir = Path(data_dir)
    roles = {r["role"]: int(r["postings"]) for r in _read(data_dir / "roles.csv")}
    categories: dict[str, str] = {}
    skills_path = data_dir / "skills.csv"
    if skills_path.exists():
        categories = {r["skill"]: r.get("category") or "" for r in _read(skills_path)}
    skills: dict[str, list[dict]] = {}
    for r in _read(data_dir / "role_skill_counts.csv"):
        skills.setdefault(r["role"], []).append(
            {"skill": r["skill"], "postings": int(r["postings"]), "share": float(r["share"])}
        )
    return RoleSkillCounts(roles=roles, categories=categories, skills=skills)


def top_skills(
    role: str, n: int = DEFAULT_N, counts: RoleSkillCounts | None = None
) -> list[dict]:
    """Top ``n`` skills for ``role``: dicts with rank, skill, category, postings, share."""
    if n < 1:
        raise ValueError("n must be at least 1")
    counts = counts or load_role_skill_counts()
    name = counts.resolve(role)
    rows = sorted(counts.skills.get(name, []), key=lambda r: (-r["share"], r["skill"]))
    out, prev, rank = [], None, 0
    for i, r in enumerate(rows[:n], start=1):
        if r["share"] != prev:
            rank, prev = i, r["share"]
        out.append({"rank": rank, "category": counts.categories.get(r["skill"], ""), **r})
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("role")
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--data", type=Path, default=DEFAULT_APP_DATA)
    args = parser.parse_args(argv)

    counts = load_role_skill_counts(args.data)
    try:
        rows = top_skills(args.role, args.n, counts)
    except UnknownRoleError as e:
        parser.exit(1, f"{e}\n")
    name = counts.resolve(args.role)
    print(f"Top skills for {name} ({counts.roles[name]} postings)")
    if not rows:
        print("No skill data for this role yet.")
    for r in rows:
        print(f"{r['rank']:>3}. {r['skill']:<22} {r['share']:>6.1%}  ({r['postings']} postings)")


if __name__ == "__main__":
    main()
