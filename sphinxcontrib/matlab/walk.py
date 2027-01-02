"""``walk``: the walk over the project.

Which folders, project files and sidecar docs are in the project, each with
its path reference, and the folders and patterns that select them. The walk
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
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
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
    ROOT,
    FolderKind,
    MatlabVersion,
    PathReference,
    bringing_folder,
    matlab_name,
    placement,
)
from sphinxcontrib.matlab.owned_files import is_link

# --- The settings of a project ----------------------------------------------

SIDECAR_SUFFIXES: tuple[str, ...] = (".md", ".rst")
DEFAULT_EXCLUDE: tuple[str, ...] = (
    "README.*",
    "CHANGES.*",
    "CHANGELOG.*",
    "LICENSE.*",
    "CONTRIBUTING.*",
    "CODE_OF_CONDUCT.*",
    "SECURITY.*",
    "**/node_modules",
)

SEARCH_PATH_SETTING = "matlab_src_search_path"
OFF_PATH_SETTING = "matlab_src_off_path_folders"
CHANGES_SETTING = "matlab_src_search_path_changes"


@dataclass(frozen=True)
class SearchPathChange:
    """What the code of some files does to the search path.

    One entry of ``matlab_src_search_path_changes``.

    Attributes
    ----------
    top, bottom : tuple of PathReference
        The folders that ``addpath`` puts before the search path, and after it
        (``addpath(..., "-end")``), each in order.
    current_folder : PathReference or None
        The folder that ``cd`` makes current.
    """

    top: tuple[PathReference, ...] = ()
    bottom: tuple[PathReference, ...] = ()
    current_folder: PathReference | None = None


@dataclass(frozen=True)
class ProjectSettings:
    """What the index stage reads of the config, without a Sphinx application.

    It is frozen, compares by value and can be pickled.

    Attributes
    ----------
    root : Path or None
        The absolute project root; `None` when none is configured.
    search_path : tuple of PathReference
        The folders of the search path, in MATLAB's order.
    off_path_folders : tuple of PathReference
        The folders to document that are not on it.
    search_path_changes : tuple of (PathReference, SearchPathChange)
        What the code of a file, or of the files a folder brings, does to the
        search path.
    exclude : tuple of str
        The exclude patterns, as `normalize_pattern` returns them.
    sidecar_suffixes : tuple of str
        The suffixes of sidecar docs, each one of `SIDECAR_SUFFIXES`; empty
        when the project has none.
    source_folder : Path or None
        The Sphinx source directory; for a command, the one it is given.
    fallback_encoding : str or None
        The encoding of project files that are not valid UTF-8, for
        `read_settings`.
    version : MatlabVersion
        The MATLAB version, for `read_settings`.
    own : tuple of (str, object)
        The values of the file types' own settings, by name.
    """

    root: Path | None
    search_path: tuple[PathReference, ...] = ()
    off_path_folders: tuple[PathReference, ...] = ()
    search_path_changes: tuple[tuple[PathReference, SearchPathChange], ...] = ()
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


# --- Patterns ---------------------------------------------------------------

_ROOT_SETTING = "matlab_src_code_project_root"
_WILDCARDS = frozenset("*?[")


class PatternError(ValueError):
    """A value that cannot be a glob pattern."""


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
        separators, without one at the start, empty and ``.`` segments dropped
        and each ``..`` resolved against the segment before it. A ``/`` at the
        end is kept.

    Raises
    ------
    PatternError
        For a value that is not a non-empty `str` or no glob pattern, holds a
        backslash, starts with ``//`` or a drive, has a ``..`` that goes above
        the root or follows a wildcard, or names nothing below the root. The
        caller puts the setting's name in front of the message.
    """
    if not isinstance(pattern, str) or not pattern:
        raise PatternError(f"{pattern!r} is not a glob pattern.")
    text = unicodedata.normalize("NFC", pattern)
    if "\\" in text:
        raise PatternError(f"{pattern!r} must use '/' as the separator.")
    text = text.removeprefix("/")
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


def split_patterns(text: str) -> list[str]:
    """Return the patterns of a text that lists them.

    The text is split at each comma and line break, as ``-D`` gives a list
    and as ``scmd quickstart`` reads a reply. A name that holds a comma is
    written with ``?`` in its place.

    Parameters
    ----------
    text : str
        The patterns, separated by commas or line breaks.

    Returns
    -------
    list of str
        Each part without the white space around it; no empty part.
    """
    parts = [part for line in text.splitlines() for part in line.split(",")]
    return [part.strip() for part in parts if part.strip()]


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


def _text(folder: PathReference) -> str:
    """Return a folder's path as patterns have it; ``""`` for the root."""
    return str(folder).removeprefix("/")


