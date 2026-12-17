"""Tests for src/build_app_data.py (CP-88)."""

from build_app_data import build, title_key
from top_skills import load_role_skill_counts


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
