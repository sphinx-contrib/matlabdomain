"""Unblind a grader's reply and sum the grades per set and per page.

Usage: uv run --no-project python -I score.py GRADES.json KEY.json --questions N

GRADES.json is the grader's reply: {"A": [{"q": 1, "grade": "right"}, ...], ...}.
Any "totals" field in it is ignored; the sums are computed here. A set without
exactly one grade for each of the questions 1 to N stops the script, so no sum hides
a missing grade.
KEY.json maps labels to sets named <page>-r<N>, as blind.py writes it.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

POINTS = {"right": 1.0, "partial": 0.5, "wrong": 0.0}


def main() -> None:
    """Check that every grade is there, then print the sums."""
    ap = argparse.ArgumentParser()
    ap.add_argument("grades", type=Path)
    ap.add_argument("key", type=Path)
    ap.add_argument("--questions", required=True, type=int)
    args = ap.parse_args()
    grades = json.loads(args.grades.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))

    wanted = list(range(1, args.questions + 1))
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
    if problems:
        raise SystemExit("\n".join(problems))

    by_page: dict[str, dict[str, list[float]]] = defaultdict(dict)
    for label, set_name in key.items():
        rows = sorted(grades[label], key=lambda r: r["q"])
        page = set_name.rsplit("-r", 1)[0]
        by_page[page][set_name] = [POINTS[r["grade"]] for r in rows]

    for page, sets in by_page.items():
        totals = {s: sum(v) for s, v in sorted(sets.items())}
        mean = sum(totals.values()) / len(totals)
        n_q = len(next(iter(sets.values())))
        per_q = [sum(v[i] for v in sets.values()) for i in range(n_q)]
        print(f"{page}: per set {totals}, mean {mean:.2f}")
        print(f"  per question (max {len(sets)}): {per_q}")


main()
