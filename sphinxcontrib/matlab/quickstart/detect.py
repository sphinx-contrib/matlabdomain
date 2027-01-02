"""``quickstart.detect``: what ``scmd quickstart`` finds in a project.

From the folder: the MATLAB releases its files name, whether it is a uv
project, its git submodules and its MATLAB project path. From the running
Python: how the package itself is installed and whether MyST can be imported.
From a built index: the inventory, the headings of the help text and the
copyright blocks that run into help.

It reads only: it writes no file, runs no program, opens no connection and
gives nothing to a logger. It names no file type, no extension of one and no
object type.
"""

import configparser
import importlib.util
import json
import os
import re
import stat
import tomllib
import unicodedata
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from types import MappingProxyType
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.index import FileRecord, ProjectIndex
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    NEWEST_VERSION,
    OLDEST_VERSION,
    ROOT,
    MatlabVersion,
    PathReference,
    bringing_folder,
)
from sphinxcontrib.matlab.resolution import Context, Entry, folder_order
from sphinxcontrib.matlab.walk import (
    Disk,
    ProjectSettings,
    Selection,
    code_folders,
    is_within,
)

DISTRIBUTION = "sphinxcontrib-matlabdomain"
"""The name of the package's distribution."""

# --- The facts of a folder --------------------------------------------------


@dataclass(frozen=True)
class Install:
    """How the running package is installed.

    Attributes
    ----------
    form : str
        ``"vcs"``, ``"editable"``, ``"url"`` or ``"version"``.
    requirement : str
        The requirement that installs it again; the folder for ``editable``.
    """

    form: str
    requirement: str


@dataclass(frozen=True)
class NamedRelease:
    """A MATLAB release that files of the project name.

    Attributes
    ----------
    release : str
        The release, such as ``R2024b``.
    files : tuple of (str, int)
        Each file that names it, from the root with ``/``, and how often;
        sorted by file.
    """

    release: str
    files: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ProjectPath:
    """The MATLAB project path.

    Attributes
    ----------
    source : str
        ``"matlab.toml"`` or ``"resources/project"``.
    folders : tuple of str
        The folders on the path, from the root with ``/``, each once, in the
        order MATLAB gives them; ``""`` is the root.
    """

    source: str
    folders: tuple[str, ...]


@dataclass(frozen=True)
class Facts:
    """What `facts` finds in a folder.

    Attributes
    ----------
    releases : tuple of NamedRelease
        The releases named, the most often named first, then by name.
    version : MatlabVersion
        The default of the ``matlab_version`` answer.
    version_note : str
        Why `version` is not the release named most often; ``""`` when it is.
    uv : str
        ``"uv.lock"``, ``"[tool.uv]"`` or ``""``: why it is a uv project.
    pyproject : bool
        ``pyproject.toml`` exists and is valid TOML.
    submodules : tuple of str
        The paths of the git submodules, in the order of ``.gitmodules``.
    project_path : ProjectPath or None
        The MATLAB project path; `None` when nothing names one.
    install : Install
        How the running package is installed.
    myst : bool
        ``myst_parser`` can be imported.
    """

    releases: tuple[NamedRelease, ...]
    version: MatlabVersion
    version_note: str
    uv: str
    pyproject: bool
    submodules: tuple[str, ...]
    project_path: ProjectPath | None
    install: Install
    myst: bool


# The files that say which MATLAB a project targets; the readme files of the
# root are found apart.
_RELEASE_FILES = (
    ".github/workflows/*.yml",
    ".github/workflows/*.yaml",
    ".gitlab-ci.yml",
    ".circleci/config.yml",
    ".travis.yml",
    "azure-pipelines.yml",
    "Jenkinsfile",
    "matlab.toml",
)
_README = "readme"
_RELEASE = re.compile(r"\bR(20[0-9]{2})([ab])\b", re.IGNORECASE)
_MATLAB_TOML = "matlab.toml"
_PRJ_FOLDER = "resources/project"
_PRJ_SUFFIX = ".xml"
_INFO = re.compile(r"<Info\b([^>]*)>")
_ATTRIBUTE = re.compile(r'([\w.:-]+)="([^"]*)"')
_ENTITIES = {"&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'", "&amp;": "&"}
_ENTITY = re.compile("|".join(_ENTITIES))
_DRIVE = re.compile(r"[A-Za-z]:")
_GIT_SPACE = " \t\v\f\r"
_GIT_ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "b": "\b"}


