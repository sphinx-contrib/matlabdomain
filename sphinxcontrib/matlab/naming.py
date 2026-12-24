"""``naming``: every naming rule of the package, written once.

The syntax of a path reference and of a quoted reference, how the folder
layout gives a file its MATLAB name, when a file is not callable and why,
identifiers and keywords, what changes with the MATLAB version, and the anchor
of a reference. It is pure functions and frozen dataclasses over text: it reads
no file, knows no project and names no file type. The extensions and their
member separators arrive as a `ReferenceSyntax`.
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import Self

# --- The MATLAB version -----------------------------------------------------

_VERSION_TEXT = re.compile(r"R([0-9]{4})([ab])")


@dataclass(frozen=True, order=True)
class MatlabVersion:
    """A MATLAB release, such as R2026a, whose naming rules apply.

    Versions order by year, then ``a`` before ``b``. Other modules make one
    only with `parse` or from the constants `OLDEST_VERSION`,
    `NEWEST_VERSION` and `DEFAULT_VERSION`.

    Attributes
    ----------
    year : int
        The year of the release.
    half : str
        ``"a"`` or ``"b"``.
    """

    year: int
    half: str

    @classmethod
    def parse(cls, text: object) -> Self:
        """Return the version written as ``R``, four digits and ``a`` or ``b``.

        Parameters
        ----------
        text : object
            The value to read; compared exactly, so ``r2026a`` is refused.

        Returns
        -------
        MatlabVersion
            The version.

        Raises
        ------
        ValueError
            For a value that is no `str`, another text, or a version older
            than `OLDEST_VERSION` or newer than `NEWEST_VERSION`. The caller
            puts the setting's name and a space in front of the message.
        """
        match = _VERSION_TEXT.fullmatch(text) if isinstance(text, str) else None
        if match is None:
            raise ValueError(f"must look like 'R2026a' or 'R2025b'; got {text!r}.")
        version = cls(int(match[1]), match[2])
        if version < OLDEST_VERSION:
            raise ValueError(
                f"{version} is older than the oldest supported release "
                f"{OLDEST_VERSION}."
            )
        if version > NEWEST_VERSION:
            raise ValueError(
                f"{version} is newer than the newest supported release "
                f"{NEWEST_VERSION}."
            )
        return version

    def __str__(self) -> str:
        """Return the text of the version, as `parse` reads it."""
        return f"R{self.year:04d}{self.half}"

    @property
    def name_length_max(self) -> int:
        """MATLAB's ``namelengthmax``: 63, and 2048 from R2025a."""
        return 2048 if self >= _LONG_NAMES_FROM else 63

    @property
    def class_subfolders_callable(self) -> bool:
        """Whether files in a subfolder of a class folder are callable.

        They are before R2026a, and not from it.
        """
        return self < _CLASS_SUBFOLDERS_CLOSED_FROM


OLDEST_VERSION = MatlabVersion(2024, "a")
"""The oldest supported MATLAB version, R2024a."""

NEWEST_VERSION = MatlabVersion(2026, "b")
"""The newest supported MATLAB version, R2026b.

Supporting a later one is work of its own (ADR 0006): what the release
changes is assessed first.
"""

DEFAULT_VERSION = NEWEST_VERSION
"""The MATLAB version the rules follow unless the project says another."""

# The first version of each rule that depends on the version.
_LONG_NAMES_FROM = MatlabVersion(2025, "a")
_CLASS_SUBFOLDERS_CLOSED_FROM = MatlabVersion(2026, "a")

# --- Path references --------------------------------------------------------


@dataclass(frozen=True)
class ReferenceSyntax:
    """Each extension with the separator that a member follows the file with.

    `filetype.FileTypes.syntax()` builds it, in the order of the file types,
    and has checked it.

    Attributes
    ----------
    separators : tuple of (str, str)
        ``(extension, member separator)`` pairs, such as ``(".m", ".")``.
    """

    separators: tuple[tuple[str, str], ...]

    @property
    def extensions(self) -> tuple[str, ...]:
        """The extensions, in the order of `separators`."""
        return tuple(extension for extension, _ in self.separators)

    def separator(self, extension: str) -> str:
        """Return the member separator of an extension.

        Parameters
        ----------
        extension : str
            One of `extensions`.

        Returns
        -------
        str
            Its member separator.

        Raises
        ------
        KeyError
            For another extension.
        """
        for known, separator in self.separators:
            if known == extension:
                return separator
        raise KeyError(extension)


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _bad_name(name: str) -> bool:
    """Whether ``name`` cannot be the name of a folder or a file."""
    return name in ("", ".", "..") or "/" in name


