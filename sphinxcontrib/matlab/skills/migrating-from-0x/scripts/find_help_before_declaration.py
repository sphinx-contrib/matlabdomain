"""List the MATLAB files with a comment block above their declaration line.

Usage: python find_help_before_declaration.py ROOT [--exclude PATTERN ...]

MATLAB's ``help``, and matlabdomain 1.0, take a comment block above the
declaration as the help, before the block below it; 0.x took the block
below. So a licence header, a ``%#ok`` pragma, a ``%%`` section title or a
signature commented out becomes the help. For each ``.m`` file below ROOT
whose first lines are comments followed by its ``function`` or ``classdef``
line, it prints the path from ROOT and the first comment line, then the
count. A block comment (``%{`` to ``%}``, each alone on its line) counts,
and shows its first line of text. ``--exclude`` takes a pattern of
``fnmatch`` against that path (``tests/*``); the script does not read
``conf.py``.

Standard library only; it imports nothing of sphinxcontrib-matlabdomain.
"""

import argparse
import fnmatch
import re
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path

DECLARATION = re.compile(r"\s*(function|classdef)\b")
SHOWN = 100


def lines(path: Path) -> Iterator[str]:
    """Yield the lines of the file at ``path`` that are not blank.

    The file is read as UTF-8, or as Latin-1 when it is not valid UTF-8.
    """
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    for line in text.splitlines():
        if line.strip():
            yield line


def help_above(path: Path) -> str | None:
    """Return the first comment line of ``path`` if comments precede its declaration.

    Every line of a block comment is a comment; they nest, as in MATLAB.
    """
    first = None
    depth = 0
    for line in lines(path):
        stripped = line.strip()
        if stripped == "%{":
            depth += 1
            first = first or stripped
        elif depth:
            if stripped == "%}":
                depth -= 1
            elif first == "%{":
                first = f"%{{ {stripped}"
        elif stripped.startswith("%"):
            first = first or stripped
        else:
            return first if first and DECLARATION.match(line) else None
    return None


def _say(text: str) -> None:
    """Print a line; escape what the encoding of stdout cannot hold."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(encoding, "backslashreplace").decode(encoding))


def main(argv: Sequence[str] | None = None) -> int:
    """Print each file with help above its declaration, and the count."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    parser.add_argument("root", type=Path, metavar="ROOT")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="leave out the files whose path from ROOT matches (repeatable)",
    )
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        parser.error(f"{args.root.as_posix()} is no folder")
    root = args.root.resolve()
    found = 0
    unread = 0
    for path in sorted(root.rglob("*.m")):
        reference = path.relative_to(root).as_posix()
        if not path.is_file() or any(
            fnmatch.fnmatchcase(reference, pattern) for pattern in args.exclude
        ):
            continue
        try:
            first = help_above(path)
        except OSError as error:
            _say(f"{reference}: cannot be read ({error.strerror or error})")
            unread += 1
            continue
        if first is not None:
            _say(f"{reference}: {first[:SHOWN]}")
            found += 1
    _say(f"\n{found} file(s)" + (f"; {unread} not read" if unread else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
