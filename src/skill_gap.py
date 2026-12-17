"""Skill-gap matching against role skill profiles (CP-32, CP-45, CP-46).

``match_roles(my_skills)`` ranks roles by how many of the user's skills they
share (breaking ties by share-weighted coverage, role postings, and role name),
excludes roles with zero matched skills, and lists the missing in-demand
skills for each matched role ordered most requested first.

Run from the repo root:

    python src/skill_gap.py SQL Python Excel
    python src/skill_gap.py SQL Python Excel --data tests/fixtures/app
"""

from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from skill_dictionary import DEFAULT_DICTIONARY_PATH, SkillDictionary, _squash, load_skill_dictionary
from top_skills import DEFAULT_APP_DATA, RoleSkillCounts, load_role_skill_counts

_SHORT = 2


@lru_cache(maxsize=1)
def _default_dictionary() -> SkillDictionary | None:
    if DEFAULT_DICTIONARY_PATH.exists():
        return load_skill_dictionary(DEFAULT_DICTIONARY_PATH)
    return None


def _known_skill_lookup(counts: RoleSkillCounts) -> tuple[dict[str, str], set[str]]:
    """Map casefolded skill names in ``counts`` -> canonical name, plus exact short terms."""
    by_lower: dict[str, str] = {}
    short_exact: set[str] = set()
    all_names = set(counts.categories) | {
        row["skill"] for rows in counts.skills.values() for row in rows
    }
    for name in sorted(all_names):
        by_lower.setdefault(name.casefold(), name)
        if len(name) <= _SHORT:
            short_exact.add(name)
    return by_lower, short_exact


def normalize_skills(
    raw_skills: Iterable[str],
    counts: RoleSkillCounts | None = None,
    sd: SkillDictionary | None = None,
) -> list[str]:
    """Normalize user skill inputs to standard names, preserving order and dropping blanks/dupes."""
    dictionary = sd if sd is not None else _default_dictionary()
    by_lower, short_exact = _known_skill_lookup(counts) if counts is not None else ({}, set())

    normalized: list[str] = []
    seen: set[str] = set()
    for raw in raw_skills:
        term = _squash(raw or "")
        if not term:
            continue
        canonical = dictionary.normalize(term) if dictionary is not None else None
        if canonical is None and counts is not None:
            if len(term) > _SHORT or term in short_exact:
                canonical = by_lower.get(term.casefold())
        name = canonical or term
        if name not in seen:
            seen.add(name)
            normalized.append(name)
    return normalized


def match_roles(
    my_skills: Iterable[str],
    counts: RoleSkillCounts | None = None,
    sd: SkillDictionary | None = None,
) -> dict:
    """Rank matching roles for ``my_skills`` and list missing in-demand skills per role."""
    counts = counts or load_role_skill_counts()
    skills = normalize_skills(my_skills, counts=counts, sd=sd)
    if not skills:
        return {"skills": [], "matches": []}

    selected = set(skills)
    ranked_rows: list[tuple[tuple[int, float, int, str], dict]] = []

    for role, rows in counts.skills.items():
        if not rows:
            continue
        ordered = sorted(rows, key=lambda r: (-r["share"], r["skill"]))
        matched = [r for r in ordered if r["skill"] in selected]
        if not matched:
            continue

        total_share = sum(r["share"] for r in ordered)
        matched_share = sum(r["share"] for r in matched)
        raw_score = matched_share / total_share if total_share > 0 else 0.0
        match_score = min(1.0, round(raw_score, 4))

        missing = [
            {"skill": r["skill"], "share": r["share"]}
            for r in ordered
            if r["skill"] not in selected
        ]
        sort_key = (-len(matched), -raw_score, -counts.roles.get(role, 0), role)
        ranked_rows.append(
            (
                sort_key,
                {
                    "role": role,
                    "match_score": match_score,
                    "matched_skills": [r["skill"] for r in matched],
                    "missing_skills": missing,
                },
            )
        )

    ranked_rows.sort(key=lambda item: item[0])
    return {"skills": skills, "matches": [entry for _, entry in ranked_rows]}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("skills", nargs="*")
    parser.add_argument("--data", type=Path, default=DEFAULT_APP_DATA)
    args = parser.parse_args(argv)

    counts = load_role_skill_counts(args.data)
    result = match_roles(args.skills, counts=counts)
    print(f"Skills: {', '.join(result['skills']) or '(none)'}")
    if not result["matches"]:
        print("No roles match these skills.")
        return
    for match in result["matches"]:
        print(
            f"- {match['role']} ({match['match_score']:.0%}, "
            f"matched: {', '.join(match['matched_skills'])})"
        )
        if match["missing_skills"]:
            top_missing = ", ".join(
                f"{m['skill']} ({m['share']:.0%})" for m in match["missing_skills"][:5]
            )
            print(f"    missing: {top_missing}")


if __name__ == "__main__":
    main()