def _read_bytes(path: Path) -> bytes | None:
    """Return the bytes of a regular file; `None` for anything else or unread.

    A FIFO or a device is not opened: reading one could wait for ever.
    """
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            return None
        return path.read_bytes()
    except OSError:
        return None


def _read_text(path: Path) -> str | None:
    """Return a file's text as UTF-8, other bytes replaced; `None` unread."""
    data = _read_bytes(path)
    return None if data is None else data.decode("utf-8", errors="replace")


def _read_toml(path: Path) -> dict[str, Any] | None:
    """Return a TOML file; `None` when it is missing, unread or malformed."""
    data = _read_bytes(path)
    if data is None:
        return None
    try:
        return tomllib.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        # tomllib's errors and a file that is not UTF-8 are ValueErrors; an
        # array nested a thousand deep exhausts the stack.
        return None


def _release_files(root: Path) -> Iterator[Path]:
    """Yield the files that may name a release; no two patterns meet."""
    for pattern in _RELEASE_FILES:
        yield from root.glob(pattern)
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return
    yield from (root / name for name in names if name.lower().startswith(_README))


def _releases(root: Path) -> tuple[NamedRelease, ...]:
    """Return the releases that the files of `root` name."""
    found: dict[str, Counter[str]] = {}
    for path in _release_files(root):
        text = _read_text(path)
        if text is None:
            continue
        for year, half in _RELEASE.findall(text):
            release = f"R{year}{half.lower()}"
            found.setdefault(release, Counter())[path.relative_to(root).as_posix()] += 1
    releases = [
        NamedRelease(release, tuple(sorted(files.items())))
        for release, files in found.items()
    ]
    return tuple(sorted(releases, key=lambda named: (-_total(named), named.release)))


def _total(named: NamedRelease) -> int:
    """Return how often the files name a release in all."""
    return sum(count for _, count in named.files)


def _default_version(releases: tuple[NamedRelease, ...]) -> tuple[MatlabVersion, str]:
    """Return the default version and its note."""
    if not releases:
        return DEFAULT_VERSION, "the default; none is named"
    # The newest of a tie: release texts order as the releases do.
    release = max(releases, key=lambda named: (_total(named), named.release)).release
    if release < str(OLDEST_VERSION):
        return OLDEST_VERSION, f"the oldest supported release; {release} is named"
    if release > str(NEWEST_VERSION):
        return NEWEST_VERSION, f"the newest supported release; {release} is named"
    return MatlabVersion.parse(release), ""


def _uv(root: Path, pyproject: dict[str, Any] | None) -> str:
    """Return why `root` is a uv project, or ``""``."""
    # os.path does not raise where Path does before Python 3.14, as for a
    # root that cannot be searched.
    if os.path.isfile(root / "uv.lock"):
        return "uv.lock"
    tool = (pyproject or {}).get("tool")
    if isinstance(tool, dict) and isinstance(tool.get("uv"), dict):
        return "[tool.uv]"
    return ""


def _git_value(raw: str) -> str:
    r"""Return a value of a git config file as git reads it.

    `raw` is the value as `configparser` gives it, stripped; a line after
    the first is git's next line. Double quotes are dropped, and inside them
    ``;``, ``#`` and white space are text; outside them ``;`` and ``#`` start
    a comment, and white space before the text or after it is dropped.
    ``\"``, ``\\``, ``\n``, ``\t`` and ``\b`` are escapes.

    Raises
    ------
    ValueError
        For another escape, a ``\`` at the end of the line (which goes on
        to the next) or a quote that does not close.
    """
    text: list[str] = []
    space = ""
    quoted = False
    chars = iter(raw.partition("\n")[0])
    for char in chars:
        if not quoted and char in _GIT_SPACE:
            space += char if any(text) else ""
            continue
        if not quoted and char in ";#":
            break
        text.append(space)
        space = ""
        if char == "\\":
            escape = _GIT_ESCAPES.get(next(chars, ""))
            if escape is None:
                raise ValueError("an escape that git refuses")
            text.append(escape)
        elif char == '"':
            quoted = not quoted
        else:
            text.append(char)
    if quoted:
        raise ValueError("a quote does not close")
    return "".join(text)


