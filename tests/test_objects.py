"""``objects``: the parse stage, by its spec ``objects.md``.

Made-up projects in ``tmp_path`` hold ``.m`` files and files of `Kit`, the
made-up file type of the test suite with functions and classes of its own, so
the store works beside ``.m``. Both file types count the files they parse.
"""

import errno
import os
import sys
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
from project_folders import whole_project
from toy_file_type import COLOUR, GADGET, Gadget, Part, Toy

from sphinxcontrib.matlab import objects
from sphinxcontrib.matlab.filetype import (
    Classified,
    FileName,
    FileTypes,
    ParsedFile,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import build
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    EVENT,
    FUNCTION,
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
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    MatlabVersion,
    PathReference,
    parse_reference,
)
from sphinxcontrib.matlab.objects import (
    Declared,
    Inheritance,
    Loaded,
    ObjectStore,
    Superclass,
)
from sphinxcontrib.matlab.resolution import InheritedMember, MemberKeys
from sphinxcontrib.matlab.walk import SearchPathChange

DENIED = os.strerror(errno.EACCES)
WITHOUT_CONTENT = "it is documented without content."


class CountingM(MFileType):
    """``.m`` files, counting each parse; the parse of a stem in `failing` raises."""

    def __init__(self, parsed: list[str]) -> None:
        self.parsed = parsed
        self.failing: set[str | None] = set()

    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        self.parsed.append(str(file.reference))
        if file.reference.stem in self.failing:
            raise RuntimeError("no parse")
        return super().parse(file, classified, settings)


class Kit(Toy):
    """The made-up file type with functions and classes, counting each parse.

    A file whose first line is ``function`` is a function, and a member of the
    class of its class folder. One whose first line is ``class`` is a class:
    each line ``<Name`` names a superclass, each line ``-key`` a property and
    each line ``!key`` an event, which have no line. ``unread`` cannot be read
    when it is classified, and ``locked`` cannot be read when it is parsed.
    """

    object_types = (*Toy.object_types, CLASS, ATTRIBUTE, EVENT)

    def __init__(self, parsed: list[str]) -> None:
        self.parsed = parsed

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        if file.reference.stem == "unread":
            raise PermissionError(errno.EACCES, DENIED)
        first = file.path.read_text(encoding="utf-8").splitlines()[0]
        first_lines = {"function": FUNCTION, "class": CLASS}
        if first in first_lines:
            return Classified(first_lines[first])
        return super().classify(file, settings)

    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        last = file.placement.last
        member = (
            classified.object_type == FUNCTION
            and last is not None
            and last.kind is FolderKind.CLASS
        )
        return replace(super().name(file, classified, version), class_member=member)

    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        self.parsed.append(str(file.reference))
        if file.reference.stem == "locked":
            raise PermissionError(errno.EACCES, DENIED)
        if classified.object_type == FUNCTION:
            function = FunctionObject(object_type=FUNCTION, help_text="A toy function.")
            return ParsedFile(function)
        if classified.object_type == CLASS:
            lines = file.path.read_text(encoding="utf-8").splitlines()
            return ParsedFile(
                ClassObject(
                    object_type=CLASS,
                    members=tuple(
                        Property(object_type=ATTRIBUTE, key=line[1:])
                        if line.startswith("-")
                        else Event(object_type=EVENT, key=line[1:])
                        for line in lines
                        if line[:1] in ("-", "!")
                    ),
                    superclasses=tuple(
                        line[1:] for line in lines if line.startswith("<")
                    ),
                )
            )
        return super().parse(file, classified, settings)


def m(*lines: str) -> str:
    """Return the text of a ``.m`` file."""
    return "\n".join(lines) + "\n"


def classdef(first: str, *body: str) -> str:
    """Return the text of a ``classdef`` file from its first line and its blocks."""
    return m(f"classdef {first}", *body, "end")


def properties(*names: str, attributes: str = "") -> tuple[str, ...]:
    return (f"properties{attributes}", *names, "end")


def ref(text: str) -> PathReference:
    """Return the reference of a folder (``a/``) or file (``a/b.m``) text."""
    reference = ROOT
    *folders, last = text.removeprefix("/").split("/")
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(last) if last else reference


def texts(references) -> list[str]:
    return [str(reference) for reference in references]


def keys(loaded: Loaded) -> list[str]:
    assert loaded.object is not None
    return [member.key for member in loaded.object.members]


class Project:
    """A made-up project with its file types, its index and one store."""

    def __init__(self, root: Path, files: dict[str, str], **settings) -> None:
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.root = root
        self.parsed: list[str] = []
        self.m = CountingM(self.parsed)
        self.file_types = FileTypes([self.m, Kit(self.parsed)])
        settings = whole_project(root, **settings)
        # The first index of a project parses the classes that have method files;
        # one made from it parses nothing.
        self.first_index = build(settings, self.file_types)
        self.index = build(settings, self.file_types, self.first_index)
        self.parsed_by_index = [*self.parsed]
        self.parsed.clear()
        self.store = ObjectStore(self.index, self.file_types)

    def get(self, text: str) -> Loaded:
        return self.store.get(ref(text))

    def member_reference(self, text: str) -> PathReference:
        reference = parse_reference(text, self.file_types.syntax())
        assert reference is not None
        return reference

    def member_of(self, file: str, key: str) -> Object:
        found = [member for member in self.members(file) if member.key == key]
        assert len(found) == 1
        return found[0]

    def members(self, file: str) -> tuple[Object, ...]:
        parsed = self.get(file).object
        assert parsed is not None
        return parsed.members


BOX = classdef(
    "Box",
    *properties("size"),
    "methods",
    "function box = Box()",
    "end",
    "open(box, how)",
    "end",
    "methods (Static)",
    "made = make(n)",
    "end",
    "methods (Access = private)",
    "tidy(box)",
    "end",
    "methods (Static = false)",
    "plain(box)",
    "end",
)
PROJECT = {
    "f.m": m("function f(x)", "% F Help of f.", "end"),
    "Odd.m": classdef("Odd", "methods", "function m(obj)", "end", "end"),
    "Odd.m.m": m("function odd()", "end"),
    "Sub.m": classdef("Sub < Box"),
    "@Box/Box.m": BOX,
    "@Box/bad.m": m("function bad(box)", "x = (1;", "end"),
    "@Box/extra.m": m("function extra(box)", "end"),
    "@Box/make.m": m("function made = make(n)", "% MAKE Make boxes.", "end"),
    "@Box/open.m": m("function open(box, how)", "% OPEN Open the box.", "end"),
    "@Box/plain.m": m("function plain(box)", "end"),
    "@Box/tidy.m": m("function tidy(box)", "end"),
    "@Box/bad-name.m": m("function bad(box)", "end"),
    "@Box/private/helper.m": m("function helper(box)", "end"),
    "+for/@Cup/Cup.m": classdef("Cup"),
    "+for/@Cup/fill.m": m("function fill(cup)", "end"),
    "@Duo/Duo.m": classdef("Duo"),
    "@Duo/run.m": m("function run(duo)", "end"),
    "@Duo/run.toy": "function\n",
    "@Duo/trail .toy": "function\n",
    "@Kit/Kit.toy": "class\n-open\n-size\n",
    "@Mix/Mix.m": classdef("Mix"),
    "@Mix/run.toy": "function\n",
    "@Kit/open.toy": "function\n",
    "@Kit/part.toy": "gadget\n",
    "@OldStyle/display.m": m("function display(obj)", "end"),
    "gadgets/g.toy": "gadget\nA gadget.\n-Group/Gain\n-Knob\n",
    "gadgets/locked.toy": "gadget\n",
    "gadgets/none.toy": "no gadget\n",
    "gadgets/unread.toy": "gadget\n",
}
BOX_FILES = [
    "/@Box/Box.m",
    "/@Box/bad.m",
    "/@Box/extra.m",
    "/@Box/make.m",
    "/@Box/open.m",
    "/@Box/plain.m",
    "/@Box/tidy.m",
]


