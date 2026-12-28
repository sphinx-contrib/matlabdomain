"""``cli``: ``scmd``, the one program of the package.

It reads the command name and hands the rest of the command line to that
command's ``main``. It is the one place where the tools get their file types.
Each command owns its options, its messages and its exit code.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import PureWindowsPath

from sphinxcontrib.matlab import unlisted_folders
from sphinxcontrib.matlab.apidoc import command as apidoc
from sphinxcontrib.matlab.command import add_version_flag, fail
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.quickstart import command as quickstart
from sphinxcontrib.matlab.skills import command as skills

_PROGRAM = "scmd"
_ALIAS = "sphinxcontrib-matlabdomain"


def _with_file_types(
    main: Callable[[Sequence[str], FileTypes, str], int],
) -> Callable[[Sequence[str], str], int]:
    """Return a command that gets the shipped file types, made once."""

    def run(rest: Sequence[str], prog: str) -> int:
        try:
            types = file_types()
        except FileTypeError as error:
            return fail(prog, str(error))
        return main(rest, types, prog)

    return run


#: One row for each command: its line in ``scmd -h`` and its ``main``.
COMMANDS = {
    "apidoc": ("Generate API pages.", _with_file_types(apidoc.main)),
    "quickstart": (
        "Set up documentation.",
        _with_file_types(quickstart.main),
    ),
    "skills": ("List or install the agent skills.", skills.main),
    "unlisted-folders": (
        "List the folders with MATLAB code in no list.",
        _with_file_types(unlisted_folders.main),
    ),
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run ``scmd`` with the arguments ``argv``; return the command's exit code.

    Parameters
    ----------
    argv : sequence of str or None, optional
        The command line after the program's name; by default the process's,
        and then the program is called ``sphinxcontrib-matlabdomain`` when it
        was started under that name.

    Returns
    -------
    int
        The exit code of the command. ``-h``, ``-V`` and a usage error raise
        `SystemExit`, as argparse does.
    """
    program = _PROGRAM
    if argv is None:
        argv = sys.argv[1:]
        # Windows rules split at "/" and "\\", and the stem drops ".exe".
        if PureWindowsPath(sys.argv[0]).stem == _ALIAS:
            program = _ALIAS
    parser = argparse.ArgumentParser(prog=program, allow_abbrev=False)
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    add_version_flag(parser)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (text, _) in COMMANDS.items():
        commands.add_parser(name, help=text, add_help=False)
    # The command reads its own options: what follows its name is not parsed
    # here, and argparse's REMAINDER cannot hold an option first.
    arguments = list(argv)
    end = next((n for n, text in enumerate(arguments) if text[:1] != "-"), None)
    end = len(arguments) if end is None else end + 1
    args = parser.parse_args(arguments[:end])
    return COMMANDS[args.command][1](arguments[end:], f"{program} {args.command}")


if __name__ == "__main__":
    sys.exit(main())
