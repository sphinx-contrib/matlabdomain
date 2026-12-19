"""``resolution``: the lookup order of ADR 0004, written once.

Which object a text means that stands in a role, in the argument of a
directive, in help text or in the base list of a class. A caller gives a
`NameTable`, the text and a `Context` that says where the text stands, and
gets one object, several, or none. The same order works on the table of the
project, on the table of the objects the pages describe and on the table of
another project's inventory. It is pure: no Sphinx, no file access, no state.
"""

import unicodedata
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass

from sphinxcontrib.matlab.model import NAMESPACE, ObjectType
from sphinxcontrib.matlab.naming import (
    QUOTE,
    ROOT,
    FolderKind,
    PathReference,
    ReferenceSyntax,
    is_member_key,
    parse_reference,
    placement,
    read_quoted,
    resolve_relative,
    visible_from,
)

# --- The table --------------------------------------------------------------


@dataclass(frozen=True)
class Entry:
    """One row of a name table: something a lookup can find.

    Attributes
    ----------
    reference : PathReference
        The row's path reference.
    matlab_name : str or None
        Its MATLAB name; `None` for a row that is found by its reference
        only. A folder's row has the MATLAB name of the namespace it is a
        folder of, or `None`.
    object_type : ObjectType or None
        `None` when the type is not known: a file without a classification,
        or an object type of another project that this project does not have.
    member_separator : str
        The separator of the row's file type when the row's members are not
        rows themselves, so a lookup may go on into the row; empty when the
        members are rows of their own, or when there are none.
    """

    reference: PathReference
    matlab_name: str | None
    object_type: ObjectType | None
    member_separator: str = ""

    @property
    def private(self) -> bool:
        """Whether one of the folders of the reference is a private folder."""
        return placement(self.reference).private

    @property
    def is_folder(self) -> bool:
        """Whether the reference is the project root or a folder."""
        return self.reference.file is None and not self.reference.namespace


class NameTable:
    """The rows a lookup searches, in the order given.

    It is made once and never changed.

    Parameters
    ----------
    entries : iterable of Entry
        The rows.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types.

    Raises
    ------
    ValueError
        When two rows have equal references.
    """

    def __init__(self, entries: Iterable[Entry], syntax: ReferenceSyntax) -> None:
        self._entries = tuple(entries)
        self._syntax = syntax
        self._by_reference: dict[PathReference, Entry] = {}
        by_text: dict[str, list[Entry]] = {}
        named: dict[str, list[Entry]] = {}
        for entry in self._entries:
            if entry.reference in self._by_reference:
                raise ValueError(
                    f"Two rows of a name table have the reference {entry.reference}."
                )
            self._by_reference[entry.reference] = entry
            by_text.setdefault(str(entry.reference), []).append(entry)
            if entry.matlab_name is not None:
                named.setdefault(entry.matlab_name, []).append(entry)
        self._by_text = {text: tuple(rows) for text, rows in by_text.items()}
        self._named = {name: tuple(rows) for name, rows in named.items()}

    @property
    def syntax(self) -> ReferenceSyntax:
        """The reference syntax of the project's file types."""
        return self._syntax

    def __iter__(self) -> Iterator[Entry]:
        """Iterate over the rows, in table order."""
        return iter(self._entries)

    def __len__(self) -> int:
        """Return the number of rows."""
        return len(self._entries)

    def by_reference(self, reference: PathReference) -> Entry | None:
        """Return the row of a reference, or `None`."""
        return self._by_reference.get(reference)

    def by_text(self, text: str) -> tuple[Entry, ...]:
        """Return the rows whose reference has this text, in table order."""
        return self._by_text.get(text, ())

    def named(self, matlab_name: str) -> tuple[Entry, ...]:
        """Return the rows with this MATLAB name, in table order."""
        return self._named.get(matlab_name, ())


# --- What a lookup is given -------------------------------------------------

ANY_ROLE = "obj"
"""The role that accepts every object type."""


