import csv

import pytest

from build_skill_dictionary import (
    APPROVED_SHORT_TERMS,
    STOPLIST,
    build_dictionary,
    load_curated_skills,
    load_onet_tech_skills,
    write_dictionary,
)
from skill_dictionary import SkillDictionary, load_skill_dictionary


def _write_onet_csv(path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "O*NET-SOC Code",
        "Title",
        "Workplace Example",
        "Element ID",
        "Element Name",
        "Hot Technology",
        "In Demand",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    "O*NET-SOC Code": r.get("code", "15-1252.00"),
                    "Title": r.get("title", "Software Developers"),
                    "Workplace Example": r["skill"],
                    "Element ID": "4.A.3.b.1",
                    "Element Name": r.get("category", "Development environment software"),
                    "Hot Technology": r.get("hot", "N"),
                    "In Demand": r.get("demand", "N"),
                }
            )


def test_load_onet_filters_by_hot_demand_and_min_occupations(tmp_path):
    onet_csv = tmp_path / "software_skills.csv"
    rows = [
        {"skill": "HotTool", "hot": "Y", "code": "1"},
        {"skill": "DemandTool", "demand": "Y", "code": "2"},
        {"skill": "RareTool", "code": "3"},
        {"skill": "RareTool", "code": "4"},
        {"skill": "CommonTool", "code": "5"},
        {"skill": "CommonTool", "code": "6"},
        {"skill": "CommonTool", "code": "7"},
    ]
    _write_onet_csv(onet_csv, rows)

    loaded = load_onet_tech_skills(onet_csv, min_occupations=3)
    assert "HotTool" in loaded
    assert "DemandTool" in loaded
    assert "CommonTool" in loaded
    assert "RareTool" not in loaded
    assert loaded["HotTool"] == ("Development environment software", [])


def test_load_onet_supports_tab_delimited_txt(tmp_path):
    onet_txt = tmp_path / "Technology Skills.txt"
    onet_txt.write_text(
        "O*NET-SOC Code\tExample\tCommodity Title\tHot Technology\tIn Demand\n"
        "15-2051.00\tSnowflake\tDatabase software\tY\tN\n"
        "15-2051.00\tNicheTool\tDatabase software\tN\tN\n",
        encoding="utf-8",
    )

    loaded = load_onet_tech_skills(onet_txt, min_occupations=5)
    assert loaded == {"Snowflake": ("Database software", [])}


def test_load_onet_filters_stoplist_and_keeps_spark(tmp_path):
    assert "spark" not in STOPLIST
    onet_csv = tmp_path / "software_skills.csv"
    _write_onet_csv(
        onet_csv,
        [
            {"skill": "Access", "hot": "Y"},
            {"skill": "word", "hot": "Y"},
            {"skill": "Teams", "demand": "Y"},
            {"skill": "Spark", "hot": "Y", "category": "Data Engineering"},
        ],
    )

    loaded = load_onet_tech_skills(onet_csv, min_occupations=1)
    assert "Access" not in loaded
    assert "word" not in loaded
    assert "Teams" not in loaded
    assert "Spark" in loaded


def test_short_term_filtering_requires_approved_exact_case(tmp_path):
    assert {"R", "ML", "AI"} <= APPROVED_SHORT_TERMS
    onet_csv = tmp_path / "software_skills.csv"
    _write_onet_csv(
        onet_csv,
        [
            {"skill": "AI", "hot": "Y"},
            {"skill": "ai", "hot": "Y"},
            {"skill": "XY", "hot": "Y"},
            {"skill": "x", "hot": "Y"},
        ],
    )

    loaded = load_onet_tech_skills(onet_csv, min_occupations=1)
    assert "AI" in loaded
    assert "ai" not in loaded
    assert "XY" not in loaded
    assert "x" not in loaded

    curated_csv = tmp_path / "curated.csv"
    curated_csv.write_text(
        "skill,category,aliases\n"
        "CustomSkill,Tech,ML;ml;ZZ;q\n",
        encoding="utf-8",
    )
    entries = build_dictionary(onet_path=onet_csv, min_occupations=1, curated_path=curated_csv)
    assert entries["CustomSkill"][1] == ["ML"]


def test_build_dictionary_curated_precedence_and_collision_handling(tmp_path):
    curated_csv = tmp_path / "curated.csv"
    curated_csv.write_text(
        "skill,category,aliases\n"
        "Spark,Data Engineering,Apache Spark;PySpark\n"
        "Git,DevOps,GitHub;GitLab\n"
        "Communication,Soft Skills,Verbal Communication\n",
        encoding="utf-8",
    )
    onet_csv = tmp_path / "software_skills.csv"
    _write_onet_csv(
        onet_csv,
        [
            {"skill": "Spark", "hot": "Y", "category": "BI"},
            {"skill": "Apache Spark", "hot": "Y", "category": "BI"},
            {"skill": "PySpark", "hot": "Y", "category": "BI"},
            {"skill": "GitHub", "hot": "Y", "category": "Dev"},
            {"skill": "Kubernetes", "hot": "Y", "category": "DevOps"},
        ],
    )

    entries = build_dictionary(onet_path=onet_csv, min_occupations=1, curated_path=curated_csv)

    # Curated canonical names, categories, and aliases win over O*NET and SOFT_SKILLS.
    assert entries["Spark"] == ("Data Engineering", ["Apache Spark", "PySpark"])
    assert entries["Git"] == ("DevOps", ["GitHub", "GitLab"])
    assert entries["Communication"][0] == "Soft Skills"
    assert "Verbal Communication" in entries["Communication"][1]
    assert "communicate" in entries["Communication"][1]

    # Colliding O*NET canonical names/aliases are skipped; non-colliding ones are added.
    assert "Apache Spark" not in entries
    assert "PySpark" not in entries
    assert "GitHub" not in entries
    assert "Kubernetes" in entries
    assert "Leadership" in entries

    # Validates cleanly in SkillDictionary.
    sd = SkillDictionary(entries)
    assert sd.normalize("PySpark") == "Spark"
    assert sd.normalize("GitHub") == "Git"


def test_build_dictionary_falls_back_to_curated_tech_skills_and_writes_csv(tmp_path):
    missing_curated = tmp_path / "does_not_exist.csv"
    entries = build_dictionary(onet_path=None, curated_path=missing_curated)
    assert "SQL" in entries
    assert "Leadership" in entries

    out_csv = tmp_path / "skill_dictionary.csv"
    write_dictionary(entries, out_csv)
    sd = load_skill_dictionary(out_csv)
    assert sd.normalize("MySQL") == "SQL"
    assert sd.normalize("ML") == "Machine Learning"


def test_load_curated_skills_parses_real_file():
    from build_skill_dictionary import DEFAULT_CURATED

    curated = load_curated_skills(DEFAULT_CURATED)
    assert "Spark" in curated
    assert "Data Visualization" in curated
    assert "R" in curated
