"""``quickstart.write``: what ``scmd quickstart`` writes and runs.

The files of the docs folder from their templates, the lines it adds to the
docs folder's ``.gitignore`` and ``.gitattributes``, the ``git`` commands
that read the state of the repository, and the ``uv add`` commands that put
the docs dependencies into ``pyproject.toml``.

It is the only module of the package that runs another program. It decides
nothing and prints nothing: ``quickstart.command`` says what to write, whether
this is a dry run and which commands to run.
"""

import codecs
import json
import shutil
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePath
from types import MappingProxyType

from sphinx.util.template import ReSTRenderer

from sphinxcontrib.matlab.owned_files import Outcome, naming, write_if_changed
from sphinxcontrib.matlab.quickstart.detect import (
    LARGE_PROJECT_THEME,
    SECTION_FILES,
    Install,
    Section,
    section_literal,
)

_TEMPLATES = Path(__file__).parent / "templates"
_MATLABDOMAIN_URL = "https://github.com/sphinx-contrib/matlabdomain"

# --- The files of the docs folder ---------------------------------------------

API_DIR = "API"
"""The folder of the API pages, below the docs folder."""

DOCS_FILES = (
    "conf.py",
    "index.rst",
    "_static/.gitkeep",
    "Makefile",
    "make.bat",
    "BUILDING_DOCS.md",
)
"""The files of the docs folder, in the order they are written."""

ANSWERS = "the answers file"
"""The ``path_source`` of a search path that the answers file gives."""

_GUIDE = "BUILDING_DOCS.md"
_GITKEEP = "_static/.gitkeep"
_MAKE_BAT = "make.bat"


@dataclass(frozen=True)
class Context:
    """Everything the templates read.

    Attributes
    ----------
    project, author, copyright : str
        The values of ``conf.py``.
    theme : str
        The HTML theme.
    root : str
        The project root relative to the docs folder, with ``/``.
    docs : str
        The docs folder relative to the project root, with ``/``.
    matlab_version : str
        The MATLAB version.
    group : str
        ``matlab_apidoc_group``.
    page_size : int
        The default of ``matlab_apidoc_page_size``.
    default_exclude : tuple of str
        The default of ``matlab_src_exclude_patterns``.
    exclude : tuple of str
        The patterns of what is not documented.
    search_path, off_path_folders : tuple of str
        The folders of the two lists, as path references.
    path_source : str
        Where the search path is from; ``""`` when its order is a guess.
    export : tuple of str
        The lines of the MATLAB code that prints the search path.
    submodules : bool
        The project has git submodules.
    markdown, sidecars : bool
        MyST is on; sidecar docs are on.
    uv : bool
        The make files run through uv.
    generate : bool
        The API pages are written before each build and not committed.
    guide : bool
        ``BUILDING_DOCS.md`` is written.
    sections : tuple of Section
        The entries of ``napoleon_custom_sections``.
    api_check_rules : tuple of str
        The rule names of the API check.
    external_names : tuple of str
        The default of ``matlab_external_names``.
    install : tuple of str
        The lines that install the docs dependencies without uv.
    """

    project: str
    author: str
    copyright: str
    theme: str
    root: str
    docs: str
    matlab_version: str
    group: str
    page_size: int
    default_exclude: tuple[str, ...]
    exclude: tuple[str, ...]
    search_path: tuple[str, ...]
    off_path_folders: tuple[str, ...]
    path_source: str
    export: tuple[str, ...]
    submodules: bool
    markdown: bool
    sidecars: bool
    uv: bool
    generate: bool
    guide: bool
    sections: tuple[Section, ...]
    api_check_rules: tuple[str, ...]
    external_names: tuple[str, ...]
    install: tuple[str, ...]


def _py(value: object) -> str:
    """Return a text, a number or a truth value as Python source.

    A text is in double quotes, without ASCII escapes.
    """
    if isinstance(value, bool):
        return repr(value)
    return json.dumps(value, ensure_ascii=False)


def _folders(folders: Sequence[str]) -> str:
    """Return a list of folders as Python source, one on each line."""
    if not folders:
        return "[]"
    return "[\n" + "".join(f"    {_py(folder)},\n" for folder in folders) + "]"


