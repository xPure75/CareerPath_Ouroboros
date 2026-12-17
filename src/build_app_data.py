"""Build data/app/ (roles, skills, role-skill counts) for the web app.

LOCAL TEST STAND-IN for CP-88 (Wilson's ticket). It reads the postings that
already have skills and maps each job title to a standard role with
data/title_roles.csv, so the site can run end to end before CP-88 lands.

Run from the repo root:

    python src/build_app_data.py
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POSTINGS = REPO_ROOT / "data" / "postings_with_skills.csv"
DEFAULT_ROLES = REPO_ROOT / "data" / "title_roles.csv"
DEFAULT_DICTIONARY = REPO_ROOT / "data" / "skill_dictionary.csv"
DEFAULT_OUT = REPO_ROOT / "data" / "app"

# words that say the level or place, not the job
NOISE = re.compile(r"\((?:remote|hybrid|onsite)\)|\b(?:sr|jr|senior|junior|lead|i{1,3}|iv)\b\.?", re.I)


def title_key(title: str) -> str:
    t = NOISE.sub(" ", title or "")
    t = re.sub(r"[^a-z0-9 ]+", " ", t.lower())
    return " ".join(t.split())


def load_role_lookup(path: Path) -> dict[str, str]:
    lookup = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            role = row["role"].strip()
            for name in [role, *(row.get("aliases") or "").split(";")]:
                if title_key(name):
                    lookup[title_key(name)] = role
    return lookup


def load_categories(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["skill"]: r.get("category") or "" for r in csv.DictReader(f)}


def build(postings: Path, roles_file: Path, dictionary: Path, out: Path) -> dict:
    lookup = load_role_lookup(roles_file)
    categories = load_categories(dictionary)
    role_postings: Counter = Counter()
    role_skills: dict[str, Counter] = defaultdict(Counter)
    skill_postings: Counter = Counter()
    unmapped = 0
    with postings.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            role = lookup.get(title_key(row["job_title"]))
            if not role:
                unmapped += 1
                continue
            role_postings[role] += 1
            skills = {s.strip() for s in (row.get("skills") or "").split(";") if s.strip()}
            role_skills[role].update(skills)
            skill_postings.update(skills)

    out.mkdir(parents=True, exist_ok=True)
    with (out / "roles.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["role", "postings"])
        w.writerows(sorted(role_postings.items(), key=lambda kv: (-kv[1], kv[0])))
    with (out / "skills.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["skill", "category", "postings"])
        for skill, n in sorted(skill_postings.items(), key=lambda kv: (-kv[1], kv[0])):
            w.writerow([skill, categories.get(skill, ""), n])
    with (out / "role_skill_counts.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["role", "skill", "postings", "share"])
        for role in sorted(role_skills):
            for skill, n in sorted(role_skills[role].items(), key=lambda kv: (-kv[1], kv[0])):
                w.writerow([role, skill, n, round(n / role_postings[role], 4)])
    return {"roles": len(role_postings), "postings": sum(role_postings.values()), "unmapped": unmapped}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--postings", type=Path, default=DEFAULT_POSTINGS)
    p.add_argument("--roles", type=Path, default=DEFAULT_ROLES)
    p.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = p.parse_args(argv)
    s = build(a.postings, a.roles, a.dictionary, a.out)
    print(f"{s['postings']} postings in {s['roles']} roles ({s['unmapped']} titles unmapped) -> {a.out}")


if __name__ == "__main__":
    main()
