"""``model``: the tables and invariants of its spec, ``model.md``."""

import pickle
import re
from dataclasses import FrozenInstanceError, dataclass, replace
from pathlib import Path

import pytest

from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    DATA,
    EVENT,
    FOLDER,
    FUNCTION,
    METHOD,
    NAMESPACE,
    SCRIPT,
    SIDECAR,
    STATIC_METHOD,
    Access,
    Argument,
    AttributeMember,
    Attributes,
    AttributeValue,
    ClassObject,
    EnumerationMember,
    Event,
    FileObject,
    FunctionObject,
    Method,
    MethodDeclaration,
    Object,
    ObjectType,
    ProjectWarning,
    Property,
    ScriptObject,
    Signature,
    access,
)
from sphinxcontrib.matlab.naming import ROOT

OBJECT_CLASSES = [
    Object,
    FunctionObject,
    ClassObject,
    ScriptObject,
    FileObject,
    Method,
    AttributeMember,
    Property,
    EnumerationMember,
    Event,
]

# --- The core object types --------------------------------------------------

# The table of the spec; `has_members`, `member` and `prefix` are given where
# they are not their defaults.
CORE_TYPES = [
    (
        FUNCTION,
        ObjectType(
            "function",
            FunctionObject,
            "function",
            "func",
            "Functions",
            "function",
            "functions",
            "%s() (function in %s)",
            parentheses=True,
        ),
    ),
    (
        CLASS,
        ObjectType(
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
        ),
    ),
    (
        SCRIPT,
        ObjectType(
            "script", ScriptObject, "script", "scpt", "Scripts", "script", "scripts", ""
        ),
    ),
    (
        DATA,
        ObjectType(
            "data", ScriptObject, "data", "data", "", "data", "data", "%s (data in %s)"
        ),
    ),
    (
        METHOD,
        ObjectType(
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
        ),
    ),
    (
        STATIC_METHOD,
        ObjectType(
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
        ),
    ),
    (
        ATTRIBUTE,
        ObjectType(
            "attribute",
            AttributeMember,
            "attribute",
            "attr",
            "",
            "property",
            "properties",
            "%s (%s attribute)",
            member=True,
        ),
    ),
    (
        EVENT,
        ObjectType(
            "event",
            Event,
            "event",
            "event",
            "",
            "event",
            "events",
            "%s (%s event)",
            member=True,
        ),
    ),
    (
        FOLDER,
        ObjectType(
            "folder", None, "folder", "folder", "", "folder", "folders", "%s (folder)"
        ),
    ),
    (
        NAMESPACE,
        ObjectType(
            "namespace",
            None,
            "namespace",
            "namespace",
            "",
            "namespace",
            "namespaces",
            "%s (namespace)",
        ),
    ),
    (
        SIDECAR,
        ObjectType(
            "sidecar",
            None,
            "sidecar doc",
            "sidecar",
            "Sidecar docs",
            "sidecar doc",
            "sidecars",
            "",
        ),
    ),
]


@pytest.mark.parametrize(
    ("constant", "expected"), CORE_TYPES, ids=[row[1].name for row in CORE_TYPES]
)
def test_the_core_object_types_have_the_words_of_the_table(constant, expected):
    assert constant == expected


def test_only_the_class_type_has_members():
    assert [row[0].name for row in CORE_TYPES if row[0].has_members] == ["class"]


PARSED_TYPES = [row[0] for row in CORE_TYPES if row[0].object_class is not None]


@pytest.mark.parametrize("object_type", PARSED_TYPES, ids=lambda t: t.name)
def test_empty_is_the_object_of_the_type_without_content(object_type):
    empty = object_type.empty()
    assert isinstance(empty, object_type.object_class)
    assert empty.object_type == object_type
    assert (empty.help_text, empty.help_line, empty.line) == ("", None, None)
    assert (empty.key, empty.members) == ("", ())


@pytest.mark.parametrize(
    "object_type", [FOLDER, NAMESPACE, SIDECAR], ids=lambda t: t.name
)
def test_a_type_without_an_object_class_has_no_empty_object(object_type):
    message = f"The object type '{object_type.name}' has no object class."
    with pytest.raises(ValueError, match=re.escape(message)):
        object_type.empty()