def _raw(text: str) -> str:
    """Return a text as a raw Python text, or quoted when it cannot be raw."""
    if '"' in text or "\n" in text or text.endswith("\\"):
        return _py(text)
    return f'r"{text}"'


def _one_line(text: str) -> str:
    """Return a text with each line break as a space, for a comment."""
    return " ".join(text.splitlines())


def _bat(text: str) -> str:
    """Return a text for ``make.bat``, where ``%`` starts a variable."""
    return text.replace("%", "%%")


def _make(text: str) -> str:
    """Return a text for a ``Makefile``, where ``$`` starts a variable."""
    return text.replace("$", "$$")


def _heading_name(section: Section) -> str:
    """Return the heading of a section, as the guide shows it."""
    return section if isinstance(section, str) else section[0]


def _renderer() -> ReSTRenderer:
    renderer = ReSTRenderer([str(_TEMPLATES)])
    renderer.env.trim_blocks = True
    renderer.env.lstrip_blocks = True
    renderer.env.filters["py"] = _py
    renderer.env.filters["folders"] = _folders
    renderer.env.filters["raw"] = _raw
    renderer.env.filters["section"] = section_literal
    renderer.env.filters["one_line"] = _one_line
    renderer.env.filters["bat"] = _bat
    renderer.env.filters["make"] = _make
    return renderer


def render(context: Context) -> Mapping[str, str | bytes]:
    """Return the text of each file of the docs folder, by its name.

    Parameters
    ----------
    context : Context
        What the templates read.

    Returns
    -------
    Mapping of str to str or bytes
        In the order of `DOCS_FILES`, without ``BUILDING_DOCS.md`` when
        ``context.guide`` is false. A text ends in one line break and has LF;
        ``make.bat`` is `bytes` with CRLF; ``_static/.gitkeep`` is empty.
    """
    renderer = _renderer()
    values = {
        **{name: getattr(context, name) for name in Context.__dataclass_fields__},
        "answers_file": ANSWERS,
        "api_dir": API_DIR,
        "section_files": SECTION_FILES,
        "theme_options": THEME_OPTIONS.get(context.theme, {}),
        "headings": ", ".join(
            f"`{_heading_name(section)}:`" for section in context.sections
        ),
        "matlabdomain_url": _MATLABDOMAIN_URL,
    }
    files: dict[str, str | bytes] = {}
    for name in DOCS_FILES:
        if name == _GUIDE and not context.guide:
            continue
        if name == _GITKEEP:
            files[name] = b""
            continue
        text = renderer.render(f"{name}.jinja", values).rstrip("\n") + "\n"
        # cmd.exe misreads labels in a file with LF.
        files[name] = text.replace("\n", "\r\n").encode() if name == _MAKE_BAT else text
    return MappingProxyType(files)


@dataclass(frozen=True)
class Written:
    """What `write_files` wrote, or would write, by name below the docs folder.

    Attributes
    ----------
    created, updated, unchanged : tuple of str
        The names of each outcome, in the order given.
    """

    created: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()


def write_files(
    docs: Path, files: Mapping[str, str | bytes], *, dry_run: bool = False
) -> Written:
    """Write each file below ``docs`` unless it holds the text already.

    Parameters
    ----------
    docs : Path
        The docs folder.
    files : Mapping of str to str or bytes
        The text of each file, by its name with ``/``.
    dry_run : bool
        Write nothing; the result is the same.

    Returns
    -------
    Written
        The names by outcome. A file with other content is written over.

    Raises
    ------
    OSError
        When a file cannot be read or written.
    """
    outcomes: dict[Outcome, list[str]] = {outcome: [] for outcome in Outcome}
    for name, text in files.items():
        outcome = write_if_changed(docs / name, text, None, dry_run=dry_run)
        outcomes[outcome].append(name)
    return Written(
        tuple(outcomes[Outcome.CREATED]),
        tuple(outcomes[Outcome.UPDATED]),
        tuple(outcomes[Outcome.UNCHANGED]),
    )


# --- Lines for git -------------------------------------------------------------