def is_member_key(key: str) -> bool:
    """Return whether ``key`` can be a member key.

    A key is one line, not empty, without white space at either end, and does
    not end with ``/``: a text that ends with ``/`` is a folder. The key is
    taken as given; its NFC form gives the same answer.

    Parameters
    ----------
    key : str
        The text after the member separator.

    Returns
    -------
    bool
        Whether it is a member key.
    """
    return (
        bool(key)
        and key == key.strip()
        and len(key.splitlines()) == 1
        and (not key.endswith("/"))
    )


@dataclass(frozen=True)
class PathReference:
    """The identity of an object: its path from the project root.

    A reference is the project root, a folder, a file, a member of a file or a
    namespace. Other modules make one with `parse_reference`,
    `namespace_reference`, `ROOT` and the ``with_`` methods, which normalize
    the text to NFC, and never with the constructor.

    Attributes
    ----------
    folders : tuple of str
        The folder names from the project root, as they are on disk.
    file : str or None
        The file's name, with its extension.
    member : str or None
        The member key.
    separator : str
        The member separator of a member reference; empty otherwise.
    namespace : bool
        Whether this is a namespace reference: the ``+`` folder names of the
        namespace's MATLAB name.
    """

    folders: tuple[str, ...] = ()
    file: str | None = None
    member: str | None = None
    separator: str = ""
    namespace: bool = False

    def __str__(self) -> str:
        """Return the text of the reference, the identity of the object."""
        if self.namespace:
            return "/".join(self.folders)
        if self.file is None:
            return "".join(f"{name}/" for name in self.folders) or "./"
        text = "/".join((*self.folders, self.file))
        if self.member is None:
            return text
        return f"{text}{self.separator}{self.member}"

    @property
    def _is_folder(self) -> bool:
        """Whether this is the project root or a folder."""
        return self.file is None and not self.namespace

    @property
    def folder(self) -> Self:
        """The folder of a file or member; any other reference itself."""
        if self.file is None:
            return self
        return type(self)(self.folders)

    @property
    def parent(self) -> Self | None:
        """One step up; `None` for the project root and a namespace reference.

        The file of a member, the folder of a file, the folder above a folder.
        """
        if self.member is not None:
            return type(self)(self.folders, self.file)
        if self.file is not None:
            return type(self)(self.folders)
        if self.namespace or not self.folders:
            return None
        return type(self)(self.folders[:-1])

    @property
    def stem(self) -> str | None:
        """The file's name before its last dot; `None` without a file.

        A name without a dot is its own stem.
        """
        if self.file is None:
            return None
        stem, dot, _ = self.file.rpartition(".")
        return stem if dot else self.file

    @property
    def extension(self) -> str | None:
        """The file's name from its last dot; `None` without a file or a dot."""
        if self.file is None or "." not in self.file:
            return None
        return self.file[self.file.rindex(".") :]

    def with_folder(self, name: str) -> Self:
        """Return the folder of this name in this folder.

        Parameters
        ----------
        name : str
            The folder's name, as it is on disk.

        Returns
        -------
        PathReference
            The folder reference, in NFC.

        Raises
        ------
        ValueError
            When this is no folder and not the root, or the name is empty,
            ``.``, ``..`` or holds ``/``.
        """
        name = self._checked_name("with_folder", name)
        return type(self)((*self.folders, name))

    def with_file(self, name: str) -> Self:
        """Return the file of this name in this folder.

        It parses nothing and checks no extension, so a sidecar doc gets a
        reference too. A hand-written object without a file gets its reference
        from `written_reference`.

        Parameters
        ----------
        name : str
            The file's name.

        Returns
        -------
        PathReference
            The file reference, in NFC.

        Raises
        ------
        ValueError
            When this is no folder and not the root, or the name is empty,
            ``.``, ``..`` or holds ``/``.
        """
        name = self._checked_name("with_file", name)
        return type(self)(self.folders, name)

    def _checked_name(self, method: str, name: str) -> str:
        if not self._is_folder:
            raise ValueError(f"{method}: {str(self)!r} is not a folder or the root")
        name = _nfc(name)
        if _bad_name(name):
            raise ValueError(f"{method}: {name!r} is not a name of a folder or file")
        return name

    def with_member(self, key: str, separator: str) -> Self:
        """Return the member of this file.

        Parameters
        ----------
        key : str
            The member key: one line, without white space at either end and
        without ``/`` at its end.
        separator : str
            The member separator of the file's file type; not empty.

        Returns
        -------
        PathReference
            The member reference, in NFC.

        Raises
        ------
        ValueError
            When this is no file, the separator is empty, or the key is empty,
            has white space at either end or a line break, or ends with ``/``.
        """
        if self.file is None or self.member is not None:
            raise ValueError(f"with_member: {str(self)!r} is not a file")
        if not separator:
            raise ValueError("with_member: the separator is empty")
        key = _nfc(key)
        if not is_member_key(key):
            raise ValueError(f"with_member: {key!r} is not a member key")
        return type(self)(self.folders, self.file, key, _nfc(separator))


