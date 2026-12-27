"""``page_records``: what the pages hold between builds, by its spec.

The spec is ``page_records.md``. The records are built by hand, as the
directives, roles and documenters of later PRs will note them. The rules of
``outdated`` run on real indexes of made-up projects in ``tmp_path``, built
again after the project changed.
"""

import os
import pickle
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
from project_folders import whole_project

from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import ProjectIndex, Stamp, build, changes
from sphinxcontrib.matlab.model import (
    CLASS,
    FOLDER,
    FUNCTION,
    METHOD,
    NAMESPACE,
    SIDECAR,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    PathReference,
    anchor,
    namespace_reference,
)
from sphinxcontrib.matlab.page_records import (
    Described,
    MissingTarget,
    Output,
    PageRecords,
    RenderedFile,
)
from sphinxcontrib.matlab.walk import ProjectSettings

SRC = Path("/src") if os.name != "nt" else Path("C:/src")
HTML = Output("html", "/build/html")
TEXT = Output("text", "/build/text")
STAMP = Stamp(1, 10)
LATER = Stamp(2, 10)


def ref(text: str) -> PathReference:
    """Return a reference to a file, ``a/b/f.m``, or a member, ``f.m.run``."""
    *folders, file = text.removeprefix("/").split("/")
    if file.count(".") > 1:
        name, _, key = file.rpartition(".")
        return folder("/".join(folders)).with_file(name).with_member(key, ".")
    return folder("/".join(folders)).with_file(file)


def folder(text: str) -> PathReference:
    """Return a reference to a folder, ``a/b/``; the project root for ``""``."""
    reference = ROOT
    for name in filter(None, text.split("/")):
        reference = reference.with_folder(name)
    return reference


def described(
    text: str,
    page: str,
    line: int | None = 1,
    object_type: str = FUNCTION.name,
    **options,
) -> Described:
    """Return a description of ``text`` on ``page``, at ``line`` of its source."""
    if object_type == FOLDER.name:
        reference = folder(text)
    elif object_type == NAMESPACE.name:
        reference = namespace_reference(text)
        assert reference is not None
    else:
        reference = ref(text)
    return Described(
        reference,
        reference.stem,
        object_type,
        page,
        anchor(reference),
        SRC / f"{page}.rst",
        line,
        **options,
    )


def warning(message: str, path: str = "f.m", line: int | None = 1) -> ProjectWarning:
    return ProjectWarning("parse_error", message, SRC / path, line)


def missing(sidecar: str, target: str, line: int | None = 1) -> MissingTarget:
    reference = ROOT.with_file(sidecar)
    return MissingTarget(reference, False, target, SRC / sidecar, line)


def noted(*descriptions: Described) -> PageRecords:
    records = PageRecords()
    for description in descriptions:
        records.note_described(description)
    return records


def messages(warnings: list[ProjectWarning]) -> list[str]:
    return [
        f"{Path(str(w.path)).name}:{w.line}: {w.message}"
        if w.line is not None
        else f"{Path(str(w.path)).name}: {w.message}"
        for w in warnings
    ]


# --- What is stored ---------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(described("/f.m", "index"), id="Described"),
        pytest.param(RenderedFile(STAMP), id="RenderedFile"),
        pytest.param(HTML, id="Output"),
        pytest.param(missing("guide.md", "nowhere"), id="MissingTarget"),
    ],
)
def test_a_stored_value_is_frozen_and_compares_by_value(value):
    field = next(iter(value.__dataclass_fields__))
    with pytest.raises(FrozenInstanceError):
        setattr(value, field, None)
    assert value == replace(value)
    assert hash(value) == hash(replace(value))


def test_the_defaults_of_the_stored_values():
    description = Described(ROOT.with_file("f.m"), "f", "function", "p", "a", SRC)
    assert (description.line, description.title, description.synopsis) == (
        None,
        "",
        "",
    )
    assert (description.platform, description.deprecated) == ("", False)
    assert RenderedFile(STAMP).warnings == ()
    assert missing("guide.md", "x", line=None).line is None
    assert PageRecords() == PageRecords(
        described={},
        rendered={},
        lookups=set(),
        linking=set(),
        missing={},
        in_step=set(),
        output_pages={},
    )


