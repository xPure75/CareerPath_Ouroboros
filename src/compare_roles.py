"""Compare two roles (CP-25, CP-92).

``compare_roles(a, b)`` shows which skills two roles share and which are unique to
each, for someone deciding between careers. It reads the per-role counts in
data/app/ (built by src/build_app_data.py, CP-88), the same data as top_skills.

The result has the shape of CompareResponse in api/models.py (CP-91):

    role_a, role_b   the role names as written in roles.csv
    shared           skills both roles ask for, with each role's share
    only_a           skills only role a asks for, with its share
    only_b           skills only role b asks for, with its share

Rules:
- A skill belongs to a role when the role has a row for it in role_skill_counts.csv.
- shared is ordered by the average of the two shares, highest first; only_a and
  only_b by share, highest first. Ties are listed alphabetically.
- A role that is in roles.csv but has no skill rows has nothing to share, so all
  three lists come out empty or one-sided (CP-44).
- A role that is not in roles.csv raises UnknownRoleError.
- Role names match without regard to case or extra spaces.
- Comparing a role with itself is allowed: everything is shared.

Run from the repo root:

    python src/compare_roles.py "Data Analyst" "Data Engineer"
    python src/compare_roles.py "Data Analyst" "Data Engineer" --data tests/fixtures/app
"""

import argparse
from pathlib import Path

from top_skills import DEFAULT_APP_DATA, UnknownRoleError, load_role_skill_counts


def skill_shares(counts, role):
    # {skill: share} for one role, as written in roles.csv
    return {row["skill"]: row["share"] for row in counts.skills.get(role, [])}


def compare_roles(role_a, role_b, counts=None):
    """The skills both roles ask for and the skills only one of them asks for."""
    counts = counts or load_role_skill_counts()
    name_a = counts.resolve(role_a)
    name_b = counts.resolve(role_b)
    share_a = skill_shares(counts, name_a)
    share_b = skill_shares(counts, name_b)

    shared = [
        {"skill": s, "share_a": share_a[s], "share_b": share_b[s]}
        for s in share_a
        if s in share_b
    ]
    shared.sort(key=lambda r: (-(r["share_a"] + r["share_b"]) / 2, r["skill"]))

    only_a = [{"skill": s, "share": share_a[s]} for s in share_a if s not in share_b]
    only_b = [{"skill": s, "share": share_b[s]} for s in share_b if s not in share_a]
    only_a.sort(key=lambda r: (-r["share"], r["skill"]))
    only_b.sort(key=lambda r: (-r["share"], r["skill"]))

    return {"role_a": name_a, "role_b": name_b, "shared": shared, "only_a": only_a, "only_b": only_b}


def print_comparison(result):
    print(f"{result['role_a']} vs {result['role_b']}")
    print(f"\nShared ({len(result['shared'])})")
    for r in result["shared"]:
        print(f"  {r['skill']:<22} {r['share_a']:>6.1%}  {r['share_b']:>6.1%}")
    for key in ("only_a", "only_b"):
        print(f"\nOnly {result['role_' + key[-1]]} ({len(result[key])})")
        for r in result[key]:
            print(f"  {r['skill']:<22} {r['share']:>6.1%}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("role_a")
    parser.add_argument("role_b")
    parser.add_argument("--data", type=Path, default=DEFAULT_APP_DATA)
    args = parser.parse_args(argv)

    counts = load_role_skill_counts(args.data)
    try:
        result = compare_roles(args.role_a, args.role_b, counts)
    except UnknownRoleError as e:
        parser.exit(1, f"{e}\n")
    print_comparison(result)


if __name__ == "__main__":
    main()