def _submodules(root: Path) -> tuple[str, ...]:
    """Return the ``path`` of each section of ``.gitmodules``, in file order."""
    text = _read_text(root / ".gitmodules")
    if text is None:
        return ()
    # As git reads it: no section is a section of defaults for the others. A
    # comment after a value is found by _git_value, which knows the quotes.
    parser = configparser.ConfigParser(interpolation=None, default_section="\0")
    try:
        parser.read_string(text)
        paths = (
            _git_value(parser[section]["path"])
            for section in parser.sections()
            if "path" in parser[section]
        )
        # A path without a value is no folder.
        return tuple(path for path in paths if path)
    except (configparser.Error, ValueError):
        # configparser's errors, or a value that git refuses.
        return ()


def _relative(text: str) -> str | None:
    """Return a path of the project from its root with ``/``, ``.`` dropped.

    `None` for a path that leaves the root: one with ``..``, a drive or a
    leading separator.
    """
    path = text.replace("\\", "/")
    if path.startswith("/") or _DRIVE.match(path):
        return None
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if ".." in parts:
        return None
    return "/".join(parts)


def _folded(name: str) -> str:
    """Return a name as it compares when only case is told apart."""
    return unicodedata.normalize("NFC", name).casefold()


def _same_file(first: Path, second: Path) -> bool:
    """Return whether two paths are one existing file."""
    try:
        return os.path.samefile(first, second)
    except (OSError, ValueError):
        # Not there, or a name no system takes (a null).
        return False


def _as_indexed(root: Path, path: str) -> str:
    """Return a path of the project spelt as the index spells it.

    Each part is spelt as its folder lists it, when the system finds it
    under another spelling (a system that folds case), and the whole is in
    NFC. A part that is not there, or not listed, stays as written; so does
    one below a name that no system takes (a null).
    """
    folder = root
    parts: list[str] = []
    for part in path.split("/") if path else ():
        try:
            names = os.listdir(folder)
        except (OSError, ValueError):
            # Not there, or a name no system takes (a null) on the way.
            names = []
        if part not in names:
            part = next(
                (
                    name
                    for name in names
                    if _folded(name) == _folded(part)
                    and _same_file(folder / part, folder / name)
                ),
                part,
            )
        parts.append(part)
        folder = folder / part
    return unicodedata.normalize("NFC", "/".join(parts))


def _texts(value: object) -> list[str]:
    """Return the texts of a TOML array; nothing for any other value."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _table(data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    """Return a table of a TOML table; an empty one for any other value."""
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def _toml_path(path: Path) -> list[str]:
    """Return the path folders of a ``matlab.toml``; none for an unread one."""
    data = _read_toml(path)
    return _texts(_table(data or {}, "folders").get("path"))


def _xml_files(folder: Path) -> Iterator[Path]:
    """Yield the ``.xml`` files below `folder`, in sorted order."""
    for top, folders, files in os.walk(folder):
        folders.sort()
        for name in sorted(files):
            if name.endswith(_PRJ_SUFFIX):
                yield Path(top, name)


def _prj_path(folder: Path) -> list[str]:
    """Return the path folders of a ``.prj`` project's files.

    Each of its three layouts writes one ``<Info ...>`` tag for each path
    folder (``Type="Relative"``, ``Ref``).
    """
    folders: list[str] = []
    for path in _xml_files(folder):
        text = _read_text(path)
        for tag in _INFO.findall(text or ""):
            attributes = {
                name: _ENTITY.sub(lambda entity: _ENTITIES[entity[0]], value)
                for name, value in _ATTRIBUTE.findall(tag)
            }
            if attributes.get("Type") == "Relative" and "Ref" in attributes:
                folders.append(attributes["Ref"])
    return folders


def _by_folder(path: str) -> list[str]:
    """Return the sort key of a folder: a folder, then its subfolders."""
    return path.split("/") if path else []


def _project_path(root: Path) -> ProjectPath | None:
    """Return the MATLAB project path of `root`, or `None`."""
    if os.path.isfile(root / _MATLAB_TOML):
        source = _MATLAB_TOML
        written = _toml_path(root / _MATLAB_TOML)
    elif os.path.isdir(root / _PRJ_FOLDER):
        source = _PRJ_FOLDER
        written = _prj_path(root / _PRJ_FOLDER)
    else:
        return None
    folders = [
        _as_indexed(root, folder)
        for folder in map(_relative, written)
        if folder is not None
    ]
    if not folders:
        return None
    if source == _MATLAB_TOML:
        # MATLAB puts the root first, though the file does not list it.
        folders.insert(0, "")
    else:
        # R2025b and later sort the folders of a .prj project so.
        folders.sort(key=_by_folder)
    return ProjectPath(source, tuple(dict.fromkeys(folders)))


def _distribution() -> metadata.Distribution | None:
    """Return the package's distribution: of two, the one an installer made."""
    found = list(metadata.distributions(name=DISTRIBUTION))
    # A checkout's egg-info, found through the working folder, has no INSTALLER.
    installed = [dist for dist in found if dist.read_text("INSTALLER") is not None]
    return (installed or found or [None])[0]


