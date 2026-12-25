"""``naming``: every naming rule of the package, written once.

The syntax of a path reference, where a path in a signature ends, how the
folder layout gives a file its MATLAB name, when a file is not callable and
why, identifiers and keywords, what changes with the MATLAB version, and the
anchor of a reference. It is pure functions and frozen dataclasses over text: it reads
no file, knows no project and names no file type. The extensions and their
member separators arrive as a `ReferenceSyntax`.
"""

import re
import unicodedata
from collections.abc import Iterator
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


def is_method_file_key(stem: str) -> bool:
    """Return whether the stem of a file in a class folder can be a member key.

    One that holds ``@`` cannot: ``/@C/C.m.area@b`` is an inherited ``area``.

    Parameters
    ----------
    stem : str
        The file's name without its extension.

    Returns
    -------
    bool
        Whether the file can be a method of the class.
    """
    return is_member_key(stem) and "@" not in stem


@dataclass(frozen=True)
class PathReference:
    """The identity of an object: its path from the project root.

    A reference is the project root, a folder, a file, a member of a file, a
    namespace or an object without a file. Other modules make one with
    `parse_reference`, `namespace_reference`, `name_reference`, `ROOT` and the
    ``with_`` methods, which normalize the text to NFC, and never with the
    constructor.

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
    declared_by : str or None
        For the inherited one of a property and a method of one name, the
        MATLAB name of the class that declares it: ``/Sub.m.level@Base``, as
        MATLAB code writes a superclass's method. `None` for any other.
    namespace : bool
        Whether this is a namespace reference: the ``+`` folder names of the
        namespace's MATLAB name.
    name : str or None
        The MATLAB name of an object without a file, which has no path.
    """

    folders: tuple[str, ...] = ()
    file: str | None = None
    member: str | None = None
    separator: str = ""
    declared_by: str | None = None
    namespace: bool = False
    name: str | None = None

    def __str__(self) -> str:
        """Return the text of the reference, the identity of the object."""
        if self.name is not None:
            return self.name
        if self.namespace:
            return "/" + "/".join(self.folders)
        folder = "".join(f"/{name}" for name in self.folders) + "/"
        if self.file is None:
            return folder
        return f"{folder}{self.file}{self.member_text}"

    @property
    def member_text(self) -> str:
        """What follows the file in the text of a member; empty for any other."""
        if self.member is None:
            return ""
        declared_by = "" if self.declared_by is None else f"@{self.declared_by}"
        return f"{self.separator}{self.member}{declared_by}"

    @property
    def is_folder(self) -> bool:
        """Whether this is the project root or a folder."""
        return self.file is None and not self.namespace and self.name is None

    @property
    def folder(self) -> Self:
        """The folder of a file or member; any other reference itself."""
        if self.file is None:
            return self
        return type(self)(self.folders)

    @property
    def parent(self) -> Self | None:
        """One step up: a member's file, a file's folder, the folder above.

        `None` for the project root, a namespace reference and an object
        without a file.
        """
        if self.member is not None:
            return type(self)(self.folders, self.file)
        if self.file is not None:
            return type(self)(self.folders)
        if not self.is_folder or not self.folders:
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
        reference too.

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
        if not self.is_folder:
            raise ValueError(f"{method}: {str(self)!r} is not a folder or the root")
        name = _nfc(name)
        if _bad_name(name):
            raise ValueError(f"{method}: {name!r} is not a name of a folder or file")
        return name

    def with_member(
        self, key: str, separator: str, declared_by: str | None = None
    ) -> Self:
        """Return the member of this file or of this object without a file.

        Parameters
        ----------
        key : str
            The member key: one line, without white space at either end and
            without ``/`` at its end.
        separator : str
            The member separator of the file's file type; not empty.
        declared_by : str, optional
            The class that declares the inherited one of a property and a
            method of one name. A ``key`` that holds it after ``@`` is read as
            `parse_reference` reads one.

        Returns
        -------
        PathReference
            The member reference, in NFC. A member of an object without a
            file is one too: its name is that object's, the separator and the
            key.

        Raises
        ------
        ValueError
            When this is neither, the separator is empty, or the key is empty,
            has white space at either end or a line break, or ends with ``/``.
        """
        if self.name is None and (self.file is None or self.member is not None):
            raise ValueError(f"with_member: {str(self)!r} is not a file")
        if not separator:
            raise ValueError("with_member: the separator is empty")
        key = _nfc(key)
        if not is_member_key(key):
            raise ValueError(f"with_member: {key!r} is not a member key")
        separator = _nfc(separator)
        if self.name is not None:
            return type(self)(name=f"{self.name}{separator}{key}")
        if declared_by is None:
            key, declared_by = _split_key(key, separator)
        else:
            declared_by = _nfc(declared_by)
        return type(self)(self.folders, self.file, key, separator, declared_by)


