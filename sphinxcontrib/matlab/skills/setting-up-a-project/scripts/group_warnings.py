"""Group the warnings of a Sphinx build by type, with counts and examples.

Usage: python group_warnings.py WARNINGS_FILE [--show N]

WARNINGS_FILE is the file of ``sphinx-build -w``. A warning starts at a line
with its level (``WARNING:``, ``ERROR:``) and goes on until the next one: a
docutils message can hold the lines of the text it is about, and its type
comes at the end of its last line. A warning with a type
(``[mat.not_callable]``, ``[ref.class]``) is grouped by it; the others by
their first line with quoted names replaced, so that the same problem in
many files is one group. The groups come most frequent first. Standard
library only; it imports nothing of sphinxcontrib-matlabdomain.
"""

import argparse
import re
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

START = re.compile(
    r"^(?:(?P<loc>.*?): )?(?P<level>WARNING|ERROR|CRITICAL|SEVERE): (?P<msg>.*)$"
)
TYPE = re.compile(r" \[(?P<type>[\w.-]+)\]$")
QUOTED = re.compile(r"[`'\"][^`'\"]*[`'\"]")
KEY_LENGTH = 90
EXAMPLE_LENGTH = 240


def _say(line: str) -> None:
    """Print a line; escape what the encoding of stdout cannot hold."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(line.encode(encoding, "backslashreplace").decode(encoding))


def group(
    lines: Sequence[str], show: int
) -> tuple[Counter[str], dict[str, list[str]], int]:
    """Group the lines of a warnings file.

    Returns the count of each group, up to ``show`` examples of each (the
    first line of a warning), and the number of lines before the first
    warning.
    """
    warnings: list[tuple[re.Match[str], list[str]]] = []
    other = 0
    for line in lines:
        start = START.match(line)
        if start:
            warnings.append((start, [line]))
        elif warnings:
            warnings[-1][1].append(line)
        else:
            other += 1
    groups: Counter[str] = Counter()
    examples: dict[str, list[str]] = {}
    for start, warning in warnings:
        while not warning[-1].strip():
            warning.pop()
        typed = TYPE.search(warning[-1])
        kind = typed["type"] if typed else QUOTED.sub("<x>", start["msg"])[:KEY_LENGTH]
        key = f"{start['level']}: {kind}"
        groups[key] += 1
        shown = examples.setdefault(key, [])
        if len(shown) < show:
            shown.append(warning[0][:EXAMPLE_LENGTH])
    return groups, examples, other


def main(argv: Sequence[str] | None = None) -> int:
    """Print the groups of WARNINGS_FILE with their examples, and the totals."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    parser.add_argument("warnings", type=Path, metavar="WARNINGS_FILE")
    parser.add_argument(
        "--show", type=int, default=3, help="examples per group (default: 3)"
    )
    args = parser.parse_args(argv)
    try:
        text = args.warnings.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        parser.error(f"cannot read {args.warnings} ({error.strerror or error})")
    groups, examples, other = group(text.splitlines(), args.show)
    for key, count in groups.most_common():
        _say(f"{count:6}  {key}")
        for example in examples[key]:
            _say(f"          {example}")
    _say(
        f"\n{sum(groups.values())} warning(s) in {len(groups)} group(s); "
        f"{other} other line(s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