OUTSIDE_FILES = ("pyproject.toml",)
"""The file outside the docs folder that a run may change, through ``uv add``."""

GITATTRIBUTES_LINE = "/make.bat text eol=crlf"
"""The line of the docs folder's ``.gitattributes`` that keeps ``make.bat``
with CRLF, and no other file of the project: with its ``/`` it matches beside
the ``.gitattributes`` alone, not in a folder below it."""


def missing_lines(path: Path, lines: Sequence[str]) -> tuple[str, ...]:
    """Return the lines that ``path`` does not hold yet as a whole line.

    Parameters
    ----------
    path : Path
        The file; one that does not exist holds no line.
    lines : Sequence of str
        The lines to look for. White space at the ends of a line of the file
        does not count; in ``.gitignore`` only spaces at its end.

    Returns
    -------
    tuple of str
        Those of ``lines`` that are missing, in their order.

    Raises
    ------
    OSError
        When the file exists and cannot be read. Its ``filename`` is the path
        of the file.
    """
    try:
        with naming(path):
            data = path.read_bytes()
    except FileNotFoundError:
        data = b""
    text = data.decode("utf-8-sig", errors="surrogateescape")
    # As git reads it: lines end at LF, a CR before it dropped.
    key = _line_key(path)
    have = {key(line.removesuffix("\r")) for line in text.split("\n")}
    return tuple(line for line in lines if key(line) not in have)


def remove_lines(path: Path, lines: Sequence[str]) -> tuple[str, ...]:
    """Remove the whole lines of a file that are one of ``lines``.

    Parameters
    ----------
    path : Path
        The file; one that does not exist holds no line.
    lines : Sequence of str
        The lines to remove, compared as `missing_lines` compares them.

    Returns
    -------
    tuple of str
        Those of ``lines`` that the file held, in their order. The file is
        written only when it held one; its other bytes stay as they were.

    Raises
    ------
    OSError
        When the file exists and cannot be read or written. Its ``filename``
        is the path of the file.
    """
    try:
        with naming(path):
            data = path.read_bytes()
    except FileNotFoundError:
        return ()
    key = _line_key(path)
    wanted = {key(line) for line in lines}
    bom = codecs.BOM_UTF8 if data.startswith(codecs.BOM_UTF8) else b""
    # As git reads it: lines end at LF, and only there.
    raws = [part + b"\n" for part in data.removeprefix(bom).split(b"\n")]
    raws[-1] = raws[-1].removesuffix(b"\n")
    kept: list[bytes] = []
    found: set[tuple[str, ...] | str] = set()
    for raw in raws:
        line = raw.removesuffix(b"\n").removesuffix(b"\r")
        line_key = key(line.decode("utf-8", errors="surrogateescape"))
        if raw and line_key in wanted:
            found.add(line_key)
        else:
            kept.append(raw)
    if found:
        with naming(path):
            path.write_bytes(bom + b"".join(kept))
    return tuple(line for line in lines if key(line) in found)


def _line_key(path: Path) -> Callable[[str], tuple[str, ...] | str]:
    """Return what makes two lines of a git file the same line, as git reads it.

    In ``.gitignore`` spaces at the end do not count, and a space before a
    pattern is part of it; in ``.gitattributes``, spaces, tabs and CRs part
    the words of a line.
    """
    if path.name == ".gitignore":
        return lambda line: line.rstrip(" ")
    return _words


def _words(line: str) -> tuple[str, ...]:
    """Return the words of a line of .gitattributes, as git parts them."""
    return tuple(filter(None, line.replace("\t", " ").replace("\r", " ").split(" ")))


def append_lines(path: Path, lines: Sequence[str]) -> None:
    """Add lines to the end of a file, in the file's line-end style.

    Parameters
    ----------
    path : Path
        The file; one that does not exist is made.
    lines : Sequence of str
        The lines, without line ends.

    Raises
    ------
    OSError
        When the file cannot be read or written. Its ``filename`` is the path
        of the file.
    """
    try:
        with naming(path):
            data = path.read_bytes()
    except FileNotFoundError:
        data = b""
    end = b"\r\n" if b"\r\n" in data else b"\n"
    if data and not data.endswith(b"\n"):
        data += end
    data += b"".join(line.encode() + end for line in lines)
    with naming(path):
        path.write_bytes(data)


