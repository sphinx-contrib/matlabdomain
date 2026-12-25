"""``output_names``: the names of what the package writes.

The names of API pages and the stable addresses ``mat/ref/...`` and
``mat/name/...``. Both are file names made from path references and MATLAB
names, which may hold any character, so both use one escape rule and one set
of rules for names that would collide in a folder. It is pure: it reads no
file and gives the same names on every system.
"""

import hashlib
import urllib.parse
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass
from typing import TypeVar

from sphinxcontrib.matlab.naming import ROOT, PathReference

STABLE_FOLDER = "mat"
"""The folder of the stable addresses, below the HTML output folder."""

_SAFE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.+@-")
_DEVICES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"{name}{digit}" for name in ("COM", "LPT") for digit in range(10)}
)
_ESCAPE_LENGTH = 3  # "~XX"
_LONGEST = 180  # the longest segment that rule 8 leaves as it is
_KEPT = 160  # the characters that rule 8 keeps of a longer one
_SHORT_DIGITS = 16  # the hex digits of a shortened segment's hash
_FULL_DIGITS = 64  # ... where 16 would leave it equal to a sibling
_PAGE_SUFFIXES = (".rst", ".md")
"""The suffixes of a source page, which a toctree drops from an entry."""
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
    """Return ``name`` with its first character outside an escape escaped.

    The escapes ``~XX`` at its start stay, since escaping the ``~`` of one
    would give the escape of a ``~`` that the text has. In a name made only
    of escapes, the ``~`` of the first one is escaped.
    """
    start = 0
    while name.startswith("~", start):
        start += _ESCAPE_LENGTH
    if start >= len(name):
        start = 0
    return name[:start] + _escape_char(name[start]) + name[start + 1 :]


def _is_device(name: str) -> bool:
    """Return whether a name up to its first ``.`` is a Windows device name."""
    return name.partition(".")[0].upper() in _DEVICES


def _escape_segment(segment: str, suffix: str = "") -> str:
    """Return a segment escaped by steps 1 to 3 of the rules.

    Step 2 tests the segment alone and with ``suffix``, the suffix of its
    file, after it, since a suffix without a ``.`` joins the segment.
    """
    name = "".join(char if char in _SAFE else _escape_char(char) for char in segment)
    if _is_device(name) or _is_device(name + suffix):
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


def _is_page_or_split(name: str, page: str) -> bool:
    """Return whether ``name`` is ``page`` or the name of a ranged page of it.

    That is ``page``, ``-`` and a number of 1 or more without a leading zero,
    as `ranged_page_name` makes it.
    """
    head, dash, number = name.rpartition("-")
    is_number = number.isascii() and number.isdigit() and not number.startswith("0")
    return name == page or (bool(dash) and head == page and is_number)


def _cut(name: str, digits: int) -> str:
    """Return a long name shortened by rule 8, with ``digits`` of its hash.

    It keeps the first 160 characters, or 158 or 159 where the 160th would
    end inside an escape ``~XX``. Every ``~`` that rules 1 to 7 write starts
    an escape, so a ``~`` at either place starts the escape that would be
    split.
    """
    split = name.find("~", _KEPT - _ESCAPE_LENGTH + 1, _KEPT)
    kept = name[: _KEPT if split < 0 else split]
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest().upper()
    return f"{kept}~~{digest[:digits]}"