ROOT = PathReference()
"""The reference of the project root, ``/``."""

_PATH_STARTS = ("/", "./", "../")


def is_path(text: str) -> bool:
    """Return whether a page writes a path with ``text``, and no MATLAB name.

    Parameters
    ----------
    text : str
        The text of a role or a directive.

    Returns
    -------
    bool
        Whether it starts with ``/``, ``./`` or ``../``. A MATLAB name never
        does.
    """
    return text.startswith(_PATH_STARTS)


def _file_parts(text: str, syntax: ReferenceSyntax) -> Iterator[tuple[int, str]]:
    """Yield the end and the member separator of each start that ends in an extension.

    From the left. At least one character of the file's name stands before the
    extension.
    """
    for place in range(1, len(text)):
        if text[place - 1] == "/":
            continue
        for extension, separator in syntax.separators:
            if text.startswith(extension, place):
                yield place + len(extension), separator


def parse_reference(text: str, syntax: ReferenceSyntax) -> PathReference | None:
    """Return the reference that ``text`` is as a whole, or `None`.

    A rule about the text alone: it does not know which files exist. The text
    starts with ``/``. The first of these that applies decides:

    1. A text that ends with ``/`` is a folder; ``/`` is the root.
    2. The file is the shortest start of the text that ends in an extension,
       after at least one character of the file's name, and is followed by the
       end of the text, or by the extension's separator and a member key to
       the end. The key holds no ``/``, no ``(`` and no white space; after a
       separator that starts with ``/`` it is any member key. After any other,
       what follows an ``@`` in it is the class that declares the member.
    3. A text whose names between ``/`` each start with ``+``, are longer than
       one character and hold no ``.`` is a namespace reference.

    Parameters
    ----------
    text : str
        The text, normalized to NFC first.
    syntax : ReferenceSyntax
        The extensions and their member separators.

    Returns
    -------
    PathReference or None
        `None` when no step applies, and when a name of a folder is empty,
        ``.`` or ``..``.
    """
    text = _nfc(text)
    if not text.startswith("/"):
        return None
    if text == "/":
        return ROOT
    if text.endswith("/"):
        return _checked(PathReference(tuple(text[1:-1].split("/"))))
    for end, separator in _file_parts(text, syntax):
        *folders, file = text[1:end].split("/")
        if end == len(text):
            return _checked(PathReference(tuple(folders), file))
        key = _whole_key(text[end:], separator)
        if key is not None:
            key, declared_by = _split_key(key, separator)
            return _checked(
                PathReference(tuple(folders), file, key, separator, declared_by)
            )
    names = tuple(text[1:].split("/"))
    if all(len(name) > 1 and name[0] == "+" and "." not in name for name in names):
        return PathReference(names, namespace=True)
    return None


def _checked(reference: PathReference) -> PathReference | None:
    """Return the reference; `None` when a folder name is none."""
    return None if any(_bad_name(name) for name in reference.folders) else reference


def _split_key(key: str, separator: str) -> tuple[str, str | None]:
    """Return the key before ``@``, and the class that declares the member."""
    name, _at, declared_by = key.partition("@")
    if separator.startswith("/") or not name or not declared_by:
        return key, None
    return name, declared_by


_KEY = re.compile(r"[^(/\s]+")


