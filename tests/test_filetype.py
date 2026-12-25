"""``filetype``: the tables and invariants of its spec, ``filetype.md``.

The file types here are the made-up file type of the test suite,
`toy_file_type.Toy`, and variants of it. `toy` makes one that declares what a
row of a table needs, and `Scripted` replaces one of its methods with what a
row of the guard's table does.
"""

import pickle
import re
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from toy_file_type import COLOUR, GADGET, PART, Gadget, Part, Toy

from sphinxcontrib.matlab.filetype import (
    Classified,
    Failed,
    FileName,
    FileType,
    FileTypeError,
    FileTypes,
    ParsedFile,
    ProjectFile,
    ReadSettings,
    Setting,
    classify_file,
    name_file,
    parse_file,
)
from sphinxcontrib.matlab.model import (
    CLASS,
    FUNCTION,
    METHOD,
    FileObject,
    Method,
    Object,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    MatlabVersion,
    ReferenceSyntax,
    placement,
)

NOTE = ObjectType("note", FileObject, "note", "note", "Notes", "note", "notes", "")


def toy(name: str = "Toy", **declared: object) -> FileType:
    """Return a file type named ``name``: `Toy` with ``declared`` changed."""
    return type(name, (Toy,), {"__module__": __name__, **declared})()


SETTINGS = ReadSettings("utf-8", DEFAULT_VERSION, ((COLOUR.name, "blue"),))
GADGET_TEXT = "gadget\nPumps water.\n- Motor\n- Group/Gain\n"


def project_file(folder: Path, name: str = "Pump.toy") -> ProjectFile:
    """Return the file ``+tools/<name>`` of a project in ``folder``."""
    reference = ROOT.with_folder("+tools").with_file(name)
    return ProjectFile(folder / "+tools" / name, reference, placement(reference))


def written(
    folder: Path, text: str = GADGET_TEXT, name: str = "Pump.toy"
) -> ProjectFile:
    """Return `project_file` with ``text`` written to it."""
    file = project_file(folder, name)
    file.path.parent.mkdir(exist_ok=True)
    file.path.write_text(text, encoding="utf-8")
    return file


# --- The file types of one build --------------------------------------------

NOTES = toy(
    "Notes",
    extensions=(".note",),
    object_types=(NOTE, FUNCTION),
    member_separator=".",
    settings=(),
)


def test_the_file_types_keep_their_order():
    first = toy()
    file_types = FileTypes([first, NOTES])
    assert list(file_types) == [first, NOTES]
    assert len(file_types) == 2
    assert file_types.extensions() == (".toy", ".toyz", ".note")
    assert file_types.syntax() == ReferenceSyntax(
        ((".toy", "/"), (".toyz", "/"), (".note", "."))
    )
    assert file_types.settings() == (COLOUR,)


def test_an_object_type_of_several_file_types_is_listed_once():
    file_types = FileTypes([toy(), NOTES])
    assert file_types.object_types() == (GADGET, PART, FUNCTION, NOTE)
    assert file_types.object_type("function") is FUNCTION
    assert file_types.object_type("note") is NOTE


def test_an_object_type_that_no_file_type_declares_is_a_key_error():
    with pytest.raises(KeyError):
        FileTypes([toy(), NOTES]).object_type("class")


def test_no_file_types():
    file_types = FileTypes([])
    assert (len(file_types), list(file_types)) == (0, [])
    assert file_types.extensions() == file_types.object_types() == ()
    assert file_types.syntax() == ReferenceSyntax(())
    assert file_types.for_file("a.m") is None


@pytest.mark.parametrize(
    ("name", "file_type"),
    [
        ("Pump.toy", "Toy"),
        ("Pump.toyz", "Toy"),
        ("read.me.note", "Notes"),
        (".toy", "Toy"),
        ("Pump.TOY", None),
        ("Pump.Toy", None),
        ("Pump.toy.bak", None),
        ("Pump.xtoy", None),
        ("Pump.oy", None),
        ("toy", None),
        ("Pump.", None),
        ("", None),
    ],
)
def test_the_file_type_of_a_name_is_by_its_extension_exactly(name, file_type):
    found = FileTypes([toy(), NOTES]).for_file(name)
    assert (None if found is None else type(found).__name__) == file_type


