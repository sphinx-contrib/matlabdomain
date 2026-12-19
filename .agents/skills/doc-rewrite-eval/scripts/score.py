"""Unblind a grader's reply and sum the grades per set and per page.

Usage: uv run --no-project python -I score.py GRADES.json KEY.json --questions N \
           [--keypoints KEYPOINTS.json]

GRADES.json is the grader's reply: {"A": [{"q": 1, "grade": "right"}, ...], ...}.
Any "totals" field in it is ignored; the sums are computed here. A set without
exactly one grade for each of the questions 1 to N stops the script, so no sum hides
a missing grade.
KEY.json maps labels to sets named <page>-r<N>, as blind.py writes it.

KEYPOINTS.json, when given, is the grader's finer count: {"A": [{"q": 1,
"stated": ["a", "c"], "missing": ["b"], "contradicted": []}, ...], ...}, with every
key point of a question in exactly one of the three lists. "(a)", "a" and "A" are
one key point. After the grades, the script then prints per page the share of key
points stated and the key points contradicted. It stops when a set lacks an entry
for a question, when a list is not a list of strings, when a key point is listed
twice in one entry, or when the sets do not name the same key points for a question.
Last come notes, one line each, where a grade and its three lists disagree under the
grader's rules (right: every key point stated; wrong: none stated, or any
contradicted; partial: otherwise). Notes do not stop the script.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

POINTS = {"right": 1.0, "partial": 0.5, "wrong": 0.0}
LISTS = ("stated", "missing", "contradicted")

# One key-point entry after the check: list name -> sorted key-point letters.
Entry = dict[str, list[str]]


def page_of(set_name: str) -> str:
    """Return the page of a set: old-high-r2 is a set of the page old-high."""
    return set_name.rsplit("-r", 1)[0]


def grade_problems(grades: dict, key: dict[str, str], wanted: list[int]) -> list[str]:
    """Return one line for each set with a missing, extra or unknown grade."""
    problems = []
    for label in key:
        found = sorted(r["q"] for r in grades.get(label, []))
        if found != wanted:
            problems.append(f"set {label}: grades for questions {found}, not {wanted}")
        problems.extend(
            f"set {label}, question {r['q']}: grade {r['grade']!r}"
            for r in grades.get(label, [])
            if r["grade"] not in POINTS
        )
    return problems


def print_grades(grades: dict, key: dict[str, str]) -> None:
    """Print the sum of the grades per set and per question, page by page."""
    by_page: dict[str, dict[str, list[float]]] = defaultdict(dict)
    for label, set_name in key.items():
        rows = sorted(grades[label], key=lambda r: r["q"])
        by_page[page_of(set_name)][set_name] = [POINTS[r["grade"]] for r in rows]

    for page, sets in by_page.items():
        totals = {s: sum(v) for s, v in sorted(sets.items())}
        mean = sum(totals.values()) / len(totals)
        n_q = len(next(iter(sets.values())))
        per_q = [sum(v[i] for v in sets.values()) for i in range(n_q)]
        print(f"{page}: per set {totals}, mean {mean:.2f}")
        print(f"  per question (max {len(sets)}): {per_q}")


def norm_point(text: str) -> str:
    """Return a key-point label without spaces and parentheses, in lower case."""
    return re.sub(r"[\s()]", "", text).lower()


def entry_problems(row: dict) -> list[str]:
    """Return what is wrong with the three lists of one key-point entry."""
    problems = []
    for name in LISTS:
        value = row.get(name)
        if name not in row:
            problems.append(f'"{name}" is missing')
        elif not isinstance(value, list) or any(not isinstance(p, str) for p in value):
            problems.append(f'"{name}" is {json.dumps(value)}, not a list of strings')
        elif any(not norm_point(p) for p in value):
            problems.append(f'"{name}" has a key point without a letter')
    if problems:
        return problems
    where: dict[str, list[str]] = defaultdict(list)
    for name in LISTS:
        for point in row[name]:
            where[norm_point(point)].append(name)
    return [
        f"key point ({point}) is listed more than once: {', '.join(names)}"
        for point, names in sorted(where.items())
        if len(names) > 1
    ]


def as_entry(row: dict) -> Entry:
    """Return the three lists of a checked entry with normalised key points."""
    return {name: sorted(norm_point(p) for p in row[name]) for name in LISTS}


def question_problems(by_label: dict[str, Entry], question: int) -> list[str]:
    """Return a line when the sets name different key points, or none, for a question.

    The key points of an entry are the union of its three lists. The script learns
    from them how many key points a question has, so every set must name the same.
    """
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for label, entry in by_label.items():
        points = tuple(sorted({p for name in LISTS for p in entry[name]}))
        groups[points].append(label)
    if len(groups) > 1:
        parts = [
            f"({', '.join(points) or 'none'}) in {', '.join(labels)}"
            for points, labels in sorted(groups.items(), key=lambda g: -len(g[1]))
        ]
        return [
            f"question {question}: key points differ between sets: " + "; ".join(parts)
        ]
    if () in groups:
        return [f"question {question}: no key points in any set"]
    return []


def keypoint_problems(
    keypoints: dict, key: dict[str, str], wanted: list[int]
) -> list[str]:
    """Return one line for each gap in the key-point entries of the sets of the key."""
    problems = []
    valid: dict[int, dict[str, Entry]] = defaultdict(dict)
    for label in key:
        rows = keypoints.get(label, [])
        found = sorted(r["q"] for r in rows)
        if found != wanted:
            problems.append(
                f"set {label}: key points for questions {found}, not {wanted}"
            )
        for row in rows:
            bad = entry_problems(row)
            problems.extend(f"set {label}, question {row['q']}: {p}" for p in bad)
            if not bad:
                valid[row["q"]][label] = as_entry(row)
    for question in wanted:
        problems.extend(question_problems(valid[question], question))
    return problems


def percent(share: Fraction) -> int:
    """Return a share as a whole percentage, with halves rounded up."""
    return int(share * 100 + Fraction(1, 2))


def print_keypoints(table: dict[str, dict[int, Entry]], key: dict[str, str]) -> None:
    """Print per page the share of key points stated and the contradicted ones.

    A question's share is the mean over the page's sets of stated key points over
    the key points of the question. The page's share is the mean of its questions'
    shares, so each question weighs the same, as it does for the grade.
    """
    by_page: dict[str, list[str]] = defaultdict(list)
    for label, set_name in key.items():
        by_page[page_of(set_name)].append(label)

    for page, labels in by_page.items():
        shares = []
        contradicted: list[str] = []
        total = 0
        for question in sorted(table[labels[0]]):
            entries = [table[label][question] for label in labels]
            n_points = sum(len(entries[0][name]) for name in LISTS)
            n_stated = sum(len(e["stated"]) for e in entries)
            shares.append(Fraction(n_stated, n_points * len(entries)))
            counts = Counter(p for e in entries for p in e["contradicted"])
            total += sum(counts.values())
            contradicted.extend(
                f"Q{question} ({point}) by {n} of {len(entries)} readers"
                for point, n in sorted(counts.items())
            )
        share = sum(shares, Fraction(0)) / len(shares)
        print(f"key points, {page}: {percent(share)}% stated, {total} contradicted")
        print(f"  per question, % stated: {[percent(s) for s in shares]}")
        if contradicted:
            print(f"  contradicted: {'; '.join(contradicted)}")


def grade_of(entry: Entry) -> str:
    """Return the grade that the grader's rules give for the three lists."""
    if entry["contradicted"] or not entry["stated"]:
        return "wrong"
    return "partial" if entry["missing"] else "right"


