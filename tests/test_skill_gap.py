"""Tests for skill_gap (CP-32, CP-45, CP-46) on tests/fixtures/app/."""

from pathlib import Path

import pytest

from api.models import SkillGapResponse
from skill_gap import main, match_roles, normalize_skills
from top_skills import RoleSkillCounts, load_role_skill_counts

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "app"


@pytest.fixture(scope="module")
def counts() -> RoleSkillCounts:
    return load_role_skill_counts(FIXTURE)


def test_normal_skill_list_ranks_by_shared_count_and_lists_missing_first(counts):
    result = match_roles(["SQL", "Python", "Excel"], counts=counts)
    parsed = SkillGapResponse(**result)

    assert parsed.skills == ["SQL", "Python", "Excel"]
    roles = [m.role for m in parsed.matches]
    # Data Analyst & Analytics Analyst share all 3 skills; remaining 9 share 2; Prompt Engineer has 0.
    assert roles[:2] == ["Data Analyst", "Analytics Analyst"]
    assert "Prompt Engineer" not in roles
    assert len(roles) == 11

    top = parsed.matches[0]
    assert top.matched_skills == ["SQL", "Excel", "Python"]
    assert top.match_score == pytest.approx(0.457, abs=1e-4)
    missing_shares = [m.share for m in top.missing_skills]
    assert missing_shares == sorted(missing_shares, reverse=True)
    assert top.missing_skills[0].skill == "Data Visualization"
    assert all(m.skill not in {"SQL", "Python", "Excel"} for m in top.missing_skills)


def test_excludes_roles_with_no_matching_skills(counts):
    result = match_roles(["Docker"], counts=counts)
    roles = [m["role"] for m in result["matches"]]
    assert roles == ["ETL Developer", "Data Engineer", "Big Data Engineer"]
    assert "Data Analyst" not in roles
    assert "Business Analyst" not in roles


def test_tie_breaking_uses_score_postings_and_role_name():
    custom = RoleSkillCounts(
        roles={"Role B": 50, "Role A": 50, "Role C": 100, "Zero Role": 200},
        categories={"SQL": "Programming", "Python": "Programming"},
        skills={
            "Role B": [{"skill": "SQL", "postings": 40, "share": 0.8}],
            "Role A": [{"skill": "SQL", "postings": 40, "share": 0.8}],
            "Role C": [{"skill": "SQL", "postings": 80, "share": 0.8}],
            "Zero Role": [{"skill": "Python", "postings": 100, "share": 0.5}],
        },
    )
    result = match_roles(["SQL"], counts=custom)
    assert [m["role"] for m in result["matches"]] == ["Role C", "Role A", "Role B"]
    assert result["matches"][0]["match_score"] == 1.0
    assert result["matches"][0]["missing_skills"] == []


def test_empty_skill_list_returns_no_matches(counts):
    assert match_roles([], counts=counts) == {"skills": [], "matches": []}
    assert match_roles(["", "   "], counts=counts) == {"skills": [], "matches": []}


def test_unknown_skills_no_role_asks_for_return_empty_matches(counts):
    result = match_roles(["Cobol", "Fortran"], counts=counts)
    assert result == {"skills": ["Cobol", "Fortran"], "matches": []}


def test_normalizes_variants_deduplicates_and_checks_short_case(counts):
    assert normalize_skills(["  sql ", "Python3", "SQL", "r", "R"], counts=counts) == [
        "SQL",
        "Python",
        "r",
        "R",
    ]
    result = match_roles(["sql", "Python3"], counts=counts)
    assert result["skills"] == ["SQL", "Python"]
    assert result["matches"][0]["role"] in {m["role"] for m in result["matches"]}


def test_cli_runs_on_fixture(capsys):
    main(["SQL", "Python", "--data", str(FIXTURE)])
    out = capsys.readouterr().out
    assert "Skills: SQL, Python" in out
    assert "Data Analyst" in out