def full() -> PageRecords:
    """Return records with something in every part, and two pages."""
    records = noted(
        described("/f.m", "index"),
        described("/g.m", "other"),
        described("/tools/", "other", object_type=FOLDER.name),
    )
    records.note_rendered("index", ref("/f.m"), STAMP, [warning("bad")])
    records.note_rendered("other", ref("/g.m"), STAMP)
    records.note_lookup("index")
    records.note_link("other")
    records.note_missing("other", missing("guide.md", "nowhere"))
    records.pages_to_write(HTML, ["index", "other"], (), changed=True)
    records.replace_output_pages(HTML, ["api/f"])
    return records


def _stored(records: PageRecords) -> PageRecords:
    return pickle.loads(pickle.dumps(records))


def test_the_records_pickle_and_compare_by_value():
    records = full()
    again = _stored(records)
    assert again == records
    assert again is not records
    # What is made from the descriptions is not stored.
    assert (len(vars(records)["_noted"]), vars(again)["_noted"]) == (2, {})
    again.note_lookup("other")
    assert again != records


def test_the_records_hold_no_object_type_and_no_callable():
    seen: list[object] = []
    stack: list[object] = [vars(full())]
    while stack:
        value = stack.pop()
        seen.append(value)
        if isinstance(value, dict):
            stack.extend(value.keys())
            stack.extend(value.values())
        elif isinstance(value, (set, frozenset, tuple, list)):
            stack.extend(value)
        elif hasattr(value, "__dataclass_fields__"):
            stack.extend(vars(value).values())
    assert not any(callable(value) for value in seen)
    assert {type(value).__name__ for value in seen} <= {
        "dict",
        "set",
        "frozenset",
        "tuple",
        "str",
        "int",
        "bool",
        "NoneType",
        "PosixPath",
        "WindowsPath",
        "Described",
        "RenderedFile",
        "MissingTarget",
        "Output",
        "PathReference",
        "Stamp",
        "ProjectWarning",
    }


# --- While a page is read ---------------------------------------------------


def test_note_described_is_true_once_for_one_object_on_one_page():
    records = PageRecords()
    assert records.note_described(described("/f.m", "index", 3)) is True
    assert records.note_described(described("/g.m", "index", 5)) is True
    assert records.note_described(described("/f.m", "index", 9)) is False
    assert records.note_described(described("/f.m", "other", 2)) is True
    assert [d.line for d in records.described["index"]] == [3, 5, 9]
    assert [d.line for d in records.described["other"]] == [2]


def _merged(records: PageRecords) -> PageRecords:
    into = noted(described("/h.m", "index"))
    into.merge(["index"], records)
    return into


def _purged(records: PageRecords) -> PageRecords:
    records.purge("index")
    return records


@pytest.mark.parametrize(
    ("then", "first"),
    [
        pytest.param(lambda records: records, False, id="nothing"),
        pytest.param(_stored, False, id="stored"),
        pytest.param(_merged, False, id="merged"),
        pytest.param(_purged, True, id="purged"),
    ],
)
def test_note_described_compares_with_what_the_page_holds(then, first):
    """What it compares with is made from the descriptions, and is not stored."""
    records = then(noted(described("/f.m", "index", 3), described("/g.m", "other")))
    assert records.note_described(described("/f.m", "index", 9)) is first
    assert records.note_described(described("/f.m", "index", 12)) is False
    assert records.note_described(described("/h.m", "index", 15)) is True


def test_two_references_with_one_text_are_one_object():
    """CHF-19: a method ``f.m.run`` and a file ``f.m.run`` share a reference text."""
    method = described("/f.m.run", "index", 3, METHOD.name)
    file = replace(method, reference=ROOT.with_file("f.m.run"), line=7)
    assert method.reference != file.reference
    assert str(method.reference) == str(file.reference)
    records = PageRecords()
    assert records.note_described(method) is True
    assert records.note_described(file) is False
    assert messages(records.reconcile()) == [
        "index.rst:7: duplicate object description of /f.m.run, other instance "
        f"in {(SRC / 'index.rst').as_posix()}:3, use :no-index: for one of them"
    ]


