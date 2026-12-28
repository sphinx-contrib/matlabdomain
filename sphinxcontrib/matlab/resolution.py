"""``resolution``: the lookup order of ADR 0006, written once.

Which object a text means that stands in a role, in the argument of a
directive, in help text or after ``<`` in a ``classdef`` line. A caller gives
a `NameTable`, the text and a `Context` that says where the text stands, and
gets one object or none: where files share a name, MATLAB's search path chooses
one. The same order works on the table of the project and on the table of
another project's inventory. For a text that finds nothing, `near_miss` says
what it almost names, and `off_path` which off-path files have the name. It is
pure: no Sphinx, no file access, no state.
"""

import unicodedata
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field, replace
from functools import cached_property, partial
from itertools import takewhile
from typing import NamedTuple

from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    FOLDER,
    METHOD,
    NAMESPACE,
    ClassObject,
    FunctionObject,
    ObjectType,
    ScriptObject,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    ReferenceSyntax,
    bringing_folder,
    is_member_key,
    is_path,
    member_name,
    parse_reference,
    placement,
    resolve_relative,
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
        folder of, or `None`; a name finds the namespace object, not the
        folder.
    object_type : ObjectType or None
        `None` when the type is not known: a file without a classification,
        or an object type of another project that this project does not have.
    member_separator : str
        The separator of the row's file type when the row's members are not
        rows themselves, so a lookup may go on into the row; empty when the
        members are rows of their own, or when there are none.
    precedence : int
        That of the row's file type (`filetype.FileType.precedence`): of two
        files of one MATLAB name in one folder, the higher one wins.
    by_hand : bool
        No file of the project is behind the row: an object without a file,
        or one that a page describes with the reference of a file that the
        project does not have. Its name is found after every other.
    """

    reference: PathReference
    matlab_name: str | None
    object_type: ObjectType | None
    member_separator: str = ""
    precedence: int = 0
    by_hand: bool = False

    @cached_property
    def folder(self) -> PathReference:
        """The folder that brings the row, for the search path."""
        return bringing_folder(self.reference)

    @property
    def private(self) -> bool:
        """Whether it lies in the private folder of the folder that brings it.

        A plain folder below a private folder is an ordinary one when a list
        names it: ``/private/x/f.m`` is not private.
        """
        return "private" in self.reference.folders[len(self.folder.folders) :]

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
    search_path : sequence of PathReference or None
        The folders of the search path, in order. `None` for a table whose
        names are already chosen, such as that of an inventory: each file
        with a MATLAB name is found by it.
    beside : mapping of PathReference to PathReference or None
        For each property that has a method file of its name beside it, the
        method file: `index.ProjectIndex.beside_properties`.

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
        search_path: Sequence[PathReference] | None = None,
        beside: Mapping[PathReference, PathReference] | None = None,
    ) -> None:
        self._entries = tuple(entries)
        self._beside = beside or {}
        self._properties = {file: key for key, file in self._beside.items()}
        self._syntax = syntax
        self._methods = methods or {}
        self._order = (
            None
            if search_path is None
            else {folder: place for place, folder in enumerate(search_path)}
        )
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

    def method_beside(self, reference: PathReference) -> PathReference | None:
        """Return the method file that stands beside this property, or `None`."""
        return self._beside.get(reference)

    def as_member(self, reference: PathReference) -> PathReference:
        """Return the member reference of a method file: its class and its key.

        For a method file beside a property of its name that is the property's;
        any other reference is returned as it is.
        """
        method = self.meant(reference)
        return self._properties.get(method, method)

    def by_text(self, text: str) -> tuple[Entry, ...]:
        """Return the rows whose reference has this text, in table order."""
        return self._by_text.get(text, ())

    def named(self, matlab_name: str) -> tuple[Entry, ...]:
        """Return the rows with this MATLAB name, in table order."""
        return self._named.get(matlab_name, ())

    def folded(self, matlab_name: str) -> tuple[Entry, ...]:
        """Return the rows with this MATLAB name in any letter case."""
        return self._folded.get(matlab_name.casefold(), ())

    @cached_property
    def _folded(self) -> dict[str, tuple[Entry, ...]]:
        folded: dict[str, list[Entry]] = {}
        for name, rows in self._named.items():
            folded.setdefault(name.casefold(), []).extend(rows)
        return {name: tuple(rows) for name, rows in folded.items()}

    def place(self, entry: Entry, context: "Context") -> tuple[int, int] | None:
        """Return where a name finds a file: the smallest place wins.

        Parameters
        ----------
        entry : Entry
            The row of a file or of a member.
        context : Context
            Where the name stands.

        Returns
        -------
        tuple of int or None
            The current folder, then ``top``, the search path and ``bottom``,
            each in its order; `None` for a file that none of them brings and
            for one of a private folder.
        """
        if entry.private:
            return None
        folder = entry.folder
        if self._order is None:
            return (0, 0)
        if folder == context.searched_folder:
            return (0, 0)
        if folder in context.top:
            return (1, context.top.index(folder))
        if folder in context.bottom:
            return (3, context.bottom.index(folder))
        place = self._order.get(folder)
        return None if place is None else (2, place)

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
_CONST_ROLE = "const"
"""The role of a constant property. It finds what the role of properties does."""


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
        `ANY_ROLE`. ``const`` gives those of the role of `ATTRIBUTE`: a constant
        is a property, and never a method of its name. Any other role that no
        object type has gives the empty set.
    """
    if role == ANY_ROLE:
        return None
    if role == _CONST_ROLE:
        role = ATTRIBUTE.role
    return frozenset(
        object_type for object_type in object_types if object_type.role == role
    )