def role_accepts(
    role: str, object_types: Iterable[ObjectType]
) -> frozenset[ObjectType] | None:
    """Return the object types a role may find.

    Parameters
    ----------
    role : str
        The role's name, such as ``func``.
    object_types : iterable of ObjectType
        The object types of the project's file types.

    Returns
    -------
    frozenset of ObjectType or None
        Those whose `role` is ``role``; `None`, which accepts everything, for
        `ANY_ROLE`. A role that no object type has gives the empty set.
    """
    if role == ANY_ROLE:
        return None
    return frozenset(
        object_type for object_type in object_types if object_type.role == role
    )


@dataclass(frozen=True, kw_only=True)
class Context:
    """Where a text stands.

    Attributes
    ----------
    current_folder : PathReference or None
        The current folder, the project root included. `None` means there is
        none, which is not the root: no step that needs it runs.
    namespace : str or None
        The MATLAB name of the namespace that ``mat:namespace`` made current.
    current_class : PathReference or None
        The file of the class whose content the text stands in.
    role : str or None
        The role that was written; `None` for a directive and for help text.
    accepts : frozenset of ObjectType or None
        The object types the lookup may return; `None` accepts every row.
    by_suffix : bool
        The role's text started with a dot, which the caller left out.

    Raises
    ------
    ValueError
        When `current_folder` is no folder and not the root, or
        `current_class` is no file.
    """

    current_folder: PathReference | None = None
    namespace: str | None = None
    current_class: PathReference | None = None
    role: str | None = None
    accepts: frozenset[ObjectType] | None = None
    by_suffix: bool = False

    def __post_init__(self) -> None:
        """Check the current folder and the current class."""
        folder = self.current_folder
        if folder is not None and (folder.file is not None or folder.namespace):
            raise ValueError(
                f"Context.current_folder: {str(folder)!r} is not a folder or the root."
            )
        current_class = self.current_class
        if current_class is not None and (
            current_class.file is None or current_class.member is not None
        ):
            raise ValueError(
                f"Context.current_class: {str(current_class)!r} is not a file."
            )


# --- The result -------------------------------------------------------------


@dataclass(frozen=True)
class Found:
    """One object.

    Attributes
    ----------
    entry : Entry
        The row.
    member : str or None
        The member key, when the object is a member of the row and no row
        itself.
    """

    entry: Entry
    member: str | None = None

    @property
    def reference(self) -> PathReference:
        """The object's reference; a member's is made with the row's separator."""
        if self.member is None:
            return self.entry.reference
        return self.entry.reference.with_member(
            self.member, self.entry.member_separator
        )


@dataclass(frozen=True)
class Ambiguous:
    """Two or more objects, sorted by the text of their references.

    Attributes
    ----------
    text : str
        The text that was looked up, after cleaning; with its leading ``.``
        when the context is `Context.by_suffix`.
    candidates : tuple of Found
        The objects.
    matlab_name : str or None
        The MATLAB name they share, which the chooser page has; `None` for
        objects found by suffix.
    role : str or None
        The role of the context.
    namespace_listed : bool
        Every candidate is a folder and the table has a namespace object of
        their name.
    """

    text: str
    candidates: tuple[Found, ...]
    matlab_name: str | None = None
    role: str | None = None
    namespace_listed: bool = False


@dataclass(frozen=True)
class NotFound:
    """Nothing that the context accepts.

    Attributes
    ----------
    other : Found or Ambiguous or None
        What the same lookup finds when it accepts every row; `None` when
        that finds nothing too or the context accepted every row already.
    """

    other: Found | Ambiguous | None = None


# --- The lookup -------------------------------------------------------------

_Accepts = frozenset[ObjectType] | None
_Keep = Callable[[Entry], bool]


def _accepted(entry: Entry, accepts: _Accepts) -> bool:
    """Whether a row is a candidate: a row without a type only for `None`."""
    if accepts is None:
        return True
    return entry.object_type is not None and entry.object_type in accepts