def test_the_file_types_do_not_change_after_they_are_built():
    given = [toy()]
    file_types = FileTypes(given)
    given.append(NOTES)
    assert len(file_types) == 1
    assert file_types.extensions() == (".toy", ".toyz")


OTHER = {"extensions": (".oth",), "settings": ()}
WRONG_SEPARATOR = (
    "Toy: the member separator must be one or more characters without white space."
)

# Each row: the file types and the message of the `FileTypeError`.
REFUSED = [
    pytest.param(
        [toy(extensions=("toy",))],
        "Toy: the extension 'toy' must be a dot and lower-case letters or digits.",
        id="no-dot",
    ),
    pytest.param(
        [toy(extensions=(".toy", ".TOY"))],
        "Toy: the extension '.TOY' must be",
        id="upper-case",
    ),
    pytest.param([toy(extensions=(".",))], "Toy: the extension '.' must", id="dot"),
    pytest.param(
        [toy(extensions=(".to.y",))], "Toy: the extension '.to.y' must", id="two-dots"
    ),
    pytest.param(
        [toy(extensions=(".tö",))], "Toy: the extension '.tö' must", id="not-ascii"
    ),
    pytest.param(
        [toy(extensions=(".toy\n",))], "Toy: the extension '.toy\n' must", id="newline"
    ),
    pytest.param(
        [toy(), toy("Other", settings=())],
        "Toy and Other both take '.toy' files.",
        id="two-take-one-extension",
    ),
    pytest.param(
        [Toy(), toy()],
        f"{Toy.__module__}.Toy and {__name__}.Toy both take '.toy' files.",
        id="two-classes-of-one-name",
    ),
    pytest.param(
        [toy(extensions=(".toy", ".toy"))],
        "Toy takes '.toy' files twice.",
        id="one-takes-an-extension-twice",
    ),
    pytest.param(
        [toy(), toy("Other", object_types=(replace(GADGET, label="widget"),), **OTHER)],
        "Toy and Other declare different object types named 'gadget'.",
        id="two-object-types-one-name",
    ),
    pytest.param(
        [toy(object_types=(GADGET, replace(GADGET, object_class=Part)))],
        "Toy declares two different object types named 'gadget'.",
        id="one-declares-two-object-types-of-one-name",
    ),
    pytest.param(
        [toy(settings=(Setting("toy_colour", "red", (str,)),))],
        "Toy: the setting 'toy_colour' must start with 'matlab_'.",
        id="setting-without-matlab",
    ),
    pytest.param(
        [toy(), toy("Other", extensions=(".oth",))],
        "Toy and Other both declare the setting 'matlab_toy_colour'.",
        id="two-declare-one-setting",
    ),
    pytest.param(
        [toy(settings=(COLOUR, COLOUR))],
        "Toy declares the setting 'matlab_toy_colour' twice.",
        id="one-declares-a-setting-twice",
    ),
    pytest.param(
        [toy(settings=(Setting("matlab_toy_sizes", [1, 2], (list,)),))],
        "Toy: the default of the setting 'matlab_toy_sizes' must be hashable.",
        id="default-not-hashable",
    ),
    pytest.param([toy(member_separator="")], WRONG_SEPARATOR, id="empty-separator"),
    pytest.param([toy(member_separator=" ")], WRONG_SEPARATOR, id="space"),
    pytest.param([toy(member_separator="a b")], WRONG_SEPARATOR, id="inner-space"),
    pytest.param([toy(member_separator="\t")], WRONG_SEPARATOR, id="tab"),
]


@pytest.mark.parametrize(("file_types", "message"), REFUSED)
def test_file_types_that_cannot_work_together_are_refused(file_types, message):
    with pytest.raises(FileTypeError, match=f"^{re.escape(message)}"):
        FileTypes(file_types)


def test_a_file_type_error_is_a_value_error():
    assert issubclass(FileTypeError, ValueError)


def test_equal_object_types_of_two_file_types_are_one():
    copy = replace(GADGET)
    file_types = FileTypes([toy(), toy("Other", object_types=(copy,), **OTHER)])
    assert file_types.object_types() == (GADGET, PART, FUNCTION)


