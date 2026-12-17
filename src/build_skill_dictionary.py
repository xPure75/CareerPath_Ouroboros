"""Generate data/skill_dictionary.csv from O*NET Technology Skills + soft skills (CP-81).

Run from the repo root:

    python src/build_skill_dictionary.py
    python src/build_skill_dictionary.py --onet "data/reference/onet/software_skills.csv"
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

from skill_dictionary import DEFAULT_DICTIONARY_PATH, SkillDictionary, _squash

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ONET_TECH = REPO_ROOT / "data" / "reference" / "onet" / "software_skills.csv"

# Ambiguous O*NET tool names that match ordinary English words in job descriptions.
STOPLIST: set[str] = {
    "access",
    "apex",
    "atlas",
    "base",
    "beam",
    "box",
    "bridge",
    "builder",
    "canvas",
    "chef",
    "client",
    "compass",
    "core",
    "dash",
    "drive",
    "echo",
    "edge",
    "flow",
    "focus",
    "forms",
    "grid",
    "keynote",
    "link",
    "linkedin",
    "mail",
    "manager",
    "mint",
    "notes",
    "nova",
    "numbers",
    "orbit",
    "pages",
    "peak",
    "platform",
    "portal",
    "prism",
    "project",
    "pulse",
    "sage",
    "scale",
    "server",
    "studio",
    "suite",
    "sync",
    "system",
    "teams",
    "tools",
    "twitter",
    "wave",
    "word",
    "work",
    "youtube",
}

# Only explicitly vetted 1-2 character skills/aliases are allowed (matched case-sensitively).
APPROVED_SHORT_TERMS: set[str] = {
    "R",
    "ML",
    "AI",
    "BI",
    "QA",
    "UI",
    "UX",
    "HR",
    "C#",
}

# Curated core technical skills & aliases (preserved so existing tests and common variants work).
CURATED_TECH_SKILLS: dict[str, tuple[str, list[str]]] = {
    "SQL": ("Databases", ["MySQL", "T-SQL", "PL/SQL"]),
    "PostgreSQL": ("Databases", ["Postgres", "PostgresQL"]),
    "Python": ("Programming", ["Python3", "Python 3"]),
    "R": ("Programming", []),
    "Power BI": ("BI & Visualization", ["PowerBI", "Power-BI", "Microsoft Power BI"]),
    "Tableau": ("BI & Visualization", ["Tableau Desktop", "Tableau Server"]),
    "Excel": ("Spreadsheets", ["Microsoft Excel", "MS Excel"]),
    "AWS": ("Cloud", ["Amazon Web Services"]),
    "Azure": ("Cloud", ["Microsoft Azure"]),
    "GCP": ("Cloud", ["Google Cloud", "Google Cloud Platform"]),
    "Machine Learning": ("Data Science", ["ML"]),
    "TensorFlow": ("Data Science", ["Tensorflow"]),
    "PyTorch": ("Data Science", ["Pytorch"]),
    "Docker": ("DevOps", []),
    "Kubernetes": ("DevOps", ["K8s"]),
    "Git": ("DevOps", []),
    "ETL": ("Data Engineering", ["ETL pipelines"]),
    "Agile": ("Methodology", ["Scrum", "Agile methodology"]),
}

# Team soft-skills list (not covered by O*NET Technology Skills).
SOFT_SKILLS: dict[str, tuple[str, list[str]]] = {
    "Communication": (
        "Soft Skills",
        [
            "verbal communication",
            "written communication",
            "interpersonal communication",
            "communicate",
            "communications skills",
        ],
    ),
    "Leadership": (
        "Soft Skills",
        ["team leadership", "people management", "leading teams", "team lead"],
    ),
    "Teamwork": (
        "Soft Skills",
        [
            "team player",
            "cross-functional collaboration",
            "collaboration",
            "collaborating",
            "collaboratively",
            "collaborative",
            "member of a team",
            "team environment",
            "working with a team",
        ],
    ),
    "Problem Solving": (
        "Soft Skills",
        [
            "problem-solving",
            "troubleshooting",
            "analytical thinking",
            "problem solver",
            "problem-solver",
            "problem-solve",
            "troubleshoot",
            "solve problems",
        ],
    ),
    "Time Management": (
        "Soft Skills",
        ["prioritization", "multitasking", "prioritize", "manage time"],
    ),
    "Project Management": ("Soft Skills", ["program management"]),
    "Customer Service": ("Soft Skills", ["client service", "customer support"]),
    "Critical Thinking": ("Soft Skills", ["thinking critically"]),
    "Attention to Detail": ("Soft Skills", ["detail-oriented", "detail oriented"]),
    "Adaptability": ("Soft Skills", ["adapt", "adaptable"]),
    "Presentation Skills": (
        "Soft Skills",
        ["public speaking", "public-speaking", "presentations"],
    ),
    "Conflict Resolution": ("Soft Skills", []),
    "Mentoring": ("Soft Skills", ["coaching", "mentor", "mentorship"]),
    "Negotiation": ("Soft Skills", ["negotiate"]),
    "Stakeholder Management": ("Soft Skills", ["stakeholders"]),
}

# Common real-world aliases for verbose O*NET Technology Skill names.
ONET_ALIASES: dict[str, list[str]] = {
    "Hypertext markup language HTML": ["HTML", "HTML5"],
    "Cascading style sheets CSS": ["CSS", "CSS3", "SCSS"],
    "Microsoft .NET Framework": [".NET", ".Net"],
    "Microsoft Office software": ["Microsoft Office", "MS Office"],
    "Microsoft PowerPoint": ["PowerPoint", "MS PowerPoint"],
    "Microsoft Word": ["MS Word"],
    "Microsoft Outlook": ["MS Outlook"],
    "HubSpot software": ["HubSpot"],
    "Citrix cloud computing software": ["Citrix"],
    "Microsoft SQL Server": ["SQL Server"],
}


def load_onet_tech_skills(
    path: Path, min_occupations: int = 5
) -> dict[str, tuple[str, list[str]]]:
    """Read O*NET Technology Skills (tab-delimited .txt or .csv) and filter to high-signal tools."""
    delimiter = "\t" if path.suffix.lower() == ".txt" else ","
    occ_counts: Counter[str] = Counter()
    hot_or_demand: set[str] = set()
    category_by_skill: dict[str, str] = {}

    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            name = _squash(row.get("Workplace Example") or row.get("Example") or "")
            if not name:
                continue
            occ_counts[name] += 1
            if (row.get("Hot Technology") or "").strip().upper() == "Y" or (
                row.get("In Demand") or ""
            ).strip().upper() == "Y":
                hot_or_demand.add(name)
            category_by_skill.setdefault(
                name,
                _squash(
                    row.get("Element Name")
                    or row.get("Commodity Title")
                    or "Technology"
                ),
            )

    entries: dict[str, tuple[str, list[str]]] = {}
    for name, count in sorted(occ_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if name not in hot_or_demand and count < min_occupations:
            continue
        if name.lower() in STOPLIST:
            continue
        if len(name) <= 2 and name not in APPROVED_SHORT_TERMS:
            continue
        entries[name] = (category_by_skill[name], list(ONET_ALIASES.get(name, [])))
    return entries


DEFAULT_CURATED = REPO_ROOT / "data" / "reference" / "curated_skills.csv"


def load_curated_skills(path: Path) -> dict[str, tuple[str, list[str]]]:
    """Read the curated baseline skill dictionary CSV."""
    entries: dict[str, tuple[str, list[str]]] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            skill = _squash(row["skill"] or "")
            if not skill:
                continue
            aliases = [
                a for a in (_squash(x) for x in (row["aliases"] or "").split(";")) if a
            ]
            entries[skill] = (_squash(row["category"] or ""), aliases)
    return entries


def build_dictionary(
    onet_path: Path | None = None,
    min_occupations: int = 5,
    curated_path: Path | None = DEFAULT_CURATED,
) -> dict[str, tuple[str, list[str]]]:
    """Combine curated tech skills, soft skills, and O*NET Technology Skills without alias collisions."""
    combined: dict[str, tuple[str, list[str]]] = {}
    used_terms: set[str] = set()

    def _add(source: dict[str, tuple[str, list[str]]], merge_aliases: bool = False) -> None:
        for skill, (category, aliases) in source.items():
            if skill.lower() in used_terms:
                if merge_aliases and skill in combined:
                    _, existing_aliases = combined[skill]
                    for a in aliases:
                        if a.lower() in used_terms or a.lower() == skill.lower():
                            continue
                        if len(a) <= 2 and a not in APPROVED_SHORT_TERMS:
                            continue
                        existing_aliases.append(a)
                        used_terms.add(a.lower())
                continue
            clean_aliases = []
            for a in aliases:
                if a.lower() in used_terms or a.lower() == skill.lower():
                    continue
                if len(a) <= 2 and a not in APPROVED_SHORT_TERMS:
                    continue
                clean_aliases.append(a)
                used_terms.add(a.lower())
            used_terms.add(skill.lower())
            combined[skill] = (category, clean_aliases)

    # Curated tech & soft skills take precedence so their canonical names/aliases stay stable.
    if curated_path and curated_path.exists():
        _add(load_curated_skills(curated_path))
    else:
        _add(CURATED_TECH_SKILLS)
    _add(SOFT_SKILLS, merge_aliases=True)
    if onet_path and onet_path.exists():
        _add(load_onet_tech_skills(onet_path, min_occupations=min_occupations))

    # Validate immediately using SkillDictionary so bad output is never written.
    SkillDictionary(combined)
    return combined


def write_dictionary(
    entries: dict[str, tuple[str, list[str]]], out_path: Path = DEFAULT_DICTIONARY_PATH
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["skill", "category", "aliases"])
        for skill, (category, aliases) in sorted(
            entries.items(), key=lambda kv: (kv[1][0], kv[0].lower())
        ):
            writer.writerow([skill, category, ";".join(aliases)])


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Generate data/skill_dictionary.csv from O*NET + soft skills."
    )
    parser.add_argument("--onet", type=Path, default=DEFAULT_ONET_TECH)
    parser.add_argument("--out", type=Path, default=DEFAULT_DICTIONARY_PATH)
    parser.add_argument("--min-occupations", type=int, default=5)
    args = parser.parse_args(argv)

    if not args.onet.exists():
        raise SystemExit(f"O*NET Technology Skills file not found at {args.onet}")

    entries = build_dictionary(args.onet, min_occupations=args.min_occupations)
    write_dictionary(entries, args.out)
    print(f"Wrote {len(entries)} skills to {args.out}")


if __name__ == "__main__":
    main()
