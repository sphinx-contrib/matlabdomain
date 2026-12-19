"""Unblind a grader's reply and sum the grades per set and per page.

Usage: uv run --no-project python -I score.py GRADES.json KEY.json --questions N \
           [--keypoints KEYPOINTS.json --questions-file QUESTIONS.md] \
           [--compare OLD,NEW]
       uv run --no-project python -I score.py --questions N \
           --questions-file QUESTIONS.md

The second form only checks that QUESTIONS.md gives the key points of the questions
1 to N, and prints how many each has. Run it before the questions are frozen.

GRADES.json is the grader's reply: {"A": [{"q": 1, "grade": "right"}, ...], ...}.
Any "totals" field in it is ignored; the sums are computed here. A set without
exactly one grade for each of the questions 1 to N stops the script, so no sum hides
a missing grade.
KEY.json maps labels to sets named <page>-r<N>, as blind.py writes it.

KEYPOINTS.json, when given, is the grader's finer count: {"A": [{"q": 1,
"stated": ["a", "c"], "missing": ["b"], "contradicted": []}, ...], ...}, with every
key point of a question in exactly one of the three lists. "(a)", "a" and "A" are
one key point. QUESTIONS.md is the file the grader read. The script takes the key
points of each question from it (a heading "## Q<n>", then list items that start
with "(a)", "(b)", ...), so a key point that the grader left out of every set is
seen. After the grades, the script then prints per page the share of key points
stated and the key points contradicted. It stops when a set lacks an entry for a
question, when a list is not a list of single letters, when a key point is listed
twice in one entry, or when an entry does not name exactly the key points that
QUESTIONS.md gives the question.

--compare OLD,NEW names two pages, and may be given more than once. For each pair
the script lists the questions that changed: those where every reader of one page
scored above every reader of the other. With three readers a page, chance alone
gives that for at most one question in ten; with fewer it is too likely, and the
script lists nothing. It is listed for the grade and, with --keypoints, for each
reader's share of key points stated.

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
MIN_READERS = 3
SET_RE = re.compile(r".+-r\d+")
QUESTION_RE = re.compile(r"^#+\s*Q(\d+)\b")
POINT_RE = re.compile(r"^\s*[-*]\s*\**\(([A-Za-z])\)")

# One key-point entry after the check: list name -> sorted key-point letters.
Entry = dict[str, list[str]]


def page_of(set_name: str) -> str:
    """Return the page of a set: old-high-r2 is a set of the page old-high."""
    return set_name.rsplit("-r", 1)[0]


def load(path: Path) -> dict:
    """Return the JSON object of a file, or stop with the file's name."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"{path}: {error}") from error
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: not a JSON object of labels")
    return data


def check_shape(data: dict, key: dict[str, str], name: str, fields: list[str]) -> None:
    """Stop unless each label of the key has a list of rows with q and the fields."""
    problems = []
    for label in key:
        rows = data.get(label, [])
        if not isinstance(rows, list):
            problems.append(f"{name}, set {label}: not a list of rows")
            continue
        problems.extend(
            f"{name}, set {label}, row {number}: needs a whole number as "
            f'"q", and {", ".join(fields)}'
            for number, row in enumerate(rows, 1)
            if not isinstance(row, dict)
            or type(row.get("q")) is not int
            or any(field not in row for field in fields)
        )
    if problems:
        raise SystemExit("\n".join(problems))


def check_key(key: dict[str, str], name: str) -> None:
    """Stop unless every set of the key is named <page>-r<N>."""
    bad = [str(s) for s in key.values() if not SET_RE.fullmatch(str(s))]
    if bad:
        raise SystemExit(f"{name}: not named <page>-r<N>: {', '.join(bad)}")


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
        else:
            problems.extend(
                f'"{name}" has {json.dumps(p)}, not the letter of a key point'
                for p in value
                if not re.fullmatch(r"[a-z]", norm_point(p))
            )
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


