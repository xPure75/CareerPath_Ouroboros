"""Local test stand-ins for CP-32 (skill gap), CP-92 (compare) and CP-88 (data/app)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.models import CompareResponse, SkillGapResponse
from build_app_data import build, title_key
from role_insights import compare_roles, resolve_skills, skill_gap
from top_skills import UnknownRoleError, load_role_skill_counts

FIXTURE = Path(__file__).parent / "fixtures" / "app"


@pytest.fixture(scope="module")
def counts():
    return load_role_skill_counts(FIXTURE)


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app(FIXTURE, web_dist=None)) as c:
        yield c


def test_resolve_skills_uses_standard_names_and_drops_unknown():
    assert resolve_skills(["sql", "SQL", "Basket Weaving", "python"], ["SQL", "Python"]) == ["SQL", "Python"]


def test_skill_gap_ranks_roles_and_lists_what_is_missing(counts):
    matches = skill_gap(["SQL", "Excel"], counts)
    assert matches, "SQL and Excel should match some role"
    scores = [m["match_score"] for m in matches]
    assert scores == sorted(scores, reverse=True)
    for m in matches:
        assert 0 < m["match_score"] <= 1
        assert set(m["matched_skills"]) <= {"SQL", "Excel"}
        assert not {s["skill"] for s in m["missing_skills"]} & {"SQL", "Excel"}


def test_skill_gap_with_no_known_skills_is_empty(counts):
    assert skill_gap([], counts) == []


def test_compare_splits_shared_and_only(counts):
    r = compare_roles("data analyst", "Data Engineer", counts)
    assert (r["role_a"], r["role_b"]) == ("Data Analyst", "Data Engineer")
    shared = {s["skill"] for s in r["shared"]}
    assert "SQL" in shared
    assert not shared & {s["skill"] for s in r["only_a"]}
    assert not shared & {s["skill"] for s in r["only_b"]}


def test_compare_unknown_role(counts):
    with pytest.raises(UnknownRoleError):
        compare_roles("Data Analyst", "Astronaut", counts)


def test_skill_gap_endpoint(client):
    r = client.get("/api/skill-gap", params={"skills": ["sql", "Python"]})
    assert r.status_code == 200
    body = SkillGapResponse.model_validate(r.json())
    assert body.skills == ["SQL", "Python"] and body.matches


def test_skill_gap_endpoint_needs_a_skill(client):
    assert client.get("/api/skill-gap").status_code == 422


def test_compare_endpoint(client):
    r = client.get("/api/compare", params={"role_a": "Data Analyst", "role_b": "Data Scientist"})
    assert r.status_code == 200
    CompareResponse.model_validate(r.json())
    assert client.get("/api/compare", params={"role_a": "Data Analyst", "role_b": "Astronaut"}).status_code == 404


def test_title_key_drops_level_words():
    assert title_key("Sr. Data Analyst (Remote)") == title_key("data analyst II") == "data analyst"


def test_build_app_data(tmp_path):
    postings = tmp_path / "p.csv"
    postings.write_text(
        "job_title,skills\nSr. Data Analyst,SQL; Excel\nData Analyst II,SQL\nAstronaut,Rockets\n", encoding="utf-8"
    )
    roles = tmp_path / "r.csv"
    roles.write_text("role,aliases\nData Analyst,DA\n", encoding="utf-8")
    stats = build(postings, roles, tmp_path / "none.csv", tmp_path / "app")
    assert stats == {"roles": 1, "postings": 2, "unmapped": 1, "small_roles": 0}
    c = load_role_skill_counts(tmp_path / "app")
    assert c.roles == {"Data Analyst": 2}
    assert {r["skill"]: r["share"] for r in c.skills["Data Analyst"]} == {"SQL": 1.0, "Excel": 0.5}


def test_build_app_data_reads_the_onet_mapping_and_drops_small_roles(tmp_path):
    from build_title_roles import title_key as onet_key

    postings = tmp_path / "p.csv"
    postings.write_text(
        "job_title,skills\nSr. Accountant,Excel\nAccountant,Excel; SQL\nChef,Cooking\n", encoding="utf-8"
    )
    mapping = tmp_path / "m.csv"
    mapping.write_text(
        f"title,role,source,postings\n{onet_key('Accountant')},Accountants and Auditors,onet,2\n"
        f"{onet_key('Chef')},Chefs,onet,1\n",
        encoding="utf-8",
    )
    stats = build(postings, mapping, tmp_path / "none.csv", tmp_path / "app", min_postings=2)
    assert stats == {"roles": 1, "postings": 2, "unmapped": 0, "small_roles": 1}
    assert load_role_skill_counts(tmp_path / "app").roles == {"Accountants and Auditors": 2}
