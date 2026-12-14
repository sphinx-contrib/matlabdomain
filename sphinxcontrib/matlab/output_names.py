"""``output_names``: the names of what the package writes.

The names of API pages and the stable addresses ``mat/ref/...`` and
``mat/name/...``. Both are file names made from path references and MATLAB
names, which may hold any character, so both use one escape rule and one set
of rules for names that would collide in a folder. It is pure: it reads no
file and gives the same names on every system.
"""

import urllib.parse
from collections.abc import Collection, Iterable
from dataclasses import dataclass

from sphinxcontrib.matlab.naming import ROOT, PathReference

STABLE_FOLDER = "mat"
"""The folder of the stable addresses, below the HTML output folder."""

_SAFE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.+@-")
_DEVICES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"{name}{digit}" for name in ("COM", "LPT") for digit in range(10)}
)
_ESCAPE_LENGTH = 3  # "~XX"
_FOLDER = "folder"
_PAGE = "page"
_OWN_PAGE = "index"
_ROOT_PAGE = "root"
_GLOBAL_PAGE = "global"


# --- The escape rule --------------------------------------------------------


def _escape_char(char: str) -> str:
    """Return ``~XX`` for each byte of the UTF-8 form of ``char``.

    A lone surrogate, which a file name that is not UTF-8 gives on Linux, takes
    the bytes of ``surrogatepass``, so escaping it cannot fail.
    """
    return "".join(f"~{byte:02X}" for byte in char.encode("utf-8", "surrogatepass"))


def _escape_first(name: str) -> str:
    """Return ``name`` with its first character escaped."""
    return _escape_char(name[0]) + name[1:]


def _escape_segment(segment: str) -> str:
    """Return a segment escaped by steps 1 to 3 of the rules."""
    name = "".join(char if char in _SAFE else _escape_char(char) for char in segment)
    if name.partition(".")[0].upper() in _DEVICES:
        name = _escape_first(name)
    if name.endswith("."):
        name = name[:-1] + _escape_char(".")
    return name


def _escape_upper(name: str) -> str:
    """Return an escaped name with its upper-case ASCII letters escaped.

    The hex digits of an escape that is there already stay as they are.
    """
    parts = []
    start = 0
    while start < len(name):
        if name[start] == "~":
            parts.append(name[start : start + _ESCAPE_LENGTH])
            start += _ESCAPE_LENGTH
            continue
        char = name[start]
        parts.append(_escape_char(char) if "A" <= char <= "Z" else char)
        start += 1
    return "".join(parts)


# --- The sibling rules ------------------------------------------------------


@dataclass(frozen=True)
class Collision:
    """Names of one output folder that rule 5 or 6 of the sibling rules finds.

    Attributes
    ----------
    folder : str
        The output folder, ``""`` at the top.
    names : tuple of str
        The names as they are in the project, sorted; a folder's ends in
        ``/``. A single name is one that equals the file of its folder's
        own page.
    """

    folder: str
    names: tuple[str, ...]


@dataclass(frozen=True)
class _Entry:
    """Where an input goes: its folders and its page in the last of them.

    ``page`` is the last segment, or `None` for the own page of the folder.
    ``shown`` is the page's name as it is in the project.
    """

    folders: tuple[str, ...]
    page: str | None
    shown: str = ""


_Key = tuple[str, str]


def _entry(reference: PathReference) -> _Entry:
    """Return the folders and the last segment of a reference."""
    if reference.namespace:
        return _Entry(reference.folders[:-1], reference.folders[-1])
    if reference.file is None:
        return _Entry(reference.folders, None)
    if reference.member is None:
        return _Entry(reference.folders, reference.file)
    return _Entry(
        reference.folders, f"{reference.file}{reference.separator}{reference.member}"
    )