class Patterns:
    """Glob patterns that select path references.

    They match the text of a path reference, without the ``/`` at its start,
    with case, on every system, by the rules of Sphinx's
    ``exclude_patterns``.

    Parameters
    ----------
    patterns : iterable of str
        The patterns; each is normalized with `normalize_pattern`.

    Raises
    ------
    PatternError
        For a value that cannot be a pattern.
    """

    def __init__(self, patterns: Iterable[str]) -> None:
        self._matcher = _matcher([normalize_pattern(each) for each in patterns])

    def matches(self, text: str) -> bool:
        """Return whether a pattern matches the text of a reference.

        Any reference's: a file's, a member's, a folder's or a sidecar doc's.
        """
        text = text.removeprefix("/")
        return self._matcher is not None and self._matcher.match(text) is not None


# --- The folders of a project -----------------------------------------------


class Selection:
    """What the listed folders bring, without what the patterns exclude.

    A listed folder brings its own files and what is in its namespace, class
    and private folders, at any depth, and never a plain subfolder. The disk
    is not looked at.

    Parameters
    ----------
    settings : ProjectSettings
        The search path, the off-path folders and the exclude patterns.
    """

    def __init__(self, settings: ProjectSettings) -> None:
        self._listed = frozenset((*settings.search_path, *settings.off_path_folders))
        above: set[PathReference] = {ROOT}
        for folder in self._listed:
            parent = folder.parent
            while parent is not None and parent not in above:
                above.add(parent)
                parent = parent.parent
        self._above = frozenset(above)
        self._exclude = Patterns(settings.exclude)

    def brings(self, folder: PathReference) -> bool:
        """Return whether a listed folder brings the files directly in this one."""
        return bringing_folder(folder) in self._listed

    def excludes(self, reference: PathReference) -> bool:
        """Return whether a pattern matches a reference or a folder above it.

        A folder is matched with and without its final ``/``.
        """
        each: PathReference | None = reference
        while each is not None:
            text = _text(each)
            if self._exclude.matches(text) or (
                each.is_folder and self._exclude.matches(text[:-1])
            ):
                return True
            each = each.parent
        return False

    def walks(self, folder: PathReference) -> bool:
        """Return whether the walk enters this folder.

        A listed folder brings it or is below it, and no pattern excludes it.
        The folders above it are taken as entered.
        """
        text = _text(folder)
        return (self.brings(folder) or folder in self._above) and not (
            self._exclude.matches(text) or self._exclude.matches(text[:-1])
        )

    def takes(self, reference: PathReference) -> bool:
        """Return whether a file directly in a walked folder is in the project."""
        return self.brings(reference.folder) and not self._exclude.matches(
            _text(reference)
        )


# --- Folders on disk ----------------------------------------------------------


@dataclass(frozen=True)
class Located:
    """Where the disk has a path reference.

    Attributes
    ----------
    path : Path
        The path, each name spelled as its folder lists it (a name can have
        another Unicode form there); from the first name that is not there,
        as the reference spells it.
    exists : bool
        Every name is there.
    other_case : PathReference or None
        The reference with the letter case of the disk, when a name is there
        in another letter case only.
    """

    path: Path
    exists: bool
    other_case: PathReference | None = None


class Disk:
    """What the folders below a project root list, each read once.

    Parameters
    ----------
    root : Path
        The project root.
    """

    def __init__(self, root: Path) -> None:
        self._root = root
        self._listed: dict[Path, Mapping[str, str]] = {}

    def _names(self, folder: Path) -> Mapping[str, str]:
        """Return the names a folder lists, by their NFC form."""
        if folder not in self._listed:
            try:
                names = sorted(os.listdir(folder))
            except OSError:
                names = []
            self._listed[folder] = {
                unicodedata.normalize("NFC", name): name for name in reversed(names)
            }
        return self._listed[folder]

    def locate(self, reference: PathReference) -> Located:
        """Return where a folder or a file is, with the letter case it has.

        A folder's reference exists when it is a folder, and a file's when it
        is a file. A folder that cannot be listed has nothing.
        """
        path = self._root
        exists = True
        spelled: list[str] = []
        parts = (*reference.folders, *((reference.file,) if reference.file else ()))
        for part in parts:
            listed = self._names(path) if exists else {}
            name = listed.get(part)
            if name is None:
                folded = part.casefold()
                name = next(
                    (listed[each] for each in listed if each.casefold() == folded),
                    None,
                )
            exists = name is not None
            spelled.append(part if name is None else unicodedata.normalize("NFC", name))
            path = path / (part if name is None else name)
        is_kind = os.path.isfile if reference.file else os.path.isdir
        exists = exists and is_kind(path)
        other = None
        if exists and tuple(spelled) != parts:
            folders = spelled[:-1] if reference.file else spelled
            other = PathReference(tuple(folders))
            if reference.file:
                other = other.with_file(spelled[-1])
        return Located(path, exists, other)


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
class MissingFolder:
    """A listed folder that does not exist.

    Attributes
    ----------
    setting : str
        The setting that lists it.
    folder : PathReference
        The folder.
    """

    setting: str
    folder: PathReference


