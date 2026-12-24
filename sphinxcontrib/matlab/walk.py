"""``walk``: the walk over the project.

Which folders, project files and sidecar docs are in the project, each with
its path reference, and the settings and patterns that select them. The walk
hides the file system from the modules above: links, link cycles, folders and
names that cannot be read, names that differ only by Unicode form, and the
folders Sphinx itself writes. It opens no file, takes the extensions from the
file types it is given and calls none of them, and returns its warnings as
data.
"""

import os
import re
import stat
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from sphinxcontrib.matlab.filetype import (
    FileType,
    FileTypes,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    QUOTE,
    ROOT,
    MatlabVersion,
    PathReference,
    placement,
    quote,
    read_quoted,
)
from sphinxcontrib.matlab.owned_files import is_link

# --- The settings of a project ----------------------------------------------

SIDECAR_SUFFIXES: tuple[str, ...] = (".md", ".rst")
DEFAULT_INCLUDE: tuple[str, ...] = ("**/*",)
DEFAULT_EXCLUDE: tuple[str, ...] = (
    "README.*",
    "CHANGES.*",
    "CHANGELOG.*",
    "LICENSE.*",
    "CONTRIBUTING.*",
    "CODE_OF_CONDUCT.*",
    "SECURITY.*",
)


@dataclass(frozen=True)
class ProjectSettings:
    """What the index stage reads of the config, without a Sphinx application.

    It is frozen, compares by value and can be pickled.

    Attributes
    ----------
    root : Path or None
        The absolute project root; `None` when none is configured.
    include, exclude : tuple of str
        The patterns, as `normalize_pattern` returns them.
    sidecar_suffixes : tuple of str
        The suffixes of sidecar docs, each one of `SIDECAR_SUFFIXES`; empty
        when the project has none.
    source_folder : Path or None
        The Sphinx source folder; for a tool, the folder of ``conf.py``.
    fallback_encoding : str or None
        The encoding of project files that are not valid UTF-8, for
        `read_settings`.
    version : MatlabVersion
        The MATLAB version, for `read_settings`.
    own : tuple of (str, object)
        The values of the file types' own settings, by name.
    """

    root: Path | None
    include: tuple[str, ...] = DEFAULT_INCLUDE
    exclude: tuple[str, ...] = DEFAULT_EXCLUDE
    sidecar_suffixes: tuple[str, ...] = ()
    source_folder: Path | None = None
    fallback_encoding: str | None = None
    version: MatlabVersion = DEFAULT_VERSION
    own: tuple[tuple[str, object], ...] = ()

    def read_settings(self, file_type: FileType) -> ReadSettings:
        """Return what one file type may know of the config.

        Parameters
        ----------
        file_type : FileType
            The file type.

        Returns
        -------
        ReadSettings
            The fallback encoding, the version, and the values of the
            settings the file type declares, in their order; a setting
            without a value gets its default.
        """
        given = dict(self.own)
        own = tuple(
            (setting.name, given.get(setting.name, setting.default))
            for setting in file_type.settings
        )
        return ReadSettings(self.fallback_encoding, self.version, own)


# --- The include and exclude patterns ---------------------------------------

_ROOT_SETTING = "matlab_src_code_project_root"
_WILDCARDS = frozenset("*?[")


class PatternError(ValueError):
    """A value that cannot be an include or exclude pattern."""


def _has_wildcard(segment: str) -> bool:
    return not _WILDCARDS.isdisjoint(segment)