def _sibling_names(
    kids: Collection[_Key], suffix: str, own: str
) -> tuple[dict[_Key, str], list[list[_Key]]]:
    """Name the siblings of one output folder by rules 1 to 7.

    Parameters
    ----------
    kids : collection of (kind, segment)
        The folders and pages of the output folder.
    suffix : str
        The suffix of a page's file.
    own : str
        The file of the folder's own page.

    Returns
    -------
    tuple
        The name of each sibling, and the groups that rules 5 and 6 found.
    """
    names: dict[_Key, str] = {}
    for kind, segment in kids:
        name = _escape_segment(segment)
        if kind == _FOLDER and name.startswith("_"):
            name = _escape_first(name)
        names[kind, segment] = name

    def file_name(key: _Key) -> str:
        return names[key] + suffix if key[0] == _PAGE else names[key]

    groups: list[list[_Key]] = []
    page_files = {file_name(key): key for key in names if key[0] == _PAGE}
    for key in names:
        page = page_files.get(names[key]) if key[0] == _FOLDER else None
        if page is not None:
            groups.append([key, page])
            base, _, last = names[key].rpartition(".")
            names[key] = f"{base}{_escape_char('.')}{last}"

    own_lower = own.lower()
    by_lower: dict[str, list[_Key]] = {}
    for key in names:
        by_lower.setdefault(file_name(key).lower(), []).append(key)
    for lower, keys in by_lower.items():
        if len(keys) > 1 or lower == own_lower:
            for key in keys:
                names[key] = _escape_upper(names[key])
            groups.append(keys)
    for key in names:
        if file_name(key).lower() == own_lower:
            names[key] = _escape_first(names[key])
    return names, groups


class _Tree:
    """The names of a tree of output folders under the sibling rules."""

    def __init__(self, entries: Iterable[_Entry], suffix: str, top_page: str):
        kids: dict[tuple[str, ...], dict[_Key, set[str]]] = {}
        for entry in entries:
            for depth, folder in enumerate(entry.folders):
                parent = kids.setdefault(entry.folders[:depth], {})
                parent.setdefault((_FOLDER, folder), set()).add(f"{folder}/")
            if entry.page is not None:
                parent = kids.setdefault(entry.folders, {})
                parent.setdefault((_PAGE, entry.page), set()).add(
                    entry.shown or entry.page
                )
        self._names: dict[tuple[tuple[str, ...], str, str], str] = {}
        groups: list[tuple[tuple[str, ...], set[str]]] = []
        for parent, siblings in kids.items():
            own = (top_page if not parent else _OWN_PAGE) + suffix
            names, found = _sibling_names(siblings, suffix, own)
            self._names.update({(parent, *key): name for key, name in names.items()})
            groups.extend(
                (parent, set().union(*(siblings[key] for key in group)))
                for group in found
            )
        self.collisions = tuple(
            sorted(
                {
                    Collision("/".join(self.folder_path(parent)), tuple(sorted(shown)))
                    for parent, shown in groups
                },
                key=lambda collision: (collision.folder, collision.names),
            )
        )

    def folder_path(self, folders: tuple[str, ...]) -> list[str]:
        """Return the output names of the folders from the top."""
        return [
            self._names[folders[:depth], _FOLDER, folder]
            for depth, folder in enumerate(folders)
        ]

    def path(self, entry: _Entry, own: str = _OWN_PAGE) -> str:
        """Return the name of an entry's page, ``own`` for a folder's page."""
        leaf = (
            own if entry.page is None else self._names[entry.folders, _PAGE, entry.page]
        )
        return "/".join([*self.folder_path(entry.folders), leaf])


# --- API pages --------------------------------------------------------------


@dataclass(frozen=True)
class PageNames:
    """The names of API pages.

    Attributes
    ----------
    names : dict of PathReference to str
        The Sphinx document name of each reference: relative to the output
        folder, with ``/`` between parts and no suffix.
    collisions : tuple of Collision
        One for each group of names that rule 5 or 6 found, sorted.
    """

    names: dict[PathReference, str]
    collisions: tuple[Collision, ...]


def _sidecar_entry(sidecar: PathReference) -> _Entry:
    """Return a sidecar doc's page: ``guide.md`` is ``guide-md``."""
    stem = sidecar.stem or ""
    extension = sidecar.extension
    segment = stem if extension is None else f"{stem}-{extension[1:]}"
    return _Entry(sidecar.folders, segment, sidecar.file or segment)


def api_page_names(
    references: Iterable[PathReference],
    sidecars: Iterable[PathReference] = (),
    *,
    tocfile: str = "index",
) -> PageNames:
    """Return the names of pages that mirror the folder tree.

    A folder ``a/+p/`` is ``a/+p/index``, a file ``a/+p/Cls.m`` is
    ``a/+p/Cls.m`` and a sidecar doc ``a/guide.md`` is ``a/guide-md``. The
    root folder is ``root``.

    Parameters
    ----------
    references : iterable of PathReference
        The folders and files that get a page; all of one call at once.
    sidecars : iterable of PathReference
        The sidecar docs that get a page.
    tocfile : str
        The name of the own page of the output folder at the top.

    Returns
    -------
    PageNames
        The name of each reference and sidecar doc, and the collisions.
    """
    entries = {reference: _entry(reference) for reference in references}
    entries.update({sidecar: _sidecar_entry(sidecar) for sidecar in sidecars})
    root = entries.pop(ROOT, None)
    tree = _Tree(entries.values(), ".rst", tocfile)
    names = {reference: tree.path(entry) for reference, entry in entries.items()}
    if root is not None:
        is_root = tocfile.lower() == _ROOT_PAGE
        names[ROOT] = _escape_first(_ROOT_PAGE) if is_root else _ROOT_PAGE
    return PageNames(names, tree.collisions)