# --- The data ---------------------------------------------------------------


def test_read_settings_give_the_values_of_the_own_settings():
    assert SETTINGS.value("matlab_toy_colour") == "blue"
    with pytest.raises(KeyError):
        SETTINGS.value("matlab_src_fallback_encoding")


def test_the_defaults_of_the_data():
    assert ReadSettings(None, DEFAULT_VERSION).own == ()
    assert COLOUR.check is None
    assert Classified() == Classified(None, True, False, False, False, ())
    assert FileName("f") == FileName("f", True, "", False, ())
    assert ParsedFile(Object()).warnings == ()
    assert project_file(Path()).siblings == ()


@pytest.mark.parametrize(
    "value",
    [
        COLOUR,
        SETTINGS,
        project_file(Path("/p").absolute()),
        Classified(GADGET, folder_help=True, warnings=(ProjectWarning("x", "y"),)),
        FileName(None, callable=False, not_callable_reason="why", class_member=True),
        ParsedFile(GADGET.empty()),
        Failed(ProjectWarning("parse_error", "z"), unreadable=True),
    ],
    ids=lambda value: type(value).__name__,
)
def test_the_data_is_equal_after_pickling(value):
    copy = pickle.loads(pickle.dumps(value))
    assert copy == value
    assert hash(copy) == hash(value)


# --- The guard: a file type that works --------------------------------------


def test_the_guard_returns_what_the_file_type_returns(tmp_path):
    file_type = toy()
    file = written(tmp_path)
    classified = classify_file(file_type, file, SETTINGS)
    assert classified == Classified(GADGET)
    assert isinstance(classified, Classified)
    assert name_file(file_type, file, classified, DEFAULT_VERSION) == FileName("Pump")
    parsed = parse_file(file_type, file, classified, SETTINGS)
    assert isinstance(parsed, ParsedFile)
    assert parsed.object == Gadget(
        object_type=GADGET,
        help_text="Pumps water.",
        help_line=2,
        line=1,
        members=(
            Part(object_type=PART, key="Motor", line=3),
            Part(object_type=PART, key="Group/Gain", line=4),
        ),
        colour="blue",
    )


def test_the_guard_returns_the_file_types_own_warnings_unchanged(tmp_path):
    file = written(tmp_path, "not a gadget\n")
    warning = ProjectWarning("toy", "/+tools/Pump.toy is no gadget", file.path, 1)
    assert classify_file(toy(), file, SETTINGS) == Classified(warnings=(warning,))


def test_a_name_that_is_no_identifier_is_not_callable(tmp_path):
    file = written(tmp_path, name="1pump.toy")
    assert name_file(toy(), file, Classified(GADGET), DEFAULT_VERSION) == FileName(
        None, callable=False, not_callable_reason="no identifier"
    )


def test_a_gadget_without_help_or_parts(tmp_path):
    file = written(tmp_path, "gadget\n")
    parsed = parse_file(toy(), file, Classified(GADGET), SETTINGS)
    assert parsed == ParsedFile(Gadget(object_type=GADGET, line=1, colour="blue"))


# --- The guard: a file type that fails --------------------------------------

CLASSIFY, NAME, PARSE = "classify", "name", "parse"