def normalize_pattern(pattern: object) -> str:
    """Return one pattern as the walk matches it.

    Parameters
    ----------
    pattern : object
        The value of one pattern of a setting.

    Returns
    -------
    str
        The pattern relative to the project root, in NFC, with ``/``
        separators, empty and ``.`` segments dropped and each ``..`` resolved
        against the segment before it. A ``/`` at the end is kept.

    Raises
    ------
    PatternError
        For a value that is not a non-empty `str` or no glob pattern, starts
        with `QUOTE` and is no quoted reference that ends there, holds a
        backslash, starts with ``/`` or a drive, has a ``..`` that goes above
        the root or follows a wildcard, or names nothing below the root. The
        caller puts the setting's name in front of the message.

    Notes
    -----
    A pattern that starts with `QUOTE` is a quoted reference, read by
    `naming.read_quoted`: the name between the quotes, white space kept, is
    the pattern, and ``*``, ``?`` and ``[...]`` keep their meaning in it.
    """
    if not isinstance(pattern, str) or not pattern:
        raise PatternError(f"{pattern!r} is not a glob pattern.")
    text = pattern
    if text.startswith(QUOTE):
        quoted = read_quoted(text)
        if quoted is None or quoted[1]:
            raise PatternError(f"{pattern!r} must end with its closing double quote.")
        text = quoted[0]
    text = unicodedata.normalize("NFC", text)
    if "\\" in text:
        raise PatternError(f"{pattern!r} must use '/' as the separator.")
    if text.startswith("/") or PureWindowsPath(text).drive:
        raise PatternError(f"{pattern!r} must be relative to {_ROOT_SETTING}.")
    segments: list[str] = []
    wildcard = False
    for segment in text.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if wildcard or not segments:
                raise PatternError(f"{pattern!r} leaves {_ROOT_SETTING}.")
            segments.pop()
            continue
        wildcard = wildcard or _has_wildcard(segment)
        segments.append(segment)
    if not segments:
        raise PatternError(f"{pattern!r} names nothing below {_ROOT_SETTING}.")
    normalized = "/".join(segments) + ("/" if text.endswith("/") else "")
    try:
        re.compile(_translate(normalized))
    except re.error:  # a set such as [z-a]
        raise PatternError(f"{pattern!r} is not a glob pattern.") from None
    return normalized


def _line_break(char: str) -> bool:
    """Return whether ``char`` is a line break, as `str.splitlines` tells."""
    return char.splitlines() != [char]


def split_patterns(text: str) -> list[str]:
    """Return the patterns of a text that lists them.

    The text is split at each comma and line break outside double quotes, as
    ``-D`` gives a list and as ``scmd quickstart`` reads a reply. A quoted
    pattern is read as `naming.read_quoted` reads it, ``""`` included, so a
    comma or a line break between its quotes splits nothing. A quote opens
    only where a part starts, after the white space before it; a ``"``
    elsewhere is a literal character, as `normalize_pattern` reads it.

    Parameters
    ----------
    text : str
        The patterns, separated by commas or line breaks.

    Returns
    -------
    list of str
        Each part without the white space around it, outside its quotes; no
        empty part. A part whose quote does not close is kept as it is, for
        `normalize_pattern` to refuse.
    """
    parts: list[str] = []
    start = 0
    quoted = False
    # only white space so far in this part, so a quote opens here
    leading = True
    # where the last quote closed; a quote right after it is ``""``
    closed = -2
    for position, char in enumerate(text):
        if quoted:
            if char == QUOTE:
                quoted = False
                closed = position
        elif char == QUOTE and (leading or closed == position - 1):
            quoted = True
            leading = False
        elif char == "," or _line_break(char):
            parts.append(text[start:position].strip())
            start = position + 1
            leading = True
        elif not char.isspace():
            leading = False
    rest = text[start:]
    # the white space at the end of an open quote is inside it
    parts.append(rest.lstrip() if quoted else rest.strip())
    return [part for part in parts if part]


def _translate(pattern: str) -> str:
    """Return the regular expression of a pattern, by Sphinx's rules.

    The rules of ``sphinx.util.matching``: ``*`` and ``?`` do not match
    ``/``, ``**`` does, and a set that starts with ``!`` does not match
    ``/`` either. A ``[`` without its ``]`` is the character itself.
    """
    index, end = 0, len(pattern)
    result = ""
    while index < end:
        char = pattern[index]
        index += 1
        if char == "*":
            if index < end and pattern[index] == "*":
                index += 1
                result += ".*"
            else:
                result += "[^/]*"
        elif char == "?":
            result += "[^/]"
        elif char == "[":
            close = index
            if close < end and pattern[close] == "!":
                close += 1
            if close < end and pattern[close] == "]":
                close += 1
            while close < end and pattern[close] != "]":
                close += 1
            if close >= end:
                result += "\\["
            else:
                chars = pattern[index:close].replace("\\", "\\\\")
                index = close + 1
                if chars[0] == "!":
                    chars = "^/" + chars[1:]
                elif chars[0] == "^":
                    chars = "\\" + chars
                result += f"[{chars}]"
        else:
            result += re.escape(char)
    return result + "$"