def read_key_points(text: str) -> dict[int, list[str]]:
    """Return the key-point letters of each question of a questions file.

    A question starts at a heading "## Q<n>". A key point is a list item that starts
    with its letter in parentheses, as prompts/questions-template.md has them.
    """
    points: dict[int, list[str]] = {}
    question = None
    for line in text.splitlines():
        heading = QUESTION_RE.match(line)
        if heading:
            question = int(heading[1])
            points.setdefault(question, [])
        elif question is not None and (item := POINT_RE.match(line)):
            points[question].append(item[1].lower())
    return points


def file_problems(
    expected: dict[int, list[str]], wanted: list[int], name: str
) -> list[str]:
    """Return what keeps a questions file from giving the key points of 1 to N."""
    problems = []
    if sorted(expected) != wanted:
        problems.append(f"{name}: questions {sorted(expected)}, not {wanted}")
    for question, points in sorted(expected.items()):
        if not points:
            problems.append(f"{name}: question {question} has no key points")
        elif len(set(points)) != len(points):
            problems.append(
                f"{name}: question {question} names a key point twice: "
                + ", ".join(points)
            )
    if problems:
        problems.append(
            f'{name}: a question is a heading "## Q<n>. ...", and a key point is a '
            'list item "- (a) ..." below it; no other list item may start that way'
        )
    return problems


def keypoint_problems(
    keypoints: dict, key: dict[str, str], expected: dict[int, list[str]], name: str
) -> list[str]:
    """Return one line for each gap in the key-point entries of the sets of the key.

    An entry must name exactly the key points that the questions file gives its
    question: the union of its three lists.
    """
    problems = []
    wanted = sorted(expected)
    for label in key:
        rows = keypoints.get(label, [])
        found = sorted(r["q"] for r in rows)
        if found != wanted:
            problems.append(
                f"set {label}: key points for questions {found}, not {wanted}"
            )
        for row in rows:
            bad = entry_problems(row)
            if not bad and row["q"] in expected:
                named = sorted({p for points in as_entry(row).values() for p in points})
                if named != sorted(expected[row["q"]]):
                    bad = [
                        f"key points ({', '.join(named) or 'none'}), "
                        f"but {name} has ({', '.join(sorted(expected[row['q']]))})"
                    ]
            problems.extend(f"set {label}, question {row['q']}: {p}" for p in bad)
    return problems


def percent(share: Fraction) -> int:
    """Return a share as a whole percentage, with halves rounded up."""
    return int(share * 100 + Fraction(1, 2))


def print_keypoints(
    table: dict[str, dict[int, Entry]],
    key: dict[str, str],
    expected: dict[int, list[str]],
) -> None:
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
        for question in sorted(expected):
            entries = [table[label][question] for label in labels]
            n_points = len(expected[question])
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


# Per page and question, one value for each reader of the page.
Values = dict[str, dict[int, list[Fraction]]]


def grade_values(grades: dict, key: dict[str, str]) -> Values:
    """Return each reader's points for each question, page by page."""
    values: Values = {}
    for label, set_name in key.items():
        page = values.setdefault(page_of(set_name), {})
        for row in grades[label]:
            points = Fraction(POINTS[row["grade"]])
            page.setdefault(row["q"], []).append(points)
    return values


def share_values(
    table: dict[str, dict[int, Entry]],
    key: dict[str, str],
    expected: dict[int, list[str]],
) -> Values:
    """Return each reader's share of key points stated for each question."""
    values: Values = {}
    for label, set_name in key.items():
        page = values.setdefault(page_of(set_name), {})
        for question, entry in table[label].items():
            share = Fraction(len(entry["stated"]), len(expected[question]))
            page.setdefault(question, []).append(share)
    return values


def changed(values: Values, old: str, new: str) -> str:
    """Return the questions where every reader of one page is above the other's.

    A question is better when the lowest value of the new page is above the highest
    of the old page, and worse the other way round. Anything else is no change.
    """
    found = []
    for question in sorted(values[old]):
        before, after = values[old][question], values[new][question]
        if min(after) > max(before):
            found.append(f"Q{question} better")
        elif max(after) < min(before):
            found.append(f"Q{question} worse")
    return "; ".join(found) or "none"


