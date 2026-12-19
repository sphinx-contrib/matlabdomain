"""Shuffle answer sets under letter labels for a blind grader.

Usage: uv run --no-project python -I blind.py --answers DIR --sets old-r1,new-r1,... \
           --seed TEXT --out DIR --key FILE

Reads DIR/<set>.json for each set, keeps only q and answer (no quotes, which
would reveal the page), and writes OUT/grader-input.json. The label-to-set key
goes to FILE, which must be outside anything the grader reads. The shuffle depends
on the seed, the set names and the answers, in whatever order --sets names them. So
the same call gives the same key, and two gradings with one seed give different
ones. A key belongs to one grading: the script will not replace a key file that
holds another key.
"""

import argparse
import hashlib
import json
import random
import string
from pathlib import Path


def read_answers(path: Path) -> list[dict]:
    """Return the answers of one set, or stop with the file's name."""
    try:
        answers = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"{path}: {error}") from error
    if not isinstance(answers, list) or not all(
        isinstance(a, dict) and type(a.get("q")) is int and "answer" in a
        for a in answers
    ):
        raise SystemExit(f'{path}: not a list of {{"q": 1, "answer": "..."}} objects')
    return answers


def main() -> None:
    """Write the shuffled sets for the grader, and the key apart from them."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--answers", required=True, type=Path, help="folder of the sets")
    ap.add_argument("--sets", required=True, help="set names, with commas between")
    ap.add_argument("--seed", required=True, help="any text, such as the date")
    ap.add_argument("--out", required=True, type=Path, help="folder for the grader")
    ap.add_argument("--key", required=True, type=Path, help="file for the key")
    args = ap.parse_args()

    sets = sorted(args.sets.split(","))
    if len(sets) > len(string.ascii_uppercase):
        raise SystemExit(f"{len(sets)} sets; there are labels for 26")
    if len(set(sets)) != len(sets) or not all(sets):
        raise SystemExit("--sets names a set twice, or has an empty name")
    answers = {s: read_answers(args.answers / f"{s}.json") for s in sets}
    questions = {s: sorted(a["q"] for a in answers[s]) for s in sets}
    first = questions[sets[0]]
    problems = [
        f"set {s}: answers for questions {found}, not {first} as set {sets[0]}"
        for s, found in questions.items()
        if found != first
    ]
    if first != list(range(1, len(first) + 1)):
        problems.append(f"set {sets[0]}: answers for questions {first}, not 1 to N")
    if problems:
        raise SystemExit("\n".join(problems))

    # The set names and the answers are part of the seed. Two gradings with one seed
    # (the open and the sealed questions, or two documents of one day) would
    # otherwise get the same shuffle, and one key would give away the other.
    mixed = json.dumps(answers, sort_keys=True)
    digest = hashlib.sha256(mixed.encode("utf-8")).hexdigest()
    random.Random(f"{args.seed}|{digest}").shuffle(sets)
    key = dict(zip(string.ascii_uppercase, sets, strict=False))
    if args.key.exists() and json.loads(args.key.read_text(encoding="utf-8")) != key:
        raise SystemExit(
            f"{args.key} holds the key of another grading; give this one its own file"
        )

    out = {
        label: [{"q": a["q"], "answer": a["answer"]} for a in answers[s]]
        for label, s in key.items()
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "grader-input.json").write_text(
        json.dumps(out, indent=1), encoding="utf-8"
    )
    args.key.parent.mkdir(parents=True, exist_ok=True)
    args.key.write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"{len(key)} sets blinded: {', '.join(key)}")


main()
