"""``model``: the data about objects that crosses module boundaries.

The words of an object type, what a file type's parse returns, and a warning
that is not yet reported. Everything here is a frozen dataclass that compares
by value and can be pickled. The module does not parse, look up or render.
Every fact about a parsed object is a field with a default, so the object
without content is an object like any other. An object does not know its path
reference, its MATLAB name, its classification or its owner.
"""

from dataclasses import dataclass
from pathlib import Path

from sphinxcontrib.matlab.naming import PathReference, is_member_key

# --- Attributes and signatures ----------------------------------------------

AttributeValue = bool | str | tuple[str, ...] | None
"""The value of one MATLAB attribute, as `Attributes` holds it."""

_QUOTES = ("'", '"')


@dataclass(frozen=True)
class Attributes:
    """The MATLAB attributes of a class, a member or an ``arguments`` block.

    Attributes
    ----------
    items : tuple of (str, AttributeValue)
        Each attribute by its name as written, in source order. A logical
        attribute is a `bool`; any other value is its text as written, or a
        tuple of texts for a cell; `None` is a name written without a value
        that is no known logical attribute (``Test``).
    """

    items: tuple[tuple[str, AttributeValue], ...] = ()

    def has(self, name: str) -> bool:
        """Return whether the attribute ``name`` is given.

        Parameters
        ----------
        name : str
            The attribute's name, compared exactly.

        Returns
        -------
        bool
            Whether it is given, with or without a value.
        """
        return any(given == name for given, _ in self.items)

    def get(self, name: str) -> AttributeValue:
        """Return the value of the attribute ``name``.

        Parameters
        ----------
        name : str
            The attribute's name, compared exactly.

        Returns
        -------
        AttributeValue
            Its value; `None` for a name that is not given, and for one
            written without a value.
        """
        for given, value in self.items:
            if given == name:
                return value
        return None

    def word(self, name: str) -> str | None:
        """Return a text value without its quotes.

        ``private``, ``'private'`` and ``"private"`` all give ``private``.

        Parameters
        ----------
        name : str
            The attribute's name, compared exactly.

        Returns
        -------
        str or None
            The text; `None` for a name that is not given or whose value is
            not one text.
        """
        value = self.get(name)
        if not isinstance(value, str):
            return None
        if len(value) > 1 and value[0] in _QUOTES and value[-1] == value[0]:
            return value[1:-1]
        return value


@dataclass(frozen=True)
class Argument:
    """One input or output of a function or method.

    Attributes
    ----------
    name : str
        As written: ``x``, ``varargin``, ``~``.
    help_text : str
        The comment of its line in an ``arguments`` block.
    help_line : int or None
        The line of the file, from 1, of that comment.
    size : tuple of str
        The declared size, as source text: ``("1", ":")``.
    type : str
        The declared class, as source text.
    validators : tuple of str
        The declared validation functions, as source text.
    default : str
        The default value, as source text.
    attributes : Attributes
        Those of the ``arguments`` block that declares it.
    fields : tuple of Argument
        For a name-value argument ``opts``, one argument for each
        ``opts.Name`` line, named as written. A field has no fields.

    Raises
    ------
    ValueError
        When a field has fields.
    """

    name: str
    help_text: str = ""
    help_line: int | None = None
    size: tuple[str, ...] = ()
    type: str = ""
    validators: tuple[str, ...] = ()
    default: str = ""
    attributes: Attributes = Attributes()
    fields: tuple["Argument", ...] = ()

    def __post_init__(self) -> None:
        """Check that the fields are one level deep."""
        for field in self.fields:
            if field.fields:
                raise ValueError(
                    f"The field '{field.name}' has fields; fields are one level deep."
                )


@dataclass(frozen=True)
class Signature:
    """The inputs and the outputs of a function or method.

    Each is in the order of its declaration line; an argument that only an
    ``arguments`` block names follows them.

    Attributes
    ----------
    inputs : tuple of Argument
        The inputs.
    outputs : tuple of Argument
        The outputs.
    brackets : bool
        Whether the declaration line has the outputs in brackets, which one
        output need not have: ``[r] = f(x)``.
    """

    inputs: tuple[Argument, ...] = ()
    outputs: tuple[Argument, ...] = ()
    brackets: bool = False