def _members_accepted(accepts: _Accepts) -> bool:
    """Whether a member of a row may be a candidate, whatever its type is."""
    return accepts is None or any(object_type.member for object_type in accepts)


def _rows(entries: Iterable[Entry], accepts: _Accepts) -> list[Found]:
    return [Found(entry) for entry in entries if _accepted(entry, accepts)]


def _row_for(table: NameTable, text: str, accepts: _Accepts) -> list[Found]:
    """Return "the row for" a reference text from the root, as a candidate."""
    reference = parse_reference(text, table.syntax)
    if reference is not None:
        entry = table.by_reference(reference)
        if entry is not None:
            return _rows((entry,), accepts)
        file = reference.parent
        if reference.member is not None and file is not None:
            entry = table.by_reference(file)
            if entry is not None and entry.member_separator == reference.separator:
                accepted = _members_accepted(accepts)
                return [Found(entry, reference.member)] if accepted else []
    return _rows(table.by_text(text)[:1], accepts)


def _class_member(
    table: NameTable, text: str, current_class: PathReference, accepts: _Accepts
) -> list[Found]:
    """Return the row that is the member of the current class with this key."""
    separator = dict(table.syntax.separators).get(current_class.extension or "")
    if separator is None or not is_member_key(text):
        return []
    entry = table.by_reference(current_class.with_member(text, separator))
    return [] if entry is None else _rows((entry,), accepts)


def _by_name(
    table: NameTable, name: str, keep: _Keep, accepts: _Accepts
) -> list[Found]:
    """Return the rows of a step with a MATLAB name, or that it splits into.

    The name is split only when no row of the step has it, whatever `accepts`
    allows.
    """
    rows = [entry for entry in table.named(name) if keep(entry)]
    if rows or not _members_accepted(accepts):
        return _rows(rows, accepts)
    found: list[Found] = []
    for end in range(len(name) - 1, 0, -1):
        for entry in filter(keep, table.named(name[:end])):
            separator = entry.member_separator
            key = name[end + len(separator) :]
            if separator and name.startswith(separator, end) and is_member_key(key):
                found.append(Found(entry, key))
        if found:
            return found
    return []


def _public_object(entry: Entry) -> bool:
    return not entry.private and not entry.is_folder


def _public_folder(entry: Entry) -> bool:
    return not entry.private and entry.is_folder


def _seen_from(folder: PathReference) -> _Keep:
    """Return whether a row's MATLAB name is seen from a current folder.

    Only files and members of files are seen: no folder, no namespace object.
    """
    last = placement(folder).last
    in_private = last is not None and last.kind is FolderKind.PRIVATE

    def seen(entry: Entry) -> bool:
        reference = entry.reference
        return reference.file is not None and (
            visible_from(reference) == folder
            or (in_private and reference.folder == folder)
        )

    return seen


def _by_suffix(table: NameTable, text: str, accepts: _Accepts) -> list[Found]:
    suffix = f".{text}"
    return _rows(
        (
            entry
            for entry in table
            if _public_object(entry)
            and entry.matlab_name is not None
            and entry.matlab_name.endswith(suffix)
        ),
        accepts,
    )


def _steps(
    table: NameTable, text: str, context: Context, accepts: _Accepts
) -> Iterator[tuple[list[Found], str | None]]:
    """Yield the candidates of each step in order, each with the name it used."""
    folder = context.current_folder
    from_root = resolve_relative(text, ROOT)
    if from_root is not None:
        yield _row_for(table, from_root, accepts), None
    if context.current_class is not None:
        yield _class_member(table, text, context.current_class, accepts), None
    if folder is not None and (relative := resolve_relative(text, folder)):
        yield _row_for(table, relative, accepts), None
    if context.namespace is not None:
        name = f"{context.namespace}.{text}"
        yield _by_name(table, name, _public_object, accepts), name
    if folder is not None:
        yield _by_name(table, text, _seen_from(folder), accepts), text
    yield (
        (
            _by_name(table, text, _public_object, accepts)
            or _by_name(table, text, _public_folder, accepts)
        ),
        text,
    )
    if not text.endswith("/"):
        folders = (ROOT,) if folder is None else (ROOT, folder)
        for start in folders:
            folder_text = resolve_relative(f"{text}/", start)
            if folder_text is not None:
                yield _row_for(table, folder_text, accepts), None
    if context.by_suffix:
        yield _by_suffix(table, text, accepts), None