@pytest.fixture
def project(tmp_path) -> Project:
    return Project(tmp_path / "project", PROJECT)


# --- The results ------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        Loaded(None),
        Superclass("handle"),
        Declared(Object(), ROOT, ROOT),
        Inheritance(),
    ],
)
def test_a_result_is_frozen_and_compares_by_value(value):
    assert replace(value) == value
    with pytest.raises(FrozenInstanceError):
        value.files = ()


def test_the_defaults_of_the_results():
    assert Loaded(None) == Loaded(None, (), ())
    assert Superclass("handle") == Superclass("handle", None)
    assert Inheritance() == Inheritance((), (), ())


# --- get ---------------------------------------------------------------------


def test_a_file_is_parsed_on_the_first_request(project):
    assert project.parsed == []
    loaded = project.get("f.m")
    assert isinstance(loaded.object, FunctionObject)
    assert loaded.object.object_type is FUNCTION
    assert loaded.object.help_text == "F Help of f."
    assert (loaded.warnings, loaded.files) == ((), (ref("/f.m"),))
    assert project.parsed == ["/f.m"]


@pytest.mark.parametrize(
    "file",
    [
        pytest.param("gadgets/none.toy", id="its-file-type-gave-none"),
        # CH-FAULT-06: the index stage has reported it; no second warning.
        pytest.param("gadgets/unread.toy", id="it-could-not-be-read"),
    ],
)
def test_a_file_without_a_classification_is_not_parsed(project, file):
    assert project.index.files[ref(file)].object_type is None
    assert project.get(file) == Loaded(None, (), (ref(file),))
    assert project.parsed == []


FAILED = [
    ("cannot-be-read", "gadgets/locked.toy", GADGET, f"cannot be read ({DENIED})"),
    ("raises", "f.m", FUNCTION, "cannot be parsed (RuntimeError: no parse)"),
]


@pytest.mark.parametrize(
    ("file", "object_type", "problem"),
    [pytest.param(*row[1:], id=row[0]) for row in FAILED],
)
def test_a_failed_parse_gives_the_object_without_content_and_one_warning(
    project, file, object_type, problem
):
    project.m.failing = {"f"}
    warning = ProjectWarning(
        "parse_error", f"/{file} {problem}; {WITHOUT_CONTENT}", project.root / file
    )
    unreadable = problem.startswith("cannot be read")
    assert project.get(file) == Loaded(
        object_type.empty(), (warning,), (ref(file),), unreadable
    )


NO_FILES = [
    pytest.param(ref("/missing.m"), id="no-such-file"),
    pytest.param(ref("/@Box/"), id="a-folder"),
    pytest.param(ref("/Odd.m").with_member("m", "."), id="a-member"),
]


@pytest.mark.parametrize("reference", NO_FILES)
@pytest.mark.parametrize(
    ("method", "more"),
    [
        ("get", ()),
        ("superclasses", ()),
        ("inherited", ()),
        ("member_keys", ()),
        ("reached", ((),)),
    ],
)
def test_a_reference_that_is_no_file_of_the_index_is_a_key_error(
    project, method, more, reference
):
    with pytest.raises(KeyError) as raised:
        getattr(project.store, method)(reference, *more)
    assert raised.value.args == (str(reference),)


@pytest.mark.parametrize("file", ["f.m", "@Box/Box.m", "gadgets/none.toy"])
def test_a_later_request_returns_the_same_loaded_and_reads_nothing(project, file):
    first = project.get(file)
    parsed = list(project.parsed)
    assert project.get(file) is first
    assert project.parsed == parsed


REQUESTS = [
    lambda project: project.get("/@Box/Box.m"),
    lambda project: project.get("/@Box/open.m"),
    lambda project: project.store.member(ref("/@Box/Box.m").with_member("make", ".")),
    lambda project: project.store.superclasses(ref("/Sub.m")),
    lambda project: project.store.inherited(ref("/Sub.m")),
    lambda project: project.store.member_keys(ref("/Sub.m")),
    lambda project: project.store.reached(ref("/Sub.m"), ()),
]


@pytest.mark.parametrize("first", range(len(REQUESTS)))
def test_a_store_parses_a_file_once_however_it_is_reached(project, first):
    for request in (*REQUESTS[first:], *REQUESTS[:first]) * 2:
        request(project)
    assert sorted(project.parsed) == sorted([*BOX_FILES, "/Sub.m"])


@pytest.mark.parametrize(
    ("own", "colour"),
    [((), "red"), (((COLOUR.name, "blue"),), "blue")],
)
def test_a_file_is_parsed_with_the_read_settings_of_the_index(tmp_path, own, colour):
    project = Project(tmp_path, {"g.toy": "gadget\n"}, own=own)
    gadget = project.get("g.toy").object
    assert isinstance(gadget, Gadget)
    assert gadget.colour == colour


class Bare(Toy):
    """The made-up file type without its gadgets."""

    object_types = (FUNCTION,)


# Each row: the file types of a store that are not those of its index, a file,
# and the error of each request for it.
OTHER_FILE_TYPES = [
    (
        "no-file-type-takes-the-file",
        lambda: [MFileType()],
        "gadgets/g.toy",
        ValueError,
        "No file type of the store takes /gadgets/g.toy; a store needs the file "
        "types its index was built with.",
    ),
    # A class whose method file cannot be parsed is not kept without it.
    (
        "no-file-type-takes-a-method-file",
        lambda: [MFileType()],
        "@Kit/Kit.toy",
        ValueError,
        "No file type of the store takes /@Kit/Kit.toy; a store needs the file "
        "types its index was built with.",
    ),
    (
        "a-method-file-of-an-m-class",
        lambda: [MFileType()],
        "@Mix/Mix.m",
        ValueError,
        "No file type of the store takes /@Mix/run.toy; a store needs the file "
        "types its index was built with.",
    ),
    # `FileRecord.classified` raises for an object type that none declares.
    (
        "no-file-type-declares-the-object-type",
        lambda: [MFileType(), Bare()],
        "gadgets/g.toy",
        KeyError,
        "'gadget'",
    ),
]