def _whole_key(rest: str, separator: str) -> str | None:
    """Return the member key when ``rest`` is the separator and a key."""
    if not rest.startswith(separator):
        return None
    key = rest[len(separator) :]
    if separator.startswith("/"):
        return key if is_member_key(key) else None
    return key if _KEY.fullmatch(key) else None


_AFTER_PATH = re.compile(r"\s*\Z|\(|\s+(?:\(|->)")
"""What follows a path in a signature: the end, arguments or a result."""


def split_path(text: str, syntax: ReferenceSyntax) -> tuple[str, str] | None:
    """Split a signature that starts with the path of a file or a member.

    ``/tools/f.m(x) -> y`` gives ``/tools/f.m`` and ``(x) -> y``. The path is
    the shortest start of the text that ends in an extension, after at least
    one character of the file's name, or in the extension's separator and a
    member key, and that is followed by the end, by ``(``, or by white space
    and then ``(`` or ``->``. Other white space belongs to a name:
    ``/a.m old/f.m`` is one path.

    Parameters
    ----------
    text : str
        A text for which `is_path` is true.
    syntax : ReferenceSyntax
        The extensions and their member separators.

    Returns
    -------
    tuple of (str, str) or None
        The path, and the rest with its white space. `None` when the text has
        no such start: the path of a folder or a namespace, or no path.
    """
    for end, separator in _file_parts(text, syntax):
        if _AFTER_PATH.match(text, end):
            return text[:end], text[end:]
        if not text.startswith(separator, end):
            continue
        start = end + len(separator)
        if separator.startswith("/"):
            ends = range(start + 1, len(text) + 1)
        else:
            key = _KEY.match(text, start)
            ends = range(0) if key is None else range(key.end(), key.end() + 1)
        for place in ends:
            if _AFTER_PATH.match(text, place) and is_member_key(text[start:place]):
                return text[:place], text[place:]
    return None


def resolve_relative(text: str, current_folder: PathReference) -> str | None:
    """Return the path from the project root that a page means with ``text``.

    A path that starts with ``/`` is returned as it is. Each ``./`` at the
    start of another is dropped, each ``../`` at its start drops the last
    folder of ``current_folder``, and the rest is appended as it is.

    Parameters
    ----------
    text : str
        The text a page writes.
    current_folder : PathReference
        The project root or a folder.

    Returns
    -------
    str or None
        The path, which starts with ``/``. `None` when the text is no path
        (`is_path`), and when a ``../`` goes above the project root.

    Raises
    ------
    ValueError
        When ``current_folder`` is no folder.
    """
    if not current_folder.is_folder:
        raise ValueError(f"resolve_relative: {str(current_folder)!r} is not a folder")
    if text.startswith("/"):
        return text
    if not is_path(text):
        return None
    folder: PathReference | None = current_folder
    while folder is not None and text.startswith(_PATH_STARTS[1:]):
        if text.startswith("../"):
            folder = folder.parent
        text = text.partition("/")[2]
    return None if folder is None else f"{folder}{text}"


def namespace_reference(matlab_name: str) -> PathReference | None:
    """Return the reference of a namespace: ``a.b`` gives ``/+a/+b``.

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
    """Return the MATLAB name of a namespace reference: ``/+a/+b`` gives ``a.b``.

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


def name_reference(matlab_name: str) -> PathReference | None:
    """Return the reference of an object without a file: its MATLAB name.

    Parameters
    ----------
    matlab_name : str
        The name, normalized to NFC first. Its identifiers are not checked.

    Returns
    -------
    PathReference or None
        `None` for a text that is empty, starts with ``.``, holds ``/`` or a
        line break, or has white space at either end.
    """
    name = _nfc(matlab_name)
    if name.startswith(".") or "/" in name or not is_member_key(name):
        return None
    return PathReference(name=name)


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