def test_note_rendered_replaces_the_stamp_and_adds_the_new_warnings():
    records = PageRecords()
    first, second, third = warning("one"), warning("two"), warning("three")
    records.note_rendered("index", ref("/f.m"), STAMP, [first, second])
    records.note_rendered("index", ref("/f.m"), LATER, [second, third, third])
    records.note_rendered("index", ref("/g.m"), STAMP)
    assert records.rendered == {
        "index": {
            ref("/f.m"): RenderedFile(LATER, (first, second, third)),
            ref("/g.m"): RenderedFile(STAMP),
        }
    }


def test_lookups_links_and_missing_targets_are_noted_per_page():
    records = PageRecords()
    records.note_lookup("index")
    records.note_lookup("index")
    records.note_link("other")
    records.note_missing("index", missing("guide.md", "a"))
    records.note_missing("index", missing("guide.md", "b"))
    assert records.lookups == {"index"}
    assert records.linking == {"other"}
    assert [m.target for m in records.missing["index"]] == ["a", "b"]


def test_missing_targets_are_sorted_and_each_once():
    records = PageRecords()
    image = replace(missing("b.md", "pic.png", 2), image=True)
    records.note_missing("two", missing("b.md", "z", 2))
    records.note_missing("two", image)
    records.note_missing("two", missing("b.md", "y", None))
    records.note_missing("one", missing("a.md", "x", 8))
    records.note_missing("one", missing("b.md", "z", 2))
    included = replace(missing("b.md", "w", 1), path=SRC / "a-part.md")
    records.note_missing("one", included)
    records.note_missing("one", replace(image, target="z"))
    assert [
        (str(m.sidecar), m.path.name, m.line, m.target)
        for m in records.missing_targets()
    ] == [
        ("/a.md", "a.md", 8, "x"),
        ("/b.md", "a-part.md", 1, "w"),
        ("/b.md", "b.md", None, "y"),
        ("/b.md", "b.md", 2, "pic.png"),
        ("/b.md", "b.md", 2, "z"),
        ("/b.md", "b.md", 2, "z"),
    ]
    assert [m.image for m in records.missing_targets()][-2:] == [False, True]
    assert image in records.missing_targets()


# --- Between pages and processes --------------------------------------------


@pytest.mark.parametrize("page", ["index", "other"])
def test_purge_removes_the_page_from_every_per_page_part(page):
    records = full()
    records.purge(page)
    assert page not in records.described
    assert page not in records.rendered
    assert page not in records.lookups
    assert page not in records.linking
    assert page not in records.missing
    assert records.in_step == {HTML}
    assert records.output_pages == {HTML: frozenset({"api/f"})}


def test_purge_of_a_page_without_records_changes_nothing():
    records = full()
    records.purge("nowhere")
    assert records == full()


def test_merge_replaces_each_page_with_what_the_other_holds():
    records = full()
    worker = PageRecords()
    worker.note_described(described("/h.m", "index"))
    worker.note_rendered("index", ref("/h.m"), LATER)
    worker.note_link("index")
    worker.note_missing("index", missing("guide.md", "gone"))
    worker.note_lookup("new")
    worker.pages_to_write(TEXT, ["index"], (), changed=True)
    worker.replace_output_pages(TEXT, ["api/h"])
    records.merge(["index", "other", "new"], worker)
    assert records.described == {"index": (described("/h.m", "index"),)}
    assert records.rendered == {"index": {ref("/h.m"): RenderedFile(LATER)}}
    assert records.lookups == {"new"}
    assert records.linking == {"index"}
    assert records.missing == {"index": (missing("guide.md", "gone"),)}
    assert records.in_step == {HTML}
    assert records.output_pages == {HTML: frozenset({"api/f"})}


