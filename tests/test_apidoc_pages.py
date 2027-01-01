"""Tests of `apidoc.pages`: the page model of ``scmd apidoc``.

Each test builds the index of a small tree in a temporary folder, or of the
fixture ``test_apidoc_basics`` of the characterization suite, and gives it to
`build_pages`. No page is written: ``apidoc.command`` renders the pages, and
``test_apidoc_command.py`` tests it.
"""

from dataclasses import fields
from pathlib import Path
from typing import cast

import pytest
from project_folders import whole_project
from toy_file_type import Toy

from sphinxcontrib.matlab.apidoc.pages import (
    FOLDER_TEMPLATE,
    NAMESPACE_TEMPLATE,
    OBJECT_TEMPLATE,
    ROOT_TEMPLATE,
    SIDECAR_TEMPLATE,
    ApidocOptions,
    ListedFile,
    ListedSidecar,
    Page,
    PageModel,
    _collision_warnings,
    build_pages,
)
from sphinxcontrib.matlab.config import ProjectSettings
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import (
    Classified,
    FileTypes,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import ProjectIndex, build
from sphinxcontrib.matlab.model import ObjectType, ProjectWarning
from sphinxcontrib.matlab.naming import ROOT
from sphinxcontrib.matlab.output_names import Collision

BASICS = Path(__file__).parent / "characterization/projects/roots/test_apidoc_basics"

FUNCTION = b"function y = %s(x)\ny = x;\nend\n"
CLASS = b"classdef %s\nend\n"
SCRIPT = b"x = 1;\n"
GADGET = b"gadget\nA gadget.\n-Gain\n"

M_ONLY = FileTypes([MFileType()])


def make(root: Path, files: dict[str, bytes]) -> None:
    """Write each file below ``root``."""
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def needs_case_twins(folder: Path) -> None:
    """Skip the test where ``folder`` cannot hold two names that differ by case.

    macOS and Windows fold case: ``A.m`` and ``a.m`` are one file there.
    """
    probe = folder / "case-probe"
    probe.mkdir()
    (probe / "x").touch()
    (probe / "X").touch()
    twins = len(list(probe.iterdir())) == 2
    for path in probe.iterdir():
        path.unlink()
    probe.rmdir()
    if not twins:
        pytest.skip("needs a file system that keeps names that differ by case")


def function(name: str) -> bytes:
    return FUNCTION % name.encode()


def index_of(
    root: Path, types: FileTypes = M_ONLY, sidecars: tuple[str, ...] = (".md",)
) -> ProjectIndex:
    """Return the index of a tree; no file is excluded, a README neither."""
    settings = whole_project(root, exclude=(), sidecar_suffixes=sidecars)
    return build(settings, types)


def pages_of(root: Path, types: FileTypes = M_ONLY, **options: object) -> PageModel:
    return build_pages(index_of(root, types), types, ApidocOptions(**options))  # pyright: ignore[reportArgumentType] - the options of each test


def page(model: PageModel, name: str) -> Page:
    (found,) = [page for page in model.pages if page.name == name]
    return found


def sections_of(page: Page) -> tuple[tuple[str, tuple[ListedFile, ...]], ...]:
    """Return the variable ``sections`` of a page."""
    sections = page.context["sections"]
    assert isinstance(sections, tuple)
    return cast("tuple[tuple[str, tuple[ListedFile, ...]], ...]", sections)


def files_of(page: Page) -> list[ListedFile]:
    """Return the files of a page, in the order of its sections."""
    return [file for _, files in sections_of(page) for file in files]


def sidecars_of(page: Page) -> tuple[ListedSidecar, ...]:
    """Return the variable ``sidecars`` of a page."""
    sidecars = page.context["sidecars"]
    assert isinstance(sidecars, tuple)
    return cast("tuple[ListedSidecar, ...]", sidecars)


def listing(page: Page) -> list[tuple[str, list[str]]]:
    """Return the sections of a page: each title with the refs of its files."""
    return [(title, [file.ref for file in files]) for title, files in sections_of(page)]


def names(model: PageModel) -> list[str]:
    return [page.name for page in model.pages]


def messages(model: PageModel) -> list[str]:
    assert all(warning.subtype == "apidoc" for warning in model.warnings)
    assert all(warning.path is None for warning in model.warnings)
    return [warning.message for warning in model.warnings]


# --- A file type with an object type that API pages do not list ----------

NOTE = ObjectType("note", None, "note", "note", "", "note", "notes", "")


class Notes(Toy):
    """Files ``.note``, of an object type without a section."""

    extensions = (".note",)
    object_types = (NOTE,)
    settings = ()

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        return Classified(NOTE)


# --- The fixture of the characterization suite ----------------------------


def basics(**options: object) -> PageModel:
    types = file_types()
    index = build(whole_project(BASICS, sidecar_suffixes=(".md",)), types)
    return build_pages(index, types, ApidocOptions(**options))  # pyright: ignore[reportArgumentType] - the options of each test


def test_namespace_grouping_of_the_fixture():
    # CH-APIDOC-01 in miniature.
    model = basics()
    assert names(model) == ["a", "a.b", "global", "index", "nmpkg"]
    assert page(model, "index").context["pages"] == ("global", "a", "nmpkg")
    assert page(model, "a").context["children"] == ("a.b",)
    assert listing(page(model, "a.b")) == [
        ("Functions", ["a.b.ab_func"]),
        ("Classes", ["a.b.AbClass"]),
    ]
    assert listing(page(model, "global")) == [
        (
            "Functions",
            [
                "/beta/nm_shared.m",
                "Bad.bad_fn",
                "donnees_fn",
                "nm_shared",
                "nm_spaced",
                "OldStyle",
                "OldStyle.display",
            ],
        ),
        ("Classes", ["ApCls", "NmBox"]),
        ("Scripts", ["ap_script"]),
        ("Apps", ["Application"]),
    ]
    assert messages(model) == [
        "nm_shared is defined by several files in Global: /alpha/nm_shared.m, "
        "/beta/nm_shared.m; the name finds /alpha/nm_shared.m, and each other one "
        "is titled by path."
    ]


def test_folder_grouping_of_the_fixture():
    # CH-APIDOC-02 in miniature, with the private files of CH-APIDOC-05.
    model = basics(group="folder", private=True)
    assert page(model, "index").context["pages"] == (
        "root",
        "+a/index",
        "+nmpkg/index",
        "alpha/index",
        "beta/index",
        "donn~C3~A9es/index",
        "my~20folder/index",
        "private/index",
    )
    assert page(model, "+a/index").context["children"] == ("+b/index",)
    assert page(model, "+nmpkg/index").context["children"] == ("private/index",)
    assert listing(page(model, "root")) == [
        ("Classes", ["ApCls", "NmBox"]),
        (
            "Functions",
            [
                "/@ApCls/private/ap_cls_helper.m",
                "Bad.bad_fn",
                "OldStyle",
                "OldStyle.display",
            ],
        ),
        ("Scripts", ["ap_script"]),
        ("Apps", ["Application"]),
    ]
    assert messages(model) == []


# --- Which files are listed ------------------------------------------------


def test_which_files_are_listed(tmp_path):
    make(
        tmp_path,
        {
            "f.m": function("f"),
            "Contents.m": b"% Contents of the project.\n",
            "@Cls/Cls.m": CLASS % b"Cls",
            "@Cls/method.m": function("method"),
            "@Loose/loose.m": function("loose"),
            "private/hidden.m": function("hidden"),
            "@Cls/private/helper.m": function("helper"),
            "x.note": b"a note\n",
            "bad.toy": b"no gadget\n",
            "g.toy": GADGET,
            "bad-name.m": function("bad"),
            "+for/kw.m": function("kw"),
            "private/a-b.m": function("ab"),
            "private/Inner.m": CLASS % b"Inner",
        },
    )
    types = FileTypes([MFileType(), Toy(), Notes()])
    listed = [
        ref
        for _, refs in listing(page(pages_of(tmp_path, types), "global"))
        for ref in refs
    ]
    # Not listed: Contents.m (not listed by its classification), a method
    # file, private files, an object type without a section, a file without a
    # classification and, with private files too, the files that are not
    # callable.
    assert sorted(listed) == ["Cls", "Loose.loose", "f", "g"]
    with_private = pages_of(tmp_path, types, private=True)
    assert sorted(
        ref for _, refs in listing(page(with_private, "global")) for ref in refs
    ) == [
        "/@Cls/private/helper.m",
        "/private/hidden.m",
        "Cls",
        "Loose.loose",
        "f",
        "g",
    ]


PRIVATE = ROOT.with_folder("private")


def test_a_plain_folder_below_a_private_one_that_the_search_path_lists(tmp_path):
    """``tests/matlab_runs/matlab-checks-19.md``, section 3b."""
    listed = {"x/ax.m": "ax", "x/+q/f.m": "q.f", "x/@K/K.m": "K"}
    private = ("f.m", "x/private/f.m", "y/f.m")
    for name in (*listed, *private):
        text = CLASS % b"K" if name.endswith("K.m") else function("f")
        make(tmp_path / "private", {name: text})
    types = FileTypes([MFileType()])
    settings = ProjectSettings(
        tmp_path,
        search_path=(ROOT, PRIVATE.with_folder("x")),
        off_path_folders=(PRIVATE.with_folder("y"),),
    )
    index = build(settings, types)
    for wanted, options in (
        ([], ApidocOptions()),
        (private, ApidocOptions(private=True)),
    ):
        pages = build_pages(index, types, options).pages
        found = [
            file.ref
            for each in pages
            if each.name != "index"
            for file in files_of(each)
        ]
        assert sorted(found) == sorted(
            [*listed.values(), *(f"/private/{name}" for name in wanted)]
        )


APP = BASICS / "Application.mlapp"


@pytest.mark.parametrize(
    "options",
    [
        pytest.param({}, id="namespace"),
        pytest.param({"separate": True}, id="namespace-separate"),
        pytest.param({"group": "folder"}, id="folder"),
        pytest.param({"group": "folder", "separate": True}, id="folder-separate"),
    ],
)
def test_an_app_that_cannot_be_read_is_on_no_page(tmp_path, options):
    # CH-FTYPE-05 and CHF-45: a .mlapp file that is no zip container, and an
    # empty one, have no classification. Beside each is a valid file of the
    # same name and another type, which keeps its name and its title.
    make(
        tmp_path,
        {
            "app.mlapp": APP.read_bytes(),
            "bad.mlapp": b"not a zip\n",
            "bad.m": function("bad"),
            "tools/empty.mlapp": b"",
            "tools/empty.m": function("empty"),
        },
    )
    types = file_types()
    index = index_of(tmp_path, types)
    assert [w.subtype for w in index.warnings()].count("parse_error") == 2
    model = build_pages(index, types, ApidocOptions(**options))  # pyright: ignore[reportArgumentType] - the options of each case
    listed = [
        file.ref
        for page_ in model.pages
        if page_.template in (NAMESPACE_TEMPLATE, FOLDER_TEMPLATE)
        for file in files_of(page_)
    ]
    assert sorted(listed) == ["app", "bad", "empty"]
    objects = [p.name for p in model.pages if p.template == OBJECT_TEMPLATE]
    assert objects == (
        ["app.mlapp", "bad.m", "tools/empty.m"] if options.get("separate") else []
    )
    titles = {
        file.ref: file.title
        for page_ in model.pages
        if page_.template in (NAMESPACE_TEMPLATE, FOLDER_TEMPLATE)
        for file in files_of(page_)
    }
    assert titles == {"app": "app", "bad": "bad", "empty": "empty"}
    assert messages(model) == []


def test_the_fields_of_a_listed_file(tmp_path):
    make(
        tmp_path,
        {
            "@Cls/Cls.m": CLASS % b"Cls",
            "fn.m": function("fn"),
            "g.toy": GADGET,
            "private/p.m": function("p"),
        },
    )
    types = FileTypes([MFileType(), Toy()])
    model = pages_of(tmp_path, types, private=True)
    files = {file.ref: file for file in files_of(page(model, "global"))}
    assert files == {
        "Cls": ListedFile(
            "Cls",
            "class",
            "mat:autoclass",
            {"members": "", "undoc-members": "", "show-inheritance": ""},
            "Cls",
            "Cls",
            "Cls",
            False,
        ),
        "fn": ListedFile(
            "fn", "function", "mat:autofunction", {}, "fn", "fn", "fn", False
        ),
        "g": ListedFile(
            "g",
            "gadget",
            "mat:autogadget",
            {"members": "", "undoc-members": ""},
            "g",
            "g",
            "g",
            False,
        ),
        "/private/p.m": ListedFile(
            "/private/p.m", "function", "mat:autofunction", {}, "p", "p", "p", True
        ),
    }
    assert list(files["Cls"].options) == [
        "members",
        "undoc-members",
        "show-inheritance",
    ]


@pytest.mark.parametrize(
    "folder",
    [
        pytest.param(" leading space", id="leading-space"),
        pytest.param("two  spaces", id="two-spaces"),
    ],
)
@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_a_reference_with_white_space_is_written_as_it_is(tmp_path, folder, group):
    # Finding 5 of the agent review of #380: the ref reads back as the file. The
    # root folder has the file that the name finds.
    make(tmp_path, {f"{folder}/f.m": function("f"), "f.m": function("f")})
    model = pages_of(tmp_path, group=group, separate=True)
    refs = [
        file.ref
        for page in model.pages
        if page.template in (NAMESPACE_TEMPLATE, FOLDER_TEMPLATE)
        for file in files_of(page)
    ]
    refs += [
        str(page.context["ref"])
        for page in model.pages
        if page.template == OBJECT_TEMPLATE
    ]
    assert sorted(refs) == [f"/{folder}/f.m"] * 2 + ["f"] * 2
    if group == "folder":
        folder_page = page(
            model,
            next(p.name for p in model.pages if p.context.get("is_root") is False),
        )
        assert folder_page.context["ref"] == f"/{folder}/"


def test_two_files_with_one_stem_are_both_listed(tmp_path):
    # FT1-R10: files are told apart by path reference. The name finds the first.
    make(tmp_path, {"w.toy": GADGET, "w.toyz": GADGET})
    types = FileTypes([MFileType(), Toy()])
    model = pages_of(tmp_path, types)
    assert listing(page(model, "global")) == [("Gadgets", ["/w.toyz", "w"])]
    assert messages(model) == [
        "w is defined by several files in Global: /w.toy, /w.toyz; the name finds "
        "/w.toy, and each other one is titled by path."
    ]
    folder = pages_of(tmp_path, types, group="folder")
    assert listing(page(folder, "root")) == [("Gadgets", ["w", "/w.toyz"])]
    assert messages(folder) == []


def test_the_model_reads_no_file(tmp_path):
    # The page model is built from the index alone and parses no file.
    make(
        tmp_path, {"f.m": function("f"), "+p/@C/C.m": CLASS % b"C", "+p/g.md": b"# G\n"}
    )
    index = index_of(tmp_path)
    for path in sorted(tmp_path.rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    for group in ("namespace", "folder"):
        model = build_pages(index, M_ONLY, ApidocOptions(group=group, separate=True))
        assert model == build_pages(
            index, M_ONLY, ApidocOptions(group=group, separate=True)
        )
        assert len(model.pages) > 1


# --- Sections and their order --------------------------------------------


def test_the_sections_follow_the_object_types(tmp_path):
    make(
        tmp_path,
        {
            "g.toy": GADGET,
            "s.m": SCRIPT,
            "fb.m": function("fb"),
            "Fa.m": function("Fa"),
            "@C/C.m": CLASS % b"C",
            "z.md": b"# Z\n",
            "A.md": b"# A\n",
        },
    )
    types = FileTypes([MFileType(), Toy()])
    namespace = page(pages_of(tmp_path, types), "global")
    assert listing(namespace) == [
        ("Functions", ["Fa", "fb"]),
        ("Classes", ["C"]),
        ("Scripts", ["s"]),
        ("Gadgets", ["g"]),
    ]
    assert namespace.context["sidecars"] == (
        ListedSidecar("/A.md", "A.md"),
        ListedSidecar("/z.md", "z.md"),
    )
    # On a folder page, the object types of classes come first.
    folder = page(pages_of(tmp_path, types, group="folder"), "root")
    assert [title for title, _ in listing(folder)] == [
        "Classes",
        "Functions",
        "Scripts",
        "Gadgets",
    ]


def test_files_of_one_section_are_sorted_without_case_then_by_path(tmp_path):
    make(
        tmp_path,
        {
            "b/x.m": function("x"),
            "a/x.m": function("x"),
            "B.m": function("B"),
            "a.m": function("a"),
        },
    )
    # The x that the name does not find is titled by path.
    assert listing(page(pages_of(tmp_path), "global")) == [
        ("Functions", ["/b/x.m", "a", "B", "x"])
    ]


# --- Namespace grouping ------------------------------------------------------


def test_namespace_grouping(tmp_path):
    make(
        tmp_path,
        {
            "+b/f.m": function("f"),
            "one/+b/g.m": function("g"),
            "+a/@C/C.m": CLASS % b"C",
            "+for/kw.m": function("kw"),
            "+for/notes.md": b"# Notes\n",
            "+a/private/p.m": function("p"),
            "+a/private/notes.md": b"# Notes\n",
            "+a/README.md": b"# Read me\n",
            "@D/sub/guide.md": b"# Guide\n",
            "+a/@E/sub/+ns/x10.m": function("x10"),
            "+a/@E/sub/@K/K.m": CLASS % b"K",
            "top.m": function("top"),
        },
    )
    model = pages_of(tmp_path)
    # The global namespace first, then the namespaces without case; a + folder
    # that gives no names (+for/) is in the global namespace, with its sidecar
    # docs and without its files. A namespace in two folders is one group.
    # Below a subfolder of a class folder a row starts afresh: ns.x10 is on
    # the page of ns, and K on the global one, not on the page of a.
    root = page(model, "index")
    assert root.context["pages"] == ("global", "a", "b", "ns")
    assert listing(page(model, "global")) == [
        ("Functions", ["top"]),
        ("Classes", ["K"]),
    ]
    assert listing(page(model, "ns")) == [("Functions", ["ns.x10"])]
    assert listing(page(model, "b")) == [("Functions", ["b.f", "b.g"])]
    a = page(model, "a")
    assert listing(a) == [("Classes", ["a.C"])]
    # Sidecar docs are on the page of their namespace, a README and those of
    # a private folder among them.
    assert [s.ref for s in sidecars_of(a)] == [
        "/+a/private/notes.md",
        "/+a/README.md",
    ]
    assert [s.ref for s in sidecars_of(page(model, "global"))] == [
        "/@D/sub/guide.md",
        "/+for/notes.md",
    ]
    assert a.context["title"] == "namespace a"
    assert page(model, "global").context["title"] == "Global"
    assert page(model, "global").context["kind"] == "global"
    assert a.context["kind"] == "namespace"
    assert a.context["namespace"] == "a"
    assert page(model, "global").context["namespace"] is None


def test_namespace_grouping_with_separate(tmp_path):
    make(
        tmp_path,
        {
            "+a/f.m": function("f"),
            "+a/+b/@C/C.m": CLASS % b"C",
            "top.m": function("top"),
        },
    )
    model = pages_of(tmp_path, separate=True)
    assert names(model) == [
        "+a/+b/@C/C.m",
        "+a/f.m",
        "a",
        "a.b",
        "global",
        "index",
        "top.m",
    ]
    a = page(model, "a")
    ((_, (f,)),) = sections_of(a)
    assert f.docname == "+a/f.m"
    own = page(model, "+a/+b/@C/C.m")
    assert own.template == OBJECT_TEMPLATE
    assert own.context["docname"] == "+a/+b/@C/C.m"
    assert own.context["title"] == "a.b.C"
    # Pages of single files are not on the root page.
    assert page(model, "index").context["pages"] == ("global", "a")
    assert a.context["children"] == ("a.b",)


def test_a_namespace_page_does_not_take_the_name_of_a_file_page(tmp_path):
    # The namespace a.m and the file a.m at the top have one page name.
    make(tmp_path, {"+a/+m/f.m": function("f"), "a.m": function("a")})
    model = pages_of(tmp_path, separate=True)
    assert page(model, "index").context["pages"] == ("global", "~61.m")
    assert len({name.lower() for name in names(model)}) == len(model.pages)


# --- Folder grouping ---------------------------------------------------------


def test_folder_grouping(tmp_path):
    make(
        tmp_path,
        {
            "f.m": function("f"),
            "README.md": b"# Read me\n",
            "readme.rst": b"Read me\n=======\n",
            "+p/@C/C.m": CLASS % b"C",
            "+p/@C/README.md": b"# Class notes\n",
            "+p/guide.md": b"# Guide\n",
            "B/g.m": function("g"),
            "a/h.m": function("h"),
            "private/notes.md": b"# Notes\n",
            "q/private/p.m": function("p"),
            "+p/@C/sub/+ns/x10.m": function("x10"),
            "+p/@C/sub/@K/K.m": CLASS % b"K",
            "+p/@C/other/guide.md": b"# Guide\n",
        },
    )
    index = index_of(tmp_path, sidecars=(".md", ".rst"))
    model = build_pages(index, M_ONLY, ApidocOptions(group="folder"))
    # A class folder gets no page; a private folder gets one for its sidecar
    # doc, and q/private/ none without the option. What is below a subfolder
    # of a class folder goes with that subfolder, and the class folder gets no
    # page where two of them meet.
    assert page(model, "index").context["pages"] == (
        "root",
        "+p/index",
        "a/index",
        "B/index",
        "private/index",
    )
    assert page(model, "+p/index").context["children"] == (
        "@C/other/index",
        "@C/sub/index",
    )
    assert "+p/@C/index" not in names(model)
    assert listing(page(model, "+p/@C/sub/index")) == [("Classes", ["K"])]
    assert listing(page(model, "+p/@C/sub/+ns/index")) == [("Functions", ["ns.x10"])]
    root = page(model, "root")
    # The README is the first sidecar doc by name whose stem is readme; the
    # other one is an item with a page of its own.
    assert root.context["readme"] == "/README.md"
    assert root.context["sidecars"] == (
        ListedSidecar("/readme.rst", "readme.rst", "readme-rst"),
    )
    assert root.context["kind"] == "root"
    assert root.context["is_root"] is True
    assert root.context["ref"] == "/"
    assert root.context["title"] == "folder /"
    p = page(model, "+p/index")
    assert p.context["kind"] == "namespace"
    assert p.context["is_root"] is False
    assert p.context["title"] == "folder /+p/"
    # A README in a class folder is an ordinary sidecar doc.
    assert p.context["readme"] is None
    assert p.context["sidecars"] == (
        ListedSidecar("/+p/guide.md", "guide.md", "guide-md"),
        ListedSidecar("/+p/@C/README.md", "README.md", "@C/README-md"),
    )
    assert page(model, "a/index").context["kind"] == "folder"
    sidecar = page(model, "+p/guide-md")
    assert sidecar.template == SIDECAR_TEMPLATE
    assert sidecar.context == {
        "ref": "/+p/guide.md",
        "name": "guide.md",
        "docname": "+p/guide-md",
    }
    assert "README-md" not in names(model)
    assert names(model) == sorted(names(model))


def test_folder_grouping_with_separate(tmp_path):
    make(
        tmp_path,
        {"+p/@C/C.m": CLASS % b"C", "+p/f.m": function("f"), "top.m": function("top")},
    )
    model = pages_of(tmp_path, group="folder", separate=True)
    p = page(model, "+p/index")
    assert [file.docname for file in files_of(p)] == ["@C/C.m", "f.m"]
    root = page(model, "root")
    assert [file.docname for file in files_of(root)] == ["top.m"]
    assert page(model, "+p/@C/C.m").context["docname"] == "+p/@C/C.m"


@pytest.mark.parametrize(
    ("tocfile", "root"),
    [
        pytest.param("index", "root", id="index"),
        pytest.param("root", "~72oot", id="root"),
        pytest.param("ROOT-3", "~72oot", id="root-split"),
    ],
)
def test_the_page_of_the_root_folder(tmp_path, tocfile, root):
    make(tmp_path, {"f.m": function("f")})
    model = pages_of(tmp_path, group="folder", tocfile=tocfile)
    assert page(model, tocfile).context["pages"] == (root,)
    assert page(model, root).context["docname"] == root


def test_the_order_of_the_folders(tmp_path):
    make(
        tmp_path,
        {
            "c/f.m": function("f"),
            "B/f.m": function("f"),
            "a/z/f.m": function("f"),
            "a b/f.m": function("f"),
            "Ab/f.m": function("f"),
        },
    )
    model = pages_of(tmp_path, group="folder")
    # Without case, folder by folder: a/z/ before "a b/".
    assert page(model, "index").context["pages"] == (
        "a/z/index",
        "a~20b/index",
        "Ab/index",
        "B/index",
        "c/index",
    )


def test_the_order_of_namespaces_and_folders_that_differ_by_case(tmp_path):
    needs_case_twins(tmp_path)
    make(
        tmp_path,
        {
            "b/f.m": function("f"),
            "B/f.m": function("f"),
            "+n/g.m": function("g"),
            "+N/h.m": function("h"),
        },
    )
    # Then by reference: B/ before b/, N before n.
    folder = pages_of(tmp_path, group="folder")
    assert page(folder, "index").context["pages"] == (
        "+~4E/index",
        "+n/index",
        "~42/index",
        "b/index",
    )
    namespace = pages_of(tmp_path)
    assert page(namespace, "index").context["pages"] == ("global", "~4E", "n")


# --- Which page lists which ---------------------------------------------------


def lists(model: PageModel) -> dict[str, list[str]]:
    """Return the pages that each page has in its toctrees, by name."""
    found: dict[str, list[str]] = {}
    for each in model.pages:
        entries: list[str] = []
        if each.template == ROOT_TEMPLATE:
            entries += cast("tuple[str, ...]", each.context["pages"])
        elif each.template in (NAMESPACE_TEMPLATE, FOLDER_TEMPLATE):
            entries += cast("tuple[str, ...]", each.context["children"])
            if each.context["part"] is None:
                entries += cast("tuple[str, ...]", each.context["parts"])
            listed = [*files_of(each), *sidecars_of(each)]
            entries += [item.docname for item in listed if item.docname is not None]
        folder = each.name[: each.name.rfind("/") + 1]
        found[each.name] = [f"{folder}{entry}" for entry in entries]
    return found


def in_one_toctree(model: PageModel) -> None:
    """Check that each page but the root page is in exactly one toctree."""
    (root,) = [each.name for each in model.pages if each.template == ROOT_TEMPLATE]
    listed = [entry for entries in lists(model).values() for entry in entries]
    assert sorted(listed) == sorted(name for name in names(model) if name != root)


NESTED = {
    # Seven deep, and no folder above it has a file.
    "+a/+b/+c/+d/+e/+f/+g/deep.m": function("deep"),
    # Two branches meet at n.p, one of them at a level of its own.
    "+n/+p/+x/one.m": function("one"),
    "+n/+p/+y/+z/two.m": function("two"),
    "+n/+p/+y/+w/three.m": function("three"),
    # A place with files and a gap below it, and one with a sidecar doc alone.
    "+top/f.m": function("f"),
    "+top/+gap/+in/g.m": function("g"),
    "+docs/guide.md": b"# Guide\n",
    "+docs/+one/h.m": function("h"),
    # The order is that of the whole names, also where a level is left out.
    "+s/f.m": function("f"),
    "+s/+d/f.m": function("f"),
    "+s/+b/f.m": function("f"),
    "+s/+c/+e/f.m": function("f"),
    "+s/+a/+z/f.m": function("f"),
    # The global namespace and the root folder are nobody's parent.
    "main.m": function("main"),
}
TREES = {
    "namespace": {
        "index": ["global", "a.b.c.d.e.f.g", "docs", "n.p", "s", "top"],
        "docs": ["docs.one"],
        "n.p": ["n.p.x", "n.p.y"],
        "n.p.y": ["n.p.y.w", "n.p.y.z"],
        "s": ["s.a.z", "s.b", "s.c.e", "s.d"],
        "top": ["top.gap.in"],
    },
    "folder": {
        "index": [
            "root",
            "+a/+b/+c/+d/+e/+f/+g/index",
            "+docs/index",
            "+n/+p/index",
            "+s/index",
            "+top/index",
        ],
        "+docs/index": ["+docs/+one/index", "+docs/guide-md"],
        "+n/+p/index": ["+n/+p/+x/index", "+n/+p/+y/index"],
        "+n/+p/+y/index": ["+n/+p/+y/+w/index", "+n/+p/+y/+z/index"],
        "+s/index": [
            "+s/+a/+z/index",
            "+s/+b/index",
            "+s/+c/+e/index",
            "+s/+d/index",
        ],
        "+top/index": ["+top/+gap/+in/index"],
    },
}


@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_a_page_is_listed_by_the_nearest_page_above_it(tmp_path, group):
    make(tmp_path, NESTED)
    model = pages_of(tmp_path, group=group)
    assert {name: below for name, below in lists(model).items() if below} == TREES[
        group
    ]
    in_one_toctree(model)
    # The page of a place where branches meet has its description alone.
    meeting = page(model, "n.p" if group == "namespace" else "+n/+p/index")
    assert (files_of(meeting), sidecars_of(meeting)) == ([], ())
    assert (meeting.context["part"], meeting.context["parts"]) == (None, ())
    assert page(model, "index").context["folder_index"] is True


@pytest.mark.parametrize("page_size", [1, 2, 100])
@pytest.mark.parametrize("separate", [False, True])
@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_every_page_is_in_one_toctree(tmp_path, group, separate, page_size):
    names_of = ("a.m", "b.m", "+top/f2.m", "+top/f3.m", "+n/+p/+x/one2.m")
    make(tmp_path, {**NESTED, **{name: function("f") for name in names_of}})
    model = pages_of(tmp_path, group=group, separate=separate, page_size=page_size)
    in_one_toctree(model)
    # A file's own page is in the toctree of its group's page or ranged page.
    listing_pages = {
        entry: name for name, entries in lists(model).items() for entry in entries
    }
    if separate:
        top = "top" if group == "namespace" else "+top/index"
        assert listing_pages["+top/f3.m"] == {1: f"{top}-3", 2: f"{top}-2"}.get(
            page_size, top
        )


@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_the_folder_index_is_linked_when_a_page_describes_a_folder(tmp_path, group):
    # The page Global describes none; that of the root folder does.
    make(tmp_path, {"f.m": function("f")})
    root = page(pages_of(tmp_path, group=group), "index")
    assert root.context["folder_index"] is (group == "folder")


# --- Ranged pages -------------------------------------------------------------


def test_a_group_with_more_items_than_a_page_holds(tmp_path):
    make(
        tmp_path,
        {
            "a.m": function("a"),
            "b.m": function("b"),
            "@C/C.m": CLASS % b"C",
            "s.m": SCRIPT,
            "guide.md": b"# Guide\n",
        },
    )
    # A group of page_size items is not split; with one item more it is.
    whole = pages_of(tmp_path, page_size=5)
    assert names(whole) == ["global", "index"]
    assert page(whole, "global").context["parts"] == ()
    assert names(pages_of(tmp_path, page_size=4)) == [
        "global",
        "global-1",
        "global-2",
        "index",
    ]
    model = pages_of(tmp_path, page_size=2)
    parts = ("global-1", "global-2", "global-3")
    # The page above lists the overview page alone, which has no item.
    assert page(model, "index").context["pages"] == ("global",)
    pages = [page(model, name) for name in ("global", *parts)]
    assert [each.context["title"] for each in pages] == [
        "Global",
        "Global (1-2)",
        "Global (3-4)",
        "Global (5-5)",
    ]
    assert [each.context["part"] for each in pages] == [None, 1, 2, 3]
    assert [each.context["parts"] for each in pages] == [parts] * 4
    assert [(each.context["first"], each.context["last"]) for each in pages] == [
        (0, 0),
        (1, 2),
        (3, 4),
        (5, 5),
    ]
    assert [listing(each) for each in pages] == [
        [],
        [("Functions", ["a", "b"])],
        [("Classes", ["C"]), ("Scripts", ["s"])],
        [],
    ]
    guide = (ListedSidecar("/guide.md", "guide.md"),)
    assert [sidecars_of(each) for each in pages] == [(), (), (), guide]


@pytest.mark.parametrize(
    ("files", "readme"),
    [
        pytest.param(("README.md", "readme.rst"), "/a/README.md", id="by-name"),
        # Without case, then by reference: not README.rst by code point.
        pytest.param(("ReadMe.md", "README.rst"), "/a/ReadMe.md", id="without-case"),
        pytest.param(("readme.rst", "Readme.rst"), "/a/Readme.rst", id="by-reference"),
    ],
)
def test_which_sidecar_doc_is_the_readme(tmp_path, files, readme):
    if files[0].lower() == files[1].lower():
        needs_case_twins(tmp_path)
    make(tmp_path, {f"a/{name}": b"Read me\n=======\n" for name in files})
    index = index_of(tmp_path, sidecars=(".md", ".rst"))
    model = build_pages(index, M_ONLY, ApidocOptions(group="folder"))
    a = page(model, "a/index")
    assert a.context["readme"] == readme
    assert [s.ref for s in sidecars_of(a)] == [
        f"/a/{name}" for name in files if f"/a/{name}" != readme
    ]


def test_what_is_on_the_overview_page_only(tmp_path):
    make(
        tmp_path,
        {
            "+p/a.m": function("a"),
            "+p/b.m": function("b"),
            "+p/README.md": b"# R\n",
            "+p/+q/c.m": function("c"),
        },
    )
    model = pages_of(tmp_path, group="folder", page_size=1)
    assert page(model, "index").context["pages"] == ("+p/index",)
    own, *ranged = (
        page(model, name) for name in ("+p/index", "+p/index-1", "+p/index-2")
    )
    assert own.context["readme"] == "/+p/README.md"
    assert own.context["children"] == ("+q/index",)
    # The names are those of a toctree on a page of this folder.
    assert own.context["parts"] == ("index-1", "index-2")
    assert own.context["title"] == "folder /+p/"
    assert files_of(own) == []
    for each in ranged:
        assert each.context["readme"] is None
        assert each.context["children"] == ()
        assert each.context["parts"] == ("index-1", "index-2")
    assert ranged[1].context["title"] == "folder /+p/ (2-2)"


def test_a_folder_with_only_a_readme_has_one_page_without_items(tmp_path):
    make(tmp_path, {"a/README.md": b"# R\n"})
    model = pages_of(tmp_path, group="folder")
    a = page(model, "a/index")
    assert (a.context["part"], a.context["parts"]) == (None, ())
    assert (a.context["first"], a.context["last"]) == (0, 0)
    assert a.context["readme"] == "/a/README.md"
    assert a.context["title"] == "folder /a/"


@pytest.mark.parametrize("tocfile", ["global-1", "root-1", "index", "Global", "ROOT"])
@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_the_names_of_ranged_pages_and_the_root_page_differ(tmp_path, tocfile, group):
    # Finding 3 of the agent review of #380: with page_size = 1, two pages in
    # the global namespace and in the root folder.
    make(tmp_path, {"a.m": function("a"), "b.m": function("b")})
    model = pages_of(tmp_path, group=group, tocfile=tocfile, page_size=1)
    lowered = [name.lower() for name in names(model)]
    assert len(set(lowered)) == len(lowered) == 4
    assert page(model, tocfile).template == ROOT_TEMPLATE
    assert lists(model)[tocfile] != []
    in_one_toctree(model)


# --- The root page ---------------------------------------------------------


def test_nothing_to_list(tmp_path):
    make(tmp_path, {"Contents.m": b"% Contents.\n", "private/p.m": function("p")})
    for group in ("namespace", "folder"):
        model = pages_of(tmp_path, group=group, tocfile="api", maxdepth=2)
        assert model.pages == (
            Page(
                "api",
                ROOT_TEMPLATE,
                {
                    "docname": "api",
                    "title": "API reference",
                    "pages": (),
                    "folder_index": False,
                    "maxdepth": 2,
                },
            ),
        )
        assert messages(model) == ["no documentable files were found."]


def test_a_project_with_only_a_sidecar_doc_is_not_empty(tmp_path):
    make(tmp_path, {"guide.md": b"# Guide\n"})
    model = pages_of(tmp_path)
    assert names(model) == ["global", "index"]
    assert messages(model) == []


# --- What a template gets -----------------------------------------------------

COMMON = {
    "docname",
    "title",
    "children",
    "parts",
    "part",
    "first",
    "last",
    "sections",
    "sidecars",
    "sidecar_section",
    "separate",
    "maxdepth",
}
VARIABLES = {
    NAMESPACE_TEMPLATE: COMMON | {"namespace", "kind"},
    FOLDER_TEMPLATE: COMMON | {"ref", "kind", "is_root", "readme"},
    ROOT_TEMPLATE: {"docname", "title", "pages", "folder_index", "maxdepth"},
    OBJECT_TEMPLATE: {field.name for field in fields(ListedFile)},
    SIDECAR_TEMPLATE: {"ref", "name", "docname"},
}


def test_each_template_gets_the_variables_of_the_spec(tmp_path):
    make(tmp_path, {"+p/f.m": function("f"), "+p/guide.md": b"# G\n"})
    seen = set()
    for group in ("namespace", "folder"):
        for page_ in pages_of(tmp_path, group=group, separate=True).pages:
            assert set(page_.context) == VARIABLES[page_.template], page_.template
            assert page_.context["docname"] == page_.name
            seen.add(page_.template)
    assert seen == set(VARIABLES)


def test_the_shared_variables(tmp_path):
    make(tmp_path, {"+p/f.m": function("f")})
    for group in ("namespace", "folder"):
        model = pages_of(tmp_path, group=group, separate=True, maxdepth=-1)
        for page_ in model.pages:
            if page_.template in (NAMESPACE_TEMPLATE, FOLDER_TEMPLATE):
                assert page_.context["sidecar_section"] == "Sidecar docs"
                assert page_.context["separate"] is True
            assert page_.context.get("maxdepth", -1) == -1


# --- Collisions of output names --------------------------------------------


def test_collisions_are_warned_about_in_both_groupings(tmp_path):
    needs_case_twins(tmp_path)
    make(
        tmp_path,
        {"a/Foo.m": function("Foo"), "a/foo.m": function("foo")},
    )
    for group in ("namespace", "folder"):
        model = pages_of(tmp_path, group=group, separate=True)
        assert messages(model) == [
            "the output names of Foo.m, foo.m in a/ are equal or differ only by "
            "case; conflicting characters are escaped as ~XX."
        ]
        lowered = [name.lower() for name in names(model)]
        assert len(set(lowered)) == len(lowered)


@pytest.mark.parametrize(
    ("collision", "message"),
    [
        pytest.param(
            Collision("my~20folder", ("A.m", "a.m", "a.toy")),
            "the output names of A.m, a.m, a.toy in my~20folder/ are equal or "
            "differ only by case; conflicting characters are escaped as ~XX.",
            id="three-names",
        ),
        pytest.param(
            Collision("a", ("index.rst/",)),
            "the output name of index.rst/ in a/ is equal to that of the folder's "
            "own page or differs only by case; conflicting characters are "
            "escaped as ~XX.",
            id="own-page",
        ),
        pytest.param(
            Collision("", ("Index.rst/",)),
            "the output name of Index.rst/ in the output folder is equal to that "
            "of the folder's own page or differs only by case; conflicting "
            "characters are escaped as ~XX.",
            id="own-page-at-the-top",
        ),
    ],
)
def test_the_warning_of_each_collision(collision, message):
    assert _collision_warnings([collision]) == [ProjectWarning("apidoc", message)]


@pytest.mark.parametrize("group", ["namespace", "folder"])
def test_a_file_page_that_the_root_page_would_take(tmp_path, group):
    # The toc file x.m is the own page of the output folder; the page of the
    # file x.m at the top is escaped, with the warning of a single name.
    make(tmp_path, {"x.m": function("x")})
    model = pages_of(tmp_path, group=group, separate=True, tocfile="x.m")
    assert messages(model) == [
        "the output name of x.m in the output folder is equal to that of the "
        "folder's own page or differs only by case; conflicting characters are "
        "escaped as ~XX."
    ]
    assert page(model, "x.m").template == ROOT_TEMPLATE
    assert "~78.m" in names(model)


def test_namespaces_that_differ_only_by_case_are_warned_about(tmp_path):
    needs_case_twins(tmp_path)
    make(tmp_path, {"+pkg/t.m": function("t"), "+PKG/t.m": function("t")})
    model = pages_of(tmp_path)
    assert page(model, "index").context["pages"] == ("~50~4B~47", "pkg")
    assert messages(model) == [
        "the output names of PKG, pkg in the output folder are equal or differ "
        "only by case; conflicting characters are escaped as ~XX."
    ]


def test_a_collision_at_the_top_names_the_output_folder(tmp_path):
    needs_case_twins(tmp_path)
    make(tmp_path, {"Foo.m": function("Foo"), "foo.m": function("foo")})
    model = pages_of(tmp_path, group="folder", separate=True)
    assert messages(model) == [
        "the output names of Foo.m, foo.m in the output folder are equal or "
        "differ only by case; conflicting characters are escaped as ~XX."
    ]


def test_the_warnings_are_in_the_order_of_the_table(tmp_path):
    needs_case_twins(tmp_path)
    make(
        tmp_path,
        {
            "x/Foo.m": function("Foo"),
            "x/foo.m": function("foo"),
            "x/dup.m": function("dup"),
            "y/dup.m": function("dup"),
            "+n/h.m": function("h"),
            "other/+n/h.m": function("h"),
        },
    )
    model = pages_of(tmp_path, separate=True)
    assert [message.split(" ", 1)[0] for message in messages(model)] == [
        "the",
        "dup",
        "n.h",
    ]


# --- Errors ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("options", "message"),
    [
        pytest.param(
            {"group": "Folder"},
            "group must be 'namespace' or 'folder', not 'Folder'.",
            id="group",
        ),
        pytest.param(
            {"page_size": 0}, "page_size must be 1 or more, not 0.", id="page-size"
        ),
    ],
)
def test_bad_options_are_refused(tmp_path, options, message):
    with pytest.raises(ValueError, match=message.replace(".", r"\.")):
        pages_of(tmp_path, **options)


@pytest.mark.parametrize(
    ("paths", "titles", "text"),
    [
        pytest.param(
            ("a/x.m", "b/x.m", "c/x.m"),
            ["/b/x.m", "/c/x.m", "x"],
            "/a/x.m, /b/x.m, /c/x.m; the name finds /a/x.m, and each other one is "
            "titled by path.",
            id="the-name-finds-one",
        ),
        pytest.param(
            ("a/private/x.m", "b/private/x.m"),
            ["/a/private/x.m", "/b/private/x.m"],
            "/a/private/x.m, /b/private/x.m; they are titled by path.",
            id="the-name-finds-none",
        ),
    ],
)
def test_files_of_one_name_are_titled_as_their_directives(
    tmp_path, paths, titles, text
):
    make(tmp_path, dict.fromkeys(paths, function("x")))
    model = pages_of(tmp_path, private=True)
    files = files_of(page(model, "global"))
    assert [file.title for file in files] == titles
    assert [file.display for file in files] == titles
    assert [file.ref for file in files] == titles
    assert model.warnings == (
        ProjectWarning("apidoc", f"x is defined by several files in Global: {text}"),
    )


def test_the_root_folder_reference_is_the_projects(tmp_path):
    make(tmp_path, {"f.m": function("f")})
    assert str(ROOT) == "/"
    assert page(pages_of(tmp_path, group="folder"), "root").context["ref"] == "/"


# --- A build of the pages -------------------------------------------------------


def rendered(page_: Page) -> str:
    """Return a namespace page as the default template writes it, in short."""
    title = str(page_.context["title"])
    lines = [title, "=" * len(title), ""]
    for section, files in sections_of(page_):
        lines += [section, "-" * len(section), ""]
        for file in files:
            lines += [file.title, "~" * len(file.title), ""]
            lines += [f".. {file.directive}:: {file.ref}", ""]
    return "\n".join(lines)


def test_the_sections_of_one_name_keep_their_targets(make_app, tmp_path):
    # CHF-41: thing.mlapp is titled by name, thing.m by path. The sections keep
    # their ids; the names of the objects' signatures are no section's.
    source = tmp_path / "src"
    make(source, {"thing.m": function("thing"), "thing.mlapp": APP.read_bytes()})
    types = file_types()
    model = build_pages(index_of(source, types), types, ApidocOptions())
    assert messages(model) == [
        "thing is defined by several files in Global: /thing.m, /thing.mlapp; the "
        "name finds /thing.mlapp, and each other one is titled by path."
    ]
    docs = tmp_path / "docs"
    make(
        docs,
        {
            "conf.py": b'extensions = ["sphinxcontrib.matlab"]\n'
            b'matlab_src_code_project_root = "../src"\n'
            b'matlab_src_search_path = ["/"]\n',
            "index.rst": rendered(page(model, "global")).encode(),
        },
    )
    app = make_app("html", srcdir=docs)
    app.build()
    tree = app.env.get_doctree("index").pformat()
    assert "dupnames" not in tree
    assert '<section ids="thing-m" names="/thing.m">' in tree
    assert '<section ids="thing" names="thing">' in tree
