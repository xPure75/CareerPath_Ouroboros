"""Predict roles: gives a role to postings whose title is not in the mapping, using the title and the description.

Run from the repo root, after build_title_roles.py and title_role_counts.py:

    python src/predict_roles.py

How it works:
1. Postings that already have a standard_role are the labeled examples.
2. A text classifier learns role from title + description on 80% of the labeled titles, and is
   tested on the other 20% (titles it has never seen). The test result picks a confidence cutoff.
3. It is retrained on all labeled postings and predicts the postings with no role. A prediction is
   kept only when its confidence is above the cutoff.
4. data/processed/postings_with_roles.csv is rewritten with two extra columns:
   role_source (title or predicted) and role_confidence.

Check the work: reports/predicted_sample.csv is a random sample of predictions with an empty `ok`
column. Mark 100 of them and you have the real accuracy for the report.
"""

import argparse
import csv
import os
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

from build_title_roles import title_key
from title_role_counts import DEFAULT_OUT_FILE, DEFAULT_REPORTS, ExperienceLevels, TARGET

TARGET_PRECISION = 0.85  # keep only predictions the test says are right at least this often
MIN_EXAMPLES = 5  # a role needs this many labeled postings to be learned
DESCRIPTION_CHARS = 1500  # the start of a description says what the job is; the rest is boilerplate
TEST_SHARE = 0.2
SAMPLE_SIZE = 200

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


def make_text(title, description):
    # the title counts double because it is the strongest clue
    return f"{title} {title} {(description or '')[:DESCRIPTION_CHARS]}"


def read_postings(path, title_col, desc_col):
    # returns one (key, text, role) per posting, in file order; role is blank when there is none yet
    postings = []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        for name in (title_col, desc_col, "standard_role"):
            if name not in fields:
                raise SystemExit(f"column '{name}' not found in {path}. Run title_role_counts.py first.")
        for row in reader:
            title = row.get(title_col) or ""
            role = row.get("standard_role") or ""
            if row.get("role_source") == "predicted":
                role = ""  # a rerun starts again from the real mapping
            postings.append((title_key(title), make_text(title, row.get(desc_col)), role))
    return postings


def train(texts, roles):
    # fits the text model; roles with too few examples, and the "All Other" catch-all roles, are left out
    counts = Counter(roles)
    keep = [i for i, r in enumerate(roles) if counts[r] >= MIN_EXAMPLES and "all other" not in r.lower()]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=300000, sublinear_tf=True, stop_words="english")
    X = vectorizer.fit_transform([texts[i] for i in keep])
    model = LinearSVC(C=0.5)
    model.fit(X, [roles[i] for i in keep])
    return vectorizer, model


def predict(vectorizer, model, texts):
    # returns the best role and its score for each text; a higher score means more sure
    scores = model.decision_function(vectorizer.transform(texts))
    if scores.ndim == 1:  # with only two roles the model gives one column
        scores = np.column_stack([-scores, scores])
    best = scores.argmax(axis=1)
    return [model.classes_[b] for b in best], scores.max(axis=1)


def pick_cutoff(scores, correct, target, min_kept=30):
    # the lowest score where predictions at or above it are right at least `target` of the time
    # (looking at no fewer than min_kept test postings, so a lucky handful cannot set the cutoff)
    order = np.argsort(-scores)
    hits = np.cumsum(np.array(correct)[order])
    precision = hits / np.arange(1, len(order) + 1)
    ok = np.where((precision >= target) & (np.arange(len(order)) >= min_kept - 1))[0]
    if len(ok) == 0:
        return None
    return float(scores[order][ok[-1]])


def test_the_model(labeled, seed=0):
    # trains on 80% of the distinct titles and tests on the other 20%, which it has not seen
    keys = sorted({k for k, _, _ in labeled})
    random.Random(seed).shuffle(keys)
    test_keys = set(keys[: int(len(keys) * TEST_SHARE)])
    train_rows = [r for r in labeled if r[0] not in test_keys]
    test_rows = [r for r in labeled if r[0] in test_keys]
    vectorizer, model = train([r[1] for r in train_rows], [r[2] for r in train_rows])
    guesses, scores = predict(vectorizer, model, [r[1] for r in test_rows])
    correct = [g == r[2] for g, r in zip(guesses, test_rows)]
    cutoff = pick_cutoff(scores, correct, TARGET_PRECISION)
    return {"tested": len(test_rows), "accuracy": sum(correct) / len(correct), "cutoff": cutoff,
            "scores": scores, "correct": np.array(correct)}