def test_merge_keeps_the_pages_it_is_not_given():
    records = full()
    records.merge(["index"], PageRecords())
    expected = full()
    expected.purge("index")
    assert records == expected


def test_merged_records_do_not_share_the_files_of_a_page():
    records = PageRecords()
    worker = PageRecords()
    worker.note_rendered("index", ref("/f.m"), STAMP)
    records.merge(["index"], worker)
    records.note_rendered("index", ref("/g.m"), STAMP)
    assert list(worker.rendered["index"]) == [ref("/f.m")]


def by_page(*descriptions: Described) -> list[PageRecords]:
    """Return one worker for each page, as ``-j`` gives them back."""
    workers: dict[str, PageRecords] = {}
    for description in descriptions:
        workers.setdefault(description.page, PageRecords()).note_described(description)
        workers[description.page].note_rendered(
            description.page, description.reference, STAMP, [warning(description.page)]
        )
    return list(workers.values())


def test_a_parallel_build_ends_with_the_records_of_a_serial_build():
    descriptions = [
        described("/f.m", "b", 4),
        described("/f.m", "a", 2),
        described("/f.m", "a", 6),
        described("/g.m", "c", 1),
    ]
    serial = PageRecords()
    for worker in by_page(*descriptions):
        serial.merge(worker.described, worker)
    parallel = PageRecords()
    for worker in reversed(by_page(*descriptions)):
        parallel.merge(list(worker.described), worker)
    assert parallel == serial
    assert parallel.reconcile() == serial.reconcile()
    assert parallel.parse_warnings() == serial.parse_warnings()
    assert parallel.described_objects() == serial.described_objects()
    assert list(parallel.described) != list(serial.described)


# --- The described objects --------------------------------------------------


def test_the_chosen_description_is_the_first_on_the_last_page():
    records = noted(
        described("/f.m", "b", 4),
        described("/f.m", "c", 8),
        described("/f.m", "c", 9),
        described("/f.m", "a", 2),
        described("/e.m", "a", 1),
    )
    assert [
        (str(d.reference), d.page, d.line) for d in records.described_objects()
    ] == [
        ("/e.m", "a", 1),
        ("/f.m", "c", 8),
    ]
    assert records.description(ref("/f.m")) == described("/f.m", "c", 8)


def test_the_chosen_description_of_a_sidecar_doc_is_the_first_on_the_first_page():
    guide = described("/guide.md", "b", 3, SIDECAR.name, title="The guide")
    records = noted(
        replace(guide, page="c"),
        guide,
        replace(guide, line=5),
    )
    assert records.described_objects() == (guide,)
    assert records.description(ref("/guide.md"), sidecar=True) == guide


def test_a_sidecar_doc_and_a_member_with_the_same_reference_are_two_objects():
    """`Cls.m.md` beside `Cls.m`, whose member `md` has the same path."""
    member = described("/Cls.m.md", "b", 1, FUNCTION.name)
    sidecar = described("/Cls.m.md", "a", 1, SIDECAR.name)
    records = noted(member, sidecar)
    assert set(records.described_objects()) == {member, sidecar}
    assert records.description(member.reference) == member
    assert records.description(sidecar.reference, sidecar=True) == sidecar
    # On two pages: no duplicate of one another.
    assert records.reconcile() == []


def test_the_chosen_description_does_not_depend_on_the_order_of_the_notes():
    notes = [
        described("/f.m", "b", 4),
        described("/f.m", "a", 2),
        described("/g.m", "b", 1),
    ]
    assert (
        noted(*notes).described_objects() == noted(*reversed(notes)).described_objects()
    )


def test_description_of_an_object_that_no_page_describes_is_none():
    assert noted(described("/f.m", "a")).description(ref("/g.m")) is None
    assert PageRecords().description(ref("/f.m")) is None
    assert PageRecords().described_objects() == ()