ROOT = PathReference()
"""The reference of the project root, ``./``."""


def parse_reference(text: str, syntax: ReferenceSyntax) -> PathReference | None:
    """Return the reference that ``text`` is, or `None`.

    A rule about the text alone: it does not know which files exist. The text
    is split at ``/``; the first of these that applies decides:

    1. ``./`` is the root.
    2. A segment is the file's name, the first such from the left: the last
       segment, when an extension stands in it after at least one character
       and is followed by the end of the text, or by its separator and more;
       an earlier segment, when it ends with an extension, after at least one
       character, and the text after it starts with that extension's
       separator and goes on. The rest after the separator is the member key.
       A key does not end with ``/``, so step 2 does not apply to a text that
       ends with ``/``.
    3. A text that ends with ``/`` is a folder.
    4. A text whose segments each start with ``+``, are longer than one
       character and hold no ``.`` is a namespace reference.

    Parameters
    ----------
    text : str
        The text, normalized to NFC first.
    syntax : ReferenceSyntax
        The extensions and their member separators.

    Returns
    -------
    PathReference or None
        `None` when no step applies, a folder name is empty, ``.`` or ``..``,
        or the member key has white space at either end or a line break.
    """
    text = _nfc(text)
    if text == "./":
        return ROOT
    segments = text.split("/")
    # A member key does not end with "/", so such a text is no file or member.
    found = None if text.endswith("/") else _find_file(text, segments, syntax)
    if found is not None:
        reference = found
    elif text.endswith("/"):
        reference = PathReference(tuple(segments[:-1]))
    elif all(len(name) > 1 and name[0] == "+" and "." not in name for name in segments):
        return PathReference(tuple(segments), namespace=True)
    else:
        return None
    if any(_bad_name(name) for name in reference.folders):
        return None
    if reference.member is not None and not is_member_key(reference.member):
        return None
    return reference


def _find_file(
    text: str, segments: list[str], syntax: ReferenceSyntax
) -> PathReference | None:
    """Find the file of a reference's text: step 2 of `parse_reference`.

    The folder names and the member key are not checked here.
    """
    start = 0
    for index, segment in enumerate(segments[:-1]):
        rest = text[start + len(segment) :]
        for extension, separator in syntax.separators:
            if (
                len(segment) > len(extension)
                and segment.endswith(extension)
                and len(rest) > len(separator)
                and rest.startswith(separator)
            ):
                key = rest[len(separator) :]
                return PathReference(tuple(segments[:index]), segment, key, separator)
        start += len(segment) + 1
    last = segments[-1]
    folders = tuple(segments[:-1])
    for place in range(1, len(last)):
        for extension, separator in syntax.separators:
            if not last.startswith(extension, place):
                continue
            end = place + len(extension)
            rest = last[end:]
            if not rest:
                return PathReference(folders, last)
            if len(rest) > len(separator) and rest.startswith(separator):
                key = rest[len(separator) :]
                return PathReference(folders, last[:end], key, separator)
    return None