def _direct_url(dist: metadata.Distribution) -> dict[str, Any]:
    """Return the ``direct_url.json`` of a distribution (PEP 610), or ``{}``."""
    try:
        text = dist.read_text("direct_url.json")
        info = json.loads(text) if text is not None else {}
    except (ValueError, RecursionError):
        # Not JSON, or bytes that are not UTF-8; or arrays nested so deep
        # that they exhaust the stack.
        return {}
    return info if isinstance(info, dict) and isinstance(info.get("url"), str) else {}


def _install(dist: metadata.Distribution | None) -> Install:
    """Return how the package is installed, from its distribution."""
    if dist is None or not isinstance(dist.version, str):
        return Install("version", DISTRIBUTION)
    info = _direct_url(dist)
    if not info:
        # A requirement cannot name a local version (+g<sha>).
        return Install("version", f"{DISTRIBUTION}>={dist.version.split('+')[0]}")
    url = info["url"]
    vcs = info.get("vcs_info")
    if isinstance(vcs, dict) and {"vcs", "commit_id"} <= vcs.keys():
        return Install("vcs", f"{DISTRIBUTION} @ {vcs['vcs']}+{url}@{vcs['commit_id']}")
    directory = info.get("dir_info")
    if isinstance(directory, dict) and directory.get("editable") is True:
        try:
            parts = urlparse(url)
            path = url2pathname(parts.path)
        except (ValueError, OSError):
            # A URL that urlparse refuses, as ``file://[``; urllib's URLError:
            # a path it cannot make one of this system.
            return Install("url", f"{DISTRIBUTION} @ {url}")
        # A host other than this one is a share: //host/share/folder.
        share = "" if parts.netloc in ("", "localhost") else os.sep * 2 + parts.netloc
        return Install("editable", share + path)
    return Install("url", f"{DISTRIBUTION} @ {url}")


def facts(root: Path) -> Facts:
    """Return what the folder `root` holds.

    Parameters
    ----------
    root : Path
        The absolute project root.

    Returns
    -------
    Facts
        What was found; a file that is missing, unread or malformed gives the
        value for "not found".
    """
    releases = _releases(root)
    version, note = _default_version(releases)
    pyproject = _read_toml(root / "pyproject.toml")
    return Facts(
        releases,
        version,
        note,
        _uv(root, pyproject),
        pyproject is not None,
        _submodules(root),
        _project_path(root),
        _install(_distribution()),
        importlib.util.find_spec("myst_parser") is not None,
    )


def matlab_version(text: object) -> MatlabVersion:
    """Return the version a text gives, as `naming.MatlabVersion.parse` does.

    Raises
    ------
    ValueError
        For a text that is no version, or a release outside the supported
        ones.
    """
    return MatlabVersion.parse(text)


# --- From the index ---------------------------------------------------------

SECTION_FILES = 10
"""A heading used in this many files or more becomes a napoleon section."""

Section = str | tuple[str, str]
"""An entry of ``napoleon_custom_sections``: a section, or an alias of one."""

NAPOLEON_SECTIONS = (
    "args", "arguments", "attention", "attributes", "caution", "danger",
    "error", "example", "examples", "hint", "important", "keyword args",
    "keyword arguments", "methods", "note", "notes", "other parameters",
    "parameters", "raise", "raises", "receive", "receives", "references",
    "return", "returns", "see also", "tip", "todo", "warn", "warning",
    "warnings", "warns", "yield", "yields",
)  # fmt: skip
"""Napoleon's own sections, the keys of ``GoogleDocstring._sections``."""