def test_names_gives_one_entry_for_each_chosen_description(tmp_path):
    records = noted(
        described("/f.m", "b"),
        described("/f.m", "a"),
        described("/Shape.m", "a", object_type=CLASS.name),
        described("/Shape.m.area", "a", object_type=METHOD.name),
        described("/old.m", "a", object_type="gone"),
    )
    (tmp_path / "Shape.m").write_text("classdef Shape\nend\n", encoding="utf-8")
    file_types = FileTypes([MFileType()])
    syntax = file_types.syntax()
    index = build(whole_project(tmp_path), file_types)
    table = records.names([FUNCTION, CLASS, METHOD], index, syntax)
    assert table.syntax == syntax
    # The project has no other of these files.
    assert [str(e.reference) for e in table if e.by_hand] == ["/f.m", "/old.m"]
    assert [
        (str(e.reference), e.matlab_name, e.object_type, e.member_separator)
        for e in table
    ] == [
        ("/Shape.m", "Shape", CLASS, ""),
        ("/Shape.m.area", "Shape", METHOD, ""),
        ("/f.m", "f", FUNCTION, ""),
        ("/old.m", "old", None, ""),
    ]


# --- outdated ---------------------------------------------------------------


class Project:
    """A made-up project, its index, and the index of each build after it."""

    def __init__(self, root: Path, files: dict[str, str]) -> None:
        self.root = root
        self.file_types = FileTypes([MFileType()])
        for name, text in files.items():
            self.write(name, text)
        self.index = build(self.settings(), self.file_types)
        self.before: ProjectIndex | None = None

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def settings(self) -> ProjectSettings:
        return whole_project(self.root, sidecar_suffixes=(".md",))

    def stamp(self, text: str) -> Stamp:
        found = self.index.stamp(ref(text))
        assert found is not None
        return found

    def rebuild(self) -> None:
        self.before, self.index = (
            self.index,
            build(self.settings(), self.file_types, self.index),
        )

    def outdated(self, records: PageRecords) -> set[str]:
        return records.outdated(changes(self.before, self.index), self.index)


FILES = {
    "f.m": "function f\n% F help.\nend\n",
    "g.m": "function g\n% G help.\nend\n",
    "tools/h.m": "function h\n% H help.\nend\n",
    "tools/k.m": "function k\n% K help.\nend\n",
    "guide.md": "# Guide\n",
}


@pytest.fixture
def project(tmp_path) -> Project:
    return Project(tmp_path, FILES)


def pages(project: Project) -> PageRecords:
    """Return the pages of the table of ``outdated``.

    ``f`` renders f.m; ``listing`` lists tools/ with a lookup and renders
    both its files, as a listing notes a file it leaves out too; ``sidecar``
    renders guide.md with a lookup; ``roles`` only links; ``g`` renders g.m
    with a lookup.
    """
    records = PageRecords()
    for page, files, lookup in [
        ("f", ["f.m"], False),
        ("listing", ["tools/h.m", "tools/k.m"], True),
        ("sidecar", ["guide.md"], True),
        ("roles", [], False),
        ("g", ["g.m"], True),
    ]:
        for text in files:
            records.note_rendered(page, ref(text), project.stamp(text))
        if lookup:
            records.note_lookup(page)
    records.note_link("roles")
    return records


def test_nothing_changed_reads_no_page(project):
    records = pages(project)
    project.rebuild()
    assert project.outdated(records) == set()


