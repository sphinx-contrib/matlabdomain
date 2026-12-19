"""Shuffle answer sets under letter labels for a blind grader.

Usage: uv run --no-project python -I blind.py --answers DIR --sets old-r1,new-r1,... \
           --seed TEXT --out DIR --key FILE

Reads DIR/<set>.json for each set, keeps only q and answer (no quotes, which
would reveal the page), and writes OUT/grader-input.json. The label-to-set key
goes to FILE, which must be outside anything the grader reads.
"""

import argparse
import json
import random
import string
from pathlib import Path


def main() -> None:
    """Write the shuffled sets for the grader, and the key apart from them."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", required=True, type=Path)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--seed", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--key", required=True, type=Path)
    args = ap.parse_args()

    sets = args.sets.split(",")
    if len(sets) > len(string.ascii_uppercase):
        raise SystemExit(f"{len(sets)} sets; there are labels for 26")
    random.Random(args.seed).shuffle(sets)
    key = dict(zip(string.ascii_uppercase, sets, strict=False))

    out = {
        label: [
            {"q": a["q"], "answer": a["answer"]}
            for a in json.loads(
                (args.answers / f"{s}.json").read_text(encoding="utf-8")
            )
        ]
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
