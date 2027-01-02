"""``index``: the records, the lookups and what is kept, by its spec ``index.md``.

One made-up project in ``tmp_path`` holds ``.m`` files and gadget files of
the made-up file type of the test suite, so the index works beside ``.m``. The
gadget files are taken by `Counting`, the made-up file type with a count of
the files it classifies and two faults of its own: ``locked.toy`` cannot be
read while its stem is in `Counting.locked`, and the name of ``broken.toy``
raises.
"""

import errno
import os
import pickle
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
from project_folders import whole_project
from toy_file_type import COLOUR, FUNCTION, GADGET, PART, Toy

from sphinxcontrib.matlab.filetype import (
    Classified,
    FileName,
    FileTypes,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import (
    Changes,
    FileRecord,
    FolderRecord,
    NamespaceRecord,
    ProjectIndex,
    SidecarRecord,
    Stamp,
    build,
    changes,
)
from sphinxcontrib.matlab.model import CLASS, FOLDER, NAMESPACE, ObjectType
from sphinxcontrib.matlab.naming import (
    ROOT,
    MatlabVersion,
    PathReference,
    parse_reference,
    placement,
)
from sphinxcontrib.matlab.resolution import Context
from sphinxcontrib.matlab.walk import ProjectSettings, SearchPathChange


class Counting(Toy):
    """The made-up file type, counting what it classifies, with two faults."""

    def __init__(self, object_types: tuple[ObjectType, ...] = Toy.object_types):
        self.object_types = object_types
        self.classified: list[str] = []
        self.locked = {"locked"}

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Count the file; one in `locked` cannot be read; `FUNCTION` for no gadget."""
        self.classified.append(str(file.reference))
        if file.reference.stem in self.locked:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        result = super().classify(file, settings)
        if result.object_type is None or result.object_type in self.object_types:
            return result
        return replace(result, object_type=FUNCTION)

    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        """Raise for ``broken``."""
        if file.reference.stem == "broken":
            raise RuntimeError("no name")
        return super().name(file, classified, version)


GADGET_TEXT = b"gadget\nA gadget.\n"
CLASS_TEXT = b"classdef %s\nend\n"
FUNCTION_TEXT = b"function %s\nend\n"
# A class with a property that has a method file of its name.
PAIR_TEXT = b"classdef Pair\nproperties\n%s\nother\nend\nend\n"
PROJECT: dict[str, bytes] = {
    "Odd.m": b"classdef Odd\nmethods\nfunction m(obj)\nend\nend\nend\n",
    "Odd.m.m": FUNCTION_TEXT % b"odd",
    "x.m/": b"",
    "@Box/Box.m": CLASS_TEXT % b"Box",
    "@Box/a-b.m": FUNCTION_TEXT % b"f",
    "@Box/if.m": FUNCTION_TEXT % b"f",
    "@Box/open.m": FUNCTION_TEXT % b"open",
    "@Box/private/helper.m": FUNCTION_TEXT % b"helper",
    "@OldStyle/display.m": FUNCTION_TEXT % b"display",
    "@Pair/Pair.m": PAIR_TEXT % b"area",
    "@Pair/area.m": FUNCTION_TEXT % b"area",
    "@Pair/run.m": FUNCTION_TEXT % b"run",
    "a/+pkg/f.m": FUNCTION_TEXT % b"f",
    "b/+pkg/Contents.m": b"% Contents of pkg.\n",
    "b/+pkg/thing.m": FUNCTION_TEXT % b"thing",
    "b/+pkg/thing.toy": GADGET_TEXT,
    "b/+pkg/+sub/h.m": FUNCTION_TEXT % b"h",
    "gadgets/bad.toy": b"\xff",
    "gadgets/broken.toy": GADGET_TEXT,
    "gadgets/g.toy": GADGET_TEXT,
    "gadgets/locked.toy": GADGET_TEXT,
    "gadgets/none.toy": b"no gadget\n",
    "tools/2bad.m": FUNCTION_TEXT % b"bad",
    "tools/invalid.m": b"function = 1;\n",
    "tools/notes.md": b"# Notes\n",
    "tools/private/p.m": FUNCTION_TEXT % b"p",
    "tools/private/+hid/f.m": FUNCTION_TEXT % b"f",
}
try:
    b"\xff".decode("utf-8")
except UnicodeDecodeError as error:
    DECODE_ERROR = f"UnicodeDecodeError: {error}"
LEFT_OUT = "it is left out of folder listings and API pages."
# Windows has no mode that stops the owner from listing or examining, and
# root lists whatever the mode says.
CAN_DENY = os.name != "nt" and os.geteuid() != 0
NEEDS_DENY = pytest.mark.skipif(
    not CAN_DENY, reason="needs a mode that denies access: not Windows, not root"
)
NFD = "cafe\u0301"
NFC = unicodedata.normalize("NFC", NFD)


def _renames_by_unicode_form() -> bool:
    """Return whether a name can change only in its Unicode form."""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / NFD).touch()
        (Path(folder) / NFD).rename(Path(folder) / NFC)
        return os.listdir(folder) == [NFC]


# macOS takes names that differ only by Unicode form as one.
NEEDS_FORMS = pytest.mark.skipif(
    not _renames_by_unicode_form(),
    reason="needs a file system that keeps the Unicode form of a name",
)


def ref(text: str) -> PathReference:
    """Return the reference of a folder (``/a/``) or file (``/a/b.m``) text."""
    if text == "/":
        return ROOT
    reference = ROOT
    *folders, last = text.removeprefix("/").split("/")
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(last) if last else reference


def make(root: Path, files: dict[str, bytes]) -> None:
    """Write each file below ``root``; a name that ends in ``/`` is a folder."""
    for name, data in files.items():
        path = root / name
        if name.endswith("/"):
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def settings_of(root: Path | None, **settings) -> ProjectSettings:
    return whole_project(root, sidecar_suffixes=(".md",), **settings)


class Project:
    """The made-up project, its file types and its index."""

    def __init__(self, root: Path) -> None:
        make(root, PROJECT)
        self.root = root
        self.toy = Counting()
        self.file_types = FileTypes([MFileType(), self.toy])
        self.index = build(settings_of(root), self.file_types)

    def again(self, previous: ProjectIndex | None = None, **settings) -> ProjectIndex:
        """Build again, counting afresh."""
        self.toy.classified.clear()
        return build(settings_of(self.root, **settings), self.file_types, previous)


@pytest.fixture
def project(tmp_path) -> Project:
    return Project(tmp_path / "project")


def texts(references) -> list[str]:
    return [str(reference) for reference in references]


# --- The records ------------------------------------------------------------


def test_the_records_compare_by_value_and_can_be_pickled(project):
    index = project.index
    assert pickle.loads(pickle.dumps(index)) == index
    for records in (index.files, index.folders, index.namespaces, index.sidecars):
        for record in records.values():
            assert pickle.loads(pickle.dumps(record)) == record
            assert replace(record) == record


def test_an_index_loads_in_a_process_without_the_file_types(project):
    """The stored index names no file type's module (index.md, Invariants)."""
    code = (
        "import pickle, sys\n"
        "index = pickle.loads(sys.stdin.buffer.read())\n"
        "print(len(index.files), sorted(m for m in sys.modules\n"
        "    if m.startswith(('sphinxcontrib.matlab.filetypes', 'toy_file_type'))))\n"
    )
    loaded = subprocess.run(
        [sys.executable, "-c", code],
        input=pickle.dumps(project.index),
        capture_output=True,
        check=True,
    )
    assert loaded.stdout.decode().split() == [str(len(project.index.files)), "[]"]


@pytest.mark.parametrize("root", [None, "missing"])
def test_settings_without_a_project_root_give_an_index_without_records(tmp_path, root):
    """CH-CONFIG-08: no project root, or one that is no folder."""
    settings = settings_of(None if root is None else tmp_path / root)
    index = build(settings, FileTypes([MFileType()]))
    assert index == ProjectIndex(settings, {}, {}, {}, {})
    assert index.warnings() == ()


# Each row: a file, then the fields of its record that are not the default.
FILES = [
    ("Odd.m", {"object_type": "class", "listed": True, "matlab_name": "Odd"}),
    (
        "Odd.m.m",
        # CHF-19: the text of the reference is that of the method m of Odd.m.
        {
            "object_type": "function",
            "listed": True,
            "not_callable_reason": "its name 'Odd.m' is not a valid MATLAB identifier",
            "reads_as_member": True,
        },
    ),
    (
        "@Box/Box.m",
        {
            "object_type": "class",
            "listed": True,
            "matlab_name": "Box",
            "properties": (),
        },
    ),
    (
        "@Pair/Pair.m",
        {
            "object_type": "class",
            "listed": True,
            "matlab_name": "Pair",
            "properties": ("area", "other"),
        },
    ),
    (
        # A file whose own name no code can call is no member of its class.
        "@Box/a-b.m",
        {
            "object_type": "function",
            "listed": True,
            "not_callable_reason": "its name 'a-b' is not a valid MATLAB identifier",
        },
    ),
    (
        # A keyword is a name after a dot: matlab-checks-19.md, section 2b.
        "@Box/if.m",
        {
            "object_type": "function",
            "listed": True,
            "matlab_name": "Box.if",
            "class_member": True,
            "method_of": ref("/@Box/Box.m"),
        },
    ),
    (
        "@Box/open.m",
        {
            "object_type": "function",
            "listed": True,
            "matlab_name": "Box.open",
            "class_member": True,
            "method_of": ref("/@Box/Box.m"),
        },
    ),
    (
        # CH-NAMES-05: a file in a private folder of a class folder is no
        # method file.
        "@Box/private/helper.m",
        {
            "object_type": "function",
            "listed": True,
            "matlab_name": "helper",
            "private": True,
        },
    ),
    (
        # CHF-11: a class folder without a classdef has no method files.
        "@OldStyle/display.m",
        {
            "object_type": "function",
            "listed": True,
            "matlab_name": "OldStyle.display",
            "class_member": True,
        },
    ),
    (
        "b/+pkg/Contents.m",
        {
            "object_type": "script",
            "folder_help": True,
            "help_only": True,
            "not_callable_reason": "MATLAB reads a file of this name in this folder "
            "by its name",
        },
    ),
    (
        "b/+pkg/thing.m",
        {
            "siblings": ("thing.toy",),
            "object_type": "function",
            "listed": True,
            "matlab_name": "pkg.thing",
        },
    ),
    (
        # FT1-R8: the file type names its own files, here by the stem alone.
        "b/+pkg/thing.toy",
        {
            "siblings": ("thing.m",),
            "object_type": "gadget",
            "listed": True,
            "matlab_name": "thing",
        },
    ),
    (
        "gadgets/g.toy",
        {
            "object_type": "gadget",
            "listed": True,
            "matlab_name": "g",
        },
    ),
    (
        "tools/private/p.m",
        {
            "object_type": "function",
            "listed": True,
            "matlab_name": "p",
            "private": True,
        },
    ),
    # Refused by its file type: no MATLAB name, no mat.not_callable.
    (
        "gadgets/none.toy",
        {
            "refused": True,
            "not_callable_reason": "its file type gave it no object type",
        },
    ),
    # Invalid, failed or unreadable: named by the layout alone, no
    # mat.not_callable.
    ("tools/invalid.m", {"matlab_name": "invalid"}),
    ("gadgets/bad.toy", {"matlab_name": "bad"}),
    (
        "gadgets/locked.toy",
        {"unreadable": True, "matlab_name": "locked"},
    ),
    ("gadgets/broken.toy", {"matlab_name": "broken"}),
]


@pytest.mark.parametrize(("text", "fields"), FILES, ids=[row[0] for row in FILES])
def test_a_file_record(project, text, fields):
    record = project.index.files[ref(text)]
    fields = {
        "member_separator": "/" if text.endswith(".toy") else ".",
        "callable": fields.get("matlab_name") is not None,
    } | fields
    status = record.path.stat()
    assert record == FileRecord(
        ref(text),
        project.root / text,
        Stamp(status.st_mtime_ns, status.st_size),
        warnings=record.warnings,
        name_warnings=record.name_warnings,
        **fields,
    )


def test_reads_as_member_is_exactly_a_reference_that_parses_otherwise(project):
    syntax = project.file_types.syntax()
    for reference, record in project.index.files.items():
        parsed = parse_reference(str(reference), syntax)
        assert record.reads_as_member is (parsed != reference)
        assert record.reference == reference


def test_a_file_record_gives_what_parse_file_needs(project):
    record = project.index.files[ref("/@Box/Box.m")]
    file = record.project_file()
    assert file == ProjectFile(record.path, record.reference, placement(ref("/@Box/")))
    assert record.classified(project.file_types) == Classified(CLASS)
    sibling = project.index.files[ref("/b/+pkg/thing.m")].project_file()
    assert sibling.siblings == ("thing.toy",)


def test_a_record_without_a_classification_gives_none(project):
    record = project.index.files[ref("/gadgets/none.toy")]
    with pytest.raises(
        ValueError, match=r"^/gadgets/none\.toy has no classification\.$"
    ):
        record.classified(project.file_types)


# Each row: a folder, then the fields of its record that are not the default.
FOLDERS = [
    ("/", {}),
    ("@Box/", {"class_file": ref("/@Box/Box.m")}),
    ("@Box/private/", {"private": True}),
    ("@OldStyle/", {}),
    ("a/", {}),
    ("a/+pkg/", {"namespace": "pkg"}),
    (
        "b/+pkg/",
        {
            "namespace": "pkg",
            "help_file": ref("/b/+pkg/Contents.m"),
        },
    ),
    ("b/+pkg/+sub/", {"namespace": "pkg.sub"}),
    ("tools/private/", {"private": True}),
]


@pytest.mark.parametrize(("text", "fields"), FOLDERS, ids=[row[0] for row in FOLDERS])
def test_a_folder_record(project, text, fields):
    reference = ref(text)
    record = project.index.folders[reference]
    path = project.root / text if text != "/" else project.root
    assert record == FolderRecord(reference, path, **fields)


def test_a_class_folder_without_a_class_file(tmp_path):
    """A file of the folder's stem defines no class, or has no classification."""
    make(tmp_path, {"@Gizmo/Gizmo.toy": GADGET_TEXT, "@Thing/Thing.toy": b"no\n"})
    index = build(whole_project(tmp_path), FileTypes([MFileType(), Toy()]))
    assert index.folders[ref("/@Gizmo/")].class_file is None
    assert index.folders[ref("/@Thing/")].class_file is None
    assert index.files[ref("/@Gizmo/Gizmo.toy")].object_type == "gadget"


def test_sphinx_project_is_the_walks(tmp_path):
    make(tmp_path, {"docs/conf.py": b"", "docs/f.m": FUNCTION_TEXT % b"f"})
    index = build(whole_project(tmp_path), FileTypes([MFileType()]))
    assert index.folders[ref("/docs/")].sphinx_project
    assert not index.folders[ROOT].sphinx_project


@NEEDS_DENY
def test_unreadable_is_the_walks(tmp_path):
    """CH-FAULT-06, CH-APICHECK-06: a folder that cannot be read keeps its record."""
    make(
        tmp_path, {"a/locked/f.m": FUNCTION_TEXT % b"f", "a/z.m": FUNCTION_TEXT % b"z"}
    )
    settings = whole_project(tmp_path)
    locked = tmp_path / "a/locked"
    mode = locked.stat().st_mode
    locked.chmod(0)
    try:
        index = build(settings, FileTypes([MFileType()]))
    finally:
        locked.chmod(mode)
    assert index.folders[ref("/a/locked/")].unreadable
    assert not index.folders[ref("/a/")].unreadable
    assert ref("/a/locked/f.m") not in index.files
    reason = os.strerror(errno.EACCES)
    assert [(w.subtype, w.message, w.path) for w in index.warnings()] == [
        (
            "parse_error",
            f"/a/locked/ cannot be read ({reason}); its contents are not documented.",
            locked,
        )
    ]


def test_the_records_are_in_walk_order_and_keyed_by_reference(project):
    index = project.index
    assert texts(index.folders) == [
        "/", "/@Box/", "/@Box/private/", "/@OldStyle/", "/@Pair/", "/a/", "/a/+pkg/",
        "/b/", "/b/+pkg/", "/b/+pkg/+sub/", "/gadgets/", "/tools/", "/tools/private/",
        "/tools/private/+hid/",
    ]  # fmt: skip
    assert texts(index.files)[:6] == [
        "/Odd.m", "/Odd.m.m", "/@Box/Box.m", "/@Box/a-b.m", "/@Box/if.m",
        "/@Box/open.m",
    ]  # fmt: skip
    for records in (index.files, index.folders, index.sidecars):
        assert all(key == record.reference for key, record in records.items())
    assert all(
        record.reference.folder in index.folders for record in index.files.values()
    )


def test_namespaces(project):
    """CH-NSPACE-02, 08: one record for a namespace in two folders.

    A ``+`` folder in a private folder, ``hid``, is of no namespace.
    """
    namespaces = project.index.namespaces
    assert list(namespaces) == ["pkg", "pkg.sub"]
    assert namespaces["pkg"] == NamespaceRecord(
        PathReference(("+pkg",), namespace=True),
        "pkg",
        (ref("/a/+pkg/"), ref("/b/+pkg/")),
    )
    assert namespaces["pkg.sub"].folders == (ref("/b/+pkg/+sub/"),)


def test_sidecar_docs_and_stamps(project):
    index = project.index
    notes = ref("/tools/notes.md")
    status = (project.root / "tools/notes.md").stat()
    stamp = Stamp(status.st_mtime_ns, status.st_size)
    assert index.sidecars == {
        notes: SidecarRecord(notes, project.root / "tools/notes.md", stamp)
    }
    assert index.stamp(notes) == stamp
    assert index.stamp(ref("/Odd.m")) == index.files[ref("/Odd.m")].stamp
    assert index.stamp(ref("/tools/")) is None
    assert index.stamp(ref("/nosuch.m")) is None


# Each row: a folder, then what is directly in it: files, folders, sidecars.
CONTENTS = [
    ("/", ["/Odd.m", "/Odd.m.m"],
     ["/@Box/", "/@OldStyle/", "/@Pair/", "/a/", "/b/"], []),
    # FT1-R10: both files of one stem.
    ("/b/+pkg/", ["/b/+pkg/Contents.m", "/b/+pkg/thing.m", "/b/+pkg/thing.toy"],
     ["/b/+pkg/+sub/"], []),
    ("/tools/", ["/tools/2bad.m", "/tools/invalid.m"],
     ["/tools/private/"], ["/tools/notes.md"]),
    ("/gadgets/",
     [f"/gadgets/{n}.toy" for n in ["bad", "broken", "g", "locked", "none"]],
     [], []),
    ("/nosuch/", [], [], []),
]  # fmt: skip


@pytest.mark.parametrize(("folder", "files", "folders", "sidecars"), CONTENTS)
def test_what_is_directly_in_a_folder(project, folder, files, folders, sidecars):
    index = project.index
    if folder == "/":
        folders = [*folders, "/gadgets/", "/tools/"]
    assert texts(r.reference for r in index.files_in(ref(folder))) == files
    assert texts(r.reference for r in index.folders_in(ref(folder))) == folders
    assert texts(r.reference for r in index.sidecars_in(ref(folder))) == sidecars


@pytest.mark.parametrize(
    ("reference", "excluded"),
    [
        ("Odd.m", False),
        ("README.m", True),
        ("scratch/f.m", True),
        ("tools/f.m", False),
        ("tools/old/f.m", True),
    ],
)
def test_the_selection_says_why_a_file_has_no_record(tmp_path, reference, excluded):
    """CH-CONFIG-09: a pattern leaves the file out (CHF-05)."""
    make(tmp_path, {reference: FUNCTION_TEXT % b"f"})
    settings = whole_project(tmp_path, exclude=("README.*", "scratch/", "tools/old/**"))
    index = build(settings, FileTypes([MFileType()]))
    assert (ref(reference) in index.files) is not excluded
    assert index.selection().excludes(ref(reference)) is excluded
    assert index.selection() is index.selection()


# --- The warnings -----------------------------------------------------------


def test_the_warnings_in_their_order(project):
    """CH-FAULT-08, CH-NAMES-08: the walk's, the classification's, the names'."""
    strerror = os.strerror(errno.EACCES)
    assert [
        (w.subtype, w.message, w.path, w.line) for w in project.index.warnings()
    ] == [
        (
            "folder_name",
            "/x.m/: a folder must not be named like a .m file; its contents are "
            "not documented.",
            project.root / "x.m",
            None,
        ),
        (
            "parse_error",
            f"/gadgets/bad.toy cannot be parsed ({DECODE_ERROR}); {LEFT_OUT}",
            project.root / "gadgets/bad.toy",
            None,
        ),
        (
            "parse_error",
            f"/gadgets/broken.toy cannot be parsed (RuntimeError: no name); {LEFT_OUT}",
            project.root / "gadgets/broken.toy",
            None,
        ),
        (
            "parse_error",
            f"/gadgets/locked.toy cannot be read ({strerror}); {LEFT_OUT}",
            project.root / "gadgets/locked.toy",
            None,
        ),
        (
            "toy",
            "/gadgets/none.toy is no gadget",
            project.root / "gadgets/none.toy",
            1,
        ),
        (
            "invalid_matlab",
            project.index.files[ref("/tools/invalid.m")].warnings[0].message,
            project.root / "tools/invalid.m",
            1,
        ),
        (
            "not_callable",
            project.index.files[ref("/Odd.m.m")].name_warnings[0].message,
            project.root / "Odd.m.m",
            None,
        ),
        (
            "not_callable",
            project.index.files[ref("/@Box/a-b.m")].name_warnings[0].message,
            project.root / "@Box/a-b.m",
            None,
        ),
        (
            "not_callable",
            project.index.files[ref("/tools/2bad.m")].name_warnings[0].message,
            project.root / "tools/2bad.m",
            None,
        ),
        (
            "not_callable",
            project.index.files[ref("/tools/private/+hid/f.m")]
            .name_warnings[0]
            .message,
            project.root / "tools/private/+hid/f.m",
            None,
        ),
    ]


def test_the_warnings_of_a_second_build_are_those_of_the_first(project):
    again = project.again(project.index)
    assert again.warnings() == project.index.warnings()


# --- The names --------------------------------------------------------------


def test_the_name_table(project):
    """CH-NAMES-04: a method file's entry has no MATLAB name."""
    table = project.index.names(project.file_types)
    assert [entry.reference for entry in table] == [
        *project.index.folders,
        *(record.reference for record in project.index.namespaces.values()),
        *project.index.files,
    ]
    assert table.syntax == project.file_types.syntax()
    rows = {str(entry.reference): entry for entry in table}
    assert rows["/b/+pkg/"].matlab_name == "pkg"
    assert rows["/b/+pkg/"].object_type is FOLDER
    assert rows["/+pkg"].matlab_name == "pkg"
    assert rows["/+pkg"].object_type is NAMESPACE
    assert rows["/@Box/open.m"].matlab_name is None
    # The path of a method file names the member of its class.
    opened = ref("/@Box/open.m")
    assert str(table.meant(opened)) == "/@Box/Box.m.open"
    assert project.index.methods()[opened] == table.meant(opened)
    assert project.index.method_files()[table.meant(opened)] == opened
    assert table.meant(ref("/@Box/Box.m")) == ref("/@Box/Box.m")
    # Beside a property of its name the method has the path of its file
    # (tests/matlab_runs/matlab-checks-24.md, section 1).
    area = ref("/@Pair/area.m")
    member = ref("/@Pair/Pair.m").with_member("area", ".")
    assert (table.meant(area), table.method_beside(member)) == (area, area)
    assert table.as_member(area) == member
    assert table.as_member(opened) == table.meant(opened)
    assert project.index.beside_properties() == {member: area}
    for reference in (area, member):
        assert project.index.member_of(reference) == (ref("/@Pair/Pair.m"), "area")
    for reference in (opened, ref("/@Pair/")):
        assert project.index.member_of(reference) is None
    # CHF-11: without a class file, a class member is a function by its name.
    assert rows["/@OldStyle/display.m"].matlab_name == "OldStyle.display"
    assert rows["/@Box/Box.m"].object_type == CLASS
    assert rows["/gadgets/g.toy"].object_type == GADGET
    assert rows["/gadgets/g.toy"].member_separator == "/"
    assert rows["/gadgets/none.toy"].object_type is None
    assert rows["/gadgets/none.toy"].matlab_name is None


@pytest.mark.parametrize("unreadable", [False, True])
def test_a_folder_without_a_file_or_a_sidecar_doc_has_no_row(tmp_path, unreadable):
    """Unless it is the root, or cannot be read: then nobody knows."""
    files = {
        "a/b/f.m": FUNCTION_TEXT % b"f",
        "docs/image.png": b"",
        "guide/deep/notes.md": b"# Notes\n",
        "out/notes.md": b"# Left out\n",
    }
    make(tmp_path, files)
    file_types = FileTypes([MFileType()])
    settings = whole_project(tmp_path, exclude=("out/*",), sidecar_suffixes=(".md",))
    index = build(settings, file_types)
    docs = ref("/docs/")
    record = replace(index.folders[docs], unreadable=unreadable)
    index = replace(index, folders={**index.folders, docs: record})
    assert [str(entry.reference) for entry in index.names(file_types)] == [
        "/",
        "/a/",
        "/a/b/",
        *["/docs/"] * unreadable,
        "/guide/",
        "/guide/deep/",
        "/a/b/f.m",
    ]


def test_the_name_table_is_kept_for_its_file_types_and_not_stored(project):
    index = project.index
    table = index.names(project.file_types)
    assert index.names(project.file_types) is table
    other = FileTypes([MFileType(), Counting()])
    assert index.names(other) is not table
    loaded = pickle.loads(pickle.dumps(index))
    assert loaded == index
    assert loaded.names(project.file_types) is not table


# --- Where the text of a file stands ---------------------------------------

OFF = ref("/off/")
PATH_CHANGES = (
    (ref("/lib/"), SearchPathChange(top=(OFF,))),
    (ref("/lib/own.m"), SearchPathChange(bottom=(OFF,), current_folder=ref("/work/"))),
    (OFF, SearchPathChange(top=(ref("/work/"),))),
)


@pytest.mark.parametrize(
    ("file", "key", "context"),
    [
        ("/f.m", None, Context(own_folder=ROOT)),
        ("/+p/@C/f.m", None, Context(own_folder=ref("/+p/@C/"), namespace="p")),
        (
            "/+p/private/f.m",
            None,
            Context(own_folder=ref("/+p/private/"), namespace="p"),
        ),
        # The entry of the folder, also for its + folders, and that of the file.
        ("/lib/f.m", "/lib/", Context(own_folder=ref("/lib/"), top=(OFF,))),
        (
            "/lib/+q/f.m",
            "/lib/",
            Context(own_folder=ref("/lib/+q/"), top=(OFF,), namespace="q"),
        ),
        (
            "/lib/own.m",
            "/lib/own.m",
            Context(
                own_folder=ref("/lib/"), bottom=(OFF,), current_folder=ref("/work/")
            ),
        ),
        # An off-path file runs with the folder that brings it as the current one.
        ("/x/f.m", None, Context(own_folder=ref("/x/"), current_folder=ref("/x/"))),
        (
            "/x/@C/f.m",
            None,
            Context(own_folder=ref("/x/@C/"), current_folder=ref("/x/")),
        ),
        (
            "/x/private/f.m",
            None,
            Context(own_folder=ref("/x/private/"), current_folder=ref("/x/")),
        ),
        (
            "/off/f.m",
            "/off/",
            Context(own_folder=OFF, current_folder=OFF, top=(ref("/work/"),)),
        ),
    ],
)
def test_where_the_text_of_a_file_stands(tmp_path, file, key, context):
    """matlab-checks-6, section 1, and matlab-checks-22, section 4."""
    settings = ProjectSettings(
        tmp_path, search_path=(ROOT, ref("/lib/")), search_path_changes=PATH_CHANGES
    )
    index = ProjectIndex(settings, {}, {}, {}, {})
    assert index.text_context(ref(file)) == context
    assert index.text_context(ref(file)) is index.text_context(ref(file))
    found = index.changes_key(ref(file))
    assert (found and str(found)) == key


def test_a_plain_folder_below_a_private_one_is_private_only_off_the_path(tmp_path):
    """``tests/matlab_runs/matlab-checks-19.md``, section 3b."""
    names = ("x/f.m", "x/+q/f.m", "x/private/f.m", "x/z/f.m", "y/f.m", "f.m")
    make(tmp_path, {f"private/{name}": FUNCTION_TEXT % b"f" for name in names})
    settings = ProjectSettings(
        tmp_path,
        search_path=(ROOT, ref("/private/x/")),
        off_path_folders=(ref("/private/x/z/"), ref("/private/y/")),
    )
    index = build(settings, FileTypes([MFileType()]))
    private = [str(file) for file, record in index.files.items() if record.private]
    assert sorted(private) == [
        "/private/f.m",
        "/private/x/private/f.m",
        "/private/x/z/f.m",
        "/private/y/f.m",
    ]
    folders = [str(each) for each, record in index.folders.items() if record.private]
    assert sorted(folders) == [
        "/private/",
        "/private/x/private/",
        "/private/x/z/",
        "/private/y/",
    ]


def test_file_types_without_the_object_type_of_a_record(project):
    """The errors row: no `ObjectType` of the record's name gives `KeyError`."""
    m_only = FileTypes([MFileType()])
    with pytest.raises(KeyError):
        project.index.files[ref("/gadgets/g.toy")].classified(m_only)
    with pytest.raises(KeyError):
        project.index.names(m_only)


# --- What is kept between builds --------------------------------------------

GADGETS = [
    "/b/+pkg/thing.toy",
    "/gadgets/bad.toy",
    "/gadgets/broken.toy",
    "/gadgets/g.toy",
    "/gadgets/locked.toy",
    "/gadgets/none.toy",
]


def test_an_unchanged_project_is_read_again_only_where_it_could_not_be(project):
    """Only the unreadable file is classified again, and the index is equal."""
    assert project.toy.classified == GADGETS
    again = project.again(project.index)
    assert project.toy.classified == ["/gadgets/locked.toy"]
    assert again == project.index


def _touch(root: Path) -> None:
    (root / "gadgets/g.toy").write_bytes(GADGET_TEXT + b"More.\n")


def _sibling(root: Path) -> None:
    (root / "gadgets/g.mexa64").write_bytes(b"")


def _retouch(root: Path) -> None:
    path = root / "gadgets/g.toy"
    status = path.stat()
    os.utime(path, ns=(status.st_atime_ns, status.st_mtime_ns + 10**9))


# Each row: what changes, then the gadget files classified again besides the
# unreadable one.
KEPT: list[tuple[str, Callable[[Path], None] | None, dict, list[str]]] = [
    ("a new stamp", _touch, {}, ["/gadgets/g.toy"]),
    ("a new mtime", _retouch, {}, ["/gadgets/g.toy"]),
    ("a new sibling", _sibling, {}, ["/gadgets/g.toy"]),
    ("its own setting", None, {"own": ((COLOUR.name, "blue"),)}, GADGETS),
    ("the encoding", None, {"fallback_encoding": "latin-1"}, GADGETS),
    ("the version", None, {"version": MatlabVersion(2025, "b")}, GADGETS),
    ("a setting of no file type", None, {"own": (("matlab_other", 1),)}, []),
]  # fmt: skip


@pytest.mark.parametrize(
    ("change", "settings", "classified"),
    [(row[1], row[2], row[3]) for row in KEPT],
    ids=[row[0] for row in KEPT],
)
def test_what_makes_a_file_classified_again(project, change, settings, classified):
    if change is not None:
        change(project.root)
    project.again(project.index, **settings)
    expected = sorted({*classified, "/gadgets/locked.toy"})
    assert sorted(project.toy.classified) == expected


def test_the_file_of_a_class_with_method_files_is_parsed_for_its_properties(
    tmp_path, monkeypatch
):
    """Once, until it changes; no other class is parsed.

    A method file that is new later needs them too.
    """
    parsed: list[str] = []
    parse = MFileType.parse

    def counting(self, file, classified, settings):
        parsed.append(str(file.reference))
        if file.reference.stem == "Bad":
            raise RuntimeError("no parse")
        return parse(self, file, classified, settings)

    monkeypatch.setattr(MFileType, "parse", counting)
    pair = "@Pair/Pair.m"
    files = {
        "Lone.m": CLASS_TEXT % b"Lone",
        "@Bad/Bad.m": CLASS_TEXT % b"Bad",
        "@Bad/run.m": FUNCTION_TEXT % b"run",
        pair: PROJECT[pair],
    }
    make(tmp_path, files)
    file_types = FileTypes([MFileType()])
    settings = settings_of(tmp_path)
    index = build(settings, file_types)
    # The class whose parse fails is asked again in the next build.
    assert parsed == ["/@Bad/Bad.m"]
    assert index.files[ref("/@Bad/Bad.m")].properties is None
    assert index.files[ref(f"/{pair}")].properties is None
    make(tmp_path, {"@Pair/area.m": FUNCTION_TEXT % b"area"})
    index = build(settings, file_types, index)
    assert sorted(parsed) == ["/@Bad/Bad.m", "/@Bad/Bad.m", f"/{pair}"]
    assert index.files[ref(f"/{pair}")].properties == ("area", "other")
    # What the parse gave is there for the store, and is not stored.
    assert index.parsed(ref(f"/{pair}")) is not None
    assert index.parsed(ref("/Lone.m")) is None
    assert pickle.loads(pickle.dumps(index)).parsed(ref(f"/{pair}")) is None
    again = build(settings, file_types, index)
    assert parsed.count(f"/{pair}") == 1
    assert again.beside_properties() == index.beside_properties() != {}


def test_another_project_root_or_none_keeps_nothing(project, tmp_path):
    copy = tmp_path / "copy"
    make(copy, PROJECT)
    project.toy.classified.clear()
    build(settings_of(copy), project.file_types, project.index)
    assert len(project.toy.classified) == len(GADGETS)
    project.again()
    assert len(project.toy.classified) == len(GADGETS)


@NEEDS_FORMS
def test_another_path_keeps_nothing(project):
    """A name changed only in Unicode form: the same reference, another path."""
    make(project.root, {f"gadgets/{NFD}.toy": GADGET_TEXT})
    previous = project.again(project.index)
    (project.root / f"gadgets/{NFD}.toy").rename(project.root / f"gadgets/{NFC}.toy")
    current = project.again(previous)
    reference = ref(f"/gadgets/{NFC}.toy")
    assert current.files[reference].stamp == previous.files[reference].stamp
    assert current.files[reference].path != previous.files[reference].path
    assert project.toy.classified == [f"/gadgets/{NFC}.toy", "/gadgets/locked.toy"]


def test_an_object_type_no_longer_declared_is_classified_again(project):
    """The gadgets are no gadgets for a file type that declares none.

    ``broken.toy`` lost its classification to its name, so it is kept.
    """
    project.toy.object_types = (PART, FUNCTION)
    file_types = FileTypes([MFileType(), project.toy])
    project.toy.classified.clear()
    index = build(settings_of(project.root), file_types, project.index)
    assert project.toy.classified == [
        "/b/+pkg/thing.toy",
        "/gadgets/g.toy",
        "/gadgets/locked.toy",
    ]
    assert index.files[ref("/gadgets/g.toy")].object_type == "function"


def test_a_kept_failure_keeps_its_warning(project):
    """After a `Failed` the record is kept, with no classification, until a change."""
    again = project.again(project.index)
    for text in ("gadgets/bad.toy", "gadgets/broken.toy"):
        assert again.files[ref(text)] == project.index.files[ref(text)]
        assert again.files[ref(text)].object_type is None
        assert not again.files[ref(text)].listed


# --- Comparing --------------------------------------------------------------


def _add(root: Path) -> None:
    make(root, {"new/f.m": FUNCTION_TEXT % b"f", "tools/more.md": b""})


def _remove(root: Path) -> None:
    (root / "tools/2bad.m").unlink()
    (root / "tools/notes.md").unlink()


def _retype(root: Path) -> None:
    (root / "gadgets/g.toy").write_bytes(b"no gadget at all\n")


def _edit_sidecar(root: Path) -> None:
    (root / "tools/notes.md").write_bytes(b"# Notes, longer\n")


def _property(root: Path) -> None:
    (root / "@Pair/Pair.m").write_bytes(PAIR_TEXT % b"run")


def _conf(root: Path) -> None:
    (root / "tools/conf.py").write_bytes(b"")


# Each row: what changes, then the fields of `Changes` that are not empty.
CHANGES = [
    ("nothing", None, {}),
    ("an edit (CH-INCR-01)", _touch, {"files_changed": {"gadgets/g.toy"}}),
    (
        "added (CH-INCR-02)",
        _add,
        {
            "files_added": {"new/f.m"},
            "folders_added": {"new/"},
            "sidecars_added": {"tools/more.md"},
        },
    ),
    (
        "removed (CH-INCR-03)",
        _remove,
        {"files_removed": {"tools/2bad.m"}, "sidecars_removed": {"tools/notes.md"}},
    ),
    (
        "retyped",
        _retype,
        {"files_changed": {"gadgets/g.toy"}, "files_retyped": {"gadgets/g.toy"}},
    ),
    # The path of the method of a method file is another one.
    (
        "a property gets the name of another method file",
        _property,
        {
            "files_changed": {"@Pair/Pair.m"},
            "files_retyped": {"@Pair/area.m", "@Pair/run.m"},
        },
    ),
    ("a sidecar doc edited", _edit_sidecar, {"sidecars_changed": {"tools/notes.md"}}),
    # CH-INCR-05, E2E-F6: the sidecar doc is none any more.
    (
        "a conf.py beside a sidecar doc",
        _conf,
        {"sidecars_removed": {"tools/notes.md"}},
    ),
]


@pytest.mark.parametrize(
    ("change", "fields"), [row[1:] for row in CHANGES], ids=[row[0] for row in CHANGES]
)
def test_changes(project, change, fields):
    if change is not None:
        change(project.root)
    current = project.again(project.index)
    found = changes(project.index, current)
    assert found == Changes(
        **{name: frozenset(map(ref, v)) for name, v in fields.items()}
    )
    lookups = set(fields) - {"files_changed", "sidecars_changed"}
    assert found.affects_lookups is bool(lookups)


def test_a_file_that_became_readable_is_retyped(project):
    project.toy.locked.clear()
    current = project.again(project.index)
    locked = ref("/gadgets/locked.toy")
    assert current.files[locked].object_type == GADGET.name
    assert not current.files[locked].unreadable
    found = changes(project.index, current)
    assert found == Changes(files_retyped=frozenset({locked}))
    assert found.affects_lookups


def test_changes_from_none_or_another_root_add_everything(project, tmp_path):
    index = project.index
    everything = Changes(
        files_added=frozenset(index.files),
        folders_added=frozenset(index.folders),
        sidecars_added=frozenset(index.sidecars),
    )
    assert changes(None, index) == everything
    other = build(settings_of(tmp_path / "missing"), project.file_types)
    assert changes(other, index) == everything
    assert changes(index, other) == Changes(
        files_removed=everything.files_added,
        folders_removed=everything.folders_added,
        sidecars_removed=everything.sidecars_added,
    )
    assert everything.affects_lookups
    assert not Changes().affects_lookups
