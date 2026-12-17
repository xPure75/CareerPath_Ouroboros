"""Skill gap (CP-32) and role comparison (CP-92) from the role-skill counts.

DEMO BRANCH stand-in for Elton's and Kainen's tickets (written with Claude Code via Matthew), so the Skill Gap and
Compare Roles pages can be seen working. The shapes match api/models.py.
"""

from __future__ import annotations

from top_skills import RoleSkillCounts, _key

IN_DEMAND = 0.2  # a skill counts for a role when at least 20% of its postings ask for it
MAX_MISSING = 5
MAX_PER_LIST = 10


def _shares(counts: RoleSkillCounts, role: str, floor: float) -> dict[str, float]:
    return {r["skill"]: r["share"] for r in counts.skills.get(role, []) if r["share"] >= floor}


def resolve_skills(names: list[str], known: list[str]) -> list[str]:
    """The picked skills as standard names, unknown ones dropped, no repeats."""
    lookup = {_key(s): s for s in known}
    out: list[str] = []
    for n in names:
        s = lookup.get(_key(n))
        if s and s not in out:
            out.append(s)
    return out


def skill_gap(mine: list[str], counts: RoleSkillCounts) -> list[dict]:
    """Roles ranked by how much of their in-demand skills the user already has.

    match_score = share-weighted coverage: the in-demand skills the user has,
    weighted by how often the role asks for them, over all its in-demand skills.
    """
    have = set(mine)
    matches = []
    for role in counts.roles:
        wanted = _shares(counts, role, IN_DEMAND)
        total = sum(wanted.values())
        if not total:
            continue
        hit = [s for s in wanted if s in have]
        if not hit:
            continue
        missing = sorted((s for s in wanted if s not in have), key=lambda s: (-wanted[s], s))
        matches.append(
            {
                "role": role,
                "match_score": round(sum(wanted[s] for s in hit) / total, 2),
                "matched_skills": sorted(hit, key=lambda s: (-wanted[s], s)),
                "missing_skills": [{"skill": s, "share": wanted[s]} for s in missing[:MAX_MISSING]],
            }
        )
    matches.sort(key=lambda m: (-m["match_score"], m["role"]))
    return matches


def compare_roles(role_a: str, role_b: str, counts: RoleSkillCounts) -> dict:
    """Skills both roles ask for, and those only one does (UnknownRoleError for a bad role)."""
    a, b = counts.resolve(role_a), counts.resolve(role_b)
    sa, sb = _shares(counts, a, IN_DEMAND), _shares(counts, b, IN_DEMAND)
    shared = sorted(set(sa) & set(sb), key=lambda s: (-(sa[s] + sb[s]), s))
    only_a = sorted(set(sa) - set(sb), key=lambda s: (-sa[s], s))
    only_b = sorted(set(sb) - set(sa), key=lambda s: (-sb[s], s))
    return {
        "role_a": a,
        "role_b": b,
        "shared": [{"skill": s, "share_a": sa[s], "share_b": sb[s]} for s in shared[:MAX_PER_LIST]],
        "only_a": [{"skill": s, "share": sa[s]} for s in only_a[:MAX_PER_LIST]],
        "only_b": [{"skill": s, "share": sb[s]} for s in only_b[:MAX_PER_LIST]],
    }