def _matcher(patterns: Sequence[str]) -> re.Pattern[str] | None:
    """Return one expression for the patterns; `None` for no pattern.

    A pattern that starts with ``**/`` also matches without it.
    """
    expanded = [*patterns, *(p[3:] for p in patterns if p.startswith("**/"))]
    if not expanded:
        return None
    return re.compile("|".join(f"(?:{_translate(p)})" for p in expanded))


def _reach(pattern: str) -> tuple[str, bool]:
    """Return the literal folder a pattern starts with, and whether it goes deeper.

    It goes deeper when a folder segment has a wildcard or the last segment
    has ``**``.
    """
    segments = pattern.rstrip("/").split("/")
    folder = ""
    for segment in segments[:-1]:
        if _has_wildcard(segment):
            return folder, True
        folder += f"{segment}/"
    return folder, "**" in segments[-1]


def _text(folder: PathReference) -> str:
    """Return the text of a folder reference; ``""`` for the root."""
    return "" if folder == ROOT else str(folder)


class Selection:
    """The include and exclude patterns of a project.

    It matches the text of a path reference, with case, on every system, by
    the rules of Sphinx's ``exclude_patterns``.

    Parameters
    ----------
    include, exclude : sequence of str
        The patterns; each is normalized with `normalize_pattern`.

    Raises
    ------
    PatternError
        For a value that cannot be a pattern.
    """

    def __init__(self, include: Sequence[str], exclude: Sequence[str]) -> None:
        include = [normalize_pattern(pattern) for pattern in include]
        exclude = [normalize_pattern(pattern) for pattern in exclude]
        self._include = _matcher(include)
        self._exclude = _matcher(exclude)
        self._reach = sorted({_reach(pattern) for pattern in include})

    def _excluded(self, text: str) -> bool:
        return self._exclude is not None and self._exclude.match(text) is not None

    def includes(self, reference: PathReference) -> bool:
        """Return whether a file with this reference is selected.

        `walks` is true for every folder above it, an include pattern matches
        the reference and no exclude pattern does. The disk is not looked at.
        """
        folder: PathReference | None = reference.folder
        while folder is not None:
            if not self.walks(folder):
                return False
            folder = folder.parent
        return self.matches(str(reference))

    def matches(self, text: str) -> bool:
        """Return whether an include pattern matches the text and no exclude does.

        The folders above are not asked about, so the text can be any
        reference's: a member's or a sidecar doc's.
        """
        return (
            self._include is not None
            and self._include.match(text) is not None
            and not self._excluded(text)
        )

    def walks(self, folder: PathReference) -> bool:
        """Return whether the walk enters this folder.

        It does not when an exclude pattern matches the folder's reference,
        with or without its final ``/``, or when no include pattern can match
        a file in or below it.
        """
        text = _text(folder)
        if self._excluded(text) or self._excluded(text[:-1]):
            return False
        return any(
            literal.startswith(text) or (deep and text.startswith(literal))
            for literal, deep in self._reach
        )

    @property
    def literal_folders(self) -> tuple[str, ...]:
        """The folders the include patterns name before their first wildcard.

        As texts (``scratch/``; ``""`` for the root), each once, sorted.
        """
        return tuple(sorted({literal for literal, _ in self._reach}))


# --- The walk ---------------------------------------------------------------


@dataclass(frozen=True)
class WalkedFolder:
    """A folder of the project.

    Attributes
    ----------
    path : Path
        Its absolute path, below a link under the link's name.
    reference : PathReference
        Its path reference.
    unreadable : bool
        Its entries could not be listed, so it has none.
    sphinx_project : bool
        It is not the root and holds a ``conf.py``.
    """

    path: Path
    reference: PathReference
    unreadable: bool = False
    sphinx_project: bool = False