def test_a_first_build_reads_the_pages_with_a_lookup(project):
    records = pages(project)
    assert records.outdated(changes(None, project.index), project.index) == {
        "listing",
        "sidecar",
        "g",
    }


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param(
            lambda p: p.write("f.m", "function f\n% F help, edited.\nend\n"),
            {"f"},
            id="content-of-a-file",
        ),
        pytest.param(
            lambda p: p.write("tools/k.m", "function k\n% K, edited.\nend\n"),
            {"listing"},
            id="content-of-a-file-a-listing-may-leave-out",
        ),
        pytest.param(
            lambda p: p.write("guide.md", "# Guide, edited\n"),
            {"sidecar"},
            id="content-of-a-sidecar-doc",
        ),
        pytest.param(
            lambda p: p.write("new.m", "function new\nend\n"),
            {"listing", "sidecar", "g"},
            id="file-added",
        ),
        pytest.param(
            lambda p: (p.root / "f.m").unlink(),
            {"f", "listing", "sidecar", "g"},
            id="file-removed",
        ),
        pytest.param(
            lambda p: (p.root / "tools/k.m").rename(p.root / "k.m"),
            {"listing", "sidecar", "g"},
            id="file-moved",
        ),
        pytest.param(
            lambda p: p.write("f.m", "x = 1;\n"),
            {"f", "listing", "sidecar", "g"},
            id="file-retyped",
        ),
        pytest.param(
            lambda p: (p.root / "more").mkdir(),
            {"listing", "sidecar", "g"},
            id="folder-added",
        ),
        pytest.param(
            lambda p: p.write("more.md", "# More\n"),
            {"listing", "sidecar", "g"},
            id="sidecar-doc-added",
        ),
        pytest.param(
            lambda p: (p.root / "guide.md").unlink(),
            {"listing", "sidecar", "g"},
            id="sidecar-doc-removed",
        ),
    ],
)
def test_the_table_of_outdated(project, change, expected):
    records = pages(project)
    change(project)
    project.rebuild()
    assert project.outdated(records) == expected


def test_a_page_that_rendered_an_unreadable_file_is_read_in_every_build(project):
    records = pages(project)
    for _ in range(2):
        project.rebuild()
        files = dict(project.index.files)
        files[ref("/g.m")] = replace(files[ref("/g.m")], unreadable=True)
        project.index = replace(project.index, files=files)
        assert project.outdated(records) == {"g"}


def test_outdated_gives_only_pages_with_a_rendered_file_or_a_lookup(project):
    records = pages(project)
    records.note_described(described("/f.m", "described-only"))
    records.note_missing("missing-only", missing("guide.md", "x"))
    (project.root / "f.m").unlink()
    project.rebuild()
    outdated = project.outdated(records)
    assert outdated <= set(records.rendered) | records.lookups
    assert "described-only" not in outdated
    assert "roles" not in outdated


# --- reconcile --------------------------------------------------------------


def place(page: str, line: int) -> str:
    return f"{(SRC / f'{page}.rst').as_posix()}:{line}"


def duplicate(
    text: str,
    page: str,
    line: int,
    other: str,
    advice: str = "use :no-index: for one of them",
) -> str:
    return (
        f"{page}.rst:{line}: duplicate object description of {text}, other instance "
        f"in {other}, {advice}"
    )


def test_a_description_on_a_second_page_is_a_duplicate():
    """CH-ANCHORS-08: other.rst:4 names index.rst:10."""
    records = noted(described("/f.m", "other", 4), described("/f.m", "index", 10))
    assert messages(records.reconcile()) == [
        duplicate("/f.m", "other", 4, place("index", 10))
    ]
    assert records.description(ref("/f.m")) == described("/f.m", "other", 4)


def test_a_later_description_on_one_page_names_the_first_on_it():
    """CHF-18: an object described twice more on one page."""
    records = noted(
        described("/f.m", "index", 10),
        described("/f.m", "index", 12),
        described("/f.m", "index", 14),
    )
    assert messages(records.reconcile()) == [
        duplicate("/f.m", "index", 12, place("index", 10)),
        duplicate("/f.m", "index", 14, place("index", 10)),
    ]


def test_a_duplicate_on_three_pages_names_the_page_before_each():
    records = noted(
        described("/f.m", "c", 3),
        described("/f.m", "a", 1),
        described("/f.m", "b", 2),
        described("/f.m", "b", 5),
    )
    assert messages(records.reconcile()) == [
        duplicate("/f.m", "b", 2, place("a", 1)),
        duplicate("/f.m", "b", 5, place("b", 2)),
        duplicate("/f.m", "c", 3, place("b", 2)),
    ]


