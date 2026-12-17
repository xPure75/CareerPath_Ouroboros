"""Build the title-to-role mapping: groups raw job titles into standard roles.

Run from the repo root:
    
python src/build_title_roles.py
python src/build_title_roles.py --postings "data/linkedin_job_postings_2023-2024.csv" --alt-titles "data/reference/onet/onet_job_titles.csv" --occupations "data/reference/onet/occupation_data.csv"

If the first option doesnt work, use the 2nd command.

How a title gets its role (first match wins):
1. data/reference/title_overrides.csv (title,role). The team's file always wins,
   even when O*NET says something different.
2. O*NET: the title matches an occupation title or one of its alternate titles
   ("Alternate Titles.txt" joined to "Occupation Data.txt"). The role is the O*NET
   occupation title.
3. Otherwise the role is blank. These titles show up in the unmapped list.

Titles are compared after cleaning (title_key): lowercase, no punctuation, and no
level words or numerals, so "Sr. Accountant" and "Staff Accountant II" both
become "accountant". A title with separators ("A - B", "A / B") is tried whole
first, then each part, and the first one that matches wins.

Writes data/title_roles.csv (title,role,source,postings), one row per cleaned title,
biggest first. To fix a title, add it to the overrides file and run this again.
Hand edits to title_roles.csv are overwritten on a rebuild.
"""

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POSTINGS = REPO_ROOT / "linkedin_job_postings_2023-2024.csv"
DEFAULT_ALT_TITLES = REPO_ROOT / "data" / "reference" / "onet" / "onet_job_titles.csv"
DEFAULT_OCCUPATIONS = REPO_ROOT / "data" / "reference" / "onet" / "occupation_data.csv"
DEFAULT_OVERRIDES = REPO_ROOT / "data" / "reference" / "title_overrides.csv"
DEFAULT_MAPPING = REPO_ROOT / "data" / "title_roles.csv"

# words dropped from a title before matching, they never decide the level
_TITLE_LEVEL_WORDS = {"senior", "sr", "junior", "jr", "lead", "principal", "staff", "associate", "entry", "level"}
_TITLE_LEVEL_SUFFIXES = {"i", "ii", "iii", "iv", "v", "1", "2", "3", "4", "5"}
_TITLE_NOISE = {"remote", "hybrid", "onsite", "contract", "contractor", "temporary", "temp", "fulltime", "parttime"}

def _clean_words(text):
    # words of a title without punctuation, noise words or level words
    text = text.replace("&", " and ")
    text = re.sub(r"[.'’]", "", text)
    text = re.sub(r"[^A-Za-z0-9+# ]", " ", text)
    words = [w for w in text.split() if w.lower() not in _TITLE_NOISE]
    while words and words[0].lower() in _TITLE_LEVEL_WORDS:
        words.pop(0)
    while words and (words[-1].lower() in _TITLE_LEVEL_SUFFIXES or words[-1].lower() in _TITLE_LEVEL_WORDS):
        words.pop()
    return words


def _split(title):
    # split "Data Scientist (Remote) - NLP Team" into its parts, dropping brackets
    if not title:
        return []
    title = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(title))
    return re.split(r"\s[-–—]\s|\||,|/|@|:|;", title)


def base_title(title):
    # the first part of a title that has any words left, e.g. "Sr. Data Eng. (Remote)" -> "Data Eng"
    for part in _split(title):
        words = _clean_words(part)
        if words:
            return " ".join(words)
    return ""

# job descriptions are long, so raise the csv field limit
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


# separators inside a title: " - ", "|", "/", "@", ":", ";", ","
SEPARATORS = r"\s[-–—]\s|[|/@:;,]"


def title_key(raw):
    # whole cleaned title: "Sr. Accountant, Tax" -> "accountant tax"
    return base_title(re.sub(SEPARATORS, " ", str(raw or ""))).lower()


def title_candidates(raw):
    # the whole title first, then each part: "Therapist / Counselor" -> [therapist counselor, therapist, counselor]
    candidates = [title_key(raw)]
    for part in re.split(SEPARATORS, str(raw or "")):
        key = base_title(part).lower()
        if key and key not in candidates:
            candidates.append(key)
    return [c for c in candidates if c]