# --- Parsed objects ---------------------------------------------------------


@dataclass(frozen=True)
class Object:
    r"""The base of every parsed object.

    Its six fields are all the core reads from an object class that a file
    type brings. A file type's own object class derives from it, is a frozen
    dataclass defined at module level, and gives every field it adds a
    default.

    Attributes
    ----------
    object_type : ObjectType or None
        What the object is; `None` only in an object made without arguments.
    key : str
        For a member, its part of the path reference, in the letter case of
        the code; ``""`` for the object a file defines.
    help_text : str
        The help text, its lines joined by ``\n``; ``""`` for none.
    help_line : int or None
        The line of the file, from 1, of the first line of `help_text`.
        `None` without help text, and for help text that is not on lines of
        the file.
    line : int or None
        The line, from 1, of the object's declaration; `None` without one.
    members : tuple of Object
        The members, in the order the file declares them.

    Raises
    ------
    ValueError
        When the object is not an instance of its object type's object class,
        a key is not a member key (`naming.is_member_key`), or a member has no
        key, no object type, members of its own, or the key of another member.
    """

    object_type: "ObjectType | None" = None
    key: str = ""
    help_text: str = ""
    help_line: int | None = None
    line: int | None = None
    members: tuple["Object", ...] = ()

    def __post_init__(self) -> None:
        """Check the object against the rules of the model."""
        object_type = self.object_type
        if object_type is not None and (
            object_type.object_class is None
            or not isinstance(self, object_type.object_class)
        ):
            raise ValueError(
                f"An object of the class {type(self).__name__} cannot have the "
                f"object type '{object_type.name}'."
            )
        if self.key and not is_member_key(self.key):
            raise ValueError(
                f"The key {self.key!r} must be one line without white space at "
                "either end and without '/' at its end."
            )
        keys: dict[str, Object] = {}
        for member in self.members:
            if not member.key or member.object_type is None:
                raise ValueError("A member needs a key and an object type.")
            if member.members:
                raise ValueError(
                    f"The member '{member.key}' has members; members are one "
                    "level deep."
                )
            same = keys.get(member.key)
            if same is not None and not (
                isinstance(same, Property)
                and isinstance(member, Method)
                and member.file is not None
            ):
                raise ValueError(f"Two members have the key '{member.key}'.")
            keys[member.key] = member


@dataclass(frozen=True)
class FunctionObject(Object):
    """A function file. Its local and nested functions are not in the model.

    Attributes
    ----------
    signature : Signature
        Its inputs and outputs.
    """

    signature: Signature = Signature()


@dataclass(frozen=True)
class MethodDeclaration:
    """A method signature that a ``classdef`` file writes without a body.

    Attributes
    ----------
    name : str
        The method's name, as written.
    attributes : Attributes
        Those of its ``methods`` block.
    """

    name: str
    attributes: Attributes = Attributes()


@dataclass(frozen=True)
class ClassObject(Object):
    """A ``classdef`` file.

    Its properties, methods, events and enumeration members are its
    `members`.

    Attributes
    ----------
    attributes : Attributes
        The class's own attributes.
    superclasses : tuple of str
        The names after ``<``, as written, in order.
    declarations : tuple of MethodDeclaration
        The method signatures written without a body; `objects` reads them to
        give a method file of the class folder its attributes.
    """

    attributes: Attributes = Attributes()
    superclasses: tuple[str, ...] = ()
    declarations: tuple[MethodDeclaration, ...] = ()


@dataclass(frozen=True)
class ScriptObject(Object):
    """A script. It has help text and nothing else."""


@dataclass(frozen=True)
class FileObject(Object):
    """A file that has help text and nothing else the core shows.

    It is the object class of a file type that needs no page part.
    """