def _shortened(names: Sequence[str], suffixes: Sequence[str]) -> list[str]:
    """Return the names of one folder with rule 8 applied to the long ones.

    Parameters
    ----------
    names : sequence of str
        The siblings' names as rules 1 to 7 left them.
    suffixes : sequence of str
        The suffix of each sibling's file-system name, ``""`` for a folder.

    Returns
    -------
    list of str
        The names in the same order. A long one gets 16 hex digits of its
        hash, or all 64 where its file-system name would still equal another
        in lower case.
    """
    short = [
        _cut(name, _SHORT_DIGITS) if len(name) > _LONGEST else name for name in names
    ]
    count: dict[str, int] = {}
    for name, suffix in zip(short, suffixes, strict=True):
        lower = (name + suffix).lower()
        count[lower] = count.get(lower, 0) + 1
    # All 64 digits are taken only when two long siblings that rules 1 to 7
    # keep apart share the first 16 hex digits (64 bits) of their SHA-256. No
    # test can make such a pair without faking hashlib, so none runs this.
    return [
        _cut(name, _FULL_DIGITS)
        if len(name) > _LONGEST and count[(cut + suffix).lower()] > 1
        else cut
        for name, cut, suffix in zip(names, short, suffixes, strict=True)
    ]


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
_Address = TypeVar("_Address", PathReference, str)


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
    kids: Collection[_Key], suffix: str, own: str, *, twins: bool
) -> tuple[dict[_Key, str], list[list[_Key]]]:
    """Name the siblings of one output folder by rules 1 to 8.

    Parameters
    ----------
    kids : collection of (kind, segment)
        The folders and pages of the output folder.
    suffix : str
        The suffix of a page's file.
    own : str
        The name of the folder's own page, without the suffix.
    twins : bool
        Keep case twins as they are: rule 5 does not run, as for stable
        addresses.

    Returns
    -------
    tuple
        The name of each sibling, and the groups that rules 5 and 6 found.
    """
    names: dict[_Key, str] = {}
    for kind, segment in kids:
        if kind == _PAGE:
            names[kind, segment] = _escape_segment(segment, suffix)
            continue
        name = _escape_segment(segment)
        names[kind, segment] = _escape_first(name) if name.startswith("_") else name

    def file_name(key: _Key) -> str:
        return names[key] + suffix if key[0] == _PAGE else names[key]

    groups: list[list[_Key]] = []
    own_lower = (own + suffix).lower()
    by_lower: dict[str, list[_Key]] = {}
    for key in names:
        by_lower.setdefault(file_name(key).lower(), []).append(key)
    for lower, keys in by_lower.items():
        if not twins and (len(keys) > 1 or lower == own_lower):
            for key in keys:
                names[key] = _escape_upper(names[key])
            groups.append(keys)

    # Rule 6 compares in lower case, as a file system that ignores case
    # would. After rule 5 that is the same as comparing the names as they are.
    page_files = {file_name(key).lower(): key for key in names if key[0] == _PAGE}
    for key in names:
        page = page_files.get(names[key].lower()) if key[0] == _FOLDER else None
        if page is not None:
            groups.append([key, page])
            base, dot, last = names[key].rpartition(".")
            names[key] = (
                f"{base}{_escape_char('.')}{last}" if dot else _escape_first(last)
            )
    keys = list(names)
    suffixes = [suffix if key[0] == _PAGE else "" for key in keys]

    def shortened() -> dict[_Key, str]:
        short = _shortened([names[key] for key in keys], suffixes)
        return dict(zip(keys, short, strict=True))

    # Rule 7 tests the file as rule 8 leaves it, since that is the file
    # written: a long name is never the own page's, but its shortened form
    # can be. It escapes the name before the cut, which rule 8 then cuts anew.
    suffix_lower = suffix.lower()
    short = shortened()
    for key, key_suffix in zip(keys, suffixes, strict=True):
        lower = (short[key] + key_suffix).lower()
        page = lower[: len(lower) - len(suffix_lower)]
        if lower.endswith(suffix_lower) and _is_page_or_split(page, own.lower()):
            names[key] = _escape_first(names[key])
    return shortened(), groups


class _Tree:
    """The names of a tree of output folders under the sibling rules."""

    def __init__(
        self,
        entries: Iterable[_Entry],
        suffix: str,
        top_page: str,
        *,
        twins: bool = False,
    ):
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
            own = top_page if not parent else _OWN_PAGE
            names, found = _sibling_names(siblings, suffix, own, twins=twins)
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


