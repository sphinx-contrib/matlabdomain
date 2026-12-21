"""``skills.command``: ``scmd skills list`` and ``scmd skills install``.

The agent skills that ship with the package, listed and copied into a
project. A skill is a folder beside this module with a ``SKILL.md``. The
module hides where those folders lie in the installed package and how a
skill's name and description are found. It copies a skill folder as it is:
nothing in the package imports or runs a skill's scripts.
"""

import argparse
import os
import shutil
import sys
import textwrap
from collections.abc import Sequence
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import NoReturn

from sphinxcontrib.matlab.command import (
    EXIT_OK,
    EXIT_PROBLEMS,
    EXIT_USAGE,
    add_version_flag,
    fail,
)
from sphinxcontrib.matlab.owned_files import is_link

#: The folder GitHub Copilot reads a project's skills from.
_DEFAULT_DEST = ".github/skills"
#: The width of a line of ``list``.
_WIDTH = 79
_INDENT = "    "


def _package_root() -> Traversable:
    """Return the folder of this package, which holds the skill folders."""
    return resources.files(__name__.rpartition(".")[0])


def _description(text: str) -> str:
    """Return the ``description:`` of a ``SKILL.md``'s front matter, or ``""``.

    The front matter is the lines between the first two ``---`` lines.
    """
    lines = text.splitlines()
    if lines[:1] != ["---"] or "---" not in lines[1:]:
        return ""
    for line in lines[1 : lines.index("---", 1)]:
        key, _, value = line.partition(":")
        if key.strip() == "description":
            return value.strip()
    return ""


def _skills(root: Traversable) -> dict[str, str]:
    """Return ``{name: description}`` of the skill folders in ``root``.

    Parameters
    ----------
    root : Traversable
        The folder that holds the skill folders.

    Returns
    -------
    dict of str to str
        One item for each folder of ``root`` with a ``SKILL.md``: the folder's
        name and the ``description:`` of its front matter, in the order of
        the names.
    """
    found = {
        entry.name: _description((entry / "SKILL.md").read_text(encoding="utf-8-sig"))
        for entry in root.iterdir()
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    }
    return dict(sorted(found.items()))


def _say(line: str) -> None:
    """Print a line on stdout; escape what its encoding cannot hold.

    A redirected stdout of Windows has the code page of the system, which holds
    not every name of a folder.
    """
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(line.encode(encoding, "backslashreplace").decode(encoding))


class _CopyFailed(Exception):
    """The error of copying one file, carried past `shutil.copytree`.

    `shutil.copytree` would collect it in a `shutil.Error` as text, with the
    file's path in the system's form; this keeps the error itself, and the
    copy stops at the first file that fails.
    """

    def __init__(self, error: OSError) -> None:
        super().__init__(error)
        self.error = error


def _copy_file(source: str, target: str) -> object:
    """Copy one file as `shutil.copytree` does; raise `_CopyFailed` on error."""
    try:
        return shutil.copy2(source, target)
    except OSError as error:
        raise _CopyFailed(error) from error


def _reason(error: OSError) -> str:
    """Return the system's message of an error, without a path.

    A `shutil.Error` of `shutil.copytree` holds what failed of its folders as
    text with their paths: it is counted.
    """
    if error.strerror:
        return error.strerror
    if isinstance(error, shutil.Error) and isinstance(error.args[0], list):
        return f"{len(error.args[0])} of its files or folders could not be copied"
    return str(error)


def _one_line(text: str) -> str:
    """Return ``text`` with each line break, of a name or a message, a space."""
    return " ".join(text.splitlines())


class _Parser(argparse.ArgumentParser):
    """An argparse parser whose error message is one line.

    argparse names an argument that it does not take as it was given, a line
    break too.
    """

    def error(self, message: str) -> NoReturn:
        super().error(_one_line(message))