@pytest.mark.parametrize(
    ("file_types", "file", "error", "message"),
    [pytest.param(*row[1:], id=row[0]) for row in OTHER_FILE_TYPES],
)
def test_a_store_needs_the_file_types_of_its_index(
    project, file_types, file, error, message
):
    store = ObjectStore(project.index, FileTypes(file_types()))
    for _ in range(2):
        with pytest.raises(error) as raised:
            store.get(ref(file))
        assert str(raised.value) == message


def test_a_store_takes_what_its_index_parsed(project):
    """The first index parsed the classes with method files; no store does again."""
    classes = ["/+for/@Cup/Cup.m", BOX_FILES[0], "/@Duo/Duo.m", "/@Mix/Mix.m"]
    assert sorted(project.parsed_by_index) == sorted([*classes, "/@Kit/Kit.toy"])
    store = ObjectStore(project.first_index, project.file_types)
    for file in project.first_index.files:
        assert store.get(file) == project.store.get(file)
    parsed = [*project.parsed]
    for text in project.parsed_by_index:
        assert parsed.count(text) == 1


def test_two_stores_share_nothing(project):
    other = ObjectStore(project.index, project.file_types)
    first, second = project.get("f.m"), other.get(ref("/f.m"))
    assert first == second
    assert first is not second
    assert project.parsed == ["/f.m", "/f.m"]


# --- The class of a class folder --------------------------------------------

STATIC = Attributes((("Static", True),))
PRIVATE = Attributes((("Access", "private"),))
# Each row: the stem of a method file of @Box, the object type and the
# attributes of its method.
METHOD_FILES = [
    ("bad", METHOD, Attributes()),
    ("extra", METHOD, Attributes()),
    ("make", STATIC_METHOD, STATIC),
    ("open", METHOD, Attributes()),
    # Static = false: the attribute is given, and the method is not static.
    ("plain", METHOD, Attributes((("Static", False),))),
    ("tidy", METHOD, PRIVATE),
]


def test_the_method_files_follow_the_members_of_the_classdef_file(project):
    """CH-CLASS-06: the files of ``private/`` are not among the methods."""
    loaded = project.get("/@Box/Box.m")
    assert isinstance(loaded.object, ClassObject)
    assert keys(loaded) == [
        "size",
        "Box",
        "bad",
        "extra",
        "make",
        "open",
        "plain",
        "tidy",
    ]
    assert texts(loaded.files) == BOX_FILES
    assert loaded.warnings == project.get("/@Box/bad.m").warnings
    assert [warning.message for warning in loaded.warnings] == [
        "/@Box/bad.m has a syntax error at line 2; it is documented as far as it "
        "could be read."
    ]


def test_a_class_that_is_not_callable_keeps_its_method_files(project):
    """The folder ``+for`` is at fault, for the class and its method alike."""
    file = "+for/@Cup/Cup.m"
    assert not project.index.files[ref(file)].callable
    assert keys(project.get(file)) == ["fill"]


@pytest.mark.parametrize(("stem", "object_type", "attributes"), METHOD_FILES)
def test_a_method_file_gives_one_method(project, stem, object_type, attributes):
    """CH-NAMES-04: the attributes are those of the declaration, or none."""
    file = ref(f"@Box/{stem}.m")
    function = project.store.get(file).object
    assert isinstance(function, FunctionObject)
    assert function.object_type is FUNCTION
    assert project.member_of("@Box/Box.m", stem) == Method(
        object_type=object_type,
        key=stem,
        help_text=function.help_text,
        help_line=function.help_line,
        line=function.line,
        signature=function.signature,
        attributes=attributes,
        file=file,
    )


def test_a_method_has_the_help_text_the_signature_and_the_lines_of_its_file(project):
    """CH-HELP-04: the help text is the one its file's parse gave."""
    method = project.member_of("@Box/Box.m", "open")
    assert isinstance(method, Method)
    assert (method.help_text, method.help_line, method.line) == (
        "OPEN Open the box.",
        2,
        1,
    )
    assert [argument.name for argument in method.signature.inputs] == ["box", "how"]


# Each row: a file, its own object type, and the class file of its folder.
NOT_PUT_IN = [
    # A stem with white space at an end is no member key.
    # The toy file type calls every file callable.
    ("stem-is-no-member-key", "@Duo/trail .toy", FUNCTION, "@Duo/Duo.m"),
    ("not-callable", "@Box/bad-name.m", FUNCTION, "@Box/Box.m"),
    ("private-folder", "@Box/private/helper.m", FUNCTION, "@Box/Box.m"),
    # CHF-11, CH-NAMES-08, CH-FAULT-01: a class folder without a classdef.
    ("no-class-file", "@OldStyle/display.m", FUNCTION, None),
    # CH-ANCHORS-08: the file Odd.m.m is reached by its record's reference.
    ("reads-as-a-member", "Odd.m.m", FUNCTION, "Odd.m"),
    # Of two method files with one stem, the first in walk order is the method.
    ("second-of-one-stem", "@Duo/run.toy", FUNCTION, "@Duo/Duo.m"),
    ("not-a-function", "@Kit/part.toy", GADGET, "@Kit/Kit.toy"),
]


@pytest.mark.parametrize(
    ("file", "object_type", "class_file"),
    [pytest.param(*row[1:], id=row[0]) for row in NOT_PUT_IN],
)
def test_a_file_that_is_no_method_file_stays_an_object_of_its_own(
    project, file, object_type, class_file
):
    loaded = project.get(file)
    assert loaded.object is not None
    assert loaded.object.object_type == object_type
    assert loaded.files == (ref(file),)
    if class_file is not None:
        assert ref(file) not in project.get(class_file).files
        methods = [m for m in project.members(class_file) if isinstance(m, Method)]
        assert ref(file) not in [method.file for method in methods]


def test_the_first_of_two_method_files_with_one_stem_is_the_method(project):
    duo = ref("/@Duo/Duo.m")
    for file in ("@Duo/run.m", "@Duo/run.toy"):
        assert project.index.files[ref(file)].method_of == duo
    loaded = project.get("@Duo/Duo.m")
    assert texts(loaded.files) == ["/@Duo/Duo.m", "/@Duo/run.m"]
    assert loaded.warnings == ()
    # The second is not parsed for its class: its stem tells.
    assert project.parsed == ["/@Duo/Duo.m", "/@Duo/run.m"]
    (method,) = project.members("@Duo/Duo.m")
    assert isinstance(method, Method)
    assert (method.key, method.file) == ("run", ref("/@Duo/run.m"))