def namespace_page_names(
    namespaces: Iterable[str | None],
    *,
    tocfile: str = "index",
    taken: Collection[str] = (),
) -> dict[str | None, str]:
    """Return the names of the pages of namespace grouping.

    Parameters
    ----------
    namespaces : iterable of str or None
        The namespaces' MATLAB names; `None` is the global namespace.
    tocfile : str
        The name of the own page of the output folder.
    taken : collection of str
        The lower-case names of the other pages at the top.

    Returns
    -------
    dict of str or None to str
        The name of each namespace's page: ``global`` for the global
        namespace, ``a.b`` for the namespace ``a.b``.
    """
    escaped = {
        namespace: _GLOBAL_PAGE if namespace is None else _escape_segment(namespace)
        for namespace in namespaces
    }
    by_lower: dict[str, list[str | None]] = {}
    for namespace, name in escaped.items():
        by_lower.setdefault(name.lower(), []).append(namespace)
    reserved = {tocfile.lower(), *(name.lower() for name in taken)}
    names = {}
    for group in by_lower.values():
        for namespace in group:
            name = escaped[namespace]
            if len(group) > 1:
                name = _escape_upper(name)
            names[namespace] = _escape_first(name) if name.lower() in reserved else name
    return names


def ranged_page_name(name: str, number: int) -> str:
    """Return the name of page ``number`` of a split page.

    Parameters
    ----------
    name : str
        The name of the first page.
    number : int
        The page's number, 1 or more.

    Returns
    -------
    str
        ``name`` for page 1, ``<name>-<number>`` from page 2 on.
    """
    return name if number == 1 else f"{name}-{number}"


# --- Stable addresses -------------------------------------------------------


def ref_addresses(references: Iterable[PathReference]) -> dict[PathReference, str]:
    """Return the address file of each reference, below the HTML output.

    Parameters
    ----------
    references : iterable of PathReference
        Every reference of the build that gets an address; every caller passes
        the same set.

    Returns
    -------
    dict of PathReference to str
        ``mat/ref/<folders>/<last segment>.html``; a folder's is
        ``mat/ref/<folders>/index.html``.
    """
    entries = {reference: _entry(reference) for reference in references}
    tree = _Tree(entries.values(), ".html", _OWN_PAGE)
    return {
        reference: f"{STABLE_FOLDER}/ref/{tree.path(entry)}.html"
        for reference, entry in entries.items()
    }


def name_addresses(names: Iterable[str]) -> dict[str, str]:
    """Return the address file of each MATLAB name, below the HTML output.

    Parameters
    ----------
    names : iterable of str
        Every MATLAB name of the build that gets an address; every caller
        passes the same set.

    Returns
    -------
    dict of str to str
        ``mat/name/<name>.html``, the name escaped as one segment.
    """
    entries = {name: _Entry((), name) for name in names}
    tree = _Tree(entries.values(), ".html", _OWN_PAGE)
    return {
        name: f"{STABLE_FOLDER}/name/{tree.path(entry)}.html"
        for name, entry in entries.items()
    }


def address_uri(address: str) -> str:
    """Return an address as a relative URL: ``+`` and ``@`` are quoted.

    Parameters
    ----------
    address : str
        An address of `ref_addresses` or `name_addresses`.

    Returns
    -------
    str
        ``urllib.parse.quote(address)``.
    """
    return urllib.parse.quote(address)


def is_name_address(uri: str) -> bool:
    """Return whether a URL is the address of a MATLAB name.

    Parameters
    ----------
    uri : str
        A URL, absolute or relative, as an inventory holds it.

    Returns
    -------
    bool
        True when the URL's path, with a ``/`` put in front, holds
        ``/mat/name/``.
    """
    path = "/" + urllib.parse.urlsplit(uri).path
    return f"/{STABLE_FOLDER}/name/" in path