_COMMENT = re.compile(r"\s*%(?![{}])")
_DECLARATION = re.compile(r"\s*(function|classdef)\b")
_HEADING = re.compile(r"\s*%+\s*([A-Za-z][A-Za-z0-9 /&()_-]{0,40}?)\s*:{1,2}\s*")
_LEGAL = re.compile(r"\b(copyright|licen[cs]e|restrictions)\b", re.IGNORECASE)
_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_MATCHABLE = re.compile(r"[\w ]+")
_PARAMS = re.compile(
    r"inputs?|outputs?|options?|(input|output) arguments?"
    r"|name value( pairs| arguments)?"
)
_PROSE_WORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "of",
        "to",
        "for",
        "in",
        "on",
        "at",
        "by",
        "with",
        "is",
        "are",
        "be",
        "this",
        "that",
        "these",
        "those",
        "which",
        "it",
    ]
)
_HEADING_WORDS = 3


@dataclass(frozen=True)
class Survey:
    """The headings and copyright blocks of a project's help text.

    Attributes
    ----------
    headings : tuple of (str, int)
        For each label, its most common spelling and the number of files that
        use it; the most used first, then by the folded label.
    legal : tuple of str
        ``<path reference>:<line>`` of the copyright lines that run into help,
        sorted.
    """

    headings: tuple[tuple[str, int], ...]
    legal: tuple[str, ...]


@dataclass(frozen=True)
class Headings:
    """What napoleon can do with the surveyed headings.

    Attributes
    ----------
    sections : tuple of Section
        The entries of ``napoleon_custom_sections``: the sections, then the
        aliases.
    used, builtin, unmatchable, unused : tuple of (str, int)
        The headings that are in `sections`, that napoleon has, that it cannot
        match, and that are too rare; as in `Survey.headings`.
    """

    sections: tuple[Section, ...]
    used: tuple[tuple[str, int], ...]
    builtin: tuple[tuple[str, int], ...]
    unmatchable: tuple[tuple[str, int], ...]
    unused: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Inventory:
    """The counts and lists of an index that the report shows.

    Attributes
    ----------
    files : int
        All files of the index.
    counts : Mapping of str to int
        For each object type name, the files classified so; by name.
    unreadable : int
        The files that could not be read.
    left_out : int
        The other files without a classification.
    namespaces, sidecars : int
        The namespaces and the sidecar docs.
    shadowing : tuple of (str, str, tuple of str)
        Each MATLAB name whose chosen file depends on the order of the search
        path: the name, the path reference of the file it finds, and those of
        the files that file shadows, in the order of the search path; sorted
        by name.
    not_callable : tuple of str
        The files with a classification that are not callable. A file MATLAB
        reads by name is not among them.
    encoding : tuple of str
        The files with a ``mat.encoding`` warning.
    """

    files: int
    counts: Mapping[str, int]
    unreadable: int
    left_out: int
    namespaces: int
    sidecars: int
    shadowing: tuple[tuple[str, str, tuple[str, ...]], ...]
    not_callable: tuple[str, ...]
    encoding: tuple[str, ...]


def _lines(record: FileRecord) -> list[str] | None:
    """Return the lines of a file that is text; `None` for any other."""
    data = _read_bytes(record.path)
    if data is None or b"\0" in data:
        return None
    return _LINE_BREAK.split(data.decode("utf-8-sig", errors="replace"))


def _help_blocks(lines: list[str]) -> list[list[tuple[int, str]]]:
    """Return the comment blocks that can be help, as ``(row, line)`` lists.

    A block can be help when no line of code stands above it, when the nearest
    line of code above it declares a function or a class, or when the line
    right below it does.
    """
    blocks: list[list[tuple[int, str]]] = []
    block: list[tuple[int, str]] = []
    code_above: str | None = None
    for row, line in enumerate([*lines, ""]):
        if _COMMENT.match(line):
            block.append((row, line))
            continue
        if block and (
            code_above is None
            or _DECLARATION.match(code_above)
            or _DECLARATION.match(line)
        ):
            blocks.append(block)
        block = []
        if line.strip():
            code_above = line
    return blocks