def takes_property(accepts: frozenset[ObjectType] | None) -> bool:
    """Whether a name finds the property, of a property and a method that have it.

    Parameters
    ----------
    accepts : frozenset of ObjectType or None
        `Context.accepts`.

    Returns
    -------
    bool
        Whether the caller takes properties and no methods.
    """
    return accepts is not None and ATTRIBUTE in accepts and METHOD not in accepts


def takes_no_member(accepts: frozenset[ObjectType] | None) -> bool:
    """Whether a role is one of objects that are no members, such as classes.

    Parameters
    ----------
    accepts : frozenset of ObjectType or None
        `Context.accepts`.

    Returns
    -------
    bool
        `False` for a role that takes everything, and for one without an object
        type: ``enum``, for an enumeration class and its members.
    """
    return bool(accepts) and not any(each.member for each in accepts or ())


@dataclass(frozen=True, kw_only=True)
class Context:
    """Where a text stands.

    Attributes
    ----------
    current_folder : PathReference or None
        The current folder, the project root included. `None` means there is
        none, which is not the root: no step that needs it runs.
    own_folder : PathReference or None
        For the text of a file, the file's own folder: relative paths are read
        from it, and its private folder is searched. `None` on a page, where
        the current folder takes its place.
    top, bottom : tuple of PathReference
        The folders that the code of the file puts before and after the
        search path.
    namespace : str or None
        The MATLAB name of the current namespace.
    current_class : PathReference or None
        The file of the class whose content the text stands in, or the class
        without a file.
    accepts : frozenset of ObjectType or None
        The object types the caller takes; `None` takes every row. They do not
        choose between objects, but for `model.NAMESPACE` alone, which finds
        the namespace object of a name first.
    no_member : bool
        The caller finds no member: a ``by_hand`` row of a member is passed by.

    Raises
    ------
    ValueError
        When `current_folder` or `own_folder` is no folder and not the root,
        or `current_class` is neither a file nor an object without a file.
    """

    current_folder: PathReference | None = None
    own_folder: PathReference | None = None
    top: tuple[PathReference, ...] = ()
    bottom: tuple[PathReference, ...] = ()
    namespace: str | None = None
    current_class: PathReference | None = None
    accepts: frozenset[ObjectType] | None = None
    no_member: bool = False

    def __post_init__(self) -> None:
        """Check the folders and the current class."""
        for name in ("current_folder", "own_folder"):
            folder = getattr(self, name)
            if folder is not None and not folder.is_folder:
                raise ValueError(
                    f"Context.{name}: {str(folder)!r} is not a folder or the root."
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

    @property
    def folder(self) -> PathReference | None:
        """The folder that relative paths are read from; `None` for the root."""
        return self.current_folder if self.own_folder is None else self.own_folder

    @cached_property
    def searched_folder(self) -> PathReference | None:
        """The plain folder whose files the current folder has.

        For a ``+`` or ``@`` folder it is the plain folder above, from which
        MATLAB finds the names of such a folder. `None` for a private folder,
        which has the files directly in it and no others.
        """
        folder = self.current_folder
        if folder is None or _is_private(folder):
            return None
        return bringing_folder(folder)


def _is_private(folder: PathReference) -> bool:
    return folder.folders[-1:] == ("private",)


class InheritedMember(NamedTuple):
    """Where a class gets a member of one key from.

    Attributes
    ----------
    declared : PathReference
        The path of the member in the class that declares it: ``/Tank.m.drain``.
    beside : bool
        Whether another member has the path under the class, ``/Boiler.m.level``:
        of a property and a method of one name the class's own has it, else the
        property.
    """

    declared: PathReference
    beside: bool = False


@dataclass(frozen=True)
class MemberKeys(Collection[str]):
    """The member keys of a class, with where it inherits members from.

    Attributes
    ----------
    own : frozenset of str
        The keys of the members that the class declares itself.
    properties : mapping of str to InheritedMember
        The inherited properties.
    others : mapping of str to InheritedMember
        The inherited members of any other type.
    """

    own: frozenset[str] = frozenset()
    properties: Mapping[str, InheritedMember] = field(
        default_factory=dict[str, InheritedMember]
    )
    others: Mapping[str, InheritedMember] = field(
        default_factory=dict[str, InheritedMember]
    )

    @cached_property
    def keys(self) -> frozenset[str]:
        """Every member key, those of the inherited members included."""
        return self.own.union(self.properties, self.others)

    def __contains__(self, key: object) -> bool:
        """Return whether the class has a member of this key."""
        return key in self.own or key in self.properties or key in self.others

    def __iter__(self) -> Iterator[str]:
        """Iterate over the keys."""
        return iter(self.keys)

    def __len__(self) -> int:
        """Return the number of keys."""
        return len(self.keys)

    def inherited(self, key: str, *, method: bool) -> InheritedMember | None:
        """Return where the member that a key names comes from.

        Parameters
        ----------
        key : str
            A member key.
        method : bool
            Of a property and a method of the key, take the method.

        Returns
        -------
        InheritedMember or None
            `None` for a member that the class declares itself.
        """
        asked, other = self.properties.get(key), self.others.get(key)
        if method:
            asked, other = other, asked
        # One that is beside another leaves the key to it: the class's own.
        return asked or (None if other is None or other.beside else other)


Members = Callable[[PathReference], Collection[str] | None]
"""Gives the member keys of a file; `None` when nobody knows them.

`MemberKeys` also tell what a class inherits. The members of any other
collection are taken to be the file's own.
"""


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
    by_name : bool
        A folder that is searched for names has the file: not when a path, the
        current class or a private folder gave it.
    placed : PathReference or None
        For the method file beside a property of its name, its path: the
        property has the row's with the key.
    inherited : InheritedMember or None
        For a member that the row's class inherits, where it comes from.
    """

    entry: Entry
    member: str | None = None
    by_name: bool = False
    placed: PathReference | None = None
    inherited: InheritedMember | None = None

    @property
    def reference(self) -> PathReference:
        """The object's reference; a member's is made with the row's separator.

        For an inherited member whose path under the class is another member's
        it is that in the class that declares it.
        """
        if self.placed is not None:
            return self.placed
        if self.inherited is not None and self.inherited.beside:
            return self.inherited.declared
        if self.member is None:
            return self.entry.reference
        return self.entry.reference.with_member(
            self.member, self.entry.member_separator
        )


@dataclass(frozen=True)
class NotFound:
    """Nothing that the context accepts.

    Attributes
    ----------
    other : Found or None
        The object that the text means, of a type that the context does not
        accept.
    lacking : Found or None
        When no object is found: the member that the text names of a file that
        does not have it.
    """

    other: Found | None = None
    lacking: Found | None = None


def member_found(
    table: NameTable,
    entry: Entry,
    key: str,
    known: Collection[str] | None,
    *,
    method: bool,
    by_name: bool = False,
) -> Found:
    """Return the member that a key names in a class.

    Parameters
    ----------
    table : NameTable
        The rows of the project.
    entry : Entry
        The row of the class.
    key : str
        The member key.
    known : collection of str or None
        What `Members` gives for the class.
    method : bool
        Of a property and a method of the key, return the method.
    by_name : bool
        `Found.by_name`.

    Returns
    -------
    Found
        The member, whether or not the class has it.
    """
    inherited = None
    if isinstance(known, MemberKeys):
        inherited = known.inherited(key, method=method)
    placed = None
    if method and inherited is None:
        own = entry.reference.with_member(key, entry.member_separator)
        placed = table.method_beside(own)
    return Found(entry, key, by_name, placed, inherited)


# --- The lookup -------------------------------------------------------------

_Accepts = frozenset[ObjectType] | None
_NAMESPACE_ONLY = frozenset({NAMESPACE})


def _accepted(found: Found, accepts: _Accepts) -> bool:
    """Whether a caller takes an object.

    A row without a type only for `None`. A member of a row has a type that
    the table does not know: any type of a member will do.
    """
    if accepts is None:
        return True
    if found.member is not None:
        return any(object_type.member for object_type in accepts)
    return found.entry.object_type in accepts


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


def _names(text: str, context: Context) -> Iterator[tuple[str, bool]]:
    """Yield the MATLAB names a text is read as, each with whether it is whole.

    A name in the current namespace is tried first; before it, one written in
    full.
    """
    namespace = context.namespace
    if namespace is not None:
        if in_full(text, namespace):
            yield text, True
        yield f"{namespace}.{text}", False
    yield text, True


class _Lacks(Exception):
    """A step chose a file, and the file does not have the member."""

    def __init__(self, found: Found | None) -> None:
        super().__init__()
        self.found = found


class _Ambiguous(Exception):
    """Names that differ in letter case have the text: the lookup ends."""


class _Search:
    """One lookup: a table, a context and what is known of members."""

    def __init__(
        self, table: NameTable, context: Context, members: Members | None, fold: bool
    ) -> None:
        self.table = table
        self.context = context
        self.members = members
        self.fold = fold
        self.lacking: Found | None = None

    # The rows of a name.

    def _rows(self, name: str) -> tuple[Entry, ...]:
        return self.table.folded(name) if self.fold else self.table.named(name)

    def files_of(self, name: str) -> list[Entry]:
        """Return the files of a MATLAB name on the search path (2.4 to 2.7).

        The first folder wins. In one folder a file comes before one of its
        class folder, and then the precedence of the file types decides. There
        is one file for each spelling of the name in that folder: more than one
        only without regard to letter case.
        """
        placed = [
            (place, entry)
            for entry in self._rows(name)
            if entry.reference.file is not None
            and not entry.by_hand
            and (place := self.table.place(entry, self.context)) is not None
        ]
        first = min((place for place, _ in placed), default=None)
        return _one_for_each_name(entry for place, entry in placed if place == first)

    def with_key(self, entry: Entry, key: str, *, by_name: bool = False) -> str | None:
        """Return a member key as the file has it, or `None`."""
        if not entry.member_separator or not is_member_key(key):
            return None
        known = None if self.members is None else self.members(entry.reference)
        if known is None or key in known:
            return key
        if self.fold:
            same = [each for each in known if each.casefold() == key.casefold()]
            if len(same) == 1:
                return same[0]
        self.lacking = self.lacking or Found(entry, key, by_name=by_name)
        return None

    def member(self, entry: Entry, key: str, *, by_name: bool = False) -> Found:
        """Return the member of a file with this key.

        Of a property and a method of one name it is the method, as for
        MATLAB's ``help``, but for a caller that takes properties and no
        methods (``tests/matlab_runs/matlab-checks-24.md``, sections 1 and 4).
        """
        method = not takes_property(self.context.accepts)
        known = None if self.members is None else self.members(entry.reference)
        return member_found(
            self.table, entry, key, known, method=method, by_name=by_name
        )

    # The steps.

    def path(self, text: str) -> Found | None:
        """Return the object of a path."""
        path = resolve_relative(text, self.context.folder or ROOT)
        found = None if path is None else row_for(self.table, path)
        if found is None or found.member is None:
            return found
        if self.with_key(found.entry, found.member) is None:
            return None
        known = None if self.members is None else self.members(found.entry.reference)
        if found.placed is not None or not isinstance(known, MemberKeys):
            return found
        # Of a property and a method the property has the path, or the class's own.
        inherited = known.inherited(found.member, method=False)
        if inherited is not None and inherited.beside:
            return found
        return replace(found, inherited=inherited)

    def in_class(self, text: str) -> Found | None:
        """Return the member of the current class with this key.

        A class of no file type, such as one written by hand without a file,
        has the separator ``.``. The name of the class is its constructor only
        where classes are not looked for.
        """
        current_class = self.context.current_class
        if current_class is None or not is_member_key(text):
            return None
        accepts = self.context.accepts
        if text == current_class.stem and accepts is not None and CLASS in accepts:
            return None
        separators = dict(self.table.syntax.separators)
        separator = separators.get(current_class.extension or "", ".")
        row = self.table.by_reference(current_class.with_member(text, separator))
        if row is not None:
            return Found(row)
        entry = self.table.by_reference(current_class)
        if entry is None:
            return None
        before = self.lacking
        key = self.with_key(entry, text)
        # A name that is no member is looked up elsewhere: the class lacks nothing.
        self.lacking = before
        return None if key is None else self.member(entry, key)

    def private(self, text: str) -> Found | None:
        """Return the file of the private folder beside the text."""
        folder = self.context.folder
        if folder is None:
            return None
        if not _is_private(folder):
            folder = folder.with_folder("private")
        rows = (
            entry
            for entry in self._rows(text)
            if entry.reference.file is not None and entry.reference.folder == folder
        )
        return _only([Found(entry) for entry in _one_for_each_name(rows)])

    def file(self, name: str) -> Found | None:
        """Return the file of a name, or the member of a file.

        A file that has the whole name comes before every member: the function
        ``f`` of the namespace ``+Cls`` before the method ``f`` of the class
        ``Cls`` (``tests/matlab_runs/matlab-checks-20.md``, section 2). The
        file is chosen first, then its member.
        """
        whole = [Found(entry, by_name=True) for entry in self.files_of(name)]
        if whole:
            return _only(whole)
        for end in range(len(name) - 1, 0, -1):
            files = self.files_of(name[:end])
            owners = [
                entry
                for entry in files
                if entry.member_separator
                and name.startswith(entry.member_separator, end)
            ]
            for entry in owners:
                rest = name[end + len(entry.member_separator) :]
                key = self.with_key(entry, rest, by_name=True)
                if key is not None:
                    if len(files) > 1:
                        raise _Ambiguous
                    return self.member(entry, key, by_name=True)
            if owners:
                return None
        return None

    def _in_namespace(self, name: str, text: str) -> Found | None:
        """Return the file or member of a name in the current namespace.

        Where the class of the namespace, or one above it, lacks the member, or
        the text could be a whole name, that says nothing about the text: it
        leaves the namespace out. A file whose members nobody knows has the
        member, but not when the text could be a whole name.
        """
        namespace = self.context.namespace or ""
        whole = in_full(text, namespace)
        before = self.lacking
        self.lacking = None
        found = self.file(name)
        lacking = self.lacking
        self.lacking = before
        if found is None:
            owner = "" if lacking is None else lacking.entry.matlab_name or ""
            if not whole and len(owner) > len(namespace):
                raise _Lacks(lacking)
            return None
        if found.member is None or self.members is None:
            return found
        unknown = self.members(found.entry.reference) is None
        return None if unknown and whole else found

    def namespace(self, name: str) -> Found | None:
        """Return the namespace object of a name, wherever its folders are.

        A table without it, of objects that pages describe, may have one of
        its folders: that is then what stands for the namespace.
        """
        named = [row for row in self._rows(name) if row.reference.file is None]
        rows = [row for row in named if row.object_type == NAMESPACE] or [
            row for row in named if row.is_folder and not row.private
        ]
        return Found(rows[0]) if len(rows) == 1 else None

    def by_hand(self, name: str) -> Found | None:
        """Return the object of a name that only a page has."""
        rows = (row for row in self.table.named(name) if row.by_hand)
        if self.context.no_member:
            rows = (row for row in rows if not _is_member_type(row.object_type))
        row = next(rows, None)
        return None if row is None else Found(row)

    def name(self, text: str) -> Found | None:
        """Return the object of a MATLAB name: the first step that has one."""
        context = self.context
        names = tuple(_names(text, context))
        if context.accepts == _NAMESPACE_ONLY:
            for name, _ in names:
                if found := self.namespace(name):
                    return found
        if found := self.in_class(text):
            return found
        for name, whole in names[:-1]:
            found = (
                self.file(name) or self.namespace(name)
                if whole
                else self._in_namespace(name, text)
            )
            if found := found or self.by_hand(name):
                return found
        return (
            self.private(text)
            or self.file(text)
            or self.namespace(text)
            or self.by_hand(text)
        )


def _one_for_each_name(entries: Iterable[Entry]) -> list[Entry]:
    """Return the file that MATLAB chooses for each MATLAB name of one folder."""
    chosen: dict[str | None, Entry] = {}
    for entry in sorted(entries, key=folder_order):
        chosen.setdefault(entry.matlab_name, entry)
    return list(chosen.values())


def _only(found: list[Found]) -> Found | None:
    """Return the one object, or `None` without one; several end the lookup."""
    if len(found) > 1:
        raise _Ambiguous
    return found[0] if found else None


def folder_order(entry: Entry) -> tuple[bool, int, str]:
    """Return the order of the files of one name in one folder, as a sort key.

    ``f.mlapp``, ``f.m``, ``@f/f.mlapp``, ``@f/f.m``
    (``tests/matlab_runs/matlab-checks-9.md``).

    Parameters
    ----------
    entry : Entry
        The row of a file.

    Returns
    -------
    tuple
        Whether it is in a class folder, its precedence, and its path.
    """
    reference = entry.reference
    in_class_folder = reference.folders[-1:] != () and reference.folders[-1][0] == "@"
    return in_class_folder, -entry.precedence, str(reference)


def row_for(table: NameTable, path: str) -> Found | None:
    """Return the object of a path from the project root.

    Parameters
    ----------
    table : NameTable
        The rows.
    path : str
        The path. That of a method file is its method. That of a namespace
        object is none: a page writes it by its MATLAB name.

    Returns
    -------
    Found or None
        The row, or a member of one, whether or not the file has it.
    """
    reference = parse_reference(path, table.syntax)
    if reference is not None:
        if reference.namespace:
            return None
        reference = table.meant(reference)
        member = table.as_member(reference)
        if member != reference and member.parent is not None:
            entry = table.by_reference(member.parent)
            if entry is not None and entry.member_separator:
                return Found(entry, member.member, placed=reference)
        entry = table.by_reference(reference)
        if entry is not None:
            return Found(entry)
        file = reference.parent
        if reference.member is not None and file is not None:
            entry = table.by_reference(file)
            if entry is not None and entry.member_separator == reference.separator:
                return Found(entry, reference.member)
    return next(map(Found, table.by_text(path)), None)


def _lookup_text(text: str) -> str:
    """Return the text the lookup steps search for; empty when none.

    The text is stripped, loses one ``()`` at its end and is put in NFC.
    """
    return unicodedata.normalize("NFC", text.strip().removesuffix("()"))


def resolve(
    table: NameTable,
    text: str,
    context: Context,
    members: Members | None = None,
    *,
    fold: bool = False,
) -> Found | NotFound:
    """Return the object that a text means.

    Parameters
    ----------
    table : NameTable
        The rows to search.
    text : str
        The text as written.
    context : Context
        Where the text stands and which object types the caller takes.
    members : callable, optional
        Gives the member keys of a file of the table. Without it, or where it
        gives `None`, a file with a member separator is taken to have every
        member.
    fold : bool, optional
        Look the MATLAB name up without regard to letter case.

    Returns
    -------
    Found or NotFound
        `Found` when ``context.accepts`` takes the object. Otherwise
        `NotFound`, whose `other` is the object it does not take. An inherited
        member that is not taken leaves the text to what it finds without it.
    """
    text = _lookup_text(text)
    if not text:
        return NotFound()
    search = _Search(table, context, members, fold)
    try:
        found = search.path(text) if is_path(text) else search.name(text)
    except _Lacks as lacks:
        return NotFound(lacking=lacks.found)
    except _Ambiguous:
        return NotFound()
    if found is None:
        return NotFound(lacking=search.lacking)
    if _accepted(found, context.accepts):
        return found
    if (
        found.inherited is not None
        and members is not None
        and takes_no_member(context.accepts)
        and not names_owner(text, table.syntax)
    ):
        # A directive that takes no members, with a name alone: what the class
        # only inherits does not hide a class or a function of the name. For
        # such a caller a member that the class declares itself is what the text
        # means, also beside an inherited one.
        again = resolve(table, text, context, _own_only(members), fold=fold)
        other = again if isinstance(again, Found) else again.other
        if other is again or (
            other is not None
            and (other.entry, other.member) == (found.entry, found.member)
        ):
            return again
    return NotFound(found)


def _is_member_type(object_type: ObjectType | None) -> bool:
    return object_type is not None and object_type.member


def names_owner(text: str, syntax: ReferenceSyntax) -> bool:
    """Return whether a text can name a member with its owner.

    Parameters
    ----------
    text : str
        The text of a role or a directive.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types.

    Returns
    -------
    bool
        For a path, and for a name with a member separator, such as ``Tank.level``.
    """
    return is_path(text) or any(end in text for _, end in syntax.separators if end)


def _own_only(members: Members) -> Members:
    """Return what gives the members that a class declares itself."""

    def own(file: PathReference) -> Collection[str] | None:
        known = members(file)
        return known.own if isinstance(known, MemberKeys) else known

    return own


def find_file(table: NameTable, name: str, context: Context) -> Found | None:
    """Return the file of a full MATLAB name, as code finds a superclass.

    Parameters
    ----------
    table : NameTable
        The rows to search.
    name : str
        The name, as written after ``<``.
    context : Context
        Where the text of the class's file stands. Its current folder, ``top``
        and ``bottom`` count; its namespace and its private folder do not.

    Returns
    -------
    Found or None
        The file, of any type; no member and no namespace object.
    """
    files = _Search(table, context, None, fold=False).files_of(_lookup_text(name))
    return _only([Found(entry, by_name=True) for entry in files])


# --- What the search path chose, and what it does not have ------------------


def shadowed(table: NameTable, found: Found, context: Context) -> tuple[Entry, ...]:
    """Return the files that the found one shadows.

    Parameters
    ----------
    table : NameTable
        The rows that `resolve` searched.
    found : Found
        What it found.
    context : Context
        Where the text stands.

    Returns
    -------
    tuple of Entry
        The other files of the same MATLAB name in the folders that are
        searched for names, in their order. None for a file that no such
        folder gave: one found by a path or in a private folder.
    """
    entry = found.entry
    name = entry.matlab_name
    if not found.by_name or name is None:
        return ()
    placed = [
        (place, other)
        for other in table.named(name)
        if other.reference.file is not None
        and other != entry
        and (place := table.place(other, context)) is not None
    ]
    placed.sort(key=lambda each: (each[0], folder_order(each[1])))
    return tuple(other for _, other in placed)


@dataclass(frozen=True)
class OffPath:
    """What finds the files that have a name but lie where it is not searched.

    Attributes
    ----------
    found : tuple of Found
        The files, or their members, sorted by reference text.
    end : str
        Where the folder of the first one must be added, so that the name finds
        it: ``bottom``, ``top``, or ``start of top`` when a folder that ``top``
        has already would come before it.
    """

    found: tuple[Found, ...]
    end: str


def _off_path_files(
    table: NameTable, name: str, context: Context, *, fold: bool
) -> list[Entry]:
    """Return the files of a MATLAB name that no searched folder brings."""
    return [
        entry
        for entry in (table.folded(name) if fold else table.named(name))
        if entry.reference.file is not None
        and not entry.by_hand
        and not entry.private
        and table.place(entry, context) is None
    ]


def _beside(
    table: NameTable, text: str, context: Context, members: Members | None, fold: bool
) -> Iterator[list[Found]]:
    """Yield the files with a name that no searched folder brings.

    One list for each reading of the text, in the order of the lookup: the
    files of the whole name, then the members of the files of each start of it.
    """
    search = _Search(table, context, members, fold)
    files = partial(_off_path_files, table, context=context, fold=fold)
    for name, _ in _names(text, context):
        yield [Found(entry) for entry in files(name)]
        for end in range(len(name) - 1, 0, -1):
            found = []
            for entry in files(name[:end]):
                separator = entry.member_separator
                if not separator or not name.startswith(separator, end):
                    continue
                key = search.with_key(entry, name[end + len(separator) :])
                if key is not None:
                    found.append(search.member(entry, key))
            yield found


def off_path(
    table: NameTable,
    text: str,
    context: Context,
    members: Members | None = None,
    *,
    fold: bool = False,
) -> OffPath | None:
    """Return the files that a name finds once their folder is on the path.

    Each is tried: the text is looked up with the folder of the file at the end
    of ``bottom``, then at the end and at the start of ``top``.

    Parameters
    ----------
    table : NameTable
        The rows that `resolve` searched.
    text : str
        The text, which `resolve` does not find.
    context : Context
        Where it stands.
    members : callable, optional
        As for `resolve`.
    fold : bool, optional
        As for `resolve`.

    Returns
    -------
    OffPath or None
        The files of the first reading of the text that has one. `None` for a
        path, when no place makes the name find such a file, and when two files
        that differ in letter case end the lookup already.
    """
    text = _lookup_text(text)
    if not text or is_path(text):
        return None
    try:
        with suppress(_Lacks):
            _Search(table, context, members, fold).name(text)
    except _Ambiguous:
        return None

    def end_for(wanted: Found) -> str | None:
        folder = (wanted.entry.folder,)
        top, bottom = context.top, context.bottom
        for end, here in (
            ("bottom", replace(context, bottom=(*bottom, *folder))),
            ("top", replace(context, top=(*top, *folder))),
            ("start of top", replace(context, top=(*folder, *top))),
        ):
            result = resolve(table, text, here, members, fold=fold)
            found = result.other if isinstance(result, NotFound) else result
            if found is not None and found.reference == wanted.reference:
                return end
        return None

    for group in _beside(table, text, context, members, fold):
        group.sort(key=lambda each: str(each.reference))
        placed = [(each, end) for each in group if (end := end_for(each))]
        if placed:
            return OffPath(tuple(each for each, _ in placed), placed[0][1])
    return None


def off_path_class(table: NameTable, name: str, context: Context) -> OffPath | None:
    """Return the classes that a superclass finds once their folder is on the path.

    Each is tried with `find_file`, with its folder at the end of ``bottom``. No
    other place helps more, since no searched folder has a file of the name.

    Parameters
    ----------
    table : NameTable
        The rows that `find_file` searched.
    name : str
        The name, as written after ``<``, which `find_file` does not find.
    context : Context
        As for `find_file`.

    Returns
    -------
    OffPath or None
        The classes; `None` without one. A file that is no class is none of
        them, since MATLAB refuses it as a superclass.
    """
    found = []
    for entry in _off_path_files(table, _lookup_text(name), context, fold=False):
        object_type = entry.object_type
        object_class = None if object_type is None else object_type.object_class
        if not issubclass(object_class or FunctionObject, ClassObject):
            continue
        here = replace(context, bottom=(*context.bottom, entry.folder))
        chosen = find_file(table, name, here)
        if chosen is not None and chosen.entry == entry:
            found.append(chosen)
    found.sort(key=lambda each: str(each.reference))
    return OffPath(tuple(found), "bottom") if found else None


# --- What to write for an object --------------------------------------------


def name_first(
    table: NameTable, path: str, context: Context, members: Members | None = None
) -> str:
    """Return what a page writes for the object of a path: its MATLAB name first.

    Parameters
    ----------
    table : NameTable
        The rows of the project.
    path : str
        The path as a page can write it; a MATLAB name stays as it is.
    context : Context
        Where the text stands.
    members : callable, optional
        As for `resolve`.

    Returns
    -------
    str
        The MATLAB name when the search path finds the object by it, and it
        finds the object from here too. Else ``path``: for a folder, and for a
        file that is shadowed, off the search path, private or not callable.
    """

    def find(text: str, where: Context) -> Found | None:
        result = resolve(table, text, where, members)
        return result.other if isinstance(result, NotFound) else result

    found = find(path, context)
    if found is None or found.entry.is_folder or found.entry.matlab_name is None:
        return path
    name = found.entry.matlab_name
    if found.member is not None:
        name = member_name(name, found.member, found.entry.member_separator)
    for where in (Context(accepts=context.accepts), context):
        by_name = find(name, where)
        if by_name is None or by_name.reference != found.reference:
            return path
    return name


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

    `None` too when the name finds something else, such as a class of the same
    name, or nothing, as when a page describes several folders of the namespace
    and not the namespace, and for a ``+`` folder that is no folder of a
    namespace, such as one in a private folder. The row of the folder says so;
    without one, the folders above it do.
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
    result = resolve(table, name, replace(context, namespace=None))
    found = result.other if isinstance(result, NotFound) else result
    if found is None or found.entry.object_type not in {FOLDER, NAMESPACE}:
        return None
    return name


def _near_path(table: NameTable, path: str, context: Context) -> _Hint | None:
    """Return the hint for a path from the project root, or `None`."""
    file = parse_reference(path.rstrip("/"), table.syntax)
    folder = parse_reference(f"{path.rstrip('/')}/", table.syntax)
    if path.endswith("/") and file is not None and file.file is not None:
        # As the lookup finds it: a member and a method file may have no row.
        return (_FILE, (str(file),)) if row_for(table, str(file)) else None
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
        if any(each.endswith(end) for each in ends) and (row_for(table, path + member)):
            found.append(path + member)
    return sorted(found)


def _start(table: NameTable, text: str, context: Context) -> tuple[str, ...]:
    """Return the paths to write for a text that is a path without its start."""
    here = context.folder or ROOT
    for start, folder in (("./", here), ("/", ROOT)):
        near = _near_path(table, f"{folder}{text}", context)
        if near is not None:
            return near[1]
        if here == ROOT and start == "./":
            continue
        if row_for(table, f"{folder}{text}"):
            return (f"{start}{text}",)
    paths: list[str] = []
    for path in _paths_ending(table, text):
        near = _near_path(table, path, context)
        paths += (path,) if near is None else near[1]
    return tuple(dict.fromkeys(paths))


def _not_by_name(table: NameTable, text: str, context: Context) -> tuple[str, ...]:
    """Return the paths of the files that a name means and does not find.

    The files with this stem that a page finds by their paths only: a private
    file, a file MATLAB cannot call and one it reads by name. A method file is
    one only with its class: a page names its method. Then the off-path files
    with this MATLAB name, and their members.
    """
    groups = _beside(table, _lookup_text(text), context, None, False)
    found = {str(each.reference) for each in next(filter(None, groups), ())}
    for entry in table.ending(text):
        reference = entry.reference
        if reference.stem != text:
            continue
        method = table.as_member(reference)
        if method != reference and method.parent is not None:
            entry = table.by_reference(method.parent) or entry
        if entry.private or entry.matlab_name is None:
            found.add(str(reference))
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
        3. The stem of files that no MATLAB name finds from here, or the
           MATLAB name of off-path files.
        4. A folder of the current folder or of the root without its ``/``.
           It comes before 3 when only folders are accepted.
    """
    text = _lookup_text(text)
    here = context.folder or ROOT
    if is_path(text):
        path = resolve_relative(text, here)
        near = None if path is None else _near_path(table, path, context)
        return None if near is None else NearMiss(text, *near)
    written = parse_reference(f"/{text}", table.syntax)
    if "/" in text or (written is not None and written.file is not None):
        return NearMiss(text, _NAME, _start(table, text, context))
    files = _not_by_name(table, text, context)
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
    here = context.folder or ROOT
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