def _lookup(
    table: NameTable, text: str, context: Context, accepts: _Accepts
) -> Found | Ambiguous | None:
    """Run the steps; the first step that has a candidate decides."""
    shown = f".{text}" if context.by_suffix else text
    for candidates, name in _steps(table, text, context, accepts):
        if len(candidates) == 1:
            return candidates[0]
        if candidates:
            ordered = tuple(sorted(candidates, key=lambda found: str(found.reference)))
            folders = all(
                found.member is None and found.entry.is_folder for found in ordered
            )
            listed = (
                folders
                and name is not None
                and any(entry.object_type == NAMESPACE for entry in table.named(name))
            )
            return Ambiguous(shown, ordered, name, context.role, listed)
    return None


def _lookup_text(text: str) -> str:
    """Return the text the lookup steps search for; empty when none.

    The text is stripped. A quoted reference gives its name as written, when
    only nothing or ``()`` follows the closing quote; any other text loses one
    ``()`` at its end. The result is put in NFC.
    """
    text = text.strip()
    if text.startswith(QUOTE):
        quoted = read_quoted(text)
        if quoted is None or quoted[1] not in {"", "()"}:
            return ""
        text = quoted[0]
    else:
        text = text.removesuffix("()")
    return unicodedata.normalize("NFC", text)


def resolve(
    table: NameTable, text: str, context: Context
) -> Found | Ambiguous | NotFound:
    """Return the object, or the objects, that a text means.

    Parameters
    ----------
    table : NameTable
        The rows to search.
    text : str
        The text as written; without the dot of a suffix (`Context.by_suffix`).
    context : Context
        Where the text stands and which object types it may find.

    Returns
    -------
    Found or Ambiguous or NotFound
        `Found` and `Ambiguous` hold only what ``context.accepts`` allows.
        Otherwise `NotFound`, whose `other` is what the lookup finds with
        ``accepts=None``.
    """
    text = _lookup_text(text)
    if not text:
        return NotFound()
    found = _lookup(table, text, context, context.accepts)
    if found is not None:
        return found
    if context.accepts is None:
        return NotFound()
    return NotFound(_lookup(table, text, context, None))


# --- The advice -------------------------------------------------------------

_HINT_PATH = "use a path reference"
_HINT_FOLDERS = (
    "use a path reference for one folder, or mat:namespace, mat:autonamespace or "
    ":mat:namespace: for the whole namespace"
)
_HINT_NAMESPACE_ROLE = (
    "use a path reference for one folder, or document the namespace with "
    "mat:namespace or mat:autonamespace"
)
_HINT_NAMESPACE_LISTED = (
    "use a path reference for one folder, or :mat:namespace: for the whole namespace"
)


def advice(ambiguous: Ambiguous) -> str:
    """Return the message of the ``mat.ambiguous`` warning.

    Parameters
    ----------
    ambiguous : Ambiguous
        What `resolve` returned.

    Returns
    -------
    str
        ``'<text>' matches several objects: <references>; <hint>``. The hint
        does not name what the user already wrote or did.
    """
    candidates = ambiguous.candidates
    if not all(found.member is None and found.entry.is_folder for found in candidates):
        hint = _HINT_PATH
    elif ambiguous.role == NAMESPACE.role:
        hint = _HINT_NAMESPACE_ROLE
    elif ambiguous.namespace_listed:
        hint = _HINT_NAMESPACE_LISTED
    else:
        hint = _HINT_FOLDERS
    references = ", ".join(str(found.reference) for found in candidates)
    return f"{ambiguous.text!r} matches several objects: {references}; {hint}"