def survey(index: ProjectIndex) -> Survey:
    """Return the headings and copyright blocks of the help of an index.

    It reads each classified file of the index that is text, once; a file
    that cannot be read is skipped.

    Parameters
    ----------
    index : ProjectIndex
        The built index.

    Returns
    -------
    Survey
        What the comment blocks hold.
    """
    spellings: dict[str, Counter[str]] = {}
    files: dict[str, set[str]] = {}
    legal: list[str] = []
    for record in index.files.values():
        lines = None if record.object_type is None else _lines(record)
        if lines is None:
            continue
        reference = str(record.reference)
        legal_row: int | None = None
        for block in _help_blocks(lines):
            for _, line in block:
                if match := _HEADING.fullmatch(line):
                    label = match[1]
                    spellings.setdefault(label.casefold(), Counter())[label] += 1
                    files.setdefault(label.casefold(), set()).add(reference)
            if legal_row is None:
                legal_row = next(
                    (row for row, line in block[1:] if _LEGAL.search(line)), None
                )
        if legal_row is not None:
            legal.append(f"{reference}:{legal_row + 1}")
    headings = [
        (min(counts, key=lambda spelling: (-counts[spelling], spelling)), folded)
        for folded, counts in spellings.items()
    ]
    return Survey(
        tuple(
            (spelling, len(files[folded]))
            for spelling, folded in sorted(
                headings, key=lambda pair: (-len(files[pair[1]]), pair[1])
            )
        ),
        tuple(sorted(legal)),
    )


def _reads_as_sentence(label: str) -> bool:
    """Whether a label is more likely a line of prose than a heading."""
    words = label.split()
    return len(words) > _HEADING_WORDS or any(word in _PROSE_WORDS for word in words)


def _partner(folded: str, sections: Mapping[str, str]) -> str | None:
    """Return the section that a label is the plural or the singular of."""
    for other in (f"{folded}s", folded.removesuffix("s")):
        if other != folded and other in sections:
            return sections[other]
    return None


def napoleon_headings(survey: Survey, threshold: int = SECTION_FILES) -> Headings:
    """Sort the surveyed headings by what ``napoleon_custom_sections`` can do.

    Parameters
    ----------
    survey : Survey
        The survey of the project.
    threshold : int
        The number of files from which a heading becomes a section.

    Returns
    -------
    Headings
        The entries, and each heading in at most one list.
    """
    sections: dict[str, str] = {}
    entries: list[Section] = []
    aliases: list[Section] = []
    used: list[tuple[str, int]] = []
    builtin: list[tuple[str, int]] = []
    unmatchable: list[tuple[str, int]] = []
    unused: list[tuple[str, int]] = []
    for heading in survey.headings:
        spelling, count = heading
        folded = spelling.casefold()
        if folded in NAPOLEON_SECTIONS:
            builtin.append(heading)
        elif not _MATCHABLE.fullmatch(folded):
            unmatchable.append(heading)
        elif (section := _partner(folded, sections)) is not None:
            aliases.append((spelling, section))
            used.append(heading)
        elif count >= threshold:
            sections[folded] = spelling
            params = _PARAMS.fullmatch(folded)
            entries.append((spelling, "params_style") if params else spelling)
            used.append(heading)
        elif not _reads_as_sentence(spelling):
            unused.append(heading)
    # Napoleon looks a section up when it reads its alias.
    return Headings(
        (*entries, *aliases),
        tuple(used),
        tuple(builtin),
        tuple(unmatchable),
        tuple(unused),
    )


def section_literal(section: Section) -> str:
    """Return a section as Python source for ``conf.py``.

    Parameters
    ----------
    section : Section
        A section, or an alias and its section.

    Returns
    -------
    str
        ``"Inputs"`` or ``("Input", "Inputs")``.
    """
    if isinstance(section, str):
        return json.dumps(section, ensure_ascii=False)
    return "({}, {})".format(
        *(json.dumps(text, ensure_ascii=False) for text in section)
    )


@dataclass(frozen=True)
class SearchPath:
    """The search path that ``conf.py`` gets.

    Attributes
    ----------
    folders : tuple of PathReference
        The folders, in order.
    source : str
        `ProjectPath.source`; ``""`` when the order is a guess.
    left_out : tuple of str
        The folders of the project path that are not in `folders`, from the
        root with ``/``.
    """

    folders: tuple[PathReference, ...]
    source: str
    left_out: tuple[str, ...] = ()