def resolve_relative(text: str, current_folder: PathReference) -> str | None:
    """Return the text of the reference that ``text`` means from a folder.

    Each ``./`` at the start is dropped, and each ``../`` at the start drops
    the last folder of ``current_folder``. The rest is appended as it is.
    ``.`` and ``..`` alone are read as ``./`` and ``../``.

    Parameters
    ----------
    text : str
        The text of a reference, maybe relative.
    current_folder : PathReference
        The project root or a folder.

    Returns
    -------
    str or None
        The text from the project root; `None` for an empty text and when a
        ``../`` goes above the project root.

    Raises
    ------
    ValueError
        When ``current_folder`` is no folder.
    """
    if not current_folder._is_folder:
        raise ValueError(f"resolve_relative: {str(current_folder)!r} is not a folder")
    if not text:
        return None
    if text in (".", ".."):
        text += "/"
    folders = list(current_folder.folders)
    while text.startswith(("./", "../")):
        if text.startswith("../"):
            if not folders:
                return None
            folders.pop()
        text = text.partition("/")[2]
    prefix = "".join(f"{name}/" for name in folders)
    return prefix + text or "./"


def namespace_reference(matlab_name: str) -> PathReference | None:
    """Return the reference of a namespace: ``a.b`` gives ``+a/+b``.

    Parameters
    ----------
    matlab_name : str
        The namespace's MATLAB name. Its identifiers are not checked.

    Returns
    -------
    PathReference or None
        `None` when a part of the name is empty or holds ``/``.
    """
    parts = _nfc(matlab_name).split(".")
    if any(not part or "/" in part for part in parts):
        return None
    return PathReference(tuple(f"+{part}" for part in parts), namespace=True)


def namespace_name(reference: PathReference) -> str | None:
    """Return the MATLAB name of a namespace reference: ``+a/+b`` gives ``a.b``.

    Parameters
    ----------
    reference : PathReference
        Any reference.

    Returns
    -------
    str or None
        `None` for a reference that is no namespace reference.
    """
    if not reference.namespace:
        return None
    return ".".join(name[1:] for name in reference.folders)


def written_reference(text: str, folder: PathReference) -> PathReference | None:
    """Return the reference of a hand-written object the project does not have.

    `resolve_relative` reads the ``./`` and ``../`` of ``text`` from
    ``folder``. The result is split at ``/``: each segment but the last is a
    folder and the last is the file. No extension is checked, since the object
    has no file.

    Parameters
    ----------
    text : str
        The name as the directive gives it, a quoted reference already read by
        `read_quoted`, in NFC.
    folder : PathReference
        The project root or a folder.

    Returns
    -------
    PathReference or None
        `None` when `resolve_relative` gives `None`, when the result ends with
        ``/``, and when a segment is empty, ``.`` or ``..``.

    Raises
    ------
    ValueError
        When ``folder`` is no folder.
    """
    resolved = resolve_relative(text, folder)
    if resolved is None or resolved.endswith("/"):
        return None
    *folders, file = resolved.split("/")
    if any(_bad_name(name) for name in (*folders, file)):
        return None
    reference = ROOT
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(file)


# --- Quoted references ------------------------------------------------------

QUOTE = '"'
"""The mark that starts and ends a quoted reference."""

_QUOTED = re.compile(r'"((?:""|[^"])*+)"')
_QUOTED_FIRST = ("!", "~", ".")
_QUOTED_ANYWHERE = frozenset('"()<>,')


def _needs_quotes(text: str) -> bool:
    """Whether a page that writes ``text`` as it is would read another text."""
    if not text or text == "./":
        return False
    if text.startswith(_QUOTED_FIRST):
        return True
    if any(name[:1].isspace() or name[-1:].isspace() for name in text.split("/")):
        return True
    if any(char.isspace() and char != " " for char in text):
        return True
    if "  " in text:
        return True
    return not _QUOTED_ANYWHERE.isdisjoint(text)