def test_a_record_named_as_a_method_file_that_is_no_function_is_left_out(project):
    """The index names only functions; a store does not rely on it."""
    part = ref("/@Kit/part.toy")
    record = replace(project.index.files[part], method_of=ref("/@Kit/Kit.toy"))
    index = replace(project.index, files={**project.index.files, part: record})
    loaded = ObjectStore(index, project.file_types).get(ref("/@Kit/Kit.toy"))
    assert loaded == project.get("/@Kit/Kit.toy")
    assert texts(loaded.files) == ["/@Kit/Kit.toy", "/@Kit/open.toy"]


def clash(key: str, line: int | None, class_file: str, method_file: str) -> str:
    at = "" if line is None else f" at line {line}"
    return (
        f"/{class_file} declares '{key}'{at} and has the method file /{method_file}, "
        "which MATLAB refuses; the method file is left out of the class."
    )


# Each row: the blocks of the classdef file, the keys of the class in order,
# the class of the member `open` that stays, and the line of the warning, if
# MATLAB refuses the class (R2026b). MATLAB runs the classdef file's method
# instead of the file.
CLASHES = [
    (
        "method-with-a-body",
        ("methods", "function a(box)", "end", "function open(box)", "end", "end"),
        ["a", "open", "extra"],
        Method,
        None,
    ),
    (
        "abstract-signature",
        ("methods (Abstract)", "open(box)", "end", *properties("z")),
        ["open", "z", "extra"],
        Method,
        None,
    ),
    ("event", ("events", "open", "end"), ["open", "extra"], Event, 3),
    (
        "enumeration-member",
        ("enumeration", "open", "last", "end"),
        ["open", "last", "extra"],
        EnumerationMember,
        3,
    ),
]


@pytest.mark.parametrize(
    ("body", "order", "member_class", "line"),
    [pytest.param(*row[1:], id=row[0]) for row in CLASHES],
)
def test_a_member_of_the_classdef_file_stays_beside_a_method_file_with_its_key(
    tmp_path, body, order, member_class, line
):
    files = {
        "@Box/Box.m": classdef("Box", *body),
        "@Box/extra.m": PROJECT["@Box/extra.m"],
        "@Box/open.m": PROJECT["@Box/open.m"],
    }
    project = Project(tmp_path, files)
    loaded = project.get("@Box/Box.m")
    assert keys(loaded) == order
    member = project.member_of("@Box/Box.m", "open")
    assert type(member) is member_class
    assert getattr(member, "file", None) is None
    # The method file joins no class, is not parsed for it, and stays the
    # function of its own reference.
    assert texts(loaded.files) == ["/@Box/Box.m", "/@Box/extra.m"]
    assert project.parsed == ["/@Box/Box.m", "/@Box/extra.m"]
    function = project.get("@Box/open.m").object
    assert isinstance(function, FunctionObject)
    assert function.help_text == "OPEN Open the box."
    expected = (
        ()
        if line is None
        else (
            ProjectWarning(
                "invalid_matlab",
                clash("open", line, "@Box/Box.m", "@Box/open.m"),
                tmp_path / "@Box" / "Box.m",
                line,
            ),
        )
    )
    assert loaded.warnings == expected


BESIDE = (
    "/{0} declares the property 'open'{1} and has the method file /{2}. MATLAB has "
    "both: write {3} for the property and /{2} for the method. Rename one of them, or "
    "add 'mat.property_and_method' to suppress_warnings to keep both."
)
REFUSED = (
    "/{0} declares the property 'open'{1} and has the method file /{2}, whose method "
    "it declares too, which MATLAB refuses; rename the property or the method."
)


@pytest.mark.parametrize(
    ("class_file", "text", "method_file", "at", "subtype", "message"),
    [
        pytest.param(
            "@Box/Box.m",
            classdef("Box", *properties("a", "open", "z")),
            "@Box/open.m",
            4,
            "property_and_method",
            BESIDE,
            id="a-property",
        ),
        # MATLAB:class:PropertyInUse.
        pytest.param(
            "@Box/Box.m",
            classdef("Box", *properties("a", "open", "z"), "methods", "open(b)", "end"),
            "@Box/open.m",
            4,
            "invalid_matlab",
            REFUSED,
            id="and-a-declared-method",
        ),
        pytest.param(
            "@Box/Box.m",
            classdef(
                "Box",
                *("methods", "function open(b)", "end", "end"),
                *properties("a", "open", "z"),
            ),
            "@Box/open.m",
            8,
            "invalid_matlab",
            REFUSED,
            id="and-a-method-with-a-body",
        ),
        # From outside the class MATLAB finds the method alone: section 1.
        pytest.param(
            "@Box/Box.m",
            classdef(
                "Box",
                *properties("a"),
                "properties (Access = private)",
                "open",
                "end",
                *properties("z"),
            ),
            "@Box/open.m",
            6,
            None,
            None,
            id="a-private-property",
        ),
        pytest.param(
            "@Box/Box.m",
            classdef(
                "Box",
                *properties("a"),
                "properties (Access = protected)",
                "open",
                "end",
                *properties("z"),
            ),
            "@Box/open.m",
            6,
            "property_and_method",
            BESIDE,
            id="a-protected-property",
        ),
        pytest.param(
            "@Kit/Kit.toy",
            "class\n-a\n-open\n-z\n",
            "@Kit/open.toy",
            None,
            "property_and_method",
            BESIDE,
            id="another-file-type",
        ),
    ],
)
def test_a_property_and_a_method_file_of_one_name_are_both_members(
    tmp_path, class_file, text, method_file, at, subtype, message
):
    """As in MATLAB: tests/matlab_runs/matlab-checks-24.md, sections 1 and 3."""
    extension = Path(method_file).suffix
    files = {
        class_file: text,
        method_file: PROJECT[f"@Box/open{extension}"]
        if extension == ".m"
        else "function\n",
    }
    project = Project(tmp_path, files)
    loaded = project.get(class_file)
    assert loaded.object is not None
    found = [m for m in loaded.object.members if m.key == "open"]
    assert keys(loaded) == ["a", "open", "z", "open"]
    beside, method = found
    assert isinstance(beside, Property)
    assert isinstance(method, Method)
    assert (method.file, method.object_type) == (ref(method_file), METHOD)
    assert texts(loaded.files) == [f"/{class_file}", f"/{method_file}"]
    # Each has its own path reference, by which the store gives it.
    separator = project.index.files[ref(class_file)].member_separator
    member = ref(class_file).with_member("open", separator)
    for reference, wanted in ((member, beside), (ref(method_file), method)):
        assert project.store.member(reference) == wanted
        assert project.store.reference_of(ref(class_file), wanted) == reference
    where = "" if at is None else f" at line {at}"
    warnings = [w for w in loaded.warnings if "more than once" not in w.message]
    if subtype is None:
        assert warnings == []
    else:
        expected = message.format(class_file, where, method_file, member)
        assert warnings == [
            ProjectWarning(subtype, expected, tmp_path / class_file, at)
        ]


