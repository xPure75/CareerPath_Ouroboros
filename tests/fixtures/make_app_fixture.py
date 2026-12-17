"""Build a small data/app-style fixture from the synthetic postings (CP-71 tests).

The real files in data/app/ come from src/build_app_data.py (CP-88). Until that
lands, the API and its tests run on this fixture, which has the same columns:

    roles.csv             role, postings
    skills.csv            skill, category, postings
    role_skill_counts.csv role, skill, postings, share

It also adds one role with postings but no skill data, for the CP-44 case.

Run from the repo root:

    python tests/fixtures/make_app_fixture.py
"""

from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_dictionary import load_skill_dictionary  # noqa: E402
from title_roles import load_title_roles  # noqa: E402

SOURCE = REPO_ROOT / "data" / "postings_with_skills.csv"
OUT = Path(__file__).resolve().parent / "app"
EMPTY_ROLE = ("Prompt Engineer", 30)  # a role with postings but no skills found


def main() -> None:
    tr = load_title_roles()
    sd = load_skill_dictionary()
    role_postings: Counter = Counter()
    role_skills: dict[str, Counter] = defaultdict(Counter)
    skill_postings: Counter = Counter()

    with SOURCE.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            role = tr.find_role(row["job_title"]) or tr.normalize(row["job_title"])
            if not role:
                continue
            role_postings[role] += 1
            skills = {s.strip() for s in (row.get("skills") or "").split(";") if s.strip()}
            role_skills[role].update(skills)
            skill_postings.update(skills)

    OUT.mkdir(parents=True, exist_ok=True)
    roles = sorted(role_postings.items(), key=lambda kv: (-kv[1], kv[0]))
    roles.append(EMPTY_ROLE)
    with (OUT / "roles.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["role", "postings"])
        w.writerows(roles)
    with (OUT / "skills.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["skill", "category", "postings"])
        for skill, n in sorted(skill_postings.items(), key=lambda kv: (-kv[1], kv[0])):
            w.writerow([skill, sd.categories.get(skill, ""), n])
    with (OUT / "role_skill_counts.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["role", "skill", "postings", "share"])
        for role, total in roles:
            for skill, n in sorted(role_skills[role].items(), key=lambda kv: (-kv[1], kv[0])):
                w.writerow([role, skill, n, round(n / total, 4)])
    print(f"Wrote {len(roles)} roles and {len(skill_postings)} skills to {OUT}")


if __name__ == "__main__":
    main()