def search_path(
    settings: ProjectSettings, file_types: FileTypes, path: ProjectPath | None
) -> SearchPath:
    """Return the search path of a project: its project path, or a guess.

    Parameters
    ----------
    settings : ProjectSettings
        The project root, the exclude patterns and the Sphinx source directory.
    file_types : FileTypes
        The file types of the run.
    path : ProjectPath or None
        The project path. A folder of it is left out when it is excluded, when
        it is not on disk and when MATLAB refuses it on its path.

    Returns
    -------
    SearchPath
        Without a project path, the folders ``genpath`` gives for the root
        (`walk.code_folders`).
    """
    if path is None or settings.root is None:
        return SearchPath(code_folders(settings, file_types), "")
    disk = Disk(settings.root)
    selection = Selection(settings)
    folders: list[PathReference] = []
    left_out: list[str] = []
    for text in path.folders:
        folder = ROOT
        for name in _by_folder(text):
            folder = folder.with_folder(name)
        found = disk.locate(folder)
        if (
            found.exists
            and found.other_case is None
            and bringing_folder(folder) == folder
            and folder.folders[-1:] != ("resources",)
            and not any(name.startswith(".") for name in folder.folders)
            and not selection.excludes(folder)
            and is_within(found.path, settings.root)
        ):
            folders.append(folder)
        else:
            left_out.append(text)
    return SearchPath(tuple(folders), path.source, tuple(left_out))


def _references(records: Iterable[FileRecord]) -> tuple[str, ...]:
    """Return the references of the records as text, sorted."""
    return tuple(sorted(str(record.reference) for record in records))


def _shadowing(
    named: Mapping[str, list[tuple[tuple[int, int], Entry]]],
) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    """Return the names whose files lie in two folders of the search path.

    Within one folder the kind of file decides, so only such a name finds
    another file when the order of the path changes.
    """
    shadowing: list[tuple[str, str, tuple[str, ...]]] = []
    for name, placed in sorted(named.items()):
        if len({place for place, _ in placed}) < 2:  # noqa: PLR2004 - two folders
            continue
        chosen, *shadowed = (
            str(entry.reference)
            for _, entry in sorted(
                placed, key=lambda each: (each[0], folder_order(each[1]))
            )
        )
        shadowing.append((name, chosen, tuple(shadowed)))
    return tuple(shadowing)


def inventory(index: ProjectIndex, file_types: FileTypes) -> Inventory:
    """Return the counts and lists of an index for the report.

    Parameters
    ----------
    index : ProjectIndex
        The built index.
    file_types : FileTypes
        The file types it was built with.

    Returns
    -------
    Inventory
        The counts; a file is counted once, by its classification, as one that
        could not be read, or as left out.
    """
    counts: Counter[str] = Counter()
    unreadable = left_out = 0
    table = index.names(file_types)
    # No current folder: where a name stands in no file, as in conf.py.
    nowhere = Context()
    named: dict[str, list[tuple[tuple[int, int], Entry]]] = {}
    for record in index.files.values():
        if record.object_type is not None:
            counts[record.object_type] += 1
        elif record.unreadable:
            unreadable += 1
        else:
            left_out += 1
        entry = table.by_reference(record.reference)
        if (
            record.object_type is not None
            and record.listed
            and record.matlab_name is not None
            and record.method_of is None
            and entry is not None
            and (place := table.place(entry, nowhere)) is not None
        ):
            named.setdefault(record.matlab_name, []).append((place, entry))
    records = index.files.values()
    return Inventory(
        len(index.files),
        MappingProxyType(dict(sorted(counts.items()))),
        unreadable,
        left_out,
        len(index.namespaces),
        len(index.sidecars),
        _shadowing(named),
        _references(
            record
            for record in records
            if record.object_type is not None and record.listed and not record.callable
        ),
        _references(
            record
            for record in records
            if any(warning.subtype == "encoding" for warning in record.warnings)
        ),
    )


DEFAULT_THEME = "furo"
"""The HTML theme suggested for up to `LARGE_PROJECT_PAGES` API pages."""

LARGE_PROJECT_THEME = "shibuya"
"""The HTML theme suggested above `LARGE_PROJECT_PAGES` API pages."""

LARGE_PROJECT_PAGES = 50
"""The most API pages for which `DEFAULT_THEME` is suggested."""


def suggested_theme(pages: int) -> str:
    """Return the HTML theme to suggest for a site of `pages` API pages.

    ``furo`` renders the whole site tree on every page, so its build time grows
    with the square of the pages; ``shibuya`` collapses the tree.
    """
    return LARGE_PROJECT_THEME if pages > LARGE_PROJECT_PAGES else DEFAULT_THEME