def test_a_member_without_a_line_gives_a_warning_without_a_line(tmp_path):
    files = {
        "@Kit/Kit.toy": "class\n!open\n",
        "@Kit/open.toy": "function\n",
        "@Kit/second.m": m("function second(kit)", "end"),
        "@Kit/open.m": m("function open(kit)", "end"),
    }
    project = Project(tmp_path, files)
    loaded = project.get("@Kit/Kit.toy")
    assert keys(loaded) == ["open", "second"]
    message = clash("open", None, "@Kit/Kit.toy", "@Kit/open.m")
    assert message == (
        "/@Kit/Kit.toy declares 'open' and has the method file /@Kit/open.m, which "
        "MATLAB refuses; the method file is left out of the class."
    )
    # One warning for the key, though two method files have it.
    assert loaded.warnings == (
        ProjectWarning("invalid_matlab", message, tmp_path / "@Kit" / "Kit.toy"),
    )


def test_the_warnings_are_those_of_the_files_in_order_and_then_the_clashes(tmp_path):
    files = {
        "@Box/Box.m": classdef("Box", "events", "open", "end", *properties("p", "p")),
        "@Box/bad.m": PROJECT["@Box/bad.m"],
        "@Box/open.m": PROJECT["@Box/open.m"],
    }
    loaded = Project(tmp_path, files).get("@Box/Box.m")
    assert [
        (warning.path, warning.line, warning.message) for warning in loaded.warnings
    ] == [
        (
            tmp_path / "@Box" / "Box.m",
            6,
            "/@Box/Box.m declares 'p' more than once (lines 6 and 7); the "
            "declaration at line 7 is documented.",
        ),
        (
            tmp_path / "@Box" / "bad.m",
            2,
            "/@Box/bad.m has a syntax error at line 2; it is documented as far as "
            "it could be read.",
        ),
        (
            tmp_path / "@Box" / "Box.m",
            3,
            clash("open", 3, "@Box/Box.m", "@Box/open.m"),
        ),
    ]


def test_a_class_whose_parse_failed_gets_its_method_files_too(project):
    project.m.failing = {"Box"}
    loaded = project.get("/@Box/Box.m")
    assert isinstance(loaded.object, ClassObject)
    assert replace(loaded.object, members=()) == CLASS.empty()
    assert keys(loaded) == ["bad", "extra", "make", "open", "plain", "tidy"]
    assert texts(loaded.files) == BOX_FILES
    assert [warning.message for warning in loaded.warnings] == [
        f"/@Box/Box.m cannot be parsed (RuntimeError: no parse); {WITHOUT_CONTENT}",
        "/@Box/bad.m has a syntax error at line 2; it is documented as far as it "
        "could be read.",
    ]
    # Without the classdef file no method is declared, so none is static.
    for member in loaded.object.members:
        assert isinstance(member, Method)
        assert (member.object_type, member.attributes) == (METHOD, Attributes())


def test_a_class_file_that_is_gone_at_the_parse_is_unreadable(project):
    (project.root / "@Box" / "Box.m").unlink()
    loaded = project.get("/@Box/Box.m")
    assert loaded.unreadable
    assert texts(loaded.files) == BOX_FILES


def test_a_method_file_whose_parse_failed_is_a_method_without_content(project):
    project.m.failing = {"make"}
    loaded = project.get("/@Box/Box.m")
    assert project.member_of("/@Box/Box.m", "make") == Method(
        object_type=STATIC_METHOD,
        key="make",
        attributes=STATIC,
        file=ref("/@Box/make.m"),
    )
    assert texts(loaded.files) == BOX_FILES
    assert loaded.warnings[1] == ProjectWarning(
        "parse_error",
        f"/@Box/make.m cannot be parsed (RuntimeError: no parse); {WITHOUT_CONTENT}",
        project.root / "@Box" / "make.m",
    )


# --- member ------------------------------------------------------------------

# Each row: the text of a member reference, and the class and the file of the
# member it names; `None` for none.
MEMBERS = [
    # CH-ANCHORS-08: the text is the member m of Odd.m, not the file Odd.m.m.
    ("/Odd.m.m", Method, "/Odd.m"),
    ("/@Box/Box.m.size", Property, "/@Box/Box.m"),
    ("/@Box/Box.m.open", Method, "/@Box/Box.m"),
    # The made-up file type: an object class of its own, the separator "/".
    ("/gadgets/g.toy/Knob", Part, "/gadgets/g.toy"),
    ("/gadgets/g.toy/Group/Gain", Part, "/gadgets/g.toy"),
    ("/gadgets/g.toy/knob", None, None),
    ("/@Box/Box.m.Open", None, None),
    ("/@Box/Box.m.helper", None, None),
    ("/f.m.x", None, None),
    ("/missing.m.x", None, None),
    ("/gadgets/none.toy/x", None, None),
]


@pytest.mark.parametrize(("text", "member_class", "file"), MEMBERS)
def test_a_member_is_found_by_its_reference(project, text, member_class, file):
    reference = project.member_reference(text)
    found = project.store.member(reference)
    if member_class is None:
        assert found is None
    else:
        assert type(found) is member_class
        assert found is project.member_of(file, str(reference.member))


@pytest.mark.parametrize("text", ["/f.m", "/@Box/", "/"])
def test_a_reference_without_a_member_key_is_a_value_error(project, text):
    with pytest.raises(ValueError, match="names no member") as raised:
        project.store.member(ref(text) if text != "./" else ROOT)
    assert str(raised.value) == f"{text} names no member."


# --- superclasses and inherited ----------------------------------------------