def is_page_name(name: str) -> bool:
    """Return whether a name can be that of an API page as it is written.

    Parameters
    ----------
    name : str
        The name, one segment without a suffix.

    Returns
    -------
    bool
        `True` when rules 1 to 3 and 8 leave the name as it is, and it does
        not end in ``.rst`` or ``.md``, in any letter case, which a toctree
        would drop.
    """
    return (
        0 < len(name) <= _LONGEST
        and _escape_segment(name) == name
        and not name.lower().endswith(_PAGE_SUFFIXES)
    )


def _toctree_entry(name: str) -> str:
    """Return the name of a namespace's page as a toctree reads it.

    Sphinx's toctree takes the entry ``self`` for the page it stands on, and
    drops a source suffix at the end of an entry. Such a name gets the
    character escaped that makes it one.
    """
    if name == "self":
        return _escape_first(name)
    if name.lower().endswith(_PAGE_SUFFIXES):
        base, _, last = name.rpartition(".")
        return f"{base}{_escape_char('.')}{last}"
    return name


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
        is_root = _is_page_or_split(tocfile.lower(), _ROOT_PAGE)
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
        namespace, ``a.b`` for the namespace ``a.b``. A name longer than
        180 characters is shortened by rule 8.
    """
    escaped = {
        namespace: (
            _GLOBAL_PAGE
            if namespace is None
            else _toctree_entry(_escape_segment(namespace))
        )
        for namespace in namespaces
    }
    by_lower: dict[str, list[str | None]] = {}
    for namespace, name in escaped.items():
        by_lower.setdefault(name.lower(), []).append(namespace)
    reserved = {name.lower() for name in taken}
    toc = tocfile.lower()
    names = {}
    for group in by_lower.values():
        for namespace in group:
            name = escaped[namespace]
            names[namespace] = _escape_upper(name) if len(group) > 1 else name
    keys = list(names)

    def shortened() -> dict[str | None, str]:
        short = _shortened([names[key] for key in keys], [""] * len(keys))
        return dict(zip(keys, short, strict=True))

    def is_reserved(name: str) -> bool:
        lower = name.lower()
        return lower in reserved or _is_page_or_split(toc, lower)

    # The reservations test a name as rule 8 leaves it, as `taken` holds them,
    # and test it again after each escape, which can land on the other one.
    # Each escape gives a new name, so the loop ends.
    short = shortened()
    while clashes := [key for key in keys if is_reserved(short[key])]:
        for key in clashes:
            names[key] = _escape_first(names[key])
        short = shortened()
    return short


def ranged_page_name(name: str, number: int) -> str:
    """Return the name of a ranged page.

    Parameters
    ----------
    name : str
        The name of the overview page.
    number : int
        The page's number, 1 or more.

    Returns
    -------
    str
        ``<name>-<number>``.
    """
    return f"{name}-{number}"


# --- Stable addresses -------------------------------------------------------


def _merged_twins(
    addresses: dict[_Address, str],
    suffix: str,
    folds_case: Callable[[str], bool] | None,
) -> dict[_Address, str]:
    """Return the addresses with the case twins of a folder that folds case merged.

    Case twins are the folders, or the files, of one output folder whose
    names are equal in lower case. Where ``folds_case`` says that their
    output folder takes them as one, each gets the first of their spellings
    in sorted order. The folders are merged first, from the top, so that the
    files of two twin folders are compared in the one folder they share.
    """
    if folds_case is None:
        return addresses
    answers: dict[str, bool] = {}
    spelled = {"": ""}  # a folder as the rules name it, and as it is written

    def respell(paths: Iterable[str], file_suffix: str) -> dict[str, str]:
        groups: dict[tuple[str, str], set[str]] = {}
        for path in paths:
            folder, _, last = path.rpartition("/")
            key = (spelled[folder], (last + file_suffix).lower())
            groups.setdefault(key, set()).add(path)
        result = {}
        for (folder, _), group in groups.items():
            lasts = {path: path.rpartition("/")[2] for path in group}
            twins = len(set(lasts.values())) > 1
            if twins and folder not in answers:
                answers[folder] = folds_case(folder)
            merge = twins and answers[folder]
            first = min(lasts.values())
            for path, last in lasts.items():
                spelling = first if merge else last
                result[path] = f"{folder}/{spelling}" if folder else spelling
        return result

    folders: dict[int, set[str]] = {}
    for address in addresses.values():
        parts = address.split("/")
        for depth in range(1, len(parts)):
            folders.setdefault(depth, set()).add("/".join(parts[:depth]))
    for depth in sorted(folders):
        spelled.update(respell(folders[depth], ""))
    files = respell(set(addresses.values()), suffix)
    return {key: files[address] for key, address in addresses.items()}


def ref_addresses(
    references: Iterable[PathReference],
    *,
    suffix: str,
    folds_case: Callable[[str], bool] | None = None,
) -> dict[PathReference, str]:
    """Return the address of each reference, below the HTML output.

    Parameters
    ----------
    references : iterable of PathReference
        Every reference of the build that gets an address; every caller passes
        the same set.
    suffix : str
        The suffix of an address file, the builder's ``out_suffix``. The
        sibling rules compare file names, so it is an input though it is not
        in the result.
    folds_case : callable, optional
        Called with an output folder, such as ``mat/ref/geom``, that holds
        case twins: whether its file system takes them as one. `None`: the
        twins keep their names, as on a file system that keeps case apart.

    Returns
    -------
    dict of PathReference to str
        ``mat/ref/<folders>/<last segment>``; a folder's is
        ``mat/ref/<folders>/index``. Its file is the address and ``suffix``.
        Case twins in a folder that folds case share the first spelling.
    """
    entries = {reference: _entry(reference) for reference in references}
    tree = _Tree(entries.values(), suffix, _OWN_PAGE, twins=True)
    addresses = {
        reference: f"{STABLE_FOLDER}/ref/{tree.path(entry)}"
        for reference, entry in entries.items()
    }
    return _merged_twins(addresses, suffix, folds_case)


def name_addresses(
    names: Iterable[str],
    *,
    suffix: str,
    folds_case: Callable[[str], bool] | None = None,
) -> dict[str, str]:
    """Return the address of each MATLAB name, below the HTML output.

    Parameters
    ----------
    names : iterable of str
        Every MATLAB name of the build that gets an address; every caller
        passes the same set.
    suffix : str
        The suffix of an address file, the builder's ``out_suffix``.
    folds_case : callable, optional
        As for `ref_addresses`; the folder is ``mat/name``.

    Returns
    -------
    dict of str to str
        ``mat/name/<name>``, the name escaped as one segment. Its file is the
        address and ``suffix``. Case twins in a folder that folds case share
        the first spelling.
    """
    entries = {name: _Entry((), name) for name in names}
    tree = _Tree(entries.values(), suffix, _OWN_PAGE, twins=True)
    addresses = {
        name: f"{STABLE_FOLDER}/name/{tree.path(entry)}"
        for name, entry in entries.items()
    }
    return _merged_twins(addresses, suffix, folds_case)


def address_uri(address: str, *, link_suffix: str) -> str:
    """Return an address as a relative URL, as Sphinx builds a page's.

    Parameters
    ----------
    address : str
        An address of `ref_addresses` or `name_addresses`.
    link_suffix : str
        The builder's ``link_suffix``, which ``html_link_suffix`` sets; it
        is not quoted.

    Returns
    -------
    str
        ``urllib.parse.quote(address) + link_suffix``: of the characters an
        address can hold, only ``+`` and ``@`` change.
    """
    return urllib.parse.quote(address) + link_suffix