# --- The docs dependencies -----------------------------------------------------

BUILTIN_THEMES = frozenset(
    {
        "agogo",
        "alabaster",
        "basic",
        "bizstyle",
        "classic",
        "default",
        "epub",
        "haiku",
        "nature",
        "nonav",
        "pyramid",
        "scrolls",
        "sphinxdoc",
        "traditional",
    }
)
"""The HTML themes that come with Sphinx: no package to install."""

THEME_OPTIONS: Mapping[str, Mapping[str, object]] = MappingProxyType(
    {
        LARGE_PROJECT_THEME: MappingProxyType(
            {"toctree_collapse": True, "toctree_maxdepth": 8}
        ),
    }
)
"""The ``html_theme_options`` that ``conf.py`` sets for a theme."""

_EDITABLE = "editable"
# What a part may hold and be typed without quotes in a POSIX shell and in
# cmd.exe; letters and digits too.
_PLAIN = frozenset("_-./:=+")
SHELL_CHANGES = frozenset('$%`"!\\\n\r')
"""What a POSIX shell or ``cmd.exe`` may change inside double quotes."""


def requirements(theme: str, markdown: bool, install: Install) -> tuple[str, ...]:
    """Return the docs dependencies as PEP 508 texts.

    Parameters
    ----------
    theme : str
        The HTML theme.
    markdown : bool
        MyST is on.
    install : Install
        How the running package is installed.

    Returns
    -------
    tuple of str
        Sphinx, the package unless its install is editable, MyST, the theme
        unless Sphinx has it, and ``sphinx-autobuild>=2024.9.19``.
    """
    found = ["sphinx>=8.0"]
    if install.form != _EDITABLE:
        found.append(install.requirement)
    if markdown:
        found.append("myst-parser>=5.2,<6")
    if theme not in BUILTIN_THEMES:
        found.append(theme.replace("_", "-"))
    # livehtml gives it -M html; 2024.9.18 and older serve <build>, not
    # <build>/html, and show a 404.
    found.append("sphinx-autobuild>=2024.9.19")
    return tuple(found)


def shell(command: Sequence[str]) -> str:
    """Return a command as a line to type.

    Parameters
    ----------
    command : Sequence of str
        The program and its arguments.

    Returns
    -------
    str
        The parts joined with spaces, a part in double quotes when it holds a
        space or one of ``<>;@&|()^%$'``. Double quotes do not keep a POSIX
        shell from replacing ``$NAME``, nor ``cmd.exe`` ``%NAME%``, and no
        quoting keeps both.
    """
    return " ".join(part if _plain(part) else f'"{part}"' for part in command)


def _plain(part: str) -> bool:
    """Return whether a part needs no quotes: letters, digits and `_PLAIN`."""
    return bool(part) and all(char.isalnum() or char in _PLAIN for char in part)


def printable(install: Install) -> bool:
    """Return whether the commands that install the package can be printed.

    Parameters
    ----------
    install : Install
        How the running package is installed.

    Returns
    -------
    bool
        False when the folder of an editable install, or the requirement of
        another, holds one of `SHELL_CHANGES`, which no quoting keeps from both
        shells.
    """
    text = _folder(install) if install.form == _EDITABLE else install.requirement
    return not SHELL_CHANGES & set(text)


def _folder(install: Install) -> str:
    """Return the folder of an editable install with ``/``."""
    return PurePath(install.requirement).as_posix()


def pip_lines(requirements: Sequence[str], install: Install) -> tuple[str, ...]:
    """Return the ``pip install`` lines of the docs dependencies.

    Parameters
    ----------
    requirements : Sequence of str
        The docs dependencies.
    install : Install
        How the running package is installed.

    Returns
    -------
    tuple of str
        One line, without the requirement of an install that is not
        `printable`; and a second, ``pip install -e`` and the folder with
        ``/``, for an editable install that is `printable`.
    """
    shown = printable(install)
    lines = [
        shell(
            [
                "pip",
                "install",
                *(req for req in requirements if shown or req != install.requirement),
            ]
        )
    ]
    if install.form == _EDITABLE and shown:
        lines.append(shell(["pip", "install", "-e", _folder(install)]))
    return tuple(lines)