HIERARCHY = {
    "+zoo/Top.m": classdef(
        "Top < handle",
        *properties("a", "shared"),
        "methods",
        "function obj = Top()",
        "end",
        "function feed(obj)",
        "end",
        "end",
        "events",
        "Fed",
        "end",
    ),
    "Left.m": classdef(
        "Left < zoo.Top",
        *properties("b"),
        *properties("secret", attributes=" (Access = private)"),
        "methods",
        "function obj = Left()",
        "end",
        "end",
    ),
    "Right.m": classdef("Right < zoo.Top", *properties("b", "c", "secret")),
    "Bottom.m": classdef("Bottom < Left & Right", *properties("shared")),
    "Hungry.m": classdef(
        "Hungry < zoo.Top", "methods", "function feed(obj)", "end", "end"
    ),
    "Second.m": classdef("Second < Left & Hungry"),
    "Ring.m": classdef("Ring < P"),
    "Asking.m": classdef("Asking", *properties("b1", attributes=" (Abstract)")),
    "Asked.m": classdef("Asked < Asking & B"),
    "Asking2.m": classdef("Asking2", *properties("b1", attributes=" (Abstract)")),
    "Rival.m": classdef("Rival", *properties("b1")),
    "AskB.m": classdef("AskB < B", *properties("b1", attributes=" (Abstract)")),
    "AskRival.m": classdef(
        "AskRival < Rival", *properties("b1", attributes=" (Abstract)")
    ),
    "AskedTwice.m": classdef("AskedTwice < AskB & AskRival"),
    "AskedThird.m": classdef("AskedThird < B & Rival & AskB"),
    "OnlyAsked.m": classdef("OnlyAsked < Asking & Asking2"),
    "A.m": classdef("A", *properties("a1")),
    "B.m": classdef("B < A", *properties("b1")),
    "C.m": classdef("C < B", *properties("c1")),
    "P.m": classdef("P < Q", *properties("p1")),
    "Q.m": classdef("Q < P", *properties("q1", "p1")),
    "S.m": classdef("S < S", *properties("s1")),
    "Colour.m": classdef(
        "Colour",
        *properties("code", attributes=" (SetAccess = private)"),
        *properties("unseen", attributes=" (GetAccess = private)"),
        *properties("guarded", attributes=" (Access = protected)"),
        *properties("tucked", attributes=" (Hidden)"),
        *properties("lent", attributes=" (Access = ?Shade)"),
        "methods (Access = private)",
        "function mix(obj)",
        "end",
        "end",
        "events",
        "Changed",
        "end",
        "events (ListenAccess = private)",
        "Quiet",
        "end",
        "enumeration",
        "Red, Green",
        "end",
    ),
    "Shade.m": classdef("Shade < Colour & missing.Base & handle"),
    "one/Twin.m": classdef("Twin", *properties("t")),
    "two/UsesNear.m": classdef("UsesNear < Twin"),
    "two/Twin.m": classdef("Twin", *properties("t")),
    "UsesTwin.m": classdef("UsesTwin < Twin"),
    "@Box/Box.m": classdef("Box", "methods", "function box = Box()", "end", "end"),
    "@Box/open.m": PROJECT["@Box/open.m"],
    "Sub.m": classdef("Sub < Box"),
    "MA.m": classdef("MA", *properties("ma")),
    "MB.m": classdef("MB", *properties("mb")),
    "Mid.m": classdef("Mid < MA & MB", *properties("mid")),
    "Deep.m": classdef("Deep < Mid"),
    "Near.m": classdef("Near", *properties("ma")),
    "Far.m": classdef("Far < Deep & Near"),
    "Free.m": classdef("Free", "methods", "function turn(obj)", "end", "end"),
    "Lock.m": classdef("Lock", "methods (Sealed)", "function turn(obj)", "end", "end"),
    "Loose.m": classdef("Loose", "methods", "function turn(obj)", "end", "end"),
    "Locked.m": classdef("Locked < Free & Lock & Loose"),
    "fnbase.m": m("function fnbase()", "end"),
    "UsesFunction.m": classdef("UsesFunction < fnbase"),
    "f.m": PROJECT["f.m"],
    "none.toy": "no gadget\n",
}


@pytest.fixture
def hierarchy(tmp_path) -> Project:
    return Project(tmp_path / "project", HIERARCHY)


# Each row: a file, and each of its superclasses with the file that defines it.
SUPERCLASSES = [
    ("Bottom.m", [("Left", "/Left.m"), ("Right", "/Right.m")]),
    ("Left.m", [("zoo.Top", "+zoo/Top.m")]),
    # CH-CLASS-01: handle is no class of the project.
    ("+zoo/Top.m", [("handle", None)]),
    ("Shade.m", [("Colour", "/Colour.m"), ("missing.Base", None), ("handle", None)]),
    ("S.m", [("S", "/S.m")]),
    # Two files define Twin: the first on the search path, also from the other.
    ("UsesTwin.m", [("Twin", "/one/Twin.m")]),
    ("two/UsesNear.m", [("Twin", "/one/Twin.m")]),
    # Only a class is a superclass: fnbase.m is a function.
    ("UsesFunction.m", [("fnbase", None)]),
    ("A.m", []),
    ("f.m", []),
    ("none.toy", []),
]


@pytest.mark.parametrize(("file", "superclasses"), SUPERCLASSES)
def test_the_superclasses_of_a_class_in_order(hierarchy, file, superclasses):
    found = hierarchy.store.superclasses(ref(file))
    assert [(each.name, each.reference) for each in found] == [
        (name, None if file is None else ref(file)) for name, file in superclasses
    ]


def test_what_the_name_of_a_superclass_finds_is_there_when_it_is_no_class(hierarchy):
    """MATLAB refuses it and tries no other file: ``matlab-checks-6.md``, section 2."""
    function, missing = (
        hierarchy.store.superclasses(ref(file))[index].found
        for file, index in (("UsesFunction.m", 0), ("Shade.m", 1))
    )
    assert function is not None and str(function.reference) == "/fnbase.m"
    assert missing is None


def test_a_superclass_is_found_with_the_changes_of_the_search_path(tmp_path):
    """And without them on the search path, or beside a file that is off it."""
    files = {
        f"{folder}/{name}.m": classdef(name if name == "Near" else f"{name} < Near")
        for folder, name in [
            *(("a", "Near"), ("b", "Near"), ("off", "Near")),
            *(("b", "Uses"), ("off", "Uses"), ("b", "Changed")),
        ]
    }
    changed = SearchPathChange(top=(ref("/off/"),))
    project = Project(
        tmp_path,
        files,
        search_path=(ref("/a/"), ref("/b/")),
        off_path_folders=(ref("/off/"),),
        search_path_changes=((ref("/b/Changed.m"), changed),),
    )
    for file, found in [
        ("/b/Uses.m", "/a/Near.m"),
        ("/off/Uses.m", "/off/Near.m"),
        ("/b/Changed.m", "/off/Near.m"),
    ]:
        (superclass,) = project.store.superclasses(ref(file))
        assert str(superclass.reference) == found