@dataclass(frozen=True)
class WalkedFile:
    """A project file with its modification time in nanoseconds and its size."""

    file: ProjectFile
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class WalkedSidecar:
    """A sidecar doc: no project file, and without siblings."""

    path: Path
    reference: PathReference
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class Walked:
    """What the walk found, each part in walk order."""

    folders: tuple[WalkedFolder, ...] = ()
    files: tuple[WalkedFile, ...] = ()
    sidecars: tuple[WalkedSidecar, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()


def is_within(path: Path, folder: Path) -> bool:
    """Return whether ``path`` is ``folder`` or below it, by their real paths.

    The names are compared as the file system compares them; false across
    drives.
    """
    real = Path(os.path.realpath(path))
    top = Path(os.path.realpath(folder))
    if len(real.parts) < len(top.parts):
        return False
    head = Path(*real.parts[: len(top.parts)])
    if os.path.normcase(head) == os.path.normcase(top):
        return True
    try:
        return os.path.samefile(head, top)
    except OSError:
        return False


_OUTPUT_MARKERS = frozenset((".buildinfo", "environment.pickle"))
_HTML_FILES = frozenset(("objects.inv", "searchindex.js"))
_DOCTREES = ("doctrees", ".doctrees")
_BUILD = "_build"
_CONF = "conf.py"
# Rule 1 of the walk: the names it leaves out, and why. Unicode category Cc
# is U+0000 to U+001F and U+007F to U+009F; U+2028 and U+2029 are the line
# breaks outside it. Only Windows drops a final dot or space from a path.
_CONTROL = (
    re.compile("[\x00-\x1f\x7f-\x9f\u2028\u2029]"),
    "holds a control character, which a page cannot write",
)
_TRIMMED = (
    re.compile("[. ]\\Z"),
    "ends in a dot or a space, which Windows cannot open by an ordinary path",
)
_REFUSALS = (_CONTROL, _TRIMMED) if os.name == "nt" else (_CONTROL,)


def _sphinx_output(path: Path, names: Sequence[str]) -> bool:
    """Return whether the folder ``path`` with these entries is Sphinx output."""
    listed = frozenset(names)
    return (
        not _OUTPUT_MARKERS.isdisjoint(listed)
        or _HTML_FILES.issubset(listed)
        or any(
            name in listed and os.path.isfile(path / name / "environment.pickle")
            for name in _DOCTREES
        )
    )


def _undecodable(name: str) -> bool:
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return True
    return False


def _refused(folder: PathReference, name: str) -> str | None:
    """Return the warning of a name that rule 1 leaves out; `None` if none."""
    if _undecodable(name):
        return (
            f"{folder}: the name {os.fsencode(name)!r} is not valid UTF-8; it is "
            "not documented."
        )
    for pattern, why in _REFUSALS:
        if pattern.search(name):
            return f"{folder}: the name {name!a} {why}; it is not documented."
    return None


def _spaced(name: str) -> bool:
    """Return whether a name has white space at its start or end."""
    return name[:1].isspace() or name[-1:].isspace()


def _reason(error: OSError) -> str:
    return error.strerror or str(error)


def _posix(path: str) -> str:
    return Path(path).as_posix()


def _identity(status: os.stat_result) -> tuple[int, int]:
    """Return what tells one folder from another, as the file system does.

    On Windows, ``os.stat`` gives the file index as ``st_ino``.
    """
    return status.st_dev, status.st_ino


def _source_identity(source: Path | None) -> tuple[int, int] | None:
    """Return the identity of the source folder; `None` when it is not there."""
    if source is None:
        return None
    try:
        return _identity(os.stat(source))
    except OSError:
        return None


@dataclass(frozen=True)
class _Folder:
    """A folder the walk will enter."""

    path: Path
    reference: PathReference
    # the identities of the folder and the folders above it
    chain: tuple[tuple[int, int], ...]
    # in a Sphinx source folder or below one
    documentation: bool


@dataclass(frozen=True)
class _Entry:
    """An entry of a folder that could be examined."""

    name: str  # as listed
    nfc: str
    path: Path
    status: os.stat_result  # of what a link points to
    link: bool


class _Walk:
    """One walk; it collects the parts of a `Walked`."""

    def __init__(self, settings: ProjectSettings, root: Path, file_types: FileTypes):
        self.settings = settings
        self.file_types = file_types
        self.selection = Selection(settings.include, settings.exclude)
        self.folder_suffixes = (*file_types.extensions(), *SIDECAR_SUFFIXES)
        self.real_root = Path(os.path.realpath(root))
        self.source = _source_identity(settings.source_folder)
        top = os.fspath(root)
        chain = (_identity(os.stat(root)),)
        self.pending = {top: _Folder(Path(top), ROOT, chain, documentation=False)}
        self.top = top
        self.folders: list[WalkedFolder] = []
        self.files: list[WalkedFile] = []
        self.sidecars: list[WalkedSidecar] = []
        self.warnings: list[ProjectWarning] = []

    def run(self) -> Walked:
        for path, folder_names, file_names in os.walk(
            self.top, onerror=self.unreadable, followlinks=True
        ):
            names = sorted(folder_names + file_names)
            folder_names[:] = self.take(self.pending.pop(path), names)
        return Walked(
            tuple(self.folders),
            tuple(self.files),
            tuple(self.sidecars),
            tuple(self.warnings),
        )

    def warn(self, subtype: str, message: str, path: Path) -> None:
        self.warnings.append(ProjectWarning(subtype, message, path))

    def unreadable(self, error: OSError) -> None:
        folder = self.pending.pop(error.filename)
        self.folders.append(WalkedFolder(folder.path, folder.reference, True))
        self.folder_spacing(folder)
        self.warn(
            "parse_error",
            f"{folder.reference} cannot be read ({_reason(error)}); its contents "
            "are not documented.",
            folder.path,
        )

    def take(self, folder: _Folder, names: list[str]) -> list[str]:
        """Take the entries of an entered folder; return the folders to enter."""
        if folder.reference != ROOT and _sphinx_output(folder.path, names):
            return []
        sphinx_project = folder.reference != ROOT and _CONF in names
        self.folders.append(
            WalkedFolder(folder.path, folder.reference, sphinx_project=sphinx_project)
        )
        self.folder_spacing(folder)
        documentation = folder.documentation or sphinx_project
        entries, denied = self.examine(folder, names)
        files = [
            entry.nfc
            for entry in entries
            if isinstance(entry, _Entry) and stat.S_ISREG(entry.status.st_mode)
        ]
        seen: dict[PathReference, _Entry] = {}
        enter: list[str] = []
        sidecars: list[_Entry] = []
        for entry in entries:
            if isinstance(entry, str):
                self.warn("parse_error", entry, folder.path)
            elif stat.S_ISDIR(entry.status.st_mode):
                if self.enters(folder, entry, documentation, seen):
                    enter.append(entry.name)
            elif not stat.S_ISREG(entry.status.st_mode):
                continue
            elif self.file_types.for_file(entry.nfc) is not None:
                self.take_file(folder, entry, files, seen)
            elif entry.nfc.endswith(self.settings.sidecar_suffixes):
                sidecars.append(entry)
        if not documentation:
            for entry in sidecars:
                self.take_sidecar(folder, entry, seen)
        if denied:
            self.warn(
                "parse_error",
                f"{folder.reference}: {len(denied)} of its entries cannot be "
                f"accessed ({_reason(denied[0])}); these are not documented.",
                folder.path,
            )
        return enter

    def examine(
        self, folder: _Folder, names: list[str]
    ) -> tuple[list[_Entry | str], list[OSError]]:
        """Return the entries that could be examined, and the permission errors.

        A name that rule 1 leaves out is in the entries as the text of its
        warning, in its place; it is not examined.
        """
        entries: list[_Entry | str] = []
        denied: list[OSError] = []
        for name in names:
            refused = _refused(folder.reference, name)
            if refused is not None:
                entries.append(refused)
                continue
            path = folder.path / name
            try:
                status = os.lstat(path)
                link = is_link(status)
                if link:
                    status = os.stat(path)
            except PermissionError as error:
                if not name.startswith("."):
                    denied.append(error)
                continue
            except OSError:  # a broken link, or a link to itself
                continue
            nfc = unicodedata.normalize("NFC", name)
            entries.append(_Entry(name, nfc, path, status, link))
        return entries, denied

    def enters(
        self,
        folder: _Folder,
        entry: _Entry,
        documentation: bool,
        seen: dict[PathReference, _Entry],
    ) -> bool:
        """Return whether the walk enters a subfolder, and queue it."""
        if entry.name.startswith(".") or (
            entry.name == _BUILD and folder.chain[-1] == self.source
        ):
            return False
        reference = folder.reference.with_folder(entry.nfc)
        if not self.selection.walks(reference):
            return False
        lowered = entry.nfc.lower()
        for suffix in self.folder_suffixes:
            if len(lowered) > len(suffix) and lowered.endswith(suffix):
                self.warn(
                    "folder_name",
                    f"{reference}: a folder must not be named like a {suffix} "
                    "file; its contents are not documented.",
                    entry.path,
                )
                return False
        here = _identity(entry.status)
        if entry.link:
            real = os.path.realpath(entry.path)
            if self.leaves(reference, entry, real):
                return False
            if here in folder.chain:
                self.warn(
                    "link_cycle",
                    f"{reference} links to {_posix(real)}, a folder that contains "
                    "it; the link is not followed.",
                    entry.path,
                )
                return False
        if self.twin(reference, entry, seen):
            return False
        path = os.path.join(os.fspath(folder.path), entry.name)
        self.pending[path] = _Folder(
            Path(path),
            reference,
            (*folder.chain, here),
            documentation or here == self.source,
        )
        return True

    def take_file(
        self,
        folder: _Folder,
        entry: _Entry,
        files: list[str],
        seen: dict[PathReference, _Entry],
    ) -> None:
        reference = folder.reference.with_file(entry.nfc)
        if not self.takes(reference, entry, seen):
            return
        siblings = sorted(
            {
                name
                for name in files
                if name != entry.nfc and name.rpartition(".")[0] == reference.stem
            }
        )
        file = ProjectFile(entry.path, reference, placement(reference), tuple(siblings))
        status = entry.status
        self.files.append(WalkedFile(file, status.st_mtime_ns, status.st_size))

    def take_sidecar(
        self, folder: _Folder, entry: _Entry, seen: dict[PathReference, _Entry]
    ) -> None:
        reference = folder.reference.with_file(entry.nfc)
        if self.takes(reference, entry, seen):
            status = entry.status
            self.sidecars.append(
                WalkedSidecar(entry.path, reference, status.st_mtime_ns, status.st_size)
            )

    def takes(
        self,
        reference: PathReference,
        entry: _Entry,
        seen: dict[PathReference, _Entry],
    ) -> bool:
        """Return whether a file is taken: selected, inside, and no twin."""
        if not self.selection.includes(reference):
            return False
        if entry.link and self.leaves(reference, entry, os.path.realpath(entry.path)):
            return False
        if self.twin(reference, entry, seen):
            return False
        self.spacing(reference, entry.nfc, entry.path)
        return True

    def folder_spacing(self, folder: _Folder) -> None:
        """Warn of a taken folder with white space at its name's start or end.

        A folder is taken once it is entered and is no Sphinx output folder,
        so its warning starts its own.
        """
        if folder.reference != ROOT:
            self.spacing(folder.reference, folder.reference.folders[-1], folder.path)

    def spacing(self, reference: PathReference, name: str, path: Path) -> None:
        """Warn of a taken name with white space at its start or end."""
        if _spaced(name):
            self.warn(
                "name_spacing",
                f"{reference}: the name {name!a} has white space at its start "
                "or end; write the reference in double quotes: "
                f"{quote(str(reference))}.",
                path,
            )

    def leaves(self, reference: PathReference, entry: _Entry, real: str) -> bool:
        """Return whether a link leaves the root, with its warning."""
        if is_within(Path(real), self.real_root):
            return False
        self.warn(
            "outside_root",
            f"{reference} links to {_posix(real)}, outside {_ROOT_SETTING}; it is "
            "not documented.",
            entry.path,
        )
        return True

    def twin(
        self,
        reference: PathReference,
        entry: _Entry,
        seen: dict[PathReference, _Entry],
    ) -> bool:
        """Return whether an earlier name has this reference, with its warning."""
        first = seen.setdefault(reference, entry)
        if first is entry:
            return False
        self.warn(
            "parse_error",
            f"{reference}: the names {first.name!a} and {entry.name!a} in its "
            f"folder differ only by Unicode form; {entry.name!a} is not "
            "documented.",
            first.path,
        )
        return True


def walk(settings: ProjectSettings, file_types: FileTypes) -> Walked:
    """Walk the project.

    One `os.walk` from the project root, top down, with pruning. The entries
    of a folder are taken sorted by code point; a subfolder is entered after
    every entry of its folder was taken, and walked whole before the next.

    Parameters
    ----------
    settings : ProjectSettings
        The project root, the patterns, the sidecar suffixes and the source
        folder.
    file_types : FileTypes
        The file types; only their extensions are read.

    Returns
    -------
    Walked
        The folders, project files, sidecar docs and warnings; empty for a
        root that is `None` or no folder.
    """
    root = settings.root
    if root is None or not os.path.isdir(root):
        return Walked()
    return _Walk(settings, root, file_types).run()