def write_output(src_path, out_path, predictions, lv, level_col="level"):
    # copies the postings file and fills the blank roles that have a kept prediction
    tmp_path = out_path.with_suffix(".tmp")
    with open(src_path, encoding="utf-8", newline="") as src, tmp_path.open("w", encoding="utf-8", newline="") as dst:
        reader = csv.DictReader(src)
        fields = [f for f in (reader.fieldnames or []) if f not in ("role_source", "role_confidence")]
        writer = csv.DictWriter(dst, fieldnames=fields + ["role_source", "role_confidence"])
        writer.writeheader()
        for i, row in enumerate(reader):
            role = "" if row.get("role_source") == "predicted" else (row.get("standard_role") or "")
            row["role_source"] = "title" if role else ""
            row["role_confidence"] = ""
            if i in predictions:
                role, score = predictions[i]
                row["role_source"] = "predicted"
                row["role_confidence"] = f"{score:.2f}"
            row["standard_role"] = role
            level = row.get(level_col) or None
            row["standard_title"] = (lv.title_for(role, level) or "") if role else ""
            writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
    os.replace(tmp_path, out_path)


def write_reports(reports_dir, stats, sample):
    reports_dir.mkdir(parents=True, exist_ok=True)
    total = stats["total"]
    with_role = stats["labeled"] + stats["kept"]
    lines = [
        "# Predicted roles", "",
        f"- Postings: **{total}**",
        f"- Role from the title mapping: **{stats['labeled']}** ({100 * stats['labeled'] / total:.1f}%)",
        f"- Role predicted from title and description: **{stats['kept']}** ({100 * stats['kept'] / total:.1f}%)",
        f"- Postings with a role in all: **{with_role} ({100 * with_role / total:.1f}%)**, target of {TARGET:.0%}: **{'met' if with_role / total >= TARGET else 'not met'}**",
        f"- Postings with no role: {total - with_role}", "",
        "## How good is the model", "",
        f"Tested on {stats['tested']} postings whose titles were hidden from training.", "",
        f"- Right on {100 * stats['accuracy']:.1f}% of them with no cutoff",
        f"- Cutoff for keeping a prediction: {stats['cutoff']:.2f} (right at least {TARGET_PRECISION:.0%} of the time on the test)" if stats["cutoff"] is not None else "- No cutoff reached the precision goal, so no predictions were kept",
        f"- Roles the model can predict: {stats['roles']}", "",
        "These tests use titles that already map, which are easier than the titles that do not. The real accuracy is lower. "
        "Mark `ok` in `predicted_sample.csv` for 100 rows to measure it.",
    ]
    (reports_dir / "predicted_roles.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with (reports_dir / "predicted_sample.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["title", "predicted_role", "confidence", "ok"])
        writer.writerows([title, role, f"{score:.2f}", ""] for title, role, score in sample)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--postings", type=Path, default=DEFAULT_OUT_FILE, help="the output of title_role_counts.py")
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--title-column", default="title")
    parser.add_argument("--description-column", default="description")
    args = parser.parse_args(argv)

    postings = read_postings(args.postings, args.title_column, args.description_column)
    labeled = [p for p in postings if p[2]]
    if len(labeled) < 100:
        raise SystemExit("fewer than 100 postings have a role, so there is nothing to learn from")
    print(f"{len(labeled)} of {len(postings)} postings have a role, testing the model on unseen titles...")
    result = test_the_model(labeled)
    print(f"right on {100 * result['accuracy']:.1f}% of {result['tested']} unseen-title postings, cutoff {result['cutoff']}")

    print("training on all labeled postings...")
    vectorizer, model = train([p[1] for p in labeled], [p[2] for p in labeled])
    todo = [i for i, p in enumerate(postings) if not p[2]]
    guesses, scores = predict(vectorizer, model, [postings[i][1] for i in todo])
    cutoff = result["cutoff"]
    predictions = {}
    if cutoff is not None:
        predictions = {i: (g, s) for i, g, s in zip(todo, guesses, scores) if s >= cutoff}

    random.seed(0)
    picked = random.sample(sorted(predictions), min(SAMPLE_SIZE, len(predictions)))
    sample = [(postings[i][0], predictions[i][0], predictions[i][1]) for i in picked]
    stats = {"total": len(postings), "labeled": len(labeled), "kept": len(predictions), "tested": result["tested"],
             "accuracy": result["accuracy"], "cutoff": cutoff, "roles": len(model.classes_)}
    write_output(args.postings, args.postings, predictions, ExperienceLevels())
    write_reports(args.reports, stats, sample)
    print(f"predicted a role for {len(predictions)} of {len(todo)} postings with no role")
    print(f"wrote {args.postings} and {args.reports / 'predicted_roles.md'}")


if __name__ == "__main__":
    main()