TOO_GENERIC = {"director", "directors"}  # "Producers and Directors" must not claim every director title

def singular(word):
    # "therapists" -> "therapist", "secretaries" -> "secretary", "nurses" -> "nurse"
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "ches", "shes", "xes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def occupation_keys(title):
    # O*NET names are plural ("Physical Therapists") but postings say "physical therapist"
    key = title_key(title)
    keys = [key]
    if "," in title or not key:  # titles with commas ("..., All Other") are too broad to shorten
        return keys
    parts = [p.split() for p in key.split(" and ")]
    if len(parts) == 2 and all(len(p) == 1 for p in parts):  # "accountants and auditors"
        keys += [singular(parts[0][0]), parts[1][0], singular(parts[1][0]), parts[0][0]]
        keys = [k for k in keys if k not in TOO_GENERIC]
    else:
        words = key.split()
        keys.append(" ".join(words[:-1] + [singular(words[-1])]))
    return keys

def load_onet(alt_path, occ_path):
    # returns {cleaned title: O*NET occupation title}
    occupations = {}
    with open(occ_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            occupations[row["O*NET-SOC Code"]] = row["Title"].strip()

    lookup = {}
    for title in occupations.values():  # an occupation's own title comes first
        for key in occupation_keys(title):
            lookup.setdefault(key, title)

    claims = {}  # alternate title -> every occupation that lists it
    with open(alt_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            role = occupations.get(row["O*NET-SOC Code"])
            if not role:
                continue
            for name in (row["Job Title"], row.get("Short Title")):
                key = title_key(name)
<<<<<<< Updated upstream
                if not key:
                    continue
                if lookup.setdefault(key, role) != role:
                    clashes += 1  # two occupations share this title, the first one kept it
=======
                if key and key not in TOO_GENERIC:
                    claims.setdefault(key, set()).add(role)

    clashes = 0
    for key, roles in claims.items():
        if key in lookup:  # an occupation's own name always wins
            continue
        if len(roles) == 1:
            lookup[key] = next(iter(roles))
        else:
            clashes += 1  # "sales", "director", "account manager": too generic to pick one, left unmapped
>>>>>>> Stashed changes
    return lookup, clashes


def load_overrides(path):
    # returns {cleaned title: role}, empty if the file does not exist yet
    path = Path(path)
    if not path.exists():
        return {}
    overrides = {}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = {"title", "role"} - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path.name} is missing column(s): {', '.join(sorted(missing))}")
        for row in reader:
            key, role = title_key(row["title"]), (row["role"] or "").strip()
            if key and role:
                overrides[key] = role
    return overrides


def count_titles(postings_path, title_column):
    # returns ({cleaned title: number of postings}, {cleaned title: keys to try}), reading one row at a time
    with open(postings_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if title_column not in (reader.fieldnames or []):
            raise SystemExit(f"column '{title_column}' not found. Columns are: {', '.join(reader.fieldnames or [])}")
        raw_counts = Counter(row[title_column] for row in reader)
    counts, candidates = Counter(), {}
    for raw, n in raw_counts.items():  # clean each distinct title once, not every row
        key = title_key(raw)
        counts[key] += n
        candidates.setdefault(key, title_candidates(raw))
    return counts, candidates

def build_similar_index(onet, overrides):
    # known titles of 2+ words, grouped by their last word (the last word names the job)
    known = dict(onet)
    known.update(overrides)
    index = {}
    for key, role in known.items():
        words = key.split()
        if len(words) >= 2 and "all other" not in role.lower():
            index.setdefault(words[-1], []).append((key, role))
    return index


def find_similar(key, index):
    # a known title whose words all appear, in order, inside this longer title, and end on the same word
    words = key.split()
    best_key, best_role = "", ""
    for known, role in index.get(words[-1], []):
        known_words = known.split()
        if known == key or len(known_words) / len(words) < 0.6:
            continue
        rest = iter(words)
        if all(w in rest for w in known_words) and len(known_words) > len(best_key.split()):
            best_key, best_role = known, role
    return best_role, best_key

def build_mapping(counts, candidates, onet, overrides, index=None, use_similar=False):
    # returns rows of (title, role, source, postings), biggest first
    rows = []
    for key, n in counts.items():
        if not key:
            continue
        keys = candidates.get(key, [key])
        role, source = "", ""
        for k in keys:  # the team's overrides win over O*NET, for every candidate
            if k in overrides:
                role, source = overrides[k], "override"
                break
        if not role:
            for k in keys:
                if k in onet:
                    role, source = onet[k], "onet"
                    break
        suggestion = ("", "")
        if not role and index is not None:  # nothing exact: look for a known title inside this one
            suggestion = find_similar(key, index)
            if use_similar and suggestion[0]:
                role, source = suggestion[0], "similar"
        rows.append((key, role, source, n, *suggestion))
    rows.sort(key=lambda r: (-r[3], r[0]))
    return rows
    rows.sort(key=lambda r: (-r[3], r[0]))
    return rows


def write_mapping(rows, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["title", "role", "source", "postings"])
        writer.writerows(r[:4] for r in rows)

def write_suggestions(rows, path, limit=500):
    # unmapped titles that contain a known title, biggest first, for a person to check and copy into the overrides
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    found = [r for r in rows if r[4] and r[2] != "override"][:limit]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["title", "suggested_role", "because_it_contains", "postings", "ok"])
        for title, role, source, n, suggested, known in found:
            writer.writerow([title, suggested, known, n, ""])
    return len(found)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--postings", type=Path, default=DEFAULT_POSTINGS)
    parser.add_argument("--alt-titles", type=Path, default=DEFAULT_ALT_TITLES)
    parser.add_argument("--occupations", type=Path, default=DEFAULT_OCCUPATIONS)
    parser.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING, help="where the mapping CSV is written")
    parser.add_argument("--title-column", default="title")
    parser.add_argument("--similar", action="store_true", help="also match titles that contain a known title (about half are right)")
    parser.add_argument("--suggestions", type=Path, default=Path("reports/suggested_titles.csv"))
    args = parser.parse_args(argv)

    onet, clashes = load_onet(args.alt_titles, args.occupations)
    overrides = load_overrides(args.overrides)
    not_onet = sorted({role for role in overrides.values() if role not in set(onet.values())})
    if not_onet:
        print(f"override roles that are not O*NET occupation names (typo?): {len(not_onet)}")
        for role in not_onet[:20]:
            print(f"  {role}")
    counts, candidates = count_titles(args.postings, args.title_column)
    index = build_similar_index(onet, overrides)
    rows = build_mapping(counts, candidates, onet, overrides, index, args.similar)
    write_mapping(rows, args.mapping)
    suggested = write_suggestions(rows, args.suggestions)

    total = sum(r[3] for r in rows)
    by_source = Counter()
    for _, _, source, n, *_ in rows:
        by_source[source or "unmapped"] += n
<<<<<<< Updated upstream
    print(f"{len(rows)} distinct cleaned titles, {len(set(r[1] for r in rows if r[1]))} roles, {len(overrides)} overrides")
    print(f"O*NET titles claimed by two occupations (first one kept): {clashes}")
    for source in ("override", "onet", "unmapped"):
        print(f"{source}: {by_source[source]} of {total} postings ({100 * by_source[source] / total:.1f}%)")
=======
    print(
        f"{len(rows)} distinct cleaned titles, {len(set(r[1] for r in rows if r[1]))} roles, {len(overrides)} overrides"
    )
    print(f"O*NET titles claimed by two occupations (left unmapped): {clashes}")
    for source in ("override", "onet", "similar", "unmapped"):
        print(
            f"{source}: {by_source[source]} of {total} postings ({100 * by_source[source] / total:.1f}%)"
        )
>>>>>>> Stashed changes
    print(f"wrote {args.mapping}")
    print(f"wrote {suggested} suggestions to {args.suggestions}, check them and copy the good ones into the overrides")


if __name__ == "__main__":
    main()