TOP = [("a", "/+zoo/Top.m"), ("feed", "/+zoo/Top.m"), ("Fed", "/+zoo/Top.m")]
# Each row: a file, the inherited keys with their owners, and the superclasses.
INHERITED = [
    # CH-CLASS-07: the direct superclasses, then theirs; Top is there once.
    # `shared` is the class's own, `b` is Left's first, and Left's `secret`
    # is private, so Right's is inherited.
    (
        "diamond",
        "Bottom.m",
        [("b", "/Left.m"), ("c", "/Right.m"), ("secret", "/Right.m"), *TOP],
        ["/Left.m", "/Right.m", "/+zoo/Top.m"],
    ),
    ("chain", "C.m", [("b1", "/B.m"), ("a1", "/A.m")], ["/B.m", "/A.m"]),
    ("cycle", "P.m", [("q1", "/Q.m")], ["/Q.m"]),
    ("its-own-superclass", "S.m", [], []),
    (
        "private-and-enumeration",
        "Shade.m",
        # Only a private member is left out: not a protected one, a hidden
        # one or one that a list of classes may use.
        [
            (key, "/Colour.m")
            for key in ("code", "guarded", "tucked", "lent", "Changed")
        ],
        ["/Colour.m"],
    ),
    # Left to right below the first level too: MA before MB.
    (
        "two-superclasses-of-one",
        "Deep.m",
        [("mid", "/Mid.m"), ("ma", "/MA.m"), ("mb", "/MB.m")],
        ["/Mid.m", "/MA.m", "/MB.m"],
    ),
    # MATLAB refuses it: MA and Near both declare `ma`. Deep, which has that of MA,
    # stands first after the `<`, though Near comes before MA in the order.
    (
        "the-order-decides-no-owner",
        "Far.m",
        [("mid", "/Mid.m"), ("ma", "/MA.m"), ("mb", "/MB.m")],
        ["/Deep.m", "/Near.m", "/Mid.m", "/MA.m", "/MB.m"],
    ),
    # tests/matlab_runs/matlab-checks-26.md, section 1: a class that overrides
    # `feed` comes before its superclass, wherever it stands in the walk.
    (
        "overridden-by-the-second",
        "Second.m",
        [
            ("b", "/Left.m"),
            ("feed", "/Hungry.m"),
            *((key, "/+zoo/Top.m") for key in ("a", "shared", "Fed")),
        ],
        ["/Left.m", "/Hungry.m", "/+zoo/Top.m"],
    ),
    # Section 3: Asking comes first, and its `b1` is abstract.
    (
        "abstract-first",
        "Asked.m",
        [("b1", "/B.m"), ("a1", "/A.m")],
        ["/Asking.m", "/B.m", "/A.m"],
    ),
    # AskB overrides the `b1` of B, and AskRival that of Rival, as abstract.
    (
        "abstract-overrides",
        "AskedTwice.m",
        [("b1", "/Rival.m"), ("a1", "/A.m")],
        ["/AskB.m", "/AskRival.m", "/B.m", "/Rival.m", "/A.m"],
    ),
    (
        "abstract-override-last",
        "AskedThird.m",
        [("b1", "/AskB.m"), ("a1", "/A.m")],
        ["/B.m", "/Rival.m", "/AskB.m", "/A.m"],
    ),
    (
        "only-abstract",
        "OnlyAsked.m",
        [("b1", "/Asking.m")],
        ["/Asking.m", "/Asking2.m"],
    ),
    # matlab-checks-27.md, section 1: only the method of Lock is sealed.
    (
        "sealed-after-one-that-is-not",
        "Locked.m",
        [("turn", "/Lock.m")],
        ["/Free.m", "/Lock.m", "/Loose.m"],
    ),
    # MATLAB refuses superclasses in a circle; each member still has one owner.
    (
        "overridden-in-a-circle",
        "Ring.m",
        [("p1", "/P.m"), ("q1", "/Q.m")],
        ["/P.m", "/Q.m"],
    ),
    ("the-first-twin", "UsesTwin.m", [("t", "/one/Twin.m")], ["/one/Twin.m"]),
    ("method-file", "Sub.m", [("open", "/@Box/Box.m")], ["/@Box/Box.m"]),
    ("no-superclass", "/A.m", [], []),
    ("function", "f.m", [], []),
    ("no-classification", "none.toy", [], []),
]


@pytest.mark.parametrize(
    ("file", "members", "classes"),
    [pytest.param(*row[1:], id=row[0]) for row in INHERITED],
)
def test_the_inherited_members_with_their_owners(hierarchy, file, members, classes):
    inheritance = hierarchy.store.inherited(ref(file))
    assert [
        (declared.member.key, str(declared.owner)) for declared in inheritance.members
    ] == members
    assert texts(inheritance.classes) == classes
    assert inheritance.beside == ()
    for declared in inheritance.members:
        owner = str(declared.owner)
        assert declared.member is hierarchy.member_of(owner, declared.member.key)
        assert hierarchy.store.member(declared.reference) is declared.member


@pytest.mark.parametrize(
    ("file", "stop", "classes"),
    [
        pytest.param(
            "Bottom.m", (), {"/Left.m", "/Right.m", "/+zoo/Top.m"}, id="nothing"
        ),
        # Top is reached through Right too.
        pytest.param("Bottom.m", ["Left"], {"/Right.m", "/+zoo/Top.m"}, id="by-stem"),
        pytest.param(
            "Bottom.m", {"zoo.Top"}, {"/Left.m", "/Right.m"}, id="by-matlab-name"
        ),
        pytest.param(
            "Bottom.m",
            ("Top", "Other"),
            {"/Left.m", "/Right.m"},
            id="by-stem-in-a-namespace",
        ),
        pytest.param("Bottom.m", frozenset({"Left", "Right"}), set(), id="all"),
        # One str is one name, not its characters: B is not in "AB".
        pytest.param("C.m", "AB", {"/B.m", "/A.m"}, id="a-str-is-one-name"),
        pytest.param("C.m", "B", set(), id="with-what-is-above-it"),
    ],
)
def test_the_superclasses_that_some_do_not_hide(hierarchy, file, stop, classes):
    assert set(texts(hierarchy.store.reached(ref(file), stop))) == classes


def test_the_superclasses_of_a_class_are_walked_once(tmp_path, monkeypatch):
    """However often they are asked for, and by however many subclasses."""
    looked_up: list[str] = []

    def find_file(table, name, context):
        looked_up.append(name)
        return objects_find_file(table, name, context)

    objects_find_file = objects.find_file
    monkeypatch.setattr(objects, "find_file", find_file)
    files = {
        "Top.m": classdef("Top", *properties("a")),
        "Left.m": classdef("Left < Top"),
        "Right.m": classdef("Right < Top"),
        "Dia.m": classdef("Dia < Left & Right"),
        "Kite.m": classdef("Kite < Left & Right"),
    }
    project = Project(tmp_path, files)
    first = project.store.inherited(ref("/Dia.m"))
    assert sorted(looked_up) == ["Left", "Right", "Top", "Top"]
    assert sorted(project.parsed) == ["/Dia.m", "/Left.m", "/Right.m", "/Top.m"]
    looked_up.clear()
    project.parsed.clear()
    assert project.store.inherited(ref("/Dia.m")) is first
    assert (looked_up, project.parsed) == ([], [])
    # Of a class with the same superclasses only its own line is new.
    assert project.store.inherited(ref("/Kite.m")) == first
    assert (looked_up, project.parsed) == (["Left", "Right"], ["/Kite.m"])