def quote(text: str) -> str:
    """Return ``text`` as a page writes it: as it is, or in double quotes.

    It quotes when a name in the text, a part between ``/``, has white space
    at its start or end; when the text has two white-space characters in a
    row or a white-space character other than U+0020 SPACE; or when it starts
    with ``!``, ``~`` or ``.``, or holds ``"``, ``(``, ``)``, ``<``, ``>`` or
    ``,``. ``./`` is never quoted. White
    space is every character for which `str.isspace` is true.

    Parameters
    ----------
    text : str
        The text of a reference.

    Returns
    -------
    str
        ``text``, or `QUOTE`, the text with each ``"`` written ``""``, and
        `QUOTE`.
    """
    if not _needs_quotes(text):
        return text
    escaped = text.replace(QUOTE, QUOTE * 2)
    return f"{QUOTE}{escaped}{QUOTE}"


def read_quoted(text: str) -> tuple[str, str] | None:
    """Read the quoted reference at the start of ``text``.

    The name is taken exactly: no white space is stripped, and no ``./``,
    ``../`` or ``()`` is read. The caller puts it in NFC.

    Parameters
    ----------
    text : str
        A text that may start with `QUOTE`.

    Returns
    -------
    tuple of (str, str) or None
        The name between the quotes, with each ``""`` read as one ``"``, and
        the text after the closing quote. `None` when the text does not start
        with `QUOTE`, the closing quote is missing, a line break comes before
        it or the name is empty.
    """
    match = _QUOTED.match(text)
    if match is None:
        return None
    name = match[1].replace(QUOTE * 2, QUOTE)
    if not name or name.splitlines() != [name]:
        return None
    return name, text[match.end() :]


# --- The folder layout ------------------------------------------------------


class FolderKind(Enum):
    """What a folder is, from its name."""

    NAMESPACE = "namespace"
    CLASS = "class"
    PRIVATE = "private"
    PLAIN = "plain"


_PREFIXES = {FolderKind.NAMESPACE: "+", FolderKind.CLASS: "@"}


@dataclass(frozen=True)
class PlacedFolder:
    """One folder of a `Placement`.

    Attributes
    ----------
    kind : FolderKind
        What the folder is.
    name : str
        Its name without its ``+`` or ``@``.
    """

    kind: FolderKind
    name: str

    @property
    def text(self) -> str:
        """The folder's name as it is on disk."""
        return _PREFIXES.get(self.kind, "") + self.name


@dataclass(frozen=True)
class Placement:
    """The folders from the project root to a file's folder, each with its kind.

    The project root is a plain folder and is not in `folders`.

    Attributes
    ----------
    folders : tuple of PlacedFolder
        The folders, from the project root down.
    """

    folders: tuple[PlacedFolder, ...] = ()

    @property
    def last(self) -> PlacedFolder | None:
        """The file's own folder; `None` at the project root."""
        return self.folders[-1] if self.folders else None

    @property
    def private(self) -> bool:
        """Whether one of the folders is a private folder."""
        return any(folder.kind is FolderKind.PRIVATE for folder in self.folders)

    @property
    def folder_in_private(self) -> bool:
        """Whether the file's own folder is a ``+`` or ``@`` folder in a private one.

        Also when it is in such a folder (``private/+a/@C/``). An ordinary
        folder in between ends the row: it can be on the search path.
        """
        return _in_private(self.folders, len(self.folders) - 1)


def _in_private(folders: tuple[PlacedFolder, ...], index: int) -> bool:
    """Whether the ``+`` or ``@`` folder at ``index`` is in a private folder.

    The row of ``+`` and ``@`` folders that ends with it stands directly in a
    private folder. False for a folder of another kind and for ``-1``, the root.
    """
    above = index
    while above >= 0 and folders[above].kind in _PREFIXES:
        above -= 1
    return 0 <= above < index and folders[above].kind is FolderKind.PRIVATE


def _placed(name: str) -> PlacedFolder:
    if name.startswith("+"):
        return PlacedFolder(FolderKind.NAMESPACE, name[1:])
    if name.startswith("@"):
        return PlacedFolder(FolderKind.CLASS, name[1:])
    if name == "private":
        return PlacedFolder(FolderKind.PRIVATE, name)
    return PlacedFolder(FolderKind.PLAIN, name)