class Scripted(Toy):
    """`Toy` with the method ``method`` replaced by ``behaviour``."""

    def __init__(self, method: str, behaviour: Callable[[], Any]) -> None:
        self.method = method
        self.behaviour = behaviour

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Return what the row gives, or what `Toy` gives."""
        if self.method == CLASSIFY:
            return self.behaviour()
        return super().classify(file, settings)

    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        """Return what the row gives, or what `Toy` gives."""
        if self.method == NAME:
            return self.behaviour()
        return super().name(file, classified, version)

    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        """Return what the row gives, or what `Toy` gives."""
        if self.method == PARSE:
            return self.behaviour()
        return super().parse(file, classified, settings)


def raising(error: BaseException) -> Callable[[], Any]:
    """Return a behaviour that raises ``error``."""

    def behaviour() -> Any:
        raise error

    return behaviour


def returning(value: object) -> Callable[[], Any]:
    """Return a behaviour that returns ``value``."""
    return lambda: value


A_WARNING = ProjectWarning("toy", "a warning")
GADGET_WITH_A_METHOD = Gadget(
    object_type=GADGET, members=(Method(object_type=METHOD, key="run"),)
)


class Unprintable(Exception):
    """An error whose text cannot be made."""

    def __str__(self) -> str:
        """Raise, as a broken exception class of a file type may."""
        raise RuntimeError


class UnprintableOSError(Unprintable, OSError):
    """An `OSError` whose text cannot be made."""


class StrerrorRaisesOSError(OSError):
    """An `OSError` whose ``strerror`` cannot be read."""

    @property
    def strerror(self) -> str:  # pyright: ignore[reportIncompatibleVariableOverride]: the broken class
        """Raise, as a broken exception class of a file type may."""
        raise RuntimeError


# Wrong values for the fields of a result. They are typed `Any`, because a file
# type that returns them breaks its declared types, which is what the rows test.
A_LIST: Any = [A_WARNING]
A_NAME: Any = "gadget"
TEXTS: Any = ("not callable",)
WITH_NONE: Any = (A_WARNING, None)

# Each row: the method that fails, what it does, the text between the path
# reference and ";", and whether the file is unreadable.
FAILURES = [
    pytest.param(
        CLASSIFY,
        raising(OSError(5, "Input/output error")),
        "cannot be read (Input/output error)",
        True,
        id="classify-os-error",
    ),
    pytest.param(
        NAME,
        raising(PermissionError(13, "Permission denied")),
        "cannot be read (Permission denied)",
        True,
        id="name-permission-error",
    ),
    pytest.param(
        PARSE,
        raising(OSError("disk gone")),
        "cannot be read (disk gone)",
        True,
        id="parse-os-error-without-errno",
    ),
    pytest.param(
        PARSE,
        raising(OSError()),
        "cannot be read (OSError)",
        True,
        id="parse-os-error-without-text",
    ),
    pytest.param(
        CLASSIFY,
        raising(ValueError("bad byte")),
        "cannot be parsed (ValueError: bad byte)",
        False,
        id="classify-value-error",
    ),
    pytest.param(
        NAME,
        raising(KeyError("x")),
        "cannot be parsed (KeyError: 'x')",
        False,
        id="name-key-error",
    ),
    pytest.param(
        PARSE,
        raising(NotImplementedError()),
        "cannot be parsed (NotImplementedError)",
        False,
        id="parse-error-without-text",
    ),
    pytest.param(
        PARSE,
        lambda: Gadget(object_type=FUNCTION),
        "cannot be parsed (ValueError: An object of the class Gadget cannot have the "
        "object type 'function'.)",
        False,
        id="parse-wrong-object-class",
    ),
    pytest.param(
        CLASSIFY,
        returning(None),
        "cannot be parsed (classify returned a value of the type 'NoneType', not a "
        "Classified)",
        False,
        id="classify-none",
    ),
    pytest.param(
        CLASSIFY,
        returning(FileName("f")),
        "cannot be parsed (classify returned a value of the type 'FileName', not a "
        "Classified)",
        False,
        id="classify-another-result",
    ),
    pytest.param(
        CLASSIFY,
        returning(Classified(GADGET, warnings=A_LIST)),
        "cannot be parsed (classify returned warnings that are not a tuple of "
        "ProjectWarning)",
        False,
        id="classify-warnings-list",
    ),
    pytest.param(
        CLASSIFY,
        returning(Classified(CLASS)),
        "cannot be parsed (classify returned the object type 'class', which "
        "Scripted does not declare)",
        False,
        id="classify-undeclared-type",
    ),
    pytest.param(
        CLASSIFY,
        returning(Classified(A_NAME)),
        "cannot be parsed (classify returned a value of the type 'str' as its "
        "object type)",
        False,
        id="classify-type-name",
    ),
    pytest.param(
        NAME,
        returning("Pump"),
        "cannot be parsed (name returned a value of the type 'str', not a FileName)",
        False,
        id="name-text",
    ),
    pytest.param(
        NAME,
        returning(FileName("Pump", warnings=TEXTS)),
        "cannot be parsed (name returned warnings that are not a tuple of "
        "ProjectWarning)",
        False,
        id="name-warnings-of-text",
    ),
    pytest.param(
        PARSE,
        returning(GADGET.empty()),
        "cannot be parsed (parse returned a value of the type 'Gadget', not a "
        "ParsedFile)",
        False,
        id="parse-object",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(A_NAME)),
        "cannot be parsed (parse returned a value of the type 'str' as its object)",
        False,
        id="parse-text-as-object",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(Part(object_type=PART, key="k"))),
        "cannot be parsed (parse returned an object of the object type 'part', "
        "not 'gadget')",
        False,
        id="parse-another-object-type",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(Gadget())),
        "cannot be parsed (parse returned an object of the object type None, "
        "not 'gadget')",
        False,
        id="parse-object-without-type",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(GADGET.empty(), warnings=WITH_NONE)),
        "cannot be parsed (parse returned warnings that are not a tuple of "
        "ProjectWarning)",
        False,
        id="parse-warnings-with-none",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(Gadget(object_type=GADGET, key="Pump"))),
        "cannot be parsed (parse returned an object with the key 'Pump')",
        False,
        id="parse-object-with-key",
    ),
    pytest.param(
        PARSE,
        returning(ParsedFile(GADGET_WITH_A_METHOD)),
        "cannot be parsed (parse returned the member 'run' of the object type "
        "'method', which Scripted does not declare)",
        False,
        id="parse-undeclared-member-type",
    ),
    pytest.param(
        NAME,
        raising(Unprintable()),
        "cannot be parsed (Unprintable)",
        False,
        id="name-error-whose-str-raises",
    ),
    pytest.param(
        PARSE,
        raising(UnprintableOSError(5, "Not printed")),
        "cannot be read (Not printed)",
        True,
        id="parse-os-error-whose-str-raises",
    ),
    pytest.param(
        CLASSIFY,
        raising(UnprintableOSError()),
        "cannot be read (UnprintableOSError)",
        True,
        id="classify-os-error-without-text-whose-str-raises",
    ),
    pytest.param(
        NAME,
        raising(StrerrorRaisesOSError(5, "Not read")),
        "cannot be read ([Errno 5] Not read)",
        True,
        id="name-os-error-whose-strerror-raises",
    ),
]

FOLLOWS = {
    CLASSIFY: "it is left out of folder listings and API pages.",
    NAME: "it is left out of folder listings and API pages.",
    PARSE: "it is documented without content.",
}


def guarded_calls(file_type: FileType, file: ProjectFile) -> dict[str, object]:
    """Return the result of each guarded call, by the method it calls."""
    classified = Classified(GADGET)
    return {
        CLASSIFY: classify_file(file_type, file, SETTINGS),
        NAME: name_file(file_type, file, classified, DEFAULT_VERSION),
        PARSE: parse_file(file_type, file, classified, SETTINGS),
    }


@pytest.mark.parametrize(("method", "behaviour", "problem", "unreadable"), FAILURES)
def test_a_failure_of_a_file_type_is_one_parse_error(
    tmp_path, method, behaviour, problem, unreadable
):
    file = written(tmp_path)
    results = guarded_calls(Scripted(method, behaviour), file)
    message = f"/+tools/Pump.toy {problem}; {FOLLOWS[method]}"
    warning = ProjectWarning("parse_error", message, file.path)
    assert results.pop(method) == Failed(warning, unreadable)
    assert not any(isinstance(result, Failed) for result in results.values())


@pytest.mark.parametrize("method", [CLASSIFY, PARSE])
def test_a_file_that_cannot_be_read_is_one_parse_error(tmp_path, method):
    file = project_file(tmp_path)
    with pytest.raises(OSError) as raised:
        file.path.read_text(encoding="utf-8")
    result = guarded_calls(toy(), file)[method]
    message = (
        f"/+tools/Pump.toy cannot be read ({raised.value.strerror}); {FOLLOWS[method]}"
    )
    assert result == Failed(ProjectWarning("parse_error", message, file.path), True)


@pytest.mark.parametrize("method", [CLASSIFY, NAME, PARSE])
@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit])
def test_an_interrupt_passes_through_the_guard(tmp_path, method, error):
    with pytest.raises(error):
        guarded_calls(Scripted(method, raising(error())), written(tmp_path))
