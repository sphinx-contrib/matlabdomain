"""``objects``: the parse stage.

A file's parsed object, on first request. An `ObjectStore` asks the file's
file type to parse it, through the guard of `filetype`, and keeps the result
for the build, in this process. It also does what needs more than one file:
it puts the method files of a class folder into their class, finds a member
by its path reference, and finds the superclasses of a class and the members
the class inherits from them.

The module hides when a file is parsed and how often. It reads no file
itself, writes nothing, and keeps nothing between builds.
"""

from collections.abc import Collection
from dataclasses import dataclass, replace
from functools import cache

from sphinxcontrib.matlab.filetype import Failed, FileTypes, parse_file
from sphinxcontrib.matlab.index import FileRecord, ProjectIndex
from sphinxcontrib.matlab.model import (
    METHOD,
    STATIC_METHOD,
    Attributes,
    ClassObject,
    EnumerationMember,
    Event,
    FunctionObject,
    Method,
    Object,
    ProjectWarning,
    Property,
    access,
)
from sphinxcontrib.matlab.naming import PathReference, is_method_file_key
from sphinxcontrib.matlab.resolution import Found, find_file


@dataclass(frozen=True)
class Loaded:
    """The object of a project file, with what came with its parse.

    Attributes
    ----------
    object : Object or None
        The object; `None` exactly when the file has no classification.
    warnings : tuple of ProjectWarning
        The parse-stage warnings of every file in `files`, in that order, and
        after them, for a class, those of putting its method files in.
    files : tuple of PathReference
        The files the object was made from, the file itself first.
    unreadable : bool
        Whether the file itself could not be read when it was parsed.
    """

    object: Object | None
    warnings: tuple[ProjectWarning, ...] = ()
    files: tuple[PathReference, ...] = ()
    unreadable: bool = False


@dataclass(frozen=True)
class Superclass:
    """One superclass of a class.

    Attributes
    ----------
    name : str
        The name after ``<``, as written.
    reference : PathReference or None
        The file of the project that defines the class; `None` when the
        lookup of the name finds no file, or one that is no class.
    found : Found or None
        What the lookup of the name finds, a class or not.
    """

    name: str
    reference: PathReference | None = None
    found: Found | None = None


@dataclass(frozen=True)
class Inherited:
    """A member that a class inherits.

    Attributes
    ----------
    member : Object
        The member, as its own class declares it.
    owner : PathReference
        The file of the class that declares it.
    reference : PathReference
        Its path reference in the class that inherits it: ``/Sub.m.area``, or
        ``/Sub.m.area@Base`` where the class has ``/Sub.m.area`` too, a
        property for a method and a method for a property.
    """

    member: Object
    owner: PathReference
    reference: PathReference


