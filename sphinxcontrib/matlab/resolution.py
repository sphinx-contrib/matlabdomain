"""``resolution``: the lookup order of ADR 0004, written once.

Which object a text means that stands in a role, in the argument of a
directive, in help text or in the base list of a class. A caller gives a
`NameTable`, the text and a `Context` that says where the text stands, and
gets one object, several, or none. The same order works on the table of the
project, on the table of the objects the pages describe and on the table of
another project's inventory. For a text that finds nothing, `near_miss` says what
it almost names. It is pure: no Sphinx, no file access, no state.
"""

import unicodedata
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import cached_property
from itertools import takewhile

from sphinxcontrib.matlab.model import (
    FOLDER,
    NAMESPACE,
    FunctionObject,
    ObjectType,
    ScriptObject,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    ReferenceSyntax,
    is_member_key,
    is_path,
    parse_reference,
    placement,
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
        return self.reference.is_folder


class NameTable:
    """The rows a lookup searches, in the order given.

    It is made once and never changed.

    Parameters
    ----------
    entries : iterable of Entry
        The rows.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types.
    methods : mapping of PathReference to PathReference or None
        For the file of each method file, the reference of its method, a
        member of the class's file; `None` when there is none.

    Raises
    ------
    ValueError
        When two rows have equal references.
    """

    def __init__(
        self,
        entries: Iterable[Entry],
        syntax: ReferenceSyntax,
        methods: Mapping[PathReference, PathReference] | None = None,
    ) -> None:
        self._entries = tuple(entries)
        self._syntax = syntax
        self._methods = methods or {}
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

    def meant(self, reference: PathReference) -> PathReference:
        """Return the reference of the method when this is its method file."""
        return self._methods.get(reference, reference)

    def by_text(self, text: str) -> tuple[Entry, ...]:
        """Return the rows whose reference has this text, in table order."""
        return self._by_text.get(text, ())

    def named(self, matlab_name: str) -> tuple[Entry, ...]:
        """Return the rows with this MATLAB name, in table order."""
        return self._named.get(matlab_name, ())

    def ending(self, name: str) -> tuple[Entry, ...]:
        """Return the rows whose path ends in this name, in table order.

        For a file, its name or its stem; for a folder, its name. Members,
        namespace objects and objects without a file are none.
        """
        return self._ending.get(name, ())

    @cached_property
    def _ending(self) -> dict[str, tuple[Entry, ...]]:
        """The rows of files and folders by the last names of their paths."""
        ending: dict[str, list[Entry]] = {}
        for entry in self._entries:
            reference = entry.reference
            if reference.file is not None and reference.member is None:
                names = {reference.file, reference.stem or reference.file}
            elif reference.is_folder and reference.folders:
                names = {reference.folders[-1]}
            else:
                continue
            for name in names:
                ending.setdefault(name, []).append(entry)
        return {name: tuple(rows) for name, rows in ending.items()}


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
        The file of the class whose content the text stands in, or the class
        without a file.
    role : str or None
        The role that was written; `None` for a directive and for help text.
    accepts : frozenset of ObjectType or None
        The object types the lookup may return; `None` accepts every row.

    Raises
    ------
    ValueError
        When `current_folder` is no folder and not the root, or
        `current_class` is neither a file nor an object without a file.
    """

    current_folder: PathReference | None = None
    namespace: str | None = None
    current_class: PathReference | None = None
    role: str | None = None
    accepts: frozenset[ObjectType] | None = None

    def __post_init__(self) -> None:
        """Check the current folder and the current class."""
        folder = self.current_folder
        if folder is not None and not folder.is_folder:
            raise ValueError(
                f"Context.current_folder: {str(folder)!r} is not a folder or the root."
            )
        current_class = self.current_class
        if (
            current_class is not None
            and current_class.name is None
            and (current_class.file is None or current_class.member is not None)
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
        The text that was looked up, after cleaning.
    candidates : tuple of Found
        The objects.
    matlab_name : str or None
        The MATLAB name they share, which the chooser page has; `None` for
        objects found by a path.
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


def _row_for(table: NameTable, path: str, accepts: _Accepts) -> list[Found]:
    """Return "the row for" a path from the project root, as a candidate.

    A namespace object is never one: a page writes it by its MATLAB name.
    """
    reference = parse_reference(path, table.syntax)
    if reference is not None:
        if reference.namespace:
            return []
        reference = table.meant(reference)
        entry = table.by_reference(reference)
        if entry is not None:
            return _rows((entry,), accepts)
        file = reference.parent
        if reference.member is not None and file is not None:
            entry = table.by_reference(file)
            if entry is not None and entry.member_separator == reference.separator:
                accepted = _members_accepted(accepts)
                return [Found(entry, reference.member)] if accepted else []
    return _rows(table.by_text(path)[:1], accepts)


def _class_member(
    table: NameTable, text: str, current_class: PathReference, accepts: _Accepts
) -> list[Found]:
    """Return the row that is the member of the current class with this key.

    A class of no file type, such as one written by hand without a file, has
    the separator ``.``.
    """
    separator = dict(table.syntax.separators).get(current_class.extension or "", ".")
    if not is_member_key(text):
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


def in_full(name: str, namespace: str) -> bool:
    """Whether a name starts as the names in a namespace do, written in full.

    MATLAB code in the namespace ``geom`` writes ``geom.f`` and never ``f``
    (``tests/matlab_runs/matlab-checks-20.md``, section 1).

    Parameters
    ----------
    name : str
        A MATLAB name.
    namespace : str
        The MATLAB name of the current namespace.

    Returns
    -------
    bool
        Whether both have the same first part.
    """
    return name.partition(".")[0] == namespace.partition(".")[0]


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


def _steps(
    table: NameTable, text: str, context: Context, accepts: _Accepts
) -> Iterator[tuple[list[Found], str | None]]:
    """Yield the candidates of each step in order, each with the name it used."""
    folder = context.current_folder
    if is_path(text):
        path = resolve_relative(text, ROOT if folder is None else folder)
        if path is not None:
            yield _row_for(table, path, accepts), None
        return
    if context.current_class is not None:
        yield _class_member(table, text, context.current_class, accepts), None
    if context.namespace is not None:
        whole = in_full(text, context.namespace)
        if whole:
            yield _by_name(table, text, _public_object, accepts), text
        # The whole name of a file is no short name, whatever `accepts` allows.
        if not whole or not any(
            entry.reference.file is not None and _public_object(entry)
            for entry in table.named(text)
        ):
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


def _lookup(
    table: NameTable, text: str, context: Context, accepts: _Accepts
) -> Found | Ambiguous | None:
    """Run the steps; the first step that has a candidate decides."""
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
            return Ambiguous(text, ordered, name, context.role, listed)
    return None


def _lookup_text(text: str) -> str:
    """Return the text the lookup steps search for; empty when none.

    The text is stripped, loses one ``()`` at its end and is put in NFC.
    """
    return unicodedata.normalize("NFC", text.strip().removesuffix("()"))


def resolve(
    table: NameTable, text: str, context: Context
) -> Found | Ambiguous | NotFound:
    """Return the object, or the objects, that a text means.

    Parameters
    ----------
    table : NameTable
        The rows to search.
    text : str
        The text as written.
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


# --- The near misses --------------------------------------------------------

_NAME = (
    "a MATLAB name holds no / and no file extension, and a path starts with /, "
    "./ or ../"
)
_FOLDER = "a folder is written as a path that ends in /"
_CLASS_FOLDER = "a class folder is documented through its class"
_NO_CLASS_FILE = f"{_CLASS_FOLDER}, and the project has no file of this one"
_NAMESPACE_FOLDER = "a namespace is written by its MATLAB name"
_FILE = "only the path of a folder ends in /"
_NOT_BY_NAME = "MATLAB does not find such a file by its name from here"


@dataclass(frozen=True)
class NearMiss:
    """A text that finds nothing and is almost the text of an object.

    Attributes
    ----------
    text : str
        The text that was looked up, after cleaning.
    reason : str
        The rule that the text breaks.
    instead : tuple of str
        What to write in its place, from where the text stands. Empty when
        the table has nothing close.
    """

    text: str
    reason: str
    instead: tuple[str, ...] = ()

    @property
    def message(self) -> str:
        """The message of the ``mat.not_found`` warning."""
        message = f"{self.text!r} finds nothing: {self.reason}"
        if self.instead:
            message += f"; write {' or '.join(self.instead)}"
        return message


_Hint = tuple[str, tuple[str, ...]]
"""The reason of a near miss, and what to write instead."""


def _class_of(table: NameTable, folder: PathReference) -> _Hint | None:
    """Return the hint for a class folder, its class; `None` for another folder.

    A function or a script of the folder's name is no class.
    """
    name = folder.folders[-1] if folder.folders else ""
    if not name.startswith("@"):
        return None
    found = tuple(
        str(entry.reference)
        for entry in table.ending(name[1:])
        if entry.reference.folder == folder
        and entry.object_type is not None
        and not issubclass(
            entry.object_type.object_class or FunctionObject,
            FunctionObject | ScriptObject,
        )
    )
    return (_CLASS_FOLDER, found) if found else (_NO_CLASS_FILE, ())


def _namespace_of(
    table: NameTable, folder: PathReference, context: Context
) -> str | None:
    """Return the MATLAB name to write for a namespace folder, or `None`.

    `None` too for a role that would find something else by the name, or
    several folders of the namespace, and for a ``+`` folder that is no folder
    of a namespace, such as one in a private folder. The row of the folder says
    so; without one, the folders above it do.
    """
    run = [*takewhile(lambda name: name.startswith("+"), reversed(folder.folders))]
    name = ".".join(part[1:] for part in reversed(run))
    row = table.by_reference(folder)
    above = [each.kind for each in placement(folder).folders[: -len(run) or None]]
    if row is None:
        if FolderKind.CLASS in above or above[-1:] == [FolderKind.PRIVATE]:
            return None
    elif row.matlab_name != name:
        return None
    rows = [row for row in table.named(name) if row.object_type in {FOLDER, NAMESPACE}]
    if not rows:
        return None
    if context.role is not None:
        result = resolve(table, name, context)
        found = result.other if isinstance(result, NotFound) else result
        if not isinstance(found, Found) or found.entry not in rows:
            return None
    return name


def _near_path(table: NameTable, path: str, context: Context) -> _Hint | None:
    """Return the hint for a path from the project root, or `None`."""
    file = parse_reference(path.rstrip("/"), table.syntax)
    folder = parse_reference(f"{path.rstrip('/')}/", table.syntax)
    if path.endswith("/") and file is not None and file.file is not None:
        # As the lookup finds it: a member and a method file may have no row.
        return (_FILE, (str(file),)) if _row_for(table, str(file), None) else None
    if folder is None:
        return None
    listed = table.by_reference(folder) is not None
    of_class = _class_of(table, folder)
    if of_class is not None and (of_class[1] or listed):
        return of_class
    if path.endswith("/") and listed:
        return None
    if name := _namespace_of(table, folder, context):
        return _NAMESPACE_FOLDER, (name,)
    return (_FOLDER, (str(folder),)) if listed else None


def _paths_ending(table: NameTable, text: str) -> list[str]:
    """Return the paths of the files and folders that end in a text.

    The text holds ``/`` or an extension. The path of a file may end in it
    without its extension, and a member follows its file.
    """
    member = ""
    whole = parse_reference(f"/{text}", table.syntax)
    if whole is not None and whole.member is not None and whole.parent is not None:
        member = f"{whole.separator}{whole.member}"
        text = str(whole.parent)[1:]
    end = f"/{text.rstrip('/')}"
    found = []
    for entry in table.ending(end.rpartition("/")[2]):
        path = str(entry.reference)
        ends = (path.rstrip("/"), path.removesuffix(entry.reference.extension or ""))
        if any(each.endswith(end) for each in ends) and (
            _row_for(table, path + member, None)
        ):
            found.append(path + member)
    return sorted(found)


def _start(table: NameTable, text: str, context: Context) -> tuple[str, ...]:
    """Return the paths to write for a text that is a path without its start."""
    here = context.current_folder or ROOT
    for start, folder in (("./", here), ("/", ROOT)):
        near = _near_path(table, f"{folder}{text}", context)
        if near is not None:
            return near[1]
        if here == ROOT and start == "./":
            continue
        if _row_for(table, f"{folder}{text}", None):
            return (f"{start}{text}",)
    paths: list[str] = []
    for path in _paths_ending(table, text):
        near = _near_path(table, path, context)
        paths += (path,) if near is None else near[1]
    return tuple(dict.fromkeys(paths))


def _not_by_name(table: NameTable, text: str) -> tuple[str, ...]:
    """Return the paths of the files with this stem that no MATLAB name finds.

    A private file, a file MATLAB cannot call and one it reads by name. A
    method file is one only with its class: a page names its method.
    """
    found = []
    for entry in table.ending(text):
        reference = entry.reference
        if reference.stem != text:
            continue
        method = table.meant(reference)
        if method != reference and method.parent is not None:
            entry = table.by_reference(method.parent) or entry
        if entry.private or entry.matlab_name is None:
            found.append(str(reference))
    return tuple(sorted(found))


def near_miss(table: NameTable, text: str, context: Context) -> NearMiss | None:
    """Return what a text that finds nothing almost names.

    Parameters
    ----------
    table : NameTable
        The rows that `resolve` searched.
    text : str
        The text as written.
    context : Context
        Where the text stands.

    Returns
    -------
    NearMiss or None
        The first of these that applies; `None` for any other text, which may
        name an object without a file.

        1. A path of a file with a final ``/``, of a class folder, or of a
           folder without its final ``/``.
        2. A text that is no path and holds ``/`` or the extension of a file
           type: the path from the current folder, else from the root, else
           every path that ends in the text.
        3. The stem of files that no MATLAB name finds from here.
        4. A folder of the current folder or of the root without its ``/``.
           It comes before 3 when only folders are accepted.
    """
    text = _lookup_text(text)
    here = context.current_folder or ROOT
    if is_path(text):
        path = resolve_relative(text, here)
        near = None if path is None else _near_path(table, path, context)
        return None if near is None else NearMiss(text, *near)
    written = parse_reference(f"/{text}", table.syntax)
    if "/" in text or (written is not None and written.file is not None):
        return NearMiss(text, _NAME, _start(table, text, context))
    files = _not_by_name(table, text)
    folder = _near_path(table, f"{here}{text}", context) or _near_path(
        table, f"/{text}", context
    )
    if files and (folder is None or context.accepts != frozenset({FOLDER})):
        return NearMiss(text, _NOT_BY_NAME, files)
    return None if folder is None else NearMiss(text, *folder)


def near_folder(
    table: NameTable, text: str, context: Context, *, class_folders: bool
) -> NearMiss:
    """Return what a folder argument that is not the path of a folder almost names.

    A folder argument is always a path: a namespace is written as one of its
    folders.

    Parameters
    ----------
    table : NameTable
        The rows of the project.
    text : str
        The argument as written.
    context : Context
        Where it stands.
    class_folders : bool
        Whether the argument may name a class folder.

    Returns
    -------
    NearMiss
        With the folder that the text names without its ``/``, from the
        current folder, else from the root, and the folders of the namespace
        of that name; else every folder whose path ends in the text. For
        ``.`` and ``..``, the same with its ``/``. For a class folder that the
        argument may not name, its class, or nothing when it has none.
    """
    text = _lookup_text(text)
    here = context.current_folder or ROOT
    if text in {".", ".."}:
        there = resolve_relative(f"{text}/", here)
        return NearMiss(text, _FOLDER, () if there is None else (f"{text}/",))
    path = is_path(text)
    starts = [resolve_relative(text, here)] if path else [f"{here}{text}", f"/{text}"]
    folders = [f"{start.rstrip('/')}/" for start in starts if start is not None]
    found = [row for folder in folders for row in table.by_text(folder)][:1]
    if not path:
        found += [row for row in table.named(text) if row.is_folder]
        found = found or [
            row
            for each in _paths_ending(table, text)
            for row in table.by_text(each)
            if row.is_folder
        ]
    of_class = [_class_of(table, row.reference) for row in found]
    if not class_folders and any(of_class):
        classes = tuple(path for each in of_class if each for path in each[1])
        return NearMiss(text, _CLASS_FOLDER if classes else _NO_CLASS_FILE, classes)
    return NearMiss(
        text, _FOLDER, tuple(dict.fromkeys(str(row.reference) for row in found))
    )