@dataclass(frozen=True)
class Walked:
    """What the walk found, each part in walk order.

    `missing` has the listed folders that do not exist, in the order of the
    settings; `warnings` starts with one for each.
    """

    folders: tuple[WalkedFolder, ...] = ()
    files: tuple[WalkedFile, ...] = ()
    sidecars: tuple[WalkedSidecar, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()
    missing: tuple[MissingFolder, ...] = ()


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
    """Return the identity of the Sphinx source directory; `None` without one."""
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
    # in a Sphinx source directory or below one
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

    def __init__(
        self,
        settings: ProjectSettings,
        root: Path,
        file_types: FileTypes,
        selection: Selection,
    ):
        self.settings = settings
        self.file_types = file_types
        self.selection = selection
        self.disk = Disk(root)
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
        self.missing: list[MissingFolder] = []

    def run(self) -> Walked:
        self.check_settings()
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
            tuple(self.missing),
        )

    def check_settings(self) -> None:
        """Warn of each folder and file of the settings that does not exist.

        An excluded one is not looked for. The folders of an entry of the
        changes are in one of the lists, which reports them.
        """
        settings = self.settings
        for setting, folders in (
            (SEARCH_PATH_SETTING, settings.search_path),
            (OFF_PATH_SETTING, settings.off_path_folders),
        ):
            for folder in folders:
                if self.gone(folder):
                    self.missing.append(MissingFolder(setting, folder))
                    self.warnings.append(
                        ProjectWarning(
                            "config",
                            f"{setting}: the folder {folder} does not exist; it "
                            "brings no files.",
                        )
                    )
                elif any(name.startswith(".") for name in folder.folders):
                    self.warnings.append(
                        ProjectWarning(
                            "config",
                            f"{setting}: {folder} is a folder whose name starts "
                            "with '.', or is below one, and such a folder is not "
                            "documented; it brings no files.",
                        )
                    )
        for key, _ in settings.search_path_changes:
            if not key.is_folder and self.gone(key):
                self.warnings.append(
                    ProjectWarning(
                        "config",
                        f"{CHANGES_SETTING}: the file {key} does not exist; its "
                        "entry has no effect.",
                    )
                )

    def gone(self, reference: PathReference) -> bool:
        """Return whether a reference is not on disk, and not excluded."""
        return not self.disk.locate(reference).exists and not self.selection.excludes(
            reference
        )

    def warn(self, subtype: str, message: str, path: Path) -> None:
        self.warnings.append(ProjectWarning(subtype, message, path))

    def unreadable(self, error: OSError) -> None:
        folder = self.pending.pop(error.filename)
        self.folders.append(WalkedFolder(folder.path, folder.reference, True))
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
        brings = self.selection.brings(folder.reference)
        sphinx_project = folder.reference != ROOT and _CONF in names
        self.folders.append(
            WalkedFolder(folder.path, folder.reference, sphinx_project=sphinx_project)
        )
        documentation = folder.documentation or sphinx_project
        if not brings:
            # Above a listed folder: only what leads to one is looked at.
            names = [name for name in names if self.leads(folder.reference, name)]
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

    def leads(self, folder: PathReference, name: str) -> bool:
        """Return whether a folder of this name is brought or above a listed one."""
        return self.selection.walks(folder.with_folder(name))

    def examine(
        self, folder: _Folder, names: list[str]
    ) -> tuple[list[_Entry | str], list[OSError]]:
        """Return the entries that could be examined, and the permission errors.

        A name that rule 1 leaves out is in the entries as the text of its
        warning, in its place; a folder that no list brings gets none.
        """
        entries: list[_Entry | str] = []
        denied: list[OSError] = []
        for name in names:
            refused = _refused(folder.reference, name)
            path = folder.path / name
            if refused is not None:
                if self.leads(folder.reference, name) or not os.path.isdir(path):
                    entries.append(refused)
                continue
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
        if not self.selection.takes(reference):
            return False
        if entry.link and self.leaves(reference, entry, os.path.realpath(entry.path)):
            return False
        return not self.twin(reference, entry, seen)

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
        The project root, the listed folders, the exclude patterns, the
        sidecar suffixes and the Sphinx source directory.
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
    return _Walk(settings, root, file_types, Selection(settings)).run()