def pairs_of(compare: list[str], key: dict[str, str]) -> list[tuple[str, str]]:
    """Return the page pairs of --compare, or stop on a page that has no set."""
    pages = {page_of(set_name) for set_name in key.values()}
    pairs = []
    for text in compare:
        names = text.split(",")
        if len(set(names)) != 2 or len(names) != 2 or not set(names) <= pages:  # noqa: PLR2004
            raise SystemExit(
                f"--compare {text}: give two different pages of "
                + ", ".join(sorted(pages))
            )
        pairs.append((names[0], names[1]))
    return pairs


def print_changes(
    pairs: list[tuple[str, str]], grades: Values, shares: Values | None
) -> None:
    """Print for each pair of pages the questions that changed."""
    for old, new in pairs:
        readers = {page: len(next(iter(grades[page].values()))) for page in (old, new)}
        if min(readers.values()) < MIN_READERS:
            counts = ", ".join(f"{page} has {n}" for page, n in readers.items())
            print(
                f"changed, {old} -> {new}: not listed, it takes {MIN_READERS} readers "
                f"a page ({counts})"
            )
            continue
        print(f"changed, {old} -> {new} (every reader of one page above the other's):")
        print(f"  grade: {changed(grades, old, new)}")
        if shares is not None:
            print(f"  key points: {changed(shares, old, new)}")


def check_questions(path: Path, wanted: list[int]) -> dict[int, list[str]]:
    """Return the key points of the questions file, or stop on what it lacks."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise SystemExit(f"{path}: {error}") from error
    expected = read_key_points(text)
    problems = file_problems(expected, wanted, path.name)
    if problems:
        raise SystemExit("\n".join(problems))
    return expected


def main() -> None:
    """Check that every grade and key-point entry is there, then print the sums."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("grades", type=Path, nargs="?", help="the grader's grades.json")
    ap.add_argument("key", type=Path, nargs="?", help="the key that blind.py wrote")
    ap.add_argument("--questions", required=True, type=int, help="how many questions")
    ap.add_argument("--keypoints", type=Path, help="the grader's keypoints.json")
    ap.add_argument(
        "--questions-file",
        type=Path,
        help="the questions with their key points; alone, it is only checked",
    )
    ap.add_argument(
        "--compare",
        action="append",
        default=[],
        metavar="OLD,NEW",
        help="list the questions that changed between two pages; may be repeated",
    )
    args = ap.parse_args()
    wanted = list(range(1, args.questions + 1))
    if args.grades is None and args.questions_file and not args.keypoints:
        expected = check_questions(args.questions_file, wanted)
        counts = [len(expected[q]) for q in wanted]
        print(f"{args.questions_file.name}: key points per question: {counts}")
        return
    if args.key is None:
        ap.error("give GRADES.json and KEY.json")
    if (args.keypoints is None) != (args.questions_file is None):
        ap.error("--keypoints and --questions-file go together")
    grades = load(args.grades)
    key = load(args.key)
    check_key(key, str(args.key))
    check_shape(grades, key, args.grades.name, ["grade"])
    pairs = pairs_of(args.compare, key)

    problems = grade_problems(grades, key, wanted)
    keypoints = expected = None
    if args.keypoints:
        expected = check_questions(args.questions_file, wanted)
        keypoints = load(args.keypoints)
        check_shape(keypoints, key, args.keypoints.name, [])
        problems.extend(
            keypoint_problems(keypoints, key, expected, args.questions_file.name)
        )
    if problems:
        raise SystemExit("\n".join(problems))

    print_grades(grades, key)
    table = shares = None
    if keypoints is not None and expected is not None:
        table = {
            label: {row["q"]: as_entry(row) for row in keypoints[label]}
            for label in key
        }
        print_keypoints(table, key, expected)
        shares = share_values(table, key, expected)
    print_changes(pairs, grade_values(grades, key), shares)
    if table is not None:
        print_notes(grades, table, key)


main()