@pytest.mark.parametrize(
    ("text", "object_type", "advice"),
    [
        pytest.param(
            "tools/", FOLDER.name, "use :no-index: for one of them", id="folder"
        ),
        pytest.param(
            "pkg.sub", NAMESPACE.name, "use :no-index: for one of them", id="namespace"
        ),
        # mat:autosidecar has no :no-index:.
        pytest.param("guide.md", SIDECAR.name, "remove one of them", id="sidecar"),
    ],
)
def test_a_folder_a_namespace_or_a_sidecar_doc_may_be_on_several_pages(
    text, object_type, advice
):
    """CH-NSPACE-04: but twice on one page is a duplicate."""
    first = described(text, "a", 1, object_type)
    records = noted(
        first, replace(first, page="b", path=SRC / "b.rst"), replace(first, line=7)
    )
    assert messages(records.reconcile()) == [
        duplicate(str(first.reference), "a", 7, place("a", 1), advice)
    ]


@pytest.mark.parametrize(
    ("first", "later", "duplicates"),
    [
        pytest.param(FOLDER.name, FUNCTION.name, 1, id="later-is-no-folder"),
        pytest.param(FUNCTION.name, FOLDER.name, 0, id="later-is-a-folder"),
    ],
)
def test_the_later_description_decides_whether_two_pages_are_a_duplicate(
    first, later, duplicates
):
    records = noted(
        replace(described("/f.m", "a", 1), object_type=first),
        replace(described("/f.m", "b", 1), object_type=later),
    )
    assert len(records.reconcile()) == duplicates


def test_a_member_described_again_on_the_page_of_its_class():
    """CH-CLASS-11: ``mat:autoattribute`` after ``mat:autoclass``."""
    member = described("/Shape.m.Width", "shape", 3, "attribute")
    records = noted(member, replace(member, line=20))
    assert messages(records.reconcile()) == [
        duplicate("/Shape.m.Width", "shape", 20, place("shape", 3))
    ]


def test_a_place_without_a_line_is_its_path():
    records = noted(described("/f.m", "a", None), described("/f.m", "a", None))
    assert [w.message for w in records.reconcile()] == [
        "duplicate object description of /f.m, other instance in "
        f"{(SRC / 'a.rst').as_posix()}, use :no-index: for one of them"
    ]
    assert records.reconcile()[0].line is None


def test_the_duplicates_are_sorted_by_path_line_and_reference():
    records = noted(
        described("/g.m", "b", 9),
        described("/f.m", "b", 9),
        described("/g.m", "b", None),
        described("/f.m", "c", 1),
        described("/f.m", "a", 30),
        described("/g.m", "a", 2),
    )
    assert [(Path(str(w.path)).name, w.line) for w in records.reconcile()] == [
        ("b.rst", None),
        ("b.rst", 9),
        ("b.rst", 9),
        ("c.rst", 1),
    ]
    assert [w.message.split(",")[0][-3:] for w in records.reconcile()][1:3] == [
        "f.m",
        "g.m",
    ]


def test_reconcile_and_parse_warnings_change_nothing():
    records = full()
    records.note_described(described("/f.m", "other"))
    kept = pickle.loads(pickle.dumps(records))
    assert records.reconcile() == records.reconcile()
    assert records.parse_warnings() == records.parse_warnings()
    assert records == kept
    assert all(w.subtype == "duplicate" for w in records.reconcile())


def test_no_duplicate_without_a_second_description():
    assert noted(described("/f.m", "a"), described("/g.m", "a")).reconcile() == []


# --- parse_warnings ---------------------------------------------------------


def test_the_warnings_of_a_file_are_given_once_however_many_pages_rendered_it():
    records = PageRecords()
    one, two = warning("one", "g.m"), warning("two", "g.m")
    other = warning("other", "f.m")
    records.note_rendered("b", ref("/g.m"), STAMP, [one, two])
    records.note_rendered("a", ref("/g.m"), STAMP, [one, two])
    records.note_rendered("c", ref("/f.m"), STAMP, [other])
    records.note_rendered("c", ref("/tools/h.m"), STAMP)
    assert records.parse_warnings() == [other, one, two]