class _Genpath(Selection):
    """A selection that brings every folder ``genpath`` gives for the root."""

    def brings(self, folder: PathReference) -> bool:
        """Return whether only plain folders lead to the one that brings this."""
        return all(
            placed.kind is FolderKind.PLAIN and placed.name != "resources"
            for placed in placement(bringing_folder(folder)).folders
        )


def code_folders(
    settings: ProjectSettings, file_types: FileTypes
) -> tuple[PathReference, ...]:
    """Return the folders that MATLAB's ``genpath`` gives for the project root.

    In its order: a folder, then its subfolders by code point, without
    those that bring no project file and those the walk leaves out.

    Parameters
    ----------
    settings : ProjectSettings
        The project root, the exclude patterns and the Sphinx source directory; its
        lists of folders are not read.
    file_types : FileTypes
        The file types; only their extensions are read.

    Returns
    -------
    tuple of PathReference
        The folders; none for a root that is `None` or no folder.
    """
    root = settings.root
    if root is None or not os.path.isdir(root):
        return ()
    listless = replace(
        settings, search_path=(), off_path_folders=(), search_path_changes=()
    )
    walked = _Walk(listless, root, file_types, _Genpath(listless)).run()
    folders = {bringing_folder(found.file.reference) for found in walked.files}
    return tuple(sorted(folders, key=lambda folder: folder.folders))


def _below_a_class_folder(folder: PathReference) -> bool:
    """Return whether a class folder is among the folders of a reference."""
    return any(placed.kind is FolderKind.CLASS for placed in placement(folder).folders)


def _has_a_name(reference: PathReference, version: MatlabVersion) -> bool:
    """Return whether `naming` names the file, whatever it defines.

    Below a subfolder of a class folder that is the code of its namespace and
    class folders, from every release (CHF-72,
    tests/matlab_runs/matlab-checks-30.md); not knowing what the file defines,
    a class file there counts too.
    """
    return matlab_name(placement(reference), reference.stem or "", version) is not None


class _Everywhere(Selection):
    """A selection that brings every folder, so the walk sees all the code."""

    def brings(self, folder: PathReference) -> bool:  # noqa: ARG002 - Selection's
        """Return true: every folder brings its files."""
        return True


@dataclass(frozen=True)
class Unlisted:
    """The folders with project files that no list brings, and the warnings.

    Attributes
    ----------
    folders : tuple of PathReference
        The folders, by their names from the root, by code point.
    warnings : tuple of ProjectWarning
        Those of the walk, in walk order.
    unreadable : tuple of PathReference
        The folders whose entries could not be listed, in the same order:
        what is below them is not known.
    """

    folders: tuple[PathReference, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()
    unreadable: tuple[PathReference, ...] = ()


def unlisted_folders(settings: ProjectSettings, file_types: FileTypes) -> Unlisted:
    """Return the folders below the root whose project files no list brings.

    The walk enters every folder that the exclude patterns do not match. A
    folder is named when it brings a project file or a sidecar doc of
    ``settings.sidecar_suffixes``, by `bringing_folder`, and is in neither
    list. So the namespace, class and private folders that a
    listed folder brings are never named, and a plain folder below one of
    them is named when it has project files. A folder below a class folder
    is named for a release whose `MatlabVersion.class_subfolders_callable`
    is false only when it brings a file that `naming` names: the code of a
    namespace or class folder below it. None of the files directly in it, or
    in its private folder, can be called then, so listing it for those alone
    would only warn.

    Parameters
    ----------
    settings : ProjectSettings
        The project root, the two lists, the exclude patterns, the Sphinx
        source directory and the release.
    file_types : FileTypes
        The file types; only their extensions are read.

    Returns
    -------
    Unlisted
        The folders, the warnings and the folders that could not be read;
        none for a root that is `None` or no folder.
    """
    root = settings.root
    if root is None or not os.path.isdir(root):
        return Unlisted()
    walked = _Walk(settings, root, file_types, _Everywhere(settings)).run()
    listed = {*settings.search_path, *settings.off_path_folders}
    version = settings.version
    # A sidecar doc is no code: below a class folder it counts only where the
    # files directly in the folder can be called.
    found = (
        *((each.file.reference, True) for each in walked.files),
        *((each.reference, False) for each in walked.sidecars),
    )
    brought = [(bringing_folder(ref), ref, code) for ref, code in found]
    folders = {
        folder
        for folder, reference, code in brought
        if version.class_subfolders_callable
        or not _below_a_class_folder(folder)
        or (code and _has_a_name(reference, version))
    }
    unreadable = (each.reference for each in walked.folders if each.unreadable)
    return Unlisted(_by_names(folders - listed), walked.warnings, _by_names(unreadable))


def _by_names(folders: Iterable[PathReference]) -> tuple[PathReference, ...]:
    """Return folders by their names from the root, by code point."""
    return tuple(sorted(folders, key=lambda folder: folder.folders))