@dataclass(frozen=True)
class Method(Object):
    """A method with a body, or an abstract method's signature.

    ``get.`` and ``set.`` methods and converter methods with a dotted name
    are not members.

    Attributes
    ----------
    signature : Signature
        Its inputs and outputs.
    attributes : Attributes
        Those of its ``methods`` block.
    file : PathReference or None
        The method's own file in the class folder, whose lines `line` and
        `help_line` then are; `None` for a method in the ``classdef`` file.
    """

    signature: Signature = Signature()
    attributes: Attributes = Attributes()
    file: PathReference | None = None


@dataclass(frozen=True)
class AttributeMember(Object):
    """The base of the member classes whose object type is `ATTRIBUTE`."""


@dataclass(frozen=True)
class Property(AttributeMember):
    r"""A property of a class.

    Attributes
    ----------
    attributes : Attributes
        Those of its ``properties`` block.
    size : tuple of str
        The declared size, as source text.
    type : str
        The declared class, as source text.
    validators : tuple of str
        The declared validation functions, as source text.
    default : str
        The source text of the default value; a value written over several
        lines keeps each line break as ``\n``, without ``...``.
    """

    attributes: Attributes = Attributes()
    size: tuple[str, ...] = ()
    type: str = ""
    validators: tuple[str, ...] = ()
    default: str = ""


@dataclass(frozen=True)
class EnumerationMember(AttributeMember):
    """An enumeration member of a class.

    Attributes
    ----------
    arguments : tuple of str
        The source texts of its constructor arguments: ``("1", "0", "0")``
        for ``Red (1, 0, 0)``.
    """

    arguments: tuple[str, ...] = ()


@dataclass(frozen=True)
class Event(Object):
    """An event of a class.

    Attributes
    ----------
    attributes : Attributes
        Those of its ``events`` block.
    """

    attributes: Attributes = Attributes()


# --- Object types -----------------------------------------------------------


@dataclass(frozen=True)
class ObjectType:
    """What an object is, with every word shown for it.

    Two object types compare by value; their object classes compare by
    identity.

    Attributes
    ----------
    name : str
        Names the directive ``mat:<name>`` and the type of an inventory
        entry; a record kept between builds holds it.
    object_class : type or None
        The class of the parsed objects of this type; `None` for a type that
        no file type parses.
    label : str
        The word the domain shows for the type.
    role : str
        The role, ``:mat:<role>:``; two object types may share one.
    section : str
        The title of the section that lists such objects on an API page;
        ``""`` for none.
    noun : str
        One such object, in the report of ``scmd quickstart``.
    plural : str
        Several of them, in the summary of the API check.
    index_text : str
        The entry in the general index, a ``%`` format; ``""`` for none.
    parentheses : bool
        The name is shown with ``()``.
    has_members : bool
        An object of this type can have members.
    member : bool
        An object of this type is a member of another object.
    prefix : str
        The word shown before the name in a signature.
    """

    name: str
    object_class: type[Object] | None
    label: str
    role: str
    section: str
    noun: str
    plural: str
    index_text: str
    parentheses: bool = False
    has_members: bool = False
    member: bool = False
    prefix: str = ""

    def empty(self) -> Object:
        """Return the object of this type without content.

        Returns
        -------
        Object
            ``object_class(object_type=self)``.

        Raises
        ------
        ValueError
            When the type has no object class.
        """
        if self.object_class is None:
            raise ValueError(f"The object type '{self.name}' has no object class.")
        return self.object_class(object_type=self)


