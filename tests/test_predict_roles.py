import csv

import numpy as np

from predict_roles import main, pick_cutoff


def test_pick_cutoff_keeps_only_the_scores_that_are_right_often_enough():
    scores = np.array([3.0, 2.0, 1.0, 0.0])
    assert pick_cutoff(scores, [True, True, False, False], 0.9, min_kept=1) == 2.0
    assert pick_cutoff(scores, [False, False, False, False], 0.9, min_kept=1) is None


def test_pick_cutoff_ignores_a_lucky_handful():
    scores = np.array([3.0, 2.0, 1.0])
    assert pick_cutoff(scores, [True, False, False], 0.9, min_kept=3) is None


def test_main_fills_blank_roles_from_the_description(tmp_path):
    path = tmp_path / "postings_with_roles.csv"
    nurse = "Provide patient care, give medication and monitor patients in a hospital ward."
    welder = "Weld metal parts, read blueprints and operate welding equipment in a fabrication shop."
    rows = []
    for i in range(80):
        word = f"{chr(97 + i % 26)}{chr(97 + i // 26)}x"
        rows.append({"title": f"nurse {word}", "description": nurse, "standard_role": "Registered Nurses", "level": "", "standard_title": ""})
        rows.append({"title": f"welder {word}", "description": welder, "standard_role": "Welders", "level": "", "standard_title": ""})
    rows.append({"title": "nurse zzz", "description": nurse, "standard_role": "", "level": "", "standard_title": ""})
    rows.append({"title": "welder zzz", "description": welder, "standard_role": "", "level": "", "standard_title": ""})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    main(["--postings", str(path), "--reports", str(tmp_path / "reports")])

    out = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    assert out[-2]["standard_role"] == "Registered Nurses" and out[-2]["role_source"] == "predicted"
    assert out[-1]["standard_role"] == "Welders" and out[-1]["role_source"] == "predicted"
    assert out[0]["role_source"] == "title" and out[0]["role_confidence"] == ""
    assert (tmp_path / "reports" / "predicted_roles.md").exists()
    assert (tmp_path / "reports" / "predicted_sample.csv").exists()