def _in_private(folders: tuple[PlacedFolder, ...], index: int) -> bool:
    """Whether the ``+`` or ``@`` folder at ``index`` is in a private folder.

    The row of ``+`` and ``@`` folders that ends with it stands directly in a
    private folder. An ordinary folder in between ends the row: it can be on
    the search path. False for a folder of another kind and for ``-1``, the root.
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
        # MATLAB: tests/matlab_runs/matlab-checks-19.md, sections 3 to 3c.
        return False
    run = _run(folders, index)
    if folder.kind is FolderKind.CLASS and not _plain_identifier(folder.name, version):
        return False
    return not run or _valid_run(run, version)


def folder_namespace(placement: Placement, version: MatlabVersion) -> str | None:
    """Return the namespace that the last folder is a folder of.

    ``/x/+a/+b/`` gives ``a.b``.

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


def bringing_folder(reference: PathReference) -> PathReference:
    """Return the folder that brings a folder's files when a list names it.

    It is the folder without the namespace, class and private folders at its
    end: MATLAB's search path holds plain folders only, and each of them
    brings what is in the ``+``, ``@`` and ``private`` folders below it.

    Parameters
    ----------
    reference : PathReference
        Any reference; its folder counts.

    Returns
    -------
    PathReference
        The project root or a plain folder.
    """
    names = reference.folders
    end = len(names)
    while end > 0 and _placed(names[end - 1]).kind is not FolderKind.PLAIN:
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
    reason = _hidden_reason(placement.folders) or _folder_reason(
        placement.folders, version, is_class=is_class
    )
    if reason is not None:
        return reason
    if (
        is_class
        and last is not None
        and last.kind is FolderKind.CLASS
        and stem != last.name
    ):
        return f"a class in {last.text} must be named {last.name}"
    # Every place that gives no name has a reason above.
    return f"its name {stem!r} {_problem(stem, version)}"


def _hidden_reason(folders: tuple[PlacedFolder, ...]) -> str | None:
    """Say which folder MATLAB does not find because it is in a private folder.

    It is the file's own folder, or for a file of a private folder the folder
    above: tests/matlab_runs/matlab-checks-19.md, sections 3 to 3c.
    """
    index = len(folders) - 1
    if index > 0 and folders[index].kind is FolderKind.PRIVATE:
        index -= 1
        if folders[index].kind is FolderKind.PRIVATE:
            return "MATLAB finds no private folder in a private folder"
    if not _in_private(folders, index):
        return None
    folder = folders[index]
    return (
        f"{folder.kind.value} folder {folder.text} is in a private folder, where "
        "MATLAB finds none"
    )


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

_SIDECAR_PREFIX = f"{ANCHOR_PREFIX}sidecar-"

_ANCHOR_KEPT = "-._!$&'()*+,;=:@/"


def _escaped(reference: PathReference) -> str:
    return "".join(
        f"~{ord(char):02X}"
        if char.isascii() and not (char.isalnum() or char in _ANCHOR_KEPT)
        else char
        for char in str(reference)
    )


def anchor(reference: PathReference) -> str:
    """Return the anchor of an object.

    `ANCHOR_PREFIX` and the text of the reference, in which every ASCII
    character other than letters, digits and ``- . _ ! $ & ' ( ) * + , ; = :
    @ /`` is written as ``~`` and two upper-case hex digits. Characters that
    are not ASCII are kept. ``~`` itself becomes ``~7E``, so the text can be
    read back.

    Parameters
    ----------
    reference : PathReference
        Any reference of an object.

    Returns
    -------
    str
        The anchor: ``/my folder/f.m`` gives ``mat-/my~20folder/f.m``.
    """
    return ANCHOR_PREFIX + _escaped(reference)


def sidecar_anchor(reference: PathReference) -> str:
    """Return the anchor of a sidecar doc.

    It is not `anchor`: the sidecar doc ``/Cls.m.md`` and the member ``md`` of
    ``/Cls.m`` have one text and can stand on one page.

    Parameters
    ----------
    reference : PathReference
        The reference of the sidecar doc.

    Returns
    -------
    str
        ``mat-sidecar-`` and the text, escaped as `anchor` does:
        ``/util/notes.md`` gives ``mat-sidecar-/util/notes.md``.
    """
    return _SIDECAR_PREFIX + _escaped(reference)
