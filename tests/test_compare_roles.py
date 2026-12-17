"""Tests for compare_roles and GET /api/compare (CP-92)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.models import CompareResponse
from compare_roles import compare_roles, main
from top_skills import UnknownRoleError, load_role_skill_counts

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "app"


@pytest.fixture(scope="module")
def counts():
    return load_role_skill_counts(FIXTURE)


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app(FIXTURE, web_dist=None)) as c:
        yield c


def names(rows):
    return [r["skill"] for r in rows]


def test_shared_and_unique_skills(counts):
    result = compare_roles("Data Analyst", "Data Engineer", counts)
    assert result["role_a"] == "Data Analyst" and result["role_b"] == "Data Engineer"
    assert names(result["shared"]) == ["SQL", "Python"]
    assert "Excel" in names(result["only_a"]) and "ETL" in names(result["only_b"])


def test_every_skill_is_in_exactly_one_list(counts):
    result = compare_roles("Data Analyst", "Data Engineer", counts)
    a, b = names(result["only_a"]), names(result["only_b"])
    shared = names(result["shared"])
    assert not set(a) & set(b) and not set(a) & set(shared) and not set(b) & set(shared)
    skills_a = {r["skill"] for r in counts.skills["Data Analyst"]}
    skills_b = {r["skill"] for r in counts.skills["Data Engineer"]}
    assert set(a) | set(shared) == skills_a and set(b) | set(shared) == skills_b


def test_shares_come_from_each_role(counts):
    shared = {r["skill"]: r for r in compare_roles("Data Analyst", "Data Engineer", counts)["shared"]}
    assert shared["SQL"]["share_a"] == pytest.approx(0.9189) and shared["SQL"]["share_b"] == pytest.approx(0.8466)


def test_lists_are_ordered_by_share(counts):
    result = compare_roles("Data Analyst", "Data Engineer", counts)
    for key in ("only_a", "only_b"):
        shares = [r["share"] for r in result[key]]
        assert shares == sorted(shares, reverse=True)
    averages = [(r["share_a"] + r["share_b"]) / 2 for r in result["shared"]]
    assert averages == sorted(averages, reverse=True)


def test_swapping_the_roles_swaps_the_sides(counts):
    ab = compare_roles("Data Analyst", "Data Engineer", counts)
    ba = compare_roles("Data Engineer", "Data Analyst", counts)
    assert ba["only_a"] == ab["only_b"] and ba["only_b"] == ab["only_a"]
    assert [(r["skill"], r["share_a"], r["share_b"]) for r in ba["shared"]] == sorted(
        [(r["skill"], r["share_b"], r["share_a"]) for r in ab["shared"]],
        key=lambda t: (-(t[1] + t[2]) / 2, t[0]),
    )


def test_role_names_ignore_case_and_extra_spaces(counts):
    result = compare_roles("  data   analyst ", "DATA ENGINEER", counts)
    assert result["role_a"] == "Data Analyst" and result["role_b"] == "Data Engineer"


def test_same_role_shares_everything(counts):
    result = compare_roles("Data Analyst", "Data Analyst", counts)
    assert result["only_a"] == [] and result["only_b"] == []
    assert len(result["shared"]) == len(counts.skills["Data Analyst"])


def test_role_with_no_skill_data_has_nothing_to_share(counts):
    result = compare_roles("Prompt Engineer", "Data Analyst", counts)
    assert result["shared"] == [] and result["only_a"] == []
    assert len(result["only_b"]) == len(counts.skills["Data Analyst"])


def test_unknown_role_raises(counts):
    with pytest.raises(UnknownRoleError, match="Astronaut"):
        compare_roles("Data Analyst", "Astronaut", counts)


def test_works_for_every_pair_of_roles_in_roles_csv(counts):
    roles = list(counts.roles)
    for a in roles:
        for b in roles:
            CompareResponse(**compare_roles(a, b, counts))


def test_endpoint_matches_the_contract(client):
    res = client.get("/api/compare", params={"role_a": "data analyst", "role_b": "Data Engineer"})
    assert res.status_code == 200
    body = CompareResponse(**res.json())
    assert body.role_a == "Data Analyst" and body.role_b == "Data Engineer"
    assert [s.skill for s in body.shared] == ["SQL", "Python"]


def test_endpoint_agrees_with_the_mock(client):
    mock = json.loads((REPO_ROOT / "web" / "mocks" / "compare.json").read_text(encoding="utf-8"))
    body = client.get("/api/compare", params={"role_a": mock["role_a"], "role_b": mock["role_b"]}).json()
    assert [s["skill"] for s in body["shared"]] == [s["skill"] for s in mock["shared"]]
    assert [s["skill"] for s in body["only_a"]] == [s["skill"] for s in mock["only_a"]]
    assert [s["skill"] for s in body["only_b"]] == [s["skill"] for s in mock["only_b"]]


def test_endpoint_unknown_role_is_404(client):
    res = client.get("/api/compare", params={"role_a": "Data Analyst", "role_b": "Astronaut"})
    assert res.status_code == 404 and "Astronaut" in res.json()["detail"]


@pytest.mark.parametrize("params", [{}, {"role_a": "Data Analyst"}, {"role_a": "Data Analyst", "role_b": ""}])
def test_endpoint_bad_params_are_422(client, params):
    assert client.get("/api/compare", params=params).status_code == 422


def test_command_line(capsys):
    main(["Data Analyst", "Data Engineer", "--data", str(FIXTURE)])
    out = capsys.readouterr().out
    assert "Data Analyst vs Data Engineer" in out and "Shared (2)" in out