def test_the_member_keys_tell_the_inherited_members(hierarchy):
    store = hierarchy.store
    keys = store.member_keys(ref("/Bottom.m"))
    assert keys == MemberKeys(
        frozenset({"shared"}),
        {
            key: InheritedMember(ref(file).with_member(key, "."))
            for key, file in (
                *(("b", "/Left.m"), ("c", "/Right.m")),
                *(("secret", "/Right.m"), ("a", "/+zoo/Top.m")),
            )
        },
        {
            key: InheritedMember(ref("/+zoo/Top.m").with_member(key, "."))
            for key in ("feed", "Fed")
        },
    )
    assert keys.keys == {"shared", "b", "c", "secret", "a", "feed", "Fed"}
    assert store.member_keys(ref("/Bottom.m")) is keys
    assert store.member_keys(ref("/f.m")) == MemberKeys()
    # Nobody knows the members of a file without a classification.
    assert store.member_keys(ref("/none.toy")) is None


LEVEL_PROPERTY = "properties\n    level\nend\n"
LEVEL_METHOD = "methods\n    function level(obj)\n    end\nend\n"
LEVEL_EVENT = "events\n    level\nend\n"
LEVEL_PRIVATE = LEVEL_PROPERTY.replace("properties", "properties (Access = private)")
LEVEL_HIDDEN = LEVEL_METHOD.replace("methods", "methods (Access = private)")
LEVEL_FILE = "function level(obj)\nend\n"
#: Classes that declare ``level``, and ``Sub``, which each row writes.
LEVELS = {
    "Prop.m": classdef("Prop", LEVEL_PROPERTY),
    "Other.m": classdef("Other", LEVEL_PROPERTY),
    "Hidden.m": classdef("Hidden", LEVEL_PRIVATE),
    "Meth.m": classdef("Meth", LEVEL_METHOD),
    "+geom/@Shape/Shape.m": classdef("Shape"),
    "+geom/@Shape/level.m": LEVEL_FILE,
    "@Both/Both.m": classdef("Both", LEVEL_PROPERTY),
    "@Both/level.m": LEVEL_FILE,
    "@Secret/Secret.m": classdef("Secret", LEVEL_PRIVATE),
    "@Secret/level.m": LEVEL_FILE,
    "Happens.m": classdef("Happens", LEVEL_EVENT),
    "Middle.m": classdef("Middle < Both"),
    "Asks.m": classdef("Asks", "methods (Abstract)\n    level(obj)\nend\n"),
    "AsksProp.m": classdef("AsksProp", LEVEL_PROPERTY.replace("ies", "ies (Abstract)")),
    "Early.m": classdef("Early < Prop & Meth"),
    "Late.m": classdef("Late < Meth", LEVEL_METHOD),
    "Pair.m": classdef("Pair < Meth", LEVEL_PROPERTY),
}
PROP, METH, LATE = "/Prop.m.level", "/Meth.m.level", "/Late.m.level"
SHAPE = "/+geom/@Shape/Shape.m.level"
BOTH = ["/@Both/Both.m.level", "/@Both/level.m"]


@pytest.mark.parametrize(
    ("superclasses", "own", "inherited", "beside"),
    [
        # tests/matlab_runs/matlab-checks-24.md, section 4: both from one class.
        # The property has the path /Sub.m.level.
        ("Both", "", BOTH, BOTH[1:]),
        ("Middle", "", BOTH, BOTH[1:]),
        # Section 5: from two classes, in either order.
        ("Prop & geom.Shape", "", [PROP, SHAPE], [SHAPE]),
        ("Meth & Prop", "", [METH, PROP], [METH]),
        # The class's own member has the path, a private one too.
        ("geom.Shape", LEVEL_PROPERTY, [SHAPE], [SHAPE]),
        ("Meth", LEVEL_PRIVATE, [METH], [METH]),
        ("Prop", LEVEL_METHOD, [PROP], [PROP]),
        ("Both", LEVEL_PROPERTY, BOTH[1:], BOTH[1:]),
        # Two of one kind: the first owner.
        ("Prop & Both", "", [PROP, BOTH[1]], BOTH[1:]),
        ("Prop", LEVEL_PROPERTY, [], []),
        # A private property is not inherited, so there is one member.
        ("Secret", "", ["/@Secret/level.m"], []),
        ("Hidden & Meth", "", [METH], []),
        # Section 8: a private method leaves its name to the property.
        ("Prop", LEVEL_HIDDEN, [PROP], [PROP]),
        # A superclass has both already: from two classes, or one of its own.
        ("Early", "", [PROP, METH], [METH]),
        ("Pair", "", ["/Pair.m.level", METH], [METH]),
        # MATLAB refuses an event of the name of either.
        ("Both", LEVEL_EVENT, [], []),
        ("Happens & Both", "", ["/Happens.m.level"], []),
        # matlab-checks-26.md, section 1: Late overrides the method of Meth.
        ("Early & Late", "", [LATE, PROP], [LATE]),
        ("Meth & Late", LEVEL_PROPERTY, [LATE], [LATE]),
        # Section 3: an abstract member yields to another class's.
        ("Asks & Meth", "", [METH], []),
        ("Both & AsksProp", "", BOTH, BOTH[1:]),
        ("AsksProp & Both", "", BOTH, BOTH[1:]),
    ],
)
def test_a_class_inherits_a_property_and_a_method_of_one_name(
    tmp_path, superclasses, own, inherited, beside
):
    files = {**LEVELS, "Sub.m": classdef(f"Sub < {superclasses}", own)}
    store = Project(tmp_path, files).store
    inheritance = store.inherited(ref("/Sub.m"))
    assert texts(each.reference for each in inheritance.members) == inherited
    assert texts(each.reference for each in inheritance.beside) == beside
    keys = store.member_keys(ref("/Sub.m"))
    assert keys is not None
    for each in inheritance.members:
        assert each.member.key == "level"
        found = keys.inherited("level", method=isinstance(each.member, Method))
        assert found == InheritedMember(each.reference, each in inheritance.beside)


def test_an_inherited_method_of_a_method_file_names_its_file(hierarchy):
    (inherited,) = hierarchy.store.inherited(ref("/Sub.m")).members
    assert isinstance(inherited.member, Method)
    assert inherited.member.file == ref("/@Box/open.m")
    assert hierarchy.get("@Box/Box.m").files == (
        ref("/@Box/Box.m"),
        ref("/@Box/open.m"),
    )


def test_a_chain_deeper_than_the_recursion_limit_is_walked(tmp_path):
    """The walk keeps a stack of its own (objects.md, Invariants)."""
    depth = sys.getrecursionlimit() + 50
    files = {"D0.toy": "class\n-p0\n"}
    for number in range(1, depth + 1):
        files[f"D{number}.toy"] = f"class\n<D{number - 1}\n-p{number}\n"
    project = Project(tmp_path, files)
    inheritance = project.store.inherited(ref(f"D{depth}.toy"))
    assert texts(inheritance.classes) == [
        f"/D{number}.toy" for number in reversed(range(depth))
    ]
    assert [inherited.member.key for inherited in inheritance.members] == [
        f"p{number}" for number in reversed(range(depth))
    ]
    assert len(project.parsed) == depth + 1