def test_a_page_not_read_again_keeps_the_warnings_of_its_files(project):
    records = PageRecords()
    records.note_rendered("a", ref("/f.m"), project.stamp("f.m"), [warning("bad")])
    project.rebuild()
    assert project.outdated(records) == set()
    assert records.parse_warnings() == [warning("bad")]
    records.purge("a")
    assert records.parse_warnings() == []


def test_files_with_one_reference_text_are_sorted_by_their_parts():
    method = ref("/f.m.run")
    file = ROOT.with_file("f.m.run")
    records = PageRecords()
    records.note_rendered("a", file, STAMP, [warning("file")])
    records.note_rendered("a", method, STAMP, [warning("method")])
    assert [w.message for w in records.parse_warnings()] == ["method", "file"]


# --- pages_to_write ---------------------------------------------------------


def written() -> PageRecords:
    records = noted(described("/f.m", "a"), described("/g.m", "b"))
    records.note_link("c")
    records.note_link("a")
    records.pages_to_write(HTML, ["a", "b", "c"], (), changed=True)
    return records


def test_an_output_not_in_step_writes_every_page():
    """CH-INCR-07: another builder read a page since."""
    records = written()
    assert records.pages_to_write(TEXT, ["a", "b", "c"], (), changed=True) == {
        "a",
        "b",
        "c",
    }
    assert records.in_step == {TEXT}
    assert records.pages_to_write(HTML, ["a", "b", "c"], (), changed=False) == {
        "a",
        "b",
        "c",
    }
    assert records.in_step == {TEXT, HTML}


def test_an_output_in_step_writes_nothing_when_no_link_can_change():
    records = written()
    before = records.described_objects()
    records.purge("a")
    records.note_described(described("/f.m", "a", line=7))
    assert records.pages_to_write(HTML, ["a", "b", "c"], before, changed=True) == set()
    assert records.in_step == {HTML}


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda d: replace(d, reference=ref("/e.m")), id="reference"),
        pytest.param(lambda d: replace(d, page="z"), id="page"),
        pytest.param(lambda d: replace(d, anchor="mat-other"), id="anchor"),
        pytest.param(lambda d: replace(d, object_type=CLASS.name), id="object-type"),
        pytest.param(lambda d: replace(d, matlab_name="other"), id="matlab-name"),
        pytest.param(lambda d: replace(d, title="Other"), id="title"),
        pytest.param(lambda d: replace(d, synopsis="New."), id="synopsis"),
        pytest.param(lambda d: replace(d, platform="Windows"), id="platform"),
        pytest.param(lambda d: replace(d, deprecated=True), id="deprecated"),
        pytest.param(lambda d: replace(d, inherited=True), id="inherited"),
    ],
)
def test_an_output_in_step_writes_the_linking_pages_when_a_link_can_change(change):
    records = written()
    before = records.described_objects()
    records.purge("a")
    records.note_described(change(described("/f.m", "a")))
    assert records.pages_to_write(HTML, ["a", "b", "c"], before, changed=True) == {"c"}


def test_files_that_move_a_link_write_the_linking_pages_in_every_output():
    records = written()
    before = records.described_objects()
    pages = ["a", "b", "c"]
    records.in_step.add(TEXT)
    found = records.pages_to_write(HTML, pages, before, changed=False, moved=True)
    assert found == {"a", "c"}
    assert records.in_step == {HTML}


def test_a_read_page_takes_every_other_output_out_of_step():
    records = written()
    records.pages_to_write(TEXT, [], (), changed=False)
    assert records.in_step == {HTML, TEXT}
    records.pages_to_write(TEXT, [], records.described_objects(), changed=True)
    assert records.in_step == {TEXT}


def test_replace_output_pages_returns_the_pages_that_are_gone():
    records = PageRecords()
    assert records.replace_output_pages(HTML, ["api/f", "api/g"]) == frozenset()
    assert records.replace_output_pages(HTML, ["api/g", "api/h"]) == {"api/f"}
    assert records.replace_output_pages(TEXT, []) == frozenset()
    assert records.output_pages == {
        HTML: frozenset({"api/g", "api/h"}),
        TEXT: frozenset(),
    }
