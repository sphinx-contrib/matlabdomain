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

from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace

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
from sphinxcontrib.matlab.naming import PathReference, is_member_key
from sphinxcontrib.matlab.resolution import (
    Found,
    InheritedMember,
    MemberKeys,
    find_file,
)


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
class Declared:
    """A member with the class that declares it, as a subclass inherits it.

    Attributes
    ----------
    member : Object
        The member.
    owner : PathReference
        The file of the class that declares it.
    reference : PathReference
        Its path reference there, as `ObjectStore.reference_of` gives it.
    """

    member: Object
    owner: PathReference
    reference: PathReference


@dataclass(frozen=True)
class Inheritance:
    """What a class inherits from the project classes among its superclasses.

    Attributes
    ----------
    members : tuple of Declared
        The inherited members, those of one owner together, in the order of
        `classes`.
    classes : tuple of PathReference
        The files of the superclasses: the direct ones in the order after ``<``,
        then their superclasses.
    beside : tuple of Declared
        Those of `members` whose path in the class, ``/Sub.m.level``, is the one
        of another member: of a property and a method of one name the class's
        own has it, else the property.
    """

    members: tuple[Declared, ...] = ()
    classes: tuple[PathReference, ...] = ()
    beside: tuple[Declared, ...] = ()


class ObjectStore:
    """The parsed objects of one build, in one process.

    A file is parsed at most once, however it is reached. Each file is parsed
    with the read settings it was classified with, those of the index. What a
    class inherits is worked out once too.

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
        self._direct: dict[PathReference, tuple[Superclass, ...]] = {}
        self._above: dict[PathReference, dict[PathReference, None]] = {}
        self._passed_on: dict[PathReference, tuple[Declared, ...]] = {}
        self._inheritance: dict[PathReference, Inheritance] = {}
        self._keys: dict[PathReference, MemberKeys | None] = {}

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
        direct = self._direct.get(class_reference)
        if direct is None:
            parsed = self.get(class_reference).object
            here = self._index.text_context(class_reference)
            table = self._index.names(self._file_types)
            names = parsed.superclasses if isinstance(parsed, ClassObject) else ()
            direct = self._direct[class_reference] = tuple(
                self._superclass(name, find_file(table, name, here)) for name in names
            )
        return direct

    @staticmethod
    def _superclass(name: str, found: Found | None) -> Superclass:
        """Return a superclass from what the lookup of its name gives."""
        object_type = None if found is None else found.entry.object_type
        object_class = None if object_type is None else object_type.object_class
        if found is None or not issubclass(object_class or Object, ClassObject):
            return Superclass(name, None, found)
        return Superclass(name, found.reference, found)

    def inherited(self, class_reference: PathReference) -> Inheritance:
        """Return the members a class inherits from the project's classes.

        MATLAB's choice of the class that a member comes from
        (``tests/matlab_runs/matlab-checks-26.md`` and ``matlab-checks-27.md``):
        of several superclasses that declare a member of one key, a class that
        derives from another comes before it. Of two that do not derive from
        each other, a sealed method comes before one that is not, then a member
        that is not abstract before an abstract one, then the first in a walk of
        the superclasses, depth-first and left to right. MATLAB refuses most
        classes in which that last rule decides.

        A property and a method of one key leave each other's place free: MATLAB
        has both, from whichever classes they come (``matlab-checks-24.md``,
        sections 4 and 5). A member that the class declares itself is not
        inherited, and neither are a constructor, an enumeration member and a
        private member.

        Parameters
        ----------
        class_reference : PathReference
            The reference of a file record of the index.

        Returns
        -------
        Inheritance
            The inherited members and the superclasses. A later request returns
            the same one.

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        """
        made = self._inheritance.get(class_reference)
        if made is None:
            made = self._inheritance[class_reference] = self._inherit(class_reference)
        return made

    def _inherit(self, class_reference: PathReference) -> Inheritance:
        """Return what `inherited` keeps."""
        chosen = {id(each) for each in self._chosen(class_reference)}
        classes = self._nearest_first(class_reference)
        members = tuple(
            each
            for owner in classes
            for each in self._heritable(owner)
            if id(each) in chosen
        )
        own = {member.key for member in self._members(class_reference)}
        properties = {
            each.member.key for each in members if isinstance(each.member, Property)
        }
        beside = tuple(
            each
            for each in members
            if each.member.key in own
            or (isinstance(each.member, Method) and each.member.key in properties)
        )
        return Inheritance(members, classes, beside)

    def member_keys(self, reference: PathReference) -> MemberKeys | None:
        """Return the members of a file for a lookup, the inherited ones included.

        Parameters
        ----------
        reference : PathReference
            The reference of a file record of the index.

        Returns
        -------
        MemberKeys or None
            `None` for a file without an object: nobody knows its members.

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        """
        if reference not in self._keys:
            parsed = self.get(reference).object
            made = None if parsed is None else self._made_keys(reference, parsed)
            self._keys[reference] = made
        return self._keys[reference]

    def _made_keys(self, reference: PathReference, parsed: Object) -> MemberKeys:
        """Return what `member_keys` keeps."""
        inheritance = self.inherited(reference)
        beside = {id(each) for each in inheritance.beside}
        properties: dict[str, InheritedMember] = {}
        others: dict[str, InheritedMember] = {}
        for each in inheritance.members:
            of_type = properties if isinstance(each.member, Property) else others
            of_type[each.member.key] = InheritedMember(
                each.reference, id(each) in beside
            )
        own = (member.key for member in parsed.members)
        return MemberKeys(frozenset((*own, *properties, *others)), properties, others)

    def reached(
        self, class_reference: PathReference, stop: Collection[str]
    ) -> frozenset[PathReference]:
        """Return the superclasses of a class that some do not hide.

        Parameters
        ----------
        class_reference : PathReference
            The reference of a file record of the index.
        stop : collection of str
            Names of superclasses: the stem of the file or the MATLAB name. One
            `str` is one name.

        Returns
        -------
        frozenset of PathReference
            The files of the superclasses, direct or not, without those that
            ``stop`` names and those that the class has through them only.

        Raises
        ------
        KeyError
            When the reference is no file of the index.
        """
        if isinstance(stop, str):
            stop = (stop,)
        return frozenset(self._nearest_first(class_reference, stop))

    def _nearest_first(
        self, class_reference: PathReference, stop: Collection[str] = ()
    ) -> tuple[PathReference, ...]:
        """Return the superclasses, the direct ones first, then theirs."""
        classes: dict[PathReference, None] = {}
        level = [class_reference]
        while level:
            above = dict.fromkeys(
                superclass.reference
                for reference in level
                for superclass in self.superclasses(reference)
                if superclass.reference is not None
            )
            level = [
                reference
                for reference in above
                if reference != class_reference
                and reference not in classes
                and not self._stopped(reference, stop)
            ]
            classes.update(dict.fromkeys(level))
        return tuple(classes)

    def _all_above(self, class_reference: PathReference) -> dict[PathReference, None]:
        """Return the superclasses of a class, direct or not, depth-first."""
        classes = self._above.get(class_reference)
        if classes is not None:
            return classes
        classes = {}
        stack = [*reversed(self.superclasses(class_reference))]
        while stack:
            reference = stack.pop().reference
            if reference is None or reference == class_reference:
                continue
            if reference not in classes:
                classes[reference] = None
                stack.extend(reversed(self.superclasses(reference)))
        self._above[class_reference] = classes
        return classes

    def _heritable(self, reference: PathReference) -> tuple[Declared, ...]:
        """Return the members that a class passes on to its subclasses."""
        found = self._passed_on.get(reference)
        if found is None:
            found = self._passed_on[reference] = tuple(
                Declared(member, reference, self.reference_of(reference, member))
                for member in self._members(reference)
                if member.key != reference.stem
                and not isinstance(member, EnumerationMember)
                and access(member).level != "private"
            )
        return found

    def _chosen(self, class_reference: PathReference) -> Iterable[Declared]:
        """Return the members a class inherits, each from the class MATLAB takes."""
        own = {
            place
            for member in self._members(class_reference)
            for place in _places(member)
        }
        chosen: dict[tuple[str, type[Object]], Declared] = {}
        for reference in self._all_above(class_reference):
            for each in self._heritable(reference):
                places = _places(each.member)
                if not own.isdisjoint(places):
                    continue
                held = [chosen[place] for place in places if place in chosen]
                if all(self._yields(other, each) for other in held):
                    for other in held:
                        for place in _places(other.member):
                            chosen.pop(place, None)
                    chosen.update(dict.fromkeys(places, each))
        return chosen.values()

    def _yields(self, held: Declared, other: Declared) -> bool:
        """Whether MATLAB takes a member further on in the walk, not the held one."""
        if other.owner in self._all_above(held.owner):
            return False
        if held.owner in self._all_above(other.owner):
            return True
        if _is(held.member, "Sealed") or _is(other.member, "Sealed"):
            return not _is(held.member, "Sealed")
        return _is(held.member, "Abstract") and not _is(other.member, "Abstract")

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
            # A stem with white space at an end is no key, so the file
            # cannot be a member: it stays the function of its own reference.
            # Of two method files with one stem, the first is the method.
            if (
                method_record.method_of != reference
                or not is_member_key(key)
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


def _is(member: Object, attribute: str) -> bool:
    """Whether a property or a method has an attribute, such as ``Abstract``."""
    return (
        isinstance(member, Property | Method)
        and member.attributes.get(attribute) is True
    )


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
    message += (
        f"{method_file}. MATLAB has both: write {written} for the property and "
        f"{method_file} for the method. Rename one of them, or add "
        "'mat.property_and_method' to suppress_warnings to keep both."
    )
    return ProjectWarning("property_and_method", message, record.path, member.line)