def test_object_types_compare_by_value_and_their_classes_by_identity():
    copy = ObjectType(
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
    assert copy == FUNCTION
    assert hash(copy) == hash(FUNCTION)
    assert replace(FUNCTION, object_class=OtherFunction) != FUNCTION


@dataclass(frozen=True)
class OtherFunction(FunctionObject):
    """An object class of a file type, with the fields of a function."""


# --- Parsed objects ---------------------------------------------------------


@pytest.mark.parametrize("object_class", OBJECT_CLASSES, ids=lambda c: c.__name__)
def test_every_object_class_is_made_without_arguments(object_class):
    made = object_class()
    assert made.object_type is None
    assert (made.key, made.help_text, made.members) == ("", "", ())
    assert (made.help_line, made.line) == (None, None)


def test_the_defaults_of_the_fields_that_object_classes_add():
    assert FunctionObject().signature == Signature((), ())
    assert ClassObject().attributes == Attributes(())
    assert (ClassObject().superclasses, ClassObject().declarations) == ((), ())
    method = Method()
    assert (method.signature, method.attributes, method.file) == (
        Signature(),
        Attributes(),
        None,
    )
    prop = Property()
    assert (prop.size, prop.type, prop.validators, prop.default) == ((), "", (), "")
    assert EnumerationMember().arguments == ()
    assert Event().attributes == Attributes()
    argument = Argument("x")
    assert (argument.help_text, argument.help_line, argument.size) == ("", None, ())
    assert (argument.type, argument.validators, argument.default) == ("", (), "")
    assert (argument.attributes, argument.fields) == (Attributes(), ())
    assert MethodDeclaration("m").attributes == Attributes()


@pytest.mark.parametrize(
    ("object_class", "object_type"),
    [
        (FunctionObject, FUNCTION),
        (ClassObject, CLASS),
        (ScriptObject, SCRIPT),
        (ScriptObject, DATA),
        (Method, METHOD),
        (Method, STATIC_METHOD),
        (Property, ATTRIBUTE),
        (EnumerationMember, ATTRIBUTE),
        (AttributeMember, ATTRIBUTE),
        (Event, EVENT),
    ],
)
def test_an_object_of_its_types_class_is_made(object_class, object_type):
    assert object_class(object_type=object_type).object_type == object_type


A_PROPERTY = Property(object_type=ATTRIBUTE, key="x")
AN_EVENT = Event(object_type=EVENT, key="Changed")
A_METHOD_FILE = Method(object_type=METHOD, key="x", file=ROOT.with_file("x.m"))

# The errors of the spec's table: how the object is made, and the message.
ERRORS = [
    pytest.param(
        lambda: ScriptObject(object_type=FUNCTION),
        "An object of the class ScriptObject cannot have the object type 'function'.",
        id="class-not-the-types",
    ),
    pytest.param(
        lambda: Object(object_type=ATTRIBUTE),
        "An object of the class Object cannot have the object type 'attribute'.",
        id="base-class-of-a-member-type",
    ),
    pytest.param(
        lambda: Object(object_type=FOLDER),
        "An object of the class Object cannot have the object type 'folder'.",
        id="type-without-object-class",
    ),
    pytest.param(
        lambda: Method(object_type=METHOD, key="a\nb"),
        "The key 'a\\nb' must be one line without white space at either end and "
        "without '/' at its end.",
        id="key-two-lines",
    ),
    pytest.param(
        lambda: Method(object_type=METHOD, key=" m"),
        "The key ' m' must be one line",
        id="key-space-before",
    ),
    pytest.param(
        lambda: Method(object_type=METHOD, key="m\t"),
        "The key 'm\\t' must be one line",
        id="key-tab-after",
    ),
    pytest.param(
        lambda: Method(object_type=METHOD, key="Group/"),
        "The key 'Group/' must be one line",
        id="key-slash-at-end",
    ),
    pytest.param(
        lambda: ClassObject(
            object_type=CLASS, members=(Property(object_type=ATTRIBUTE),)
        ),
        "A member needs a key and an object type.",
        id="member-without-key",
    ),
    pytest.param(
        lambda: ClassObject(object_type=CLASS, members=(Property(key="x"),)),
        "A member needs a key and an object type.",
        id="member-without-type",
    ),
    pytest.param(
        lambda: ClassObject(
            object_type=CLASS,
            members=(Event(object_type=EVENT, key="e", members=(A_PROPERTY,)),),
        ),
        "The member 'e' has members; members are one level deep.",
        id="member-with-members",
    ),
    pytest.param(
        lambda: ClassObject(
            object_type=CLASS,
            members=(A_PROPERTY, AN_EVENT, Method(object_type=METHOD, key="x")),
        ),
        "Two members have the key 'x'.",
        id="two-members-one-key",
    ),
    pytest.param(
        lambda: ClassObject(
            object_type=CLASS, members=(A_PROPERTY, A_METHOD_FILE, A_METHOD_FILE)
        ),
        "Two members have the key 'x'.",
        id="a-property-and-two-method-files",
    ),
    pytest.param(
        lambda: Argument(
            "opts", fields=(Argument("opts.Size", fields=(Argument("opts.Size.x"),)),)
        ),
        "The field 'opts.Size' has fields; fields are one level deep.",
        id="field-with-fields",
    ),
]


@pytest.mark.parametrize(("make", "message"), ERRORS)
def test_a_wrong_object_is_refused(make, message):
    with pytest.raises(ValueError, match=f"^{re.escape(message)}"):
        make()


@pytest.mark.parametrize(
    "key", ["m", "Inner.prop", "Group/Gain", "a b", "Ünï", "/root", "x.m"]
)
def test_a_key_of_one_line_is_kept_as_written(key):
    assert Method(object_type=METHOD, key=key).key == key


def test_a_property_and_the_method_of_a_method_file_may_share_a_key():
    members = (A_PROPERTY, AN_EVENT, A_METHOD_FILE)
    assert ClassObject(object_type=CLASS, members=members).members == members


def test_keys_differing_in_case_are_two_members_in_source_order():
    members = (
        Property(object_type=ATTRIBUTE, key="Box"),
        Property(object_type=ATTRIBUTE, key="area"),
        Property(object_type=ATTRIBUTE, key="box"),
    )
    made = ClassObject(object_type=CLASS, members=members)
    assert [member.key for member in made.members] == ["Box", "area", "box"]


# --- Equality, hashing, pickling --------------------------------------------

A_CLASS = ClassObject(
    object_type=CLASS,
    help_text="A class.\n\nMore.",
    help_line=2,
    line=1,
    attributes=Attributes((("Abstract", True), ("Hidden", None))),
    superclasses=("handle", "matlab.mixin.Copyable"),
    declarations=(MethodDeclaration("run", Attributes((("Static", True),))),),
    members=(
        Property(
            object_type=ATTRIBUTE,
            key="Size",
            attributes=Attributes((("SetAccess", "private"),)),
            size=("1", ":"),
            type="double",
            validators=("mustBePositive",),
            default="[1\n2]",
        ),
        Method(
            object_type=STATIC_METHOD,
            key="run",
            signature=Signature(
                (
                    Argument("x", size=("1", "1")),
                    Argument(
                        "opts",
                        attributes=Attributes((("Repeating", True),)),
                        fields=(Argument("opts.Name", default="'a'"),),
                    ),
                ),
                (Argument("y"),),
            ),
            attributes=Attributes((("Static", True), ("Access", ("?A", "?B")))),
            file=ROOT.with_folder("@Cls").with_file("run.m"),
        ),
        EnumerationMember(object_type=ATTRIBUTE, key="Red", arguments=("1", "0")),
        Event(object_type=EVENT, key="Changed"),
    ),
)

VALUES = [
    pytest.param(A_CLASS, id="class"),
    pytest.param(FUNCTION.empty(), id="empty-function"),
    pytest.param(FUNCTION, id="object-type"),
    pytest.param(FOLDER, id="object-type-without-class"),
    pytest.param(Access("list", ("A",), hidden=True), id="access"),
    pytest.param(
        ProjectWarning("encoding", "f.m has bytes", Path("/p/f.m").absolute(), 3),
        id="warning",
    ),
    pytest.param(ProjectWarning("config", "matlab_x is wrong"), id="warning-no-path"),
]


@pytest.mark.parametrize("value", VALUES)
def test_a_value_is_equal_to_its_copy_and_after_pickling(value):
    copy = pickle.loads(pickle.dumps(value))
    assert copy == value
    assert hash(copy) == hash(value)
    assert copy is not value


def test_equal_fields_make_equal_objects_and_one_field_makes_a_difference():
    assert ClassObject(object_type=CLASS, line=1) == ClassObject(
        object_type=CLASS, line=1
    )
    assert ClassObject(object_type=CLASS, line=1) != ClassObject(
        object_type=CLASS, line=2
    )
    assert FunctionObject(object_type=FUNCTION) != ScriptObject(object_type=SCRIPT)


@pytest.mark.parametrize("value", VALUES)
def test_a_value_is_frozen(value):
    with pytest.raises(FrozenInstanceError):
        value.line = 5


# --- Attributes -------------------------------------------------------------

ATTRIBUTES = Attributes(
    (
        ("Abstract", True),
        ("Hidden", False),
        ("Test", None),
        ("Access", "private"),
        ("SetAccess", "'protected'"),
        ("GetAccess", '"public"'),
        ("Friends", "?Friend"),
        ("Cell", ("?A", "?B")),
        ("Quote", "'"),
        ("Mixed", "'x\""),
        ("Empty", "''"),
        ("Access", "public"),
    )
)


@pytest.mark.parametrize(
    ("name", "has", "value", "word"),
    [
        ("Abstract", True, True, None),
        ("Hidden", True, False, None),
        ("Test", True, None, None),
        ("Missing", False, None, None),
        ("abstract", False, None, None),
        ("Access", True, "private", "private"),
        ("SetAccess", True, "'protected'", "protected"),
        ("GetAccess", True, '"public"', "public"),
        ("Friends", True, "?Friend", "?Friend"),
        ("Cell", True, ("?A", "?B"), None),
        ("Quote", True, "'", "'"),
        ("Mixed", True, "'x\"", "'x\""),
        ("Empty", True, "''", ""),
    ],
)
def test_attributes_by_name(name, has, value, word):
    assert ATTRIBUTES.has(name) is has
    assert ATTRIBUTES.get(name) == value
    assert ATTRIBUTES.word(name) == word


def test_attributes_without_items():
    assert Attributes().has("Access") is False
    assert Attributes().get("Access") is None
    assert Attributes().word("Access") is None


# --- Access -----------------------------------------------------------------


def attrs(*items: tuple[str, AttributeValue]) -> Attributes:
    """Return the attributes of ``items``."""
    return Attributes(items)


ACCESS = [
    # Each row: its id, the member, the level, the classes, hidden.
    ("none", Method(), "public", (), False),
    ("public", Method(attributes=attrs(("Access", "public"))), "public", (), False),
    (
        "protected",
        Property(attributes=attrs(("Access", "protected"))),
        "protected",
        (),
        False,
    ),
    (
        "quoted",
        Event(attributes=attrs(("ListenAccess", "'private'"))),
        "private",
        (),
        False,
    ),
    (
        "double-quoted",
        Method(attributes=attrs(("Access", '"private"'))),
        "private",
        (),
        False,
    ),
    (
        "get-access",
        Property(attributes=attrs(("GetAccess", "private"))),
        "private",
        (),
        False,
    ),
    (
        "set-access-alone",
        Property(attributes=attrs(("SetAccess", "private"))),
        "public",
        (),
        False,
    ),
    (
        "first-given",
        Property(attributes=attrs(("GetAccess", "private"), ("Access", "protected"))),
        "protected",
        (),
        False,
    ),
    (
        "one-class",
        Method(attributes=attrs(("Access", "?Friend"))),
        "list",
        ("Friend",),
        False,
    ),
    (
        "quoted-class",
        Method(attributes=attrs(("Access", "'?Friend'"))),
        "list",
        ("Friend",),
        False,
    ),
    (
        "cell",
        Method(attributes=attrs(("Access", ("?A", "?pkg.B")))),
        "list",
        ("A", "pkg.B"),
        False,
    ),
    # Private in MATLAB: tests/matlab_runs/matlab-checks-8.md, section 1.
    ("empty-cell", Method(attributes=attrs(("Access", ()))), "private", (), False),
    (
        "empty-cell-hidden",
        Property(attributes=attrs(("GetAccess", ()), ("Hidden", True))),
        "private",
        (),
        True,
    ),
    (
        "upper-case",
        Method(attributes=attrs(("Access", "Private"))),
        "public",
        (),
        False,
    ),
    ("logical", Method(attributes=attrs(("Access", True))), "public", (), False),
    ("no-value", Method(attributes=attrs(("Access", None))), "public", (), False),
    ("hidden", Method(attributes=attrs(("Hidden", True))), "public", (), True),
    (
        "hidden-private",
        Method(attributes=attrs(("Hidden", True), ("Access", "private"))),
        "private",
        (),
        True,
    ),
    ("hidden-false", Event(attributes=attrs(("Hidden", False))), "public", (), False),
    ("hidden-text", Event(attributes=attrs(("Hidden", "true"))), "public", (), False),
    ("enumeration", EnumerationMember(), "public", (), False),
    (
        "class",
        ClassObject(attributes=attrs(("Access", "private"))),
        "public",
        (),
        False,
    ),
]


@pytest.mark.parametrize(
    ("member", "level", "classes", "hidden"),
    [pytest.param(*row[1:], id=row[0]) for row in ACCESS],
)
def test_access_is_read_from_the_attributes(member, level, classes, hidden):
    assert access(member) == Access(level, classes, hidden)


@pytest.mark.parametrize(
    ("value", "public"),
    [
        (Access("public"), True),
        (Access("public", hidden=True), False),
        (Access("protected"), False),
        (Access("private"), False),
        (Access("list", ("A",)), False),
    ],
)
def test_public_is_the_public_level_not_hidden(value, public):
    assert value.public is public
