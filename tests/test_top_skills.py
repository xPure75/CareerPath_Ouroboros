"""Tests for top_skills (CP-22, CP-24, CP-44) on the fixture in tests/fixtures/app/."""

from pathlib import Path

import pytest

from top_skills import UnknownRoleError, load_role_skill_counts, top_skills

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "app"


@pytest.fixture(scope="module")
def counts():
    return load_role_skill_counts(FIXTURE)


def test_normal_role_returns_top_ten_ranked_by_share(counts):
    rows = top_skills("Data Analyst", counts=counts)
    assert 0 < len(rows) <= 10
    assert rows[0]["skill"] == "SQL" and rows[0]["rank"] == 1
    shares = [r["share"] for r in rows]
    assert shares == sorted(shares, reverse=True)
    assert set(rows[0]) == {"rank", "skill", "category", "postings", "share"}


def test_stops_at_n_skills(counts):
    assert len(top_skills("Data Analyst", n=3, counts=counts)) == 3
    for role in counts.roles:
        assert len(top_skills(role, counts=counts)) <= 10


def test_default_is_ten_when_role_has_more(counts):
    # Add skills to a copy of one role so it has more than ten.
    extra = [{"skill": f"Skill {i:02}", "postings": 1, "share": 0.001} for i in range(15)]
    counts.skills["Data Engineer"] = counts.skills["Data Engineer"] + extra
    try:
        assert len(top_skills("Data Engineer", counts=counts)) == 10
    finally:
        counts.skills["Data Engineer"] = counts.skills["Data Engineer"][: -len(extra)]


def test_ties_share_a_rank(counts):
    rows = top_skills("Data Analyst", counts=counts)
    ranks = {r["skill"]: r["rank"] for r in rows}
    assert ranks["Python"] == ranks["Tableau"] == 5  # same share in the fixture
    assert rows[6]["rank"] == 7  # competition ranking skips 6


def test_role_with_no_skill_data_returns_empty_list(counts):
    assert top_skills("Prompt Engineer", counts=counts) == []


def test_unknown_role_raises(counts):
    with pytest.raises(UnknownRoleError):
        top_skills("Astronaut", counts=counts)


def test_role_name_ignores_case_and_spaces(counts):
    assert top_skills("  data   ANALYST ", counts=counts) == top_skills("Data Analyst", counts=counts)


def test_n_must_be_positive(counts):
    with pytest.raises(ValueError):
        top_skills("Data Analyst", n=0, counts=counts)