def _parsers(prog: str) -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    """Return the parser of ``scmd skills`` and that of its ``install``."""
    parser = _Parser(
        prog=prog,
        allow_abbrev=False,
        description=(
            "List the agent skills that ship with sphinxcontrib-matlabdomain, "
            "or copy them into a project."
        ),
        epilog=(
            "Agent tools read a project's skills from their own folder: GitHub "
            "Copilot from .github/skills, Claude from .claude/skills, Codex "
            "from .agents/skills."
        ),
    )
    add_version_flag(parser)
    commands = parser.add_subparsers(
        dest="command", required=True, metavar="COMMAND", parser_class=_Parser
    )
    commands.add_parser(
        "list",
        allow_abbrev=False,
        help="print the name and description of each skill",
        description="Print the name and description of each skill.",
    )
    install = commands.add_parser(
        "install",
        allow_abbrev=False,
        help="copy skills into a project",
        description=(
            "Copy skill folders into DIR, each to DIR/NAME. Nothing is copied "
            "when anything of such a name exists in DIR, unless --force."
        ),
    )
    install.add_argument(
        "names", nargs="*", metavar="NAME", help="the skills to copy (default: all)"
    )
    install.add_argument(
        "-d",
        "--dest",
        default=_DEFAULT_DEST,
        metavar="DIR",
        help=f"the project's skill folder, relative to the working folder "
        f"(default: {_DEFAULT_DEST}; Claude reads .claude/skills, Codex "
        ".agents/skills)",
    )
    install.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="replace what exists at DIR/NAME",
    )
    for each in (parser, *commands.choices.values()):
        each.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    return parser, install


def _list(available: dict[str, str]) -> int:
    for name, description in available.items():
        _say(name)
        for line in textwrap.wrap(
            description,
            width=_WIDTH,
            initial_indent=_INDENT,
            subsequent_indent=_INDENT,
            break_on_hyphens=False,
            break_long_words=False,
        ):
            _say(line)
    return EXIT_OK


def _remove(target: Path) -> None:
    """Remove a folder with all it holds, or a file or a link alone.

    A Windows junction is a link too: `os.unlink` removes it, where
    `shutil.rmtree` refuses it.
    """
    if is_link(os.lstat(target)) or not target.is_dir():
        os.unlink(target)
    else:
        shutil.rmtree(target)


def _install(
    install: argparse.ArgumentParser,
    available: dict[str, str],
    root: Traversable,
    args: argparse.Namespace,
) -> int:
    asked = list(dict.fromkeys(args.names))
    unknown = [name for name in asked if name not in available]
    if unknown:
        install.error(
            f"unknown skill {', '.join(unknown)} (the skills: {', '.join(available)})"
        )
    prog = install.prog
    dest = Path(args.dest)
    shown = _one_line(dest.as_posix())
    if os.path.exists(dest) and not os.path.isdir(dest):
        return fail(prog, f"DIR '{shown}' is not a folder.", EXIT_USAGE)
    names = asked or list(available)
    existing = [name for name in names if os.path.lexists(dest / name)]
    if existing and not args.force:
        for name in existing:
            fail(prog, f"{shown}/{name} exists")
        print("Nothing copied; --force replaces them.", file=sys.stderr)
        return EXIT_PROBLEMS
    with resources.as_file(root) as folder:
        for name in names:
            target = dest / name
            try:
                if name in existing:
                    _remove(target)
                shutil.copytree(
                    folder / name,
                    target,
                    ignore=shutil.ignore_patterns("__pycache__"),
                    copy_function=_copy_file,
                )
            except (OSError, _CopyFailed) as error:
                reason = _reason(
                    error.error if isinstance(error, _CopyFailed) else error
                )
                return fail(
                    prog,
                    _one_line(f"cannot copy {name} to {shown}/{name} ({reason})."),
                    EXIT_PROBLEMS,
                )
            _say(f"Installed {name} in {shown}/{name}.")
    return EXIT_OK


def main(argv: Sequence[str], prog: str = "scmd skills") -> int:
    """Run ``scmd skills`` with the arguments ``argv``; return the exit code.

    Parameters
    ----------
    argv : sequence of str
        The command line after ``skills``.
    prog : str, optional
        The name in usage and error lines.

    Returns
    -------
    int
        `EXIT_OK`; `EXIT_PROBLEMS` when something exists at ``DIR/NAME``
        without ``--force``, or a copy failed; `EXIT_USAGE` when ``DIR`` is
        no folder. ``-h``, ``-V`` and a usage error, an unknown skill among
        them, raise `SystemExit`, as argparse does.
    """
    parser, install = _parsers(prog)
    args = parser.parse_args(argv)
    root = _package_root()
    available = _skills(root)
    if args.command == "list":
        return _list(available)
    return _install(install, available, root, args)