def install_lines(
    requirements: Sequence[str], install: Install, pyproject: bool
) -> tuple[str, ...]:
    """Return how to install the docs dependencies without uv.

    Parameters
    ----------
    requirements : Sequence of str
        The docs dependencies.
    install : Install
        How the running package is installed.
    pyproject : bool
        The project has a ``pyproject.toml``.

    Returns
    -------
    tuple of str
        The lines of `pip_lines`; with a ``pyproject.toml``, after a
        ``[dependency-groups]`` table to add to it.
    """
    lines = pip_lines(requirements, install)
    if not pyproject:
        return lines
    return (
        "Add to pyproject.toml (pip install --group docs needs pip 25.1 or later):",
        "  [dependency-groups]",
        "  docs = [",
        *(f"      {_py(requirement)}," for requirement in requirements),
        "  ]",
        "or install them directly:",
        *(f"  {line}" for line in lines),
    )


def uv_commands(
    requirements: Sequence[str], install: Install
) -> tuple[tuple[str, ...], ...]:
    """Return the ``uv add`` commands that add the docs dependencies.

    Parameters
    ----------
    requirements : Sequence of str
        The docs dependencies.
    install : Install
        How the running package is installed.

    Returns
    -------
    tuple of tuple of str
        One command, and a second, ``--editable`` and the folder with ``/``,
        for an editable install, also one that is not `printable`. The
        requirement of another install that is not `printable` is the second
        command's alone, so that the first can be printed.
    """
    base = ("uv", "add", "--frozen", "--group", "docs")
    if install.form == _EDITABLE:
        return (
            (*base, *requirements),
            (*base, "--editable", _folder(install)),
        )
    if printable(install):
        return ((*base, *requirements),)
    rest = tuple(req for req in requirements if req != install.requirement)
    return ((*base, *rest), (*base, install.requirement))


# --- Running programs -----------------------------------------------------------


@dataclass(frozen=True)
class GitState:
    """The state of the git repository of a project root.

    Attributes
    ----------
    work_tree : bool
        The root is inside a git work tree.
    author : str
        ``git config user.name``; ``""`` when it has none.
    dirty : tuple of str
        The files of `OUTSIDE_FILES` that git tracks and that have
        uncommitted changes, as git prints them: from the top of the work
        tree, with ``/``; sorted.
    untracked : tuple of str
        The files of `OUTSIDE_FILES` that git does not track, in the same
        form. Git holds no version of them, so ``git restore`` could not
        undo an edit.
    submodules : tuple of str or None
        The ``path`` of each submodule of ``.gitmodules``, in file order, as
        git reads them; ``()`` without the file or when git refuses it;
        `None` when git was not run.
    """

    work_tree: bool = False
    author: str = ""
    dirty: tuple[str, ...] = ()
    untracked: tuple[str, ...] = ()
    submodules: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Ran:
    """What a program that was run gave.

    Attributes
    ----------
    status : int
        Its exit status; 127 when it could not be started.
    output : str
        What it wrote to stdout and then to stderr, without white space at
        the end; the system's message when it could not be started.
    """

    status: int
    output: str


_NOT_STARTED = 127
# Untracked files are listed whatever status.showUntrackedFiles says.
# All of .gitmodules, as git reads it: a value that goes on to the next line
# too. --get-regexp would miss a name with a byte that is not UTF-8.
_GIT_SUBMODULES = ("git", "config", "--file", ".gitmodules", "-z", "--list")
_GIT_STATUS = (
    "--no-optional-locks",
    "status",
    "--porcelain",
    "-z",
    "--untracked-files=normal",
)