def placement(reference: PathReference) -> Placement:
    """Return the folders of a reference, each with what it is.

    A name that starts with ``+`` is a namespace folder, one that starts with
    ``@`` a class folder, the name ``private`` a private folder, and any other
    a plain folder. The comparison is exact: ``Private`` is a plain folder.

    Parameters
    ----------
    reference : PathReference
        Any reference; the folders up to the folder of its file count.

    Returns
    -------
    Placement
        The folders from the project root.
    """
    return Placement(tuple(_placed(name) for name in reference.folders))


def _run(folders: tuple[PlacedFolder, ...], index: int) -> tuple[str, ...]:
    """Return the names of the run of the folder at ``index``.

    The run is the unbroken row of namespace folders that ends with the
    folder, or for a class folder right above it.
    """
    end = index + 1 if folders[index].kind is FolderKind.NAMESPACE else index
    start = end
    while start > 0 and folders[start - 1].kind is FolderKind.NAMESPACE:
        start -= 1
    return tuple(folder.name for folder in folders[start:end])


def _valid_run(run: tuple[str, ...], version: MatlabVersion) -> bool:
    """Whether a run is valid: an identifier and no keyword, then identifiers."""
    first, *others = run
    return _plain_identifier(first, version) and all(
        is_identifier(name, version) for name in others
    )


def _gives_names(
    folders: tuple[PlacedFolder, ...], index: int, version: MatlabVersion
) -> bool:
    """Whether the folder at ``index`` gives names (``-1`` is the root)."""
    if index < 0:
        return True
    folder = folders[index]
    class_above = any(above.kind is FolderKind.CLASS for above in folders[:index])
    if folder.kind is FolderKind.PLAIN:
        return not class_above or version.class_subfolders_callable
    if folder.kind is FolderKind.PRIVATE or class_above:
        return False
    if _in_private(folders, index):
        # MATLAB: tests/matlab_runs/matlab-checks-19.md, sections 3 and 3b.
        return False
    run = _run(folders, index)
    if folder.kind is FolderKind.CLASS and not _plain_identifier(folder.name, version):
        return False
    return not run or _valid_run(run, version)


def folder_namespace(placement: Placement, version: MatlabVersion) -> str | None:
    """Return the namespace that the last folder is a folder of.

    ``x/+a/+b/`` gives ``a.b``.

    Parameters
    ----------
    placement : Placement
        The folders of a folder.
    version : MatlabVersion
        The MATLAB version whose rules apply.

    Returns
    -------
    str or None
        The namespace's MATLAB name; `None` when the last folder is no
        namespace folder or gives no names.
    """
    folders = placement.folders
    index = len(folders) - 1
    if index < 0 or folders[index].kind is not FolderKind.NAMESPACE:
        return None
    if not _gives_names(folders, index, version):
        return None
    return ".".join(_run(folders, index))


def visible_from(reference: PathReference) -> PathReference:
    """Return the current folder from which the names of a folder are found.

    For a private folder it is the folder above. Otherwise it is the folders
    above the first class folder, without the namespace folders at their end.

    Parameters
    ----------
    reference : PathReference
        Any reference; its folder counts.

    Returns
    -------
    PathReference
        The project root or a folder.
    """
    names = reference.folders
    if names and names[-1] == "private":
        return PathReference(names[:-1])
    kinds = [_placed(name).kind for name in names]
    end = kinds.index(FolderKind.CLASS) if FolderKind.CLASS in kinds else len(kinds)
    while end > 0 and kinds[end - 1] is FolderKind.NAMESPACE:
        end -= 1
    return PathReference(names[:end])


# --- Names ------------------------------------------------------------------

_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

# MATLAB's iskeyword list, the same in every supported release.
_KEYWORDS = frozenset(
    (
        *("break", "case", "catch", "classdef", "continue", "else", "elseif", "end"),
        *("for", "function", "global", "if", "otherwise", "parfor", "persistent"),
        *("return", "spmd", "switch", "try", "while"),
    )
)


def is_identifier(name: str, version: MatlabVersion) -> bool:
    """Whether ``name`` is a MATLAB identifier at this version.

    An ASCII letter, then ASCII letters, digits and ``_``, at most
    ``version.name_length_max`` characters in all. A keyword is an identifier.

    Parameters
    ----------
    name : str
        The name.
    version : MatlabVersion
        The MATLAB version whose length limit applies.

    Returns
    -------
    bool
        Whether it is an identifier.
    """
    return (
        _IDENTIFIER.fullmatch(name) is not None and len(name) <= version.name_length_max
    )