@dataclass(frozen=True)
class Inheritance:
    """What a class inherits from the project classes among its superclasses.

    Attributes
    ----------
    members : tuple of Inherited
        The inherited members, in the order the superclasses were walked.
    classes : tuple of PathReference
        The files of the superclasses that were walked, in order.
    warnings : tuple of ProjectWarning
        One for each property and method of one name that meet in this class.
    """

    members: tuple[Inherited, ...] = ()
    classes: tuple[PathReference, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()


class ObjectStore:
    """The parsed objects of one build, in one process.

    A file is parsed at most once, however it is reached. Each file is parsed
    with the read settings it was classified with, those of the index.

    Parameters
    ----------
    index : ProjectIndex
        The index of the build.
    file_types : FileTypes
        The file types the index was built with.
    """

    def __init__(self, index: ProjectIndex, file_types: FileTypes) -> None:
        self._index = index
        self._file_types = file_types
        self._loaded: dict[PathReference, Loaded] = {}

    def get(self, reference: PathReference) -> Loaded:
        """Return the object of a project file, parsing it on first request.

        The class file of a class folder gets the method files of the folder
        among its members. A later request returns the same `Loaded` and
        reads nothing.

        Parameters
        ----------
        reference : PathReference
            The reference of a file record of the index.

        Returns
        -------
        Loaded
            The object, its warnings and the files it was made from. A file
            that cannot be read or parsed gives the object without content
            and one warning.

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        ValueError
            When no file type of the store takes the file: the store was not
            given the file types the index was built with.
        """
        loaded = self._loaded.get(reference)
        if loaded is not None:
            return loaded
        record = self._index.files.get(reference)
        if record is None:
            raise KeyError(str(reference))
        loaded = self._parse(record)
        parsed = loaded.object
        folder = self._index.folders[reference.folder]
        if isinstance(parsed, ClassObject) and folder.class_file == reference:
            loaded = self._with_method_files(record, parsed, loaded)
        # Kept only once it is whole: a call that raised keeps nothing.
        self._loaded[reference] = loaded
        return loaded

    def member(self, reference: PathReference) -> Object | None:
        """Return the member that a member reference names.

        Parameters
        ----------
        reference : PathReference
            A member reference, or that of a method file beside a property of
            its name.

        Returns
        -------
        Object or None
            The member of the file's object whose key is the reference's,
            compared exactly; `None` when the index has no such file, the
            file has no classification, or its object has no such member.

        Raises
        ------
        ValueError
            When the reference names no member.
        """
        named = self._index.member_of(reference)
        if named is None:
            raise ValueError(f"{reference} names no member.")
        file, key = named
        if file not in self._index.files:
            return None
        same = (member for member in self._members(file) if member.key == key)
        return next(
            (each for each in same if self.reference_of(file, each) == reference), None
        )

    def reference_of(self, file: PathReference, member: Object) -> PathReference:
        """Return the path reference of a member where it is declared.

        Parameters
        ----------
        file : PathReference
            The file of the class or other object that declares it.
        member : Object
            One of the members that `get` gives for that file.

        Returns
        -------
        PathReference
            The member reference, ``/@Box/Box.m.open``; for the method of a
            method file beside a property of its name, that of the method
            file, ``/@Box/area.m``.
        """
        if isinstance(member, Method) and member.file is not None:
            return self._index.methods()[member.file]
        return file.with_member(member.key, self._index.files[file].member_separator)

    def superclasses(self, class_reference: PathReference) -> tuple[Superclass, ...]:
        """Return the direct superclasses of a class, in the order it names them.

        Parameters
        ----------
        class_reference : PathReference
            The reference of a file record of the index.

        Returns
        -------
        tuple of Superclass
            One for each name after ``<``; none for an object that is no
            class. The name is a full MATLAB name: it is looked up on the
            search path that the class's file has, with its current folder,
            and not in the class's namespace or its private folder
            (``tests/matlab_runs/matlab-checks-5.md``).

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        """
        parsed = self.get(class_reference).object
        if not isinstance(parsed, ClassObject):
            return ()
        here = self._index.text_context(class_reference)
        table = self._index.names(self._file_types)
        return tuple(
            self._superclass(name, find_file(table, name, here))
            for name in parsed.superclasses
        )

    @staticmethod
    def _superclass(name: str, found: Found | None) -> Superclass:
        """Return a superclass from what the lookup of its name gives."""
        object_type = None if found is None else found.entry.object_type
        object_class = None if object_type is None else object_type.object_class
        if found is None or not issubclass(object_class or Object, ClassObject):
            return Superclass(name, None, found)
        return Superclass(name, found.reference, found)

    def inherited(
        self, class_reference: PathReference, stop: Collection[str] = ()
    ) -> Inheritance:
        """Return the members a class inherits from the project's classes.

        The superclasses are walked depth-first, left to right: one, then its
        superclasses, then the next one. Each class is walked once. Of several
        that declare a member of one key, the first owns it, but a class that
        overrides the member of its superclass comes before that superclass, and
        an abstract member comes last (``tests/matlab_runs/matlab-checks-26.md``,
        sections 1 and 3). The keys of the class's own members are taken first. A
        property and a method of one key leave each other's place free: MATLAB has
        both, from whichever classes they come (``matlab-checks-24.md``, sections
        4 and 5). A constructor, an enumeration member and a private member are
        not inherited.

        Parameters
        ----------
        class_reference : PathReference
            The reference of a file record of the index.
        stop : collection of str
            A superclass whose file's stem or whose MATLAB name is among these
            is not walked, nor its superclasses through it. One `str` is one name.
            It leaves out members, and never gives one that the class does not
            have: a member that a stopped superclass owns has no other owner.

        Returns
        -------
        Inheritance
            The inherited members, each with the file of the class that
            declares it, the superclasses that were walked, and the warnings.

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        """
        if isinstance(stop, str):
            stop = (stop,)
        every = self._above(class_reference)
        classes = self._above(class_reference, stop) if stop else every
        owned = self._owned(class_reference, every)
        # The path of a member does not depend on where the caller stops.
        owners = {
            (member.key, isinstance(member, Method)): owner
            for owner, members in owned.items()
            for member in members
        }
        properties = {
            member.key
            for members in owned.values()
            for member in members
            if isinstance(member, Property)
        }
        own = {member.key for member in self._members(class_reference)}
        separator = self._index.files[class_reference].member_separator

        def placed(member: Object, owner: PathReference) -> Inherited:
            key, method = member.key, isinstance(member, Method)
            by = None
            if key in own or (method and key in properties):
                by = self._index.files[owners[key, method]].matlab_name
            reference = class_reference.with_member(key, separator, by)
            return Inherited(member, owner, reference)

        inherited = tuple(
            placed(member, owner) for owner in classes for member in owned[owner]
        )
        warnings = self._meetings(class_reference, inherited, every)
        return Inheritance(inherited, tuple(classes), warnings)

    def _meetings(
        self,
        class_reference: PathReference,
        inherited: tuple[Inherited, ...],
        superclasses: list[PathReference],
    ) -> tuple[ProjectWarning, ...]:
        """Return a warning for each property and method that meet in a class.

        They meet where the class has both and none of its superclasses has.
        A private member leaves its name to the other outside the class.
        """
        sides = [
            _Side(member, self.reference_of(class_reference, member), None)
            for member in self._members(class_reference)
        ]
        sides += [_Side(each.member, each.reference, each.owner) for each in inherited]
        shared = [side for side in sides if _is_shared(side.member)]
        methods = {
            side.member.key: side for side in shared if isinstance(side.member, Method)
        }
        met = {
            side.member.key: (side, methods[side.member.key])
            for side in shared
            if isinstance(side.member, Property) and side.member.key in methods
        }
        # The two of a class folder have the warning of `_with_method_files`.
        met = {key: two for key, two in met.items() if two[0].owner or two[1].owner}
        for above in superclasses if met else ():
            for key in self._both(above):
                met.pop(key, None)
        if not met:
            return ()
        record = self._index.files[class_reference]
        line = self._line(class_reference)
        return tuple(_meeting(record, *two, line) for two in met.values())

    def _both(self, reference: PathReference) -> set[str]:
        """Return the names that a class has as a property and as a method."""
        members = [*self._members(reference)]
        for owned in self._owned(reference, self._above(reference)).values():
            members += owned
        shared = [member for member in members if _is_shared(member)]
        methods = {member.key for member in shared if isinstance(member, Method)}
        return methods & {each.key for each in shared if isinstance(each, Property)}

    def _line(self, reference: PathReference) -> int | None:
        """Return the line of a file's object."""
        parsed = self.get(reference).object
        return None if parsed is None else parsed.line

    def _above(
        self, class_reference: PathReference, stop: Collection[str] = ()
    ) -> list[PathReference]:
        """Return the superclasses of a class, direct or not, depth-first."""
        walked = {class_reference}
        classes: list[PathReference] = []
        stack = [*reversed(self.superclasses(class_reference))]
        while stack:
            reference = stack.pop().reference
            if (
                reference is None
                or reference in walked
                or self._stopped(reference, stop)
            ):
                continue
            walked.add(reference)
            classes.append(reference)
            stack.extend(reversed(self.superclasses(reference)))
        return classes

    def _owned(
        self, class_reference: PathReference, superclasses: list[PathReference]
    ) -> dict[PathReference, list[Object]]:
        """Return the members a class inherits from each of its superclasses."""
        own = {
            place
            for member in self._members(class_reference)
            for place in _places(member)
        }
        declared = {
            reference: [
                member
                for member in self._members(reference)
                if own.isdisjoint(_places(member))
                and member.key != reference.stem
                and not isinstance(member, EnumerationMember)
                and access(member).level != "private"
            ]
            for reference in superclasses
        }
        declaring: dict[tuple[str, type[Object]], list[tuple[PathReference, Object]]]
        declaring = {}
        for reference, members in declared.items():
            for member in members:
                for place in _places(member):
                    declaring.setdefault(place, []).append((reference, member))
        above = cache(lambda reference: frozenset(self._above(reference)))

        def overridden(reference: PathReference, member: Object) -> bool:
            """Whether MATLAB takes the member of another class instead.

            That of a class below this one, else one that is not abstract.
            """
            return any(
                reference in above(other)
                or (_is_abstract(member) and not _is_abstract(instead))
                for place in _places(member)
                for other, instead in declaring[place]
                if other != reference and other not in above(reference)
            )

        taken: set[tuple[str, type[Object]]] = set()
        owned: dict[PathReference, list[Object]] = {}
        for reference, members in declared.items():
            owned[reference] = []
            for member in members:
                places = _places(member)
                if taken.isdisjoint(places) and not overridden(reference, member):
                    taken.update(places)
                    owned[reference].append(member)
        return owned

    def _members(self, reference: PathReference) -> tuple[Object, ...]:
        """Return the members of a file's object; none without an object."""
        parsed = self.get(reference).object
        return () if parsed is None else parsed.members

    def _stopped(self, reference: PathReference, stop: Collection[str]) -> bool:
        """Whether ``stop`` names the class of a file: its stem or MATLAB name."""
        return (
            reference.stem in stop or self._index.files[reference].matlab_name in stop
        )

    def _method_file(self, record: FileRecord) -> Loaded:
        """Return the object of a method file, parsing it on first request."""
        loaded = self._loaded.get(record.reference)
        if loaded is None:
            loaded = self._loaded[record.reference] = self._parse(record)
        return loaded

    def _parse(self, record: FileRecord) -> Loaded:
        """Return the object of one file alone, from its file type's parse."""
        reference = record.reference
        if record.object_type is None:
            return Loaded(None, (), (reference,))
        file_type = self._file_types.for_file(reference.file or "")
        if file_type is None:
            raise ValueError(
                f"No file type of the store takes {reference}; a store needs the "
                "file types its index was built with."
            )
        result = self._index.parsed(reference) or parse_file(
            file_type,
            record.project_file(),
            record.classified(self._file_types),
            self._index.settings.read_settings(file_type),
        )
        if isinstance(result, Failed):
            empty = self._file_types.object_type(record.object_type).empty()
            return Loaded(empty, (result.warning,), (reference,), result.unreadable)
        return Loaded(result.object, result.warnings, (reference,))

    def _with_method_files(
        self,
        record: FileRecord,
        parsed: ClassObject,
        own: Loaded,
    ) -> Loaded:
        """Return the class of a class folder with its method files put in.

        A method file follows the members of the ``classdef`` file. One beside
        a property of its key is a member too, as in MATLAB, with one warning.
        One with the key of another such member joins no class: the member
        stays, and an event or an enumeration member gets one warning, as
        MATLAB refuses that class.
        """
        reference = record.reference
        declared = {
            declaration.name: declaration.attributes
            for declaration in parsed.declarations
        }
        members = {member.key: member for member in parsed.members}
        beside = set(self._index.beside_properties().values())
        methods: list[Object] = []
        files = [reference]
        parse_warnings = [*own.warnings]
        clashes: list[ProjectWarning] = []
        stems: set[str] = set()
        for method_record in self._index.files_in(reference.folder):
            key = method_record.reference.stem or ""
            # A stem with white space at an end or an "@" is no key, so the file
            # cannot be a member: it stays the function of its own reference.
            # Of two method files with one stem, the first is the method.
            if (
                method_record.method_of != reference
                or not is_method_file_key(key)
                or key in stems
            ):
                continue
            declared_member = members.get(key)
            file = method_record.reference
            if isinstance(declared_member, Property) and file in beside:
                refused = key in declared
                # A private property leaves its name to the method.
                if refused or access(declared_member).level != "private":
                    clashes.append(
                        _property_and_method(
                            record, declared_member, file, refused=refused
                        )
                    )
            elif declared_member is not None:
                stems.add(key)
                # MATLAB runs a method of the classdef file instead of the file.
                if isinstance(declared_member, Event | EnumerationMember):
                    clashes.append(_clash(record, declared_member, file))
                continue
            loaded = self._method_file(method_record)
            function = loaded.object
            if not isinstance(function, FunctionObject):
                continue
            attributes = declared.get(key, Attributes())
            method = Method(
                object_type=(
                    STATIC_METHOD if attributes.get("Static") is True else METHOD
                ),
                key=key,
                help_text=function.help_text,
                help_line=function.help_line,
                line=function.line,
                signature=function.signature,
                attributes=attributes,
                file=file,
            )
            methods.append(method)
            stems.add(key)
            files.append(file)
            parse_warnings.extend(loaded.warnings)
        return Loaded(
            replace(parsed, members=(*members.values(), *methods)),
            (*parse_warnings, *clashes),
            tuple(files),
            own.unreadable,
        )


@dataclass(frozen=True)
class _Side:
    """A property or a method of a name that a class has twice.

    ``owner`` is the class that it is inherited from; `None` for the class's own.
    """

    member: Object
    reference: PathReference
    owner: PathReference | None


def _is_abstract(member: Object) -> bool:
    """Whether a property or a method is declared for other classes to write."""
    return (
        isinstance(member, Property | Method)
        and member.attributes.get("Abstract") is True
    )


def _is_shared(member: Object) -> bool:
    """Whether a member can share its name: a property or a method, not private."""
    return isinstance(member, Property | Method) and access(member).level != "private"


def _places(member: Object) -> tuple[tuple[str, type[Object]], ...]:
    """Return what a member takes in a class: its key as a property or a method.

    Any other member takes both.
    """
    for kind in (Property, Method):
        if isinstance(member, kind):
            return ((member.key, kind),)
    return (member.key, Property), (member.key, Method)


def _clash(
    record: FileRecord, member: Object, method_file: PathReference
) -> ProjectWarning:
    """Return the warning of a method file with the key of an event or enum member."""
    at = "" if member.line is None else f" at line {member.line}"
    message = (
        f"{record.reference} declares '{member.key}'{at} and has the method file "
        f"{method_file}, which MATLAB refuses; the method file is left out of "
        "the class."
    )
    return ProjectWarning("invalid_matlab", message, record.path, member.line)


def _property_and_method(
    record: FileRecord, member: Property, method_file: PathReference, *, refused: bool
) -> ProjectWarning:
    """Return the warning of a property and a method file of one name.

    MATLAB has both, but refuses the class when a ``methods`` block declares
    the method too (``tests/matlab_runs/matlab-checks-24.md``, sections 1 and 3).
    """
    file, key = record.reference, member.key
    at = "" if member.line is None else f" at line {member.line}"
    message = f"{file} declares the property '{key}'{at} and has the method file "
    if refused:
        message += (
            f"{method_file}, whose method it declares too, which MATLAB refuses; "
            "rename the property or the method."
        )
        return ProjectWarning("invalid_matlab", message, record.path, member.line)
    written = file.with_member(key, record.member_separator)
    message += f"{method_file}. {_both_written(written, method_file)}"
    return ProjectWarning("property_and_method", message, record.path, member.line)


def _meeting(
    record: FileRecord, prop: _Side, method: _Side, line: int | None
) -> ProjectWarning:
    """Return the warning of a property and a method that meet in a class.

    MATLAB has both (``tests/matlab_runs/matlab-checks-24.md``, section 5).
    """
    key, at = prop.member.key, ""
    own = next((side.member for side in (prop, method) if side.owner is None), None)
    # A method of a method file has its line in that file.
    if own is not None and not (isinstance(own, Method) and own.file is not None):
        line = own.line
        at = "" if line is None else f" at line {line}"
    has = [
        f"has the {kind} '{key}'{at}"
        if side.owner is None
        else f"inherits the {kind} '{key}' from {side.owner}"
        for kind, side in (("property", prop), ("method", method))
    ]
    # "inherits the property ... and the method ...", for two inherited ones.
    second = has[1] if own is not None else has[1].removeprefix("inherits ")
    message = (
        f"{record.reference} {has[0]} and {second}. "
        f"{_both_written(prop.reference, method.reference)}"
    )
    return ProjectWarning("property_and_method", message, record.path, line)


def _both_written(prop: PathReference, method: PathReference) -> str:
    """Return how to write a property and a method of one name, and what to do."""
    return (
        f"MATLAB has both: write {prop} for the property and {method} for the "
        "method. Rename one of them, or add 'mat.property_and_method' to "
        "suppress_warnings to keep both."
    )