FUNCTION = ObjectType(
    "function",
    FunctionObject,
    "function",
    "func",
    "Functions",
    "function",
    "functions",
    "%s() (function in %s)",
    parentheses=True,
)
CLASS = ObjectType(
    "class",
    ClassObject,
    "class",
    "class",
    "Classes",
    "class",
    "classes",
    "%s (class in %s)",
    has_members=True,
    prefix="class",
)
SCRIPT = ObjectType(
    "script", ScriptObject, "script", "scpt", "Scripts", "script", "scripts", ""
)
DATA = ObjectType(
    "data", ScriptObject, "data", "data", "", "data", "data", "%s (data in %s)"
)
"""A script that a page documents as data; no file has it as classification."""
METHOD = ObjectType(
    "method",
    Method,
    "method",
    "meth",
    "",
    "method",
    "methods",
    "%s() (%s method)",
    parentheses=True,
    member=True,
)
STATIC_METHOD = ObjectType(
    "staticmethod",
    Method,
    "static method",
    "meth",
    "",
    "static method",
    "static methods",
    "%s() (%s static method)",
    parentheses=True,
    member=True,
    prefix="static",
)
ATTRIBUTE = ObjectType(
    "attribute",
    AttributeMember,
    "attribute",
    "attr",
    "",
    "property",
    "properties",
    "%s (%s attribute)",
    member=True,
)
"""The type of a property and of an enumeration member."""
EVENT = ObjectType(
    "event",
    Event,
    "event",
    "event",
    "",
    "event",
    "events",
    "%s (%s event)",
    member=True,
)
FOLDER = ObjectType(
    "folder", None, "folder", "folder", "", "folder", "folders", "%s (folder)"
)
NAMESPACE = ObjectType(
    "namespace",
    None,
    "namespace",
    "namespace",
    "",
    "namespace",
    "namespaces",
    "%s (namespace)",
)
SIDECAR = ObjectType(
    "sidecar",
    None,
    "sidecar doc",
    "sidecar",
    "Sidecar docs",
    "sidecar doc",
    "sidecars",
    "",
)

# --- Access -----------------------------------------------------------------

_ACCESS_ATTRIBUTES = ("Access", "GetAccess", "ListenAccess")
_LEVELS = ("public", "protected", "private")


@dataclass(frozen=True)
class Access:
    """Who may use a member.

    Attributes
    ----------
    level : str
        ``"public"``, ``"protected"``, ``"private"`` or ``"list"``.
    classes : tuple of str
        For the level ``"list"``, the class names, without ``?``.
    hidden : bool
        Whether the member's ``Hidden`` attribute is true.
    """

    level: str
    classes: tuple[str, ...] = ()
    hidden: bool = False

    @property
    def public(self) -> bool:
        """Whether the level is public and the member is not hidden."""
        return self.level == "public" and not self.hidden


def access(member: Object) -> Access:
    """Return who may use a member, read from its attributes.

    For a `Method`, a `Property` or an `Event`, the value read is that of the
    first attribute given among ``Access``, ``GetAccess`` and
    ``ListenAccess``. A level in lower case is the level; a tuple, or a text
    that starts with ``?``, is a list of classes; an empty tuple is private,
    as in MATLAB; anything else is public.
    Any other object is public and not hidden.

    Parameters
    ----------
    member : Object
        The member.

    Returns
    -------
    Access
        Its level, its classes and whether it is hidden.
    """
    if not isinstance(member, Method | Property | Event):
        return Access("public")
    attributes = member.attributes
    hidden = attributes.get("Hidden") is True
    given = [name for name in _ACCESS_ATTRIBUTES if attributes.has(name)]
    if not given:
        return Access("public", hidden=hidden)
    value = attributes.get(given[0])
    word = attributes.word(given[0])
    if isinstance(value, tuple):
        if not value:
            return Access("private", hidden=hidden)
        classes = tuple(name.removeprefix("?") for name in value)
        return Access("list", classes, hidden)
    if word is not None and word.startswith("?"):
        return Access("list", (word[1:],), hidden)
    if word in _LEVELS:
        return Access(word, hidden=hidden)
    return Access("public", hidden=hidden)


# --- Warnings ---------------------------------------------------------------


@dataclass(frozen=True)
class ProjectWarning:
    """A warning as data. Pure modules return it; only `reporting` reports it.

    Attributes
    ----------
    subtype : str
        The part after ``mat.``: ``parse_error`` for ``mat.parse_error``.
    message : str
        The whole text as its producer words it. A warning about a project
        file starts with the file's path reference.
    path : Path or None
        The absolute path of what the warning is about; `None` when it is
        about no file.
    line : int or None
        The line, from 1; `None` for a warning about a whole file or folder.
    """

    subtype: str
    message: str
    path: Path | None = None
    line: int | None = None