# The list is the same at every supported version; `version` keeps the call the
# same for when a release changes it.
def is_keyword(name: str, version: MatlabVersion) -> bool:  # noqa: ARG001
    """Whether ``name`` is a MATLAB keyword at this version.

    Parameters
    ----------
    name : str
        The name.
    version : MatlabVersion
        The MATLAB version. The list is the same at every supported version.

    Returns
    -------
    bool
        Whether it is a keyword.
    """
    return name in _KEYWORDS


def _plain_identifier(name: str, version: MatlabVersion) -> bool:
    """Whether ``name`` is an identifier and no keyword."""
    return is_identifier(name, version) and not is_keyword(name, version)


class Definition(Enum):
    """What a file defines, as far as a naming rule depends on it.

    A file type gives it from the file's classification. It gives `None` for a
    file whose object type is none of these.
    """

    FUNCTION = "function"
    CLASS = "class"
    SCRIPT = "script"


def valid_stem(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> bool:
    """Whether MATLAB can call a file's own name, whatever the folders above it.

    The stem is an identifier. A keyword is accepted only for a function or a
    script directly in a namespace folder or a class folder, where a dot comes
    before the name. Whether the code declares that name, which MATLAB cannot
    parse, plays no part.

    Parameters
    ----------
    placement : Placement
        The folders of the file.
    stem : str
        The file's name without its extension.
    version : MatlabVersion
        The MATLAB version whose rules apply.
    defines : Definition or None, optional
        What the file defines.

    Returns
    -------
    bool
        Whether the name is valid there.
    """
    if not is_identifier(stem, version):
        return False
    if not is_keyword(stem, version):
        return True
    return (
        defines in (Definition.FUNCTION, Definition.SCRIPT)
        and placement.last is not None
        and placement.last.kind in _PREFIXES
    )


def matlab_name(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> str | None:
    """Return the MATLAB name of a file, or `None` when it is not callable.

    The name comes from the layout and from what the file defines. It does not
    know whether a class folder holds a ``classdef``.

    Parameters
    ----------
    placement : Placement
        The folders of the file.
    stem : str
        The file's name without its extension.
    version : MatlabVersion
        The MATLAB version whose rules apply.
    defines : Definition or None, optional
        What the file defines.

    Returns
    -------
    str or None
        The MATLAB name.
    """
    if not valid_stem(placement, stem, version, defines=defines):
        return None
    folders = placement.folders
    index = len(folders) - 1
    last = placement.last
    is_class = defines is Definition.CLASS
    if last is not None and last.kind is FolderKind.PRIVATE:
        # The folder above decides, as for the files directly in it.
        named = not is_class and _gives_names(folders, index - 1, version)
        return stem if named else None
    if not _gives_names(folders, index, version):
        return None
    if last is None or last.kind is FolderKind.PLAIN:
        class_above = any(above.kind is FolderKind.CLASS for above in folders)
        return None if is_class and class_above else stem
    run = _run(folders, index)
    if last.kind is FolderKind.NAMESPACE:
        return ".".join((*run, stem))
    qualified = ".".join((*run, last.name))
    if is_class:
        return qualified if stem == last.name else None
    if stem == last.name and not run:
        return stem
    return f"{qualified}.{stem}"


def _problem(name: str, version: MatlabVersion) -> str:
    """Say why ``name`` is no identifier, or is a keyword."""
    if _IDENTIFIER.fullmatch(name) is None:
        return "is not a valid MATLAB identifier"
    if len(name) > version.name_length_max:
        return f"is longer than {version.name_length_max} characters"
    return "is a MATLAB keyword"


def not_callable_reason(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> str | None:
    """Say why a file has no MATLAB name, in words for a warning.

    Parameters
    ----------
    placement : Placement
        The folders of the file.
    stem : str
        The file's name without its extension.
    version : MatlabVersion
        The MATLAB version whose rules apply.
    defines : Definition or None, optional
        What the file defines.

    Returns
    -------
    str or None
        The reason; `None` when the file is callable.
    """
    if matlab_name(placement, stem, version, defines=defines) is not None:
        return None
    last = placement.last
    is_class = defines is Definition.CLASS
    if is_class and last is not None and last.kind is FolderKind.PRIVATE:
        return "MATLAB allows no class in a private folder"
    if last is not None and placement.folder_in_private:
        return (
            f"{last.kind.value} folder {last.text} is in a private folder, where "
            "MATLAB finds none"
        )
    own_name = None
    if not valid_stem(placement, stem, version, defines=defines):
        own_name = f"its name {stem!r} {_problem(stem, version)}"
        if placement.private:
            # The file types warn about such a file for its own name alone.
            return own_name
    reason = _folder_reason(placement.folders, version, is_class=is_class)
    if reason is not None:
        return reason
    if (
        is_class
        and last is not None
        and last.kind is FolderKind.CLASS
        and stem != last.name
    ):
        return f"a class in {last.text} must be named {last.name}"
    # Without a wrong name, only a file of a private folder is left whose folder
    # above is a private folder, or is itself in one.
    return own_name or "MATLAB cannot form a name for it"


def _folder_reason(
    folders: tuple[PlacedFolder, ...], version: MatlabVersion, *, is_class: bool
) -> str | None:
    """Rules 1 to 3 of the reasons, tried on each folder in turn.

    The rules start after the last plain folder with no class folder above
    it, or at the project root: the folders above that one play no part in
    the file's name.
    """
    start = 0
    for index, folder in enumerate(folders):
        if folder.kind is FolderKind.CLASS:
            break
        if folder.kind is FolderKind.PLAIN:
            start = index + 1
    in_class = False
    for index, folder in enumerate(folders[start:], start):
        if folder.kind in _PREFIXES:
            if in_class:
                return (
                    f"{folder.kind.value} folder {folder.text} is inside a class folder"
                )
            first = (
                folder.kind is FolderKind.CLASS
                or index == 0
                or folders[index - 1].kind is not FolderKind.NAMESPACE
            )
            if not is_identifier(folder.name, version) or (
                first and is_keyword(folder.name, version)
            ):
                return f"folder name {folder.name!r} {_problem(folder.name, version)}"
            in_class = folder.kind is FolderKind.CLASS
        elif in_class and not (
            folder.kind is FolderKind.PRIVATE
            and folders[index - 1].kind is FolderKind.CLASS
        ):
            # The private folder of a class folder is no subfolder of it here.
            if is_class:
                return "classes in subfolders of a class folder are not callable"
            if not version.class_subfolders_callable:
                return (
                    "files in subfolders of a class folder are not callable "
                    f"since {_CLASS_SUBFOLDERS_CLOSED_FROM}"
                )
    return None


def member_name(matlab_name: str, key: str, separator: str) -> str:
    """Return the MATLAB name of a member: its file's name, separator and key.

    Parameters
    ----------
    matlab_name : str
        The MATLAB name of the member's file.
    key : str
        The member key.
    separator : str
        The member separator of the file's file type.

    Returns
    -------
    str
        The member's MATLAB name.
    """
    return f"{matlab_name}{separator}{key}"


# --- Anchors ----------------------------------------------------------------

ANCHOR_PREFIX = "mat-"
"""What every anchor starts with."""

_ANCHOR_KEPT = "-._!$&'()*+,;=:@/"


def anchor(reference: PathReference) -> str:
    """Return the anchor of a reference.

    `ANCHOR_PREFIX` and the text of the reference, in which every ASCII
    character other than letters, digits and ``- . _ ! $ & ' ( ) * + , ; = :
    @ /`` is written as ``~`` and two upper-case hex digits. Characters that
    are not ASCII are kept. ``~`` itself becomes ``~7E``, so the text can be
    read back.

    Parameters
    ----------
    reference : PathReference
        Any reference.

    Returns
    -------
    str
        The anchor: ``my folder/f.m`` gives ``mat-my~20folder/f.m``.
    """
    return ANCHOR_PREFIX + "".join(
        f"~{ord(char):02X}"
        if char.isascii() and not (char.isalnum() or char in _ANCHOR_KEPT)
        else char
        for char in str(reference)
    )
