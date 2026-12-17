"""Endpoint tests for the CareerPath API (CP-71, CP-22, CP-75)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.data import AppDataError, load_app_data
from api.main import create_app
from api.models import Role, Skill, SkillGapResponse, TopSkillsResponse

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "app"
MOCKS = REPO_ROOT / "web" / "mocks"


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app(FIXTURE, web_dist=None)) as c:
        yield c


def test_roles(client):
    res = client.get("/api/roles")
    assert res.status_code == 200
    roles = [Role(**r) for r in res.json()]
    assert roles[0].role == "Data Analyst"
    assert [r.postings for r in roles] == sorted((r.postings for r in roles), reverse=True)


def test_skills(client):
    res = client.get("/api/skills")
    assert res.status_code == 200
    skills = [Skill(**s) for s in res.json()]
    assert {"SQL", "Python", "Excel"} <= {s.skill for s in skills}


def test_top_skills_normal_role(client):
    res = client.get("/api/top-skills", params={"role": "data analyst"})
    assert res.status_code == 200
    body = TopSkillsResponse(**res.json())
    assert body.role == "Data Analyst" and body.role_postings == 259
    assert len(body.skills) == 9  # the fixture role has 9 skills, fewer than the cap of 10
    assert body.skills[0].skill == "SQL"


def test_top_skills_n(client):
    res = client.get("/api/top-skills", params={"role": "Data Analyst", "n": 3})
    assert len(res.json()["skills"]) == 3


def test_top_skills_role_with_no_data(client):
    res = client.get("/api/top-skills", params={"role": "Prompt Engineer"})
    assert res.status_code == 200
    assert res.json() == {"role": "Prompt Engineer", "role_postings": 30, "skills": []}


def test_top_skills_unknown_role(client):
    res = client.get("/api/top-skills", params={"role": "Astronaut"})
    assert res.status_code == 404
    assert "Astronaut" in res.json()["detail"]


@pytest.mark.parametrize("params", [{}, {"role": ""}, {"role": "Data Analyst", "n": 0}])
def test_top_skills_bad_params(client, params):
    assert client.get("/api/top-skills", params=params).status_code == 422


def test_skill_gap_normal_skills(client):
    res = client.get("/api/skill-gap", params={"skills": ["sql", "Python3", "Excel"]})
    assert res.status_code == 200
    body = SkillGapResponse(**res.json())
    assert body.skills == ["SQL", "Python", "Excel"]
    assert body.matches[0].role == "Data Analyst"
    assert body.matches[0].matched_skills == ["SQL", "Excel", "Python"]
    missing_shares = [m.share for m in body.matches[0].missing_skills]
    assert missing_shares == sorted(missing_shares, reverse=True)
    assert "Prompt Engineer" not in {m.role for m in body.matches}


def test_skill_gap_comma_separated_and_excludes_zero_matches(client):
    res = client.get("/api/skill-gap", params={"skills": "Docker,Java"})
    assert res.status_code == 200
    body = SkillGapResponse(**res.json())
    assert body.skills == ["Docker", "Java"]
    roles = [m.role for m in body.matches]
    assert set(roles) == {"Data Engineer", "ETL Developer", "Big Data Engineer"}


@pytest.mark.parametrize("params", [{}, {"skills": ""}, {"skills": ["", "  "]}])
def test_skill_gap_empty_skills(client, params):
    res = client.get("/api/skill-gap", params=params)
    assert res.status_code == 200
    assert res.json() == {"skills": [], "matches": []}


def test_skill_gap_unmatched_skills(client):
    res = client.get("/api/skill-gap", params={"skills": ["Cobol"]})
    assert res.status_code == 200
    assert res.json() == {"skills": ["Cobol"], "matches": []}


def test_missing_data_dir_has_helpful_error(tmp_path):
    with pytest.raises(AppDataError, match="CAREERPATH_DATA_DIR"):
        load_app_data(tmp_path)


def test_serves_front_end_at_root(tmp_path):
    (tmp_path / "index.html").write_text("<h1>CareerPath</h1>", encoding="utf-8")
    with TestClient(create_app(FIXTURE, web_dist=tmp_path)) as c:
        assert "CareerPath" in c.get("/").text
        assert c.get("/api/roles").status_code == 200  # API still wins over the site


@pytest.mark.parametrize(
    "mock, model",
    [
        ("roles.json", Role),
        ("skills.json", Skill),
    ],
)
def test_list_mocks_match_contract(mock, model):
    for item in json.loads((MOCKS / mock).read_text(encoding="utf-8")):
        model(**item)


def test_object_mocks_match_contract():
    from api.models import CompareResponse, SkillGapResponse

    for mock, model in [
        ("top-skills.json", TopSkillsResponse),
        ("skill-gap.json", SkillGapResponse),
        ("compare.json", CompareResponse),
    ]:
        model(**json.loads((MOCKS / mock).read_text(encoding="utf-8")))