def print_notes(
    grades: dict, table: dict[str, dict[int, Entry]], key: dict[str, str]
) -> None:
    """Print a note for each answer whose grade and three lists disagree."""
    for label, set_name in key.items():
        for row in sorted(grades[label], key=lambda r: r["q"]):
            entry = table[label][row["q"]]
            if row["grade"] != grade_of(entry):
                lists = "; ".join(
                    f"{name} {', '.join(entry[name]) or 'none'}" for name in LISTS
                )
                print(
                    f"note: label {label} (set {set_name}), question {row['q']}: "
                    f'grade "{row["grade"]}", but the key points give '
                    f'"{grade_of(entry)}" ({lists})'
                )


def main() -> None:
    """Check that every grade and key-point entry is there, then print the sums."""
    ap = argparse.ArgumentParser()
    ap.add_argument("grades", type=Path)
    ap.add_argument("key", type=Path)
    ap.add_argument("--questions", required=True, type=int)
    ap.add_argument("--keypoints", type=Path)
    args = ap.parse_args()
    grades = json.loads(args.grades.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))
    keypoints = None
    if args.keypoints:
        keypoints = json.loads(args.keypoints.read_text(encoding="utf-8"))

    wanted = list(range(1, args.questions + 1))
    problems = grade_problems(grades, key, wanted)
    if keypoints is not None:
        problems.extend(keypoint_problems(keypoints, key, wanted))
    if problems:
        raise SystemExit("\n".join(problems))

    print_grades(grades, key)
    if keypoints is not None:
        table = {
            label: {row["q"]: as_entry(row) for row in keypoints[label]}
            for label in key
        }
        print_keypoints(table, key)
        print_notes(grades, table, key)


main()