def _run(command: Sequence[str], root: Path) -> tuple[int, str, str]:
    """Run a program without a shell in ``root``.

    Return its exit status, its stdout and its stderr; for a program that
    cannot be started, 127, ``""`` and the system's message.
    """
    program = shutil.which(command[0]) or command[0]
    try:
        done = subprocess.run(
            [program, *command[1:]],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as error:
        return _NOT_STARTED, "", str(error)
    return done.returncode, done.stdout, done.stderr


def _changed(output: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return the tracked and the untracked paths of ``git status -z``.

    Each list holds a path once, sorted.
    """
    paths: set[str] = set()
    untracked: set[str] = set()
    entries = iter(output.split("\0"))
    for entry in entries:
        if len(entry) < 4:  # noqa: PLR2004 - two letters, a space and a path
            continue
        (untracked if entry[:2] == "??" else paths).add(entry[3:])
        if "R" in entry[:2] or "C" in entry[:2]:
            # The path it was renamed or copied from, without status letters.
            paths.add(next(entries))
    return tuple(sorted(paths)), tuple(sorted(untracked))


def _submodule_paths(listed: str) -> tuple[str, ...]:
    """Return the ``submodule.<name>.path`` values of ``git config -z --list``.

    Each entry is a key, a line break and the value, ended by a NUL.
    """
    paths: dict[str, str] = {}
    for entry in filter(None, listed.split("\0")):
        key, _, value = entry.partition("\n")
        section, _, rest = key.partition(".")
        _, dot, last = rest.rpartition(".")
        if section == "submodule" and dot and last == "path":
            paths[key] = value  # as in git, the last value of a key counts
    # A path without a value is no folder.
    return tuple(path for path in paths.values() if path)


def git_state(root: Path) -> GitState:
    """Return the state of the git repository that ``root`` is in.

    Parameters
    ----------
    root : Path
        The project root.

    Returns
    -------
    GitState
        `GitState()` when git is not found or cannot be started. Nothing on
        disk changes.
    """
    if shutil.which("git") is None:
        return GitState()
    # Only stdout is read: git writes its own warnings to stderr.
    status, name, _ = _run(["git", "config", "user.name"], root)
    if status == _NOT_STARTED:
        return GitState()
    author = name.strip() if status == 0 else ""
    status, listed, _ = _run(_GIT_SUBMODULES, root)
    submodules = _submodule_paths(listed) if status == 0 else ()
    status, inside, _ = _run(["git", "rev-parse", "--is-inside-work-tree"], root)
    if status != 0 or inside.strip() != "true":
        return GitState(author=author, submodules=submodules)
    # Git matches a path in its letter case, also where core.ignorecase says
    # that the file system folds case and PYPROJECT.toml is pyproject.toml.
    status, fold, _ = _run(["git", "config", "--type=bool", "core.ignorecase"], root)
    icase = ["--icase-pathspecs"] if status == 0 and fold.strip() == "true" else []
    command = ["git", *icase, *_GIT_STATUS, "--", *OUTSIDE_FILES]
    status, changed, _ = _run(command, root)
    dirty, untracked = _changed(changed) if status == 0 else ((), ())
    return GitState(
        work_tree=True,
        author=author,
        dirty=dirty,
        untracked=untracked,
        submodules=submodules,
    )


BATCH_SUFFIXES = (".bat", ".cmd")
"""The suffixes of a batch file, which ``cmd.exe`` runs, in any letter case."""


def uv_path() -> str | None:
    """Return the ``uv`` found first on ``PATH``, or `None`."""
    return shutil.which("uv")


def batch_file(program: str) -> bool:
    """Return whether a program is a batch file.

    Windows runs a batch file through ``cmd.exe``, which reads ``<``, ``>``,
    ``|`` and ``&`` in its arguments as its own: ``sphinx>=8.0`` would become
    ``sphinx``, with the output in a file of what follows ``>``. No quoting
    of ``subprocess`` keeps
    them.
    """
    return PurePath(program).suffix.lower() in BATCH_SUFFIXES


def run_uv(command: Sequence[str], root: Path) -> Ran:
    """Run a command of `uv_commands` in the project root.

    Parameters
    ----------
    command : Sequence of str
        The command, ``uv`` first.
    root : Path
        The project root.

    Returns
    -------
    Ran
        Its exit status and output; it raises nothing for a status that is
        not 0.
    """
    status, out, err = _run(command, root)
    return Ran(status, (out + err).rstrip())
