"""``sidecars``: sidecar docs rendered into a page, by the spec.

Each build has its project root ``src/`` inside the Sphinx source directory, so
the exclusion runs, and loads MyST, so Markdown sidecar docs render. A test
reads the page's document, the page records of the build and the warnings.
"""

import inspect
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from docutils import nodes
from sphinx.errors import ConfigError

from sphinxcontrib.matlab import domain, sidecars
from sphinxcontrib.matlab.naming import PathReference

CONF = """\
extensions = ["sphinxcontrib.matlab", "myst_parser"]
from project_folders import every_folder
matlab_src_code_project_root = "src"
matlab_src_search_path = every_folder("src")
matlab_src_sidecar_suffixes = [".md", ".rst"]
{extra}
"""

FILES: dict[str, str | bytes] = {
    "a/titled.rst": "Title\n=====\n\nText.\n\nPart\n----\n\nMore.\n",
    "a/two.rst": "First\n=====\n\nOne.\n\nSecond\n======\n\nTwo.\n",
    "a/plain.rst": "Just text.\n",
    "a/f.m": "function f\n% F A function.\nend\n",
    "a/guide.md": "# Guide\n\nRead [the title](titled.rst) and [](f.m).\n\n## Usage\n",
}


@pytest.fixture(autouse=True)
def _in_the_build_folder(monkeypatch, tmp_path):
    """Run from the build's folder, as a user does.

    docutils gives the source of an included file as a path from the working
    folder when the two share their first folder.
    """
    monkeypatch.chdir(tmp_path)


class Page:
    """What a build of the page ``index`` shows."""

    def __init__(self, app: Any) -> None:
        self.app = app
        self.warnings = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
        resolve = app.env.get_and_resolve_doctree
        # Sphinx 8.0 has no tags parameter; from 9.1 on it is asked for.
        tags = (
            {"tags": app.builder.tags}
            if "tags" in inspect.signature(resolve).parameters
            else {}
        )
        self.tree = resolve("index", app.builder, **tags)
        self.records = domain.of(app.env).records

    def lines(self) -> list[str]:
        """Return the warnings, each from the path below the Sphinx source directory.

        Sphinx prints the location of a warning that MyST gives with the
        system's separator; it is read with ``/``.
        """
        source = Path(self.app.srcdir).as_posix() + "/"
        found = []
        for line in self.warnings.splitlines():
            where, colon, rest = line.partition(": ")
            found.append(Path(where).as_posix().replace(source, "") + colon + rest)
        return found

    def titles(self) -> list[str]:
        """Return the title of each section of the page, in document order."""
        return [
            section[0].astext()
            for section in self.tree.findall(nodes.section)
            if isinstance(section[0], nodes.title)
        ]

    def sidecar(self, text: str) -> PathReference:
        """Return the reference of the sidecar doc ``text`` of the index."""
        index = domain.of(self.app.env).index
        return next(each for each in index.sidecars if str(each) == text)

    def described(self) -> list[tuple[str, str, str]]:
        """Return reference, title and anchor of each sidecar doc described."""
        return [
            (str(each.reference), each.title, each.anchor)
            for each in self.records.described.get("index", ())
            if each.object_type == "sidecar"
        ]


def build(
    make_app: Any,
    source: Path,
    page: str,
    *,
    extra: str = "",
    files: Mapping[str, str | bytes] | None = None,
    suffix: str = ".rst",
) -> Page:
    """Build the project of ``FILES`` below ``src/`` and the page ``index``."""
    every: dict[str, str | bytes] = {
        f"src/{path}": text for path, text in {**FILES, **(files or {})}.items()
    }
    every["conf.py"] = CONF.format(extra=extra)
    every[f"index{suffix}"] = page
    for path, content in every.items():
        target = source / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    return Page(app)


def page_of(text: str) -> str:
    """Return a reST page of one title and ``text``."""
    return f"Page\n====\n\n{text}"


# --- The title and the section ----------------------------------------------


@pytest.mark.parametrize(
    ("file", "option", "titles", "title", "warned"),
    [
        pytest.param(
            "/a/titled.rst",
            "",
            ["Page", "Title", "Part"],
            "Title",
            [],
            id="section",
        ),
        pytest.param(
            "/a/titled.rst",
            "   :no-title:\n",
            ["Page", "Part"],
            "Title",
            [],
            id="section-no-title",
        ),
        pytest.param(
            "/a/plain.rst",
            "",
            ["Page", "plain.rst"],
            "plain.rst",
            [
                "src/a/plain.rst:1: WARNING: [sphinxcontrib-matlabdomain] "
                "/a/plain.rst has no heading; its file name is its title. "
                "[mat.sidecar]"
            ],
            id="no-section",
        ),
        pytest.param(
            "/a/plain.rst",
            "   :no-title:\n",
            ["Page"],
            "plain.rst",
            [],
            id="no-section-no-title",
        ),
        pytest.param(
            "/a/two.rst",
            "",
            ["Page", "First", "Second"],
            "First",
            [],
            id="two-top-headings",
        ),
        pytest.param(
            "/a/empty.md",
            "",
            ["Page", ""],
            "empty.md",
            [
                "src/a/empty.md:1: WARNING: [sphinxcontrib-matlabdomain] "
                "/a/empty.md has an empty first heading; its file name is its "
                "title. [mat.sidecar]"
            ],
            id="empty-heading",
        ),
        pytest.param(
            "/a/empty.md",
            "   :no-title:\n",
            ["Page"],
            "empty.md",
            [],
            id="empty-heading-no-title",
        ),
    ],
)
def test_the_title_and_the_section(
    make_app, tmp_path, file, option, titles, title, warned
):
    page = build(
        make_app,
        tmp_path,
        page_of(f".. mat:autosidecar:: {file}\n{option}"),
        files={"a/empty.md": "# \n\nBody.\n"},
    )
    assert page.titles() == titles
    anchor = f"mat-sidecar-{file}"
    assert page.described() == [(file, title, anchor)]
    assert page.lines() == warned
    # The anchor is an id of the section, or of the text's first node without one.
    assert page.tree.ids[anchor].parent is page.tree[0]
    assert isinstance(page.tree.ids[anchor], nodes.section) == (not option)


def test_a_new_section_is_a_target_and_a_contents_entry(make_app, tmp_path):
    page = build(make_app, tmp_path, page_of(".. mat:autosidecar:: /a/plain.rst\n"))
    section = page.tree.ids["plain-rst"]
    assert section["names"] == ["plain.rst"]
    assert "plain.rst" in page.app.env.tocs["index"].astext()


def test_a_markdown_sidecar_doc_is_below_the_section_of_the_directive(
    make_app, tmp_path
):
    rst = "Page\n====\n\nBelow\n-----\n\n.. mat:autosidecar:: /a/guide.md\n"
    page = build(make_app, tmp_path, rst)
    guide = page.tree.ids["guide"]
    assert guide.parent is page.tree.ids["below"]
    assert [each[0].astext() for each in guide.findall(nodes.section)] == [
        "Guide",
        "Usage",
    ]


# --- What the directive finds -----------------------------------------------


SUFFIXES = " (see matlab_src_sidecar_suffixes)."
NO_FILE = ": no file below matlab_src_code_project_root has this path reference."
NO_PATH = ": write its path; a path starts with /, ./ or ../."
HINT = ": write {}; a path starts with /, ./ or ../."


@pytest.mark.parametrize(
    ("argument", "found", "extra"),
    [
        pytest.param("/a/titled.rst", "/a/titled.rst", "", id="from-the-root"),
        pytest.param("  /a/titled.rst  ", "/a/titled.rst", "", id="stripped"),
        pytest.param("/ n/intro.md", "/ n/intro.md", "", id="white-space-in-a-name"),
        pytest.param("/top.rst", "/top.rst", "", id="file-at-the-root"),
        pytest.param("./a/titled.rst", "/a/titled.rst", "", id="no-current-folder"),
        pytest.param("./titled.rst", NO_FILE, "", id="file-name-alone"),
        pytest.param("../titled.rst", NO_FILE, "", id="above-the-root"),
        pytest.param("/a//titled.rst", NO_FILE, "", id="empty-folder-name"),
        pytest.param("/a/", SUFFIXES, "", id="folder"),
        # A literal path: no member of a file is read in it.
        pytest.param("/Cls.m.md", "/Cls.m.md", "", id="named-like-a-member"),
        pytest.param(
            "a/titled.rst", HINT.format("/a/titled.rst"), "", id="no-leading-slash"
        ),
        pytest.param('"/a/titled.rst"', NO_PATH, "", id="quotes"),
        pytest.param("f", NO_PATH, "", id="matlab-name"),
        pytest.param("/a/f.m", SUFFIXES, "", id="code-file"),
        pytest.param(
            "/README.md",
            ": matlab_src_exclude_patterns has 'README.*'.",
            "",
            id="excluded",
        ),
        pytest.param(
            "/n/intro.md",
            ": matlab_src_exclude_patterns has 'n/'.",
            "matlab_src_exclude_patterns = ['n/']",
            id="in-an-excluded-folder",
        ),
        pytest.param(
            "/n/+p/intro.md",
            ": /n/ is in neither matlab_src_search_path nor "
            "matlab_src_off_path_folders.",
            "matlab_src_search_path = ['/a/']",
            id="in-no-listed-folder",
        ),
    ],
)
def test_the_argument_is_a_path(make_app, tmp_path, argument, found, extra):
    """``found`` is the reference found, or the end of the warning."""
    files = {
        "Cls.m": "classdef Cls\nend\n",
        "Cls.m.md": "# Beside the class\n",
        " n/intro.md": "# Spaced\n",
        "n/intro.md": "# Unspaced\n",
        "README.md": "# Read me\n",
        "top.rst": "Top\n===\n",
    }
    page = build(
        make_app,
        tmp_path,
        page_of(f".. mat:autosidecar:: {argument}\n"),
        files=files,
        extra=extra,
    )
    if found.startswith((" (see", ":")):
        assert page.described() == []
        assert [line for line in page.lines() if line.startswith("index")] == [
            f"index.rst:4: WARNING: [sphinxcontrib-matlabdomain] {argument.strip()} "
            f"is not a sidecar doc{found} [mat.sidecar]"
        ]
    else:
        assert [each[0] for each in page.described()] == [found]
        assert "index" in page.records.lookups


@pytest.mark.parametrize(
    ("argument", "found"),
    [("./guide.md", "/a/guide.md"), ("../top.md", "/top.md")],
)
@pytest.mark.parametrize("place", ["rst", "myst", "content"])
def test_a_relative_argument_is_read_from_the_current_folder(
    make_app, tmp_path, argument, found, place
):
    if place == "myst":
        text = (
            "# Page\n\n```{mat:currentfolder} /a/\n```\n\n"
            f"```{{mat:autosidecar}} {argument}\n```\n\n{{mat:sidecar}}`{argument}`\n"
        )
    elif place == "content":
        # The text of a file on the search path, which has no current folder.
        text = page_of(
            f".. mat:function:: /a/f.m\n\n   .. mat:autosidecar:: {argument}\n\n"
            f"   :mat:sidecar:`{argument}`\n"
        )
    else:
        text = page_of(
            ".. mat:currentfolder:: /a/\n\n"
            f".. mat:autosidecar:: {argument}\n\n:mat:sidecar:`{argument}`\n"
        )
    page = build(
        make_app,
        tmp_path,
        text,
        files={"a/guide.md": "# Guide\n", "top.md": "# Top\n"},
        extra="nitpicky = True",
        suffix=".md" if place == "myst" else ".rst",
    )
    assert page.lines() == []
    assert [each[0] for each in page.described()] == [found]
    links = [each.get("refid") for each in page.tree.findall(nodes.reference)]
    assert links == [f"mat-sidecar-{found}"]


def test_a_folder_of_sidecar_docs_alone_is_a_folder_of_the_project(make_app, tmp_path):
    """A folder of images is none, and the current folder stays."""
    page = build(
        make_app,
        tmp_path,
        page_of(
            ".. mat:currentfolder:: /docs/\n\n.. mat:currentfolder:: /images/\n\n"
            ".. mat:autosidecar:: ./notes.md\n"
        ),
        files={"docs/notes.md": "# Notes\n", "images/a.png": ""},
    )
    assert page.lines() == [
        "index.rst:6: WARNING: [sphinxcontrib-matlabdomain] '/images/' finds nothing: "
        "the project has no folder of this path with a file or a sidecar doc in or "
        "below it [mat.not_found]"
    ]
    records = domain.of(page.app.env).records
    assert "/docs/notes.md" in {str(each) for each in records.rendered["index"]}


def test_a_path_without_its_start_is_told_the_path(make_app, tmp_path):
    """From the current folder, else from the root; in a role, under ``-n``."""
    page = build(
        make_app,
        tmp_path,
        page_of(
            ".. mat:currentfolder:: /a/\n\n.. mat:autosidecar:: guide.md\n\n"
            ".. mat:autosidecar:: top.md\n\n.. mat:autosidecar:: ./guide.md\n\n"
            ":mat:sidecar:`guide.md`\n:mat:sidecar:`top.md`\n"
        ),
        files={"a/guide.md": "# Guide\n", "top.md": "# Top\n"},
        extra="nitpicky = True",
    )
    argument = "is not a sidecar doc: write {}; a path starts with /, ./ or ../."
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    assert page.lines() == [
        f"index.rst:6: {prefix} guide.md {argument.format('./guide.md')} [mat.sidecar]",
        f"index.rst:8: {prefix} top.md {argument.format('/top.md')} [mat.sidecar]",
        f"index.rst:12: {prefix} 'guide.md' finds nothing: a path starts with /, ./ or "
        "../; write ./guide.md [mat.not_found]",
        "index.rst:12: WARNING: mat:sidecar reference target not found: top.md "
        "[ref.sidecar]",
    ]


def test_the_argument_is_put_in_nfc(make_app, tmp_path):
    files = {"a/née.rst": "N\u00e9e\n====\n"}
    page = build(
        make_app,
        tmp_path,
        page_of(".. mat:autosidecar:: /a/ne\u0301e.rst\n"),
        files=files,
    )
    assert [each[0] for each in page.described()] == ["/a/née.rst"]


def test_a_lookup_is_noted_also_when_nothing_is_found(make_app, tmp_path):
    page = build(make_app, tmp_path, page_of(".. mat:autosidecar:: /a/none.rst\n"))
    assert "index" in page.records.lookups
    assert page.records.rendered.get("index", {}) == {}


def test_a_folder_of_another_sphinx_project_is_named(make_app, tmp_path):
    files = {"other/conf.py": "", "other/x.rst": "X\n=\n"}
    page = build(
        make_app, tmp_path, page_of(".. mat:autosidecar:: /other/x.rst\n"), files=files
    )
    assert page.lines() == [
        "index.rst:4: WARNING: [sphinxcontrib-matlabdomain] /other/x.rst is not a "
        "sidecar doc: /other/ has a conf.py, so its files are the pages of another "
        "Sphinx project. [mat.sidecar]"
    ]


# --- What rendering notes ---------------------------------------------------


def test_rendering_notes_the_file_with_its_stamp_and_describes_it(make_app, tmp_path):
    page = build(make_app, tmp_path, page_of(".. mat:autosidecar:: /a/titled.rst\n"))
    reference = page.sidecar("/a/titled.rst")
    index = domain.of(page.app.env).index
    assert page.records.rendered["index"][reference].stamp == index.stamp(reference)
    (described,) = page.records.described["index"]
    assert described.matlab_name is None
    assert described.path == Path(page.app.srcdir) / "index.rst"
    assert described.line == 4


def test_a_sidecar_doc_named_in_another_is_described_where_it_is_named(
    make_app, tmp_path
):
    files = {"a/outer.rst": "Outer\n=====\n\n.. mat:autosidecar:: /a/titled.rst\n"}
    page = build(
        make_app, tmp_path, page_of(".. mat:autosidecar:: /a/outer.rst\n"), files=files
    )
    inner = next(
        each
        for each in page.records.described["index"]
        if str(each.reference) == "/a/titled.rst"
    )
    assert inner.path == Path(page.app.srcdir) / "src" / "a" / "outer.rst"
    assert inner.line == 4


def test_a_second_rendering_on_a_page_renders_it_again(make_app, tmp_path):
    rst = page_of(
        ".. mat:autosidecar:: /a/titled.rst\n\n.. mat:autosidecar:: /a/titled.rst\n"
    )
    page = build(make_app, tmp_path, rst)
    assert page.titles() == ["Page", "Title", "Part", "Title", "Part"]
    first, second = page.described()
    chosen = page.records.description(page.sidecar("/a/titled.rst"), sidecar=True)
    assert chosen is not None
    assert chosen.anchor == first[2]
    # Both have the one anchor, and the id is on the first.
    assert first[2] == second[2]
    assert page.tree.ids[first[2]] is page.tree[0][1]
    assert page.lines() == [
        "index.rst:6: WARNING: [sphinxcontrib-matlabdomain] duplicate object "
        "description of /a/titled.rst, other instance in "
        f"{Path(page.app.srcdir).as_posix()}/index.rst:4, remove one of them "
        "[mat.duplicate]"
    ]


def test_a_sidecar_doc_that_renders_itself_is_rendered_once(make_app, tmp_path):
    files = {"a/self.rst": "Self\n====\n\n.. mat:autosidecar:: /a/self.rst\n"}
    page = build(
        make_app, tmp_path, page_of(".. mat:autosidecar:: /a/self.rst\n"), files=files
    )
    assert page.titles() == ["Page", "Self"]
    assert [each[0] for each in page.described()] == ["/a/self.rst"]
    assert page.lines() == [
        "src/a/self.rst:4: WARNING: [sphinxcontrib-matlabdomain] /a/self.rst is "
        "already being rendered here and cannot be rendered inside itself "
        "[mat.directive]"
    ]


def test_render_gives_none_for_a_reference_the_index_does_not_have(make_app, tmp_path):
    page = build(make_app, tmp_path, page_of("Text.\n"))
    env = page.app.env
    env.temp_data["docname"] = "index"
    state = SimpleNamespace(document=SimpleNamespace(settings=SimpleNamespace(env=env)))
    reference = page.sidecar("/a/titled.rst").folder.with_file("none.rst")
    assert sidecars.render(state, 1, reference) is None  # type: ignore[arg-type]


def test_missing_targets_are_noted_with_their_file_and_line(make_app, tmp_path):
    files = {
        "a/links.rst": (
            "Links\n=====\n\n.. image:: gone.png\n\n`away <away.txt>`_\n\n"
            ".. include:: part.txt\n"
        ),
        "a/part.txt": "\n`lost <lost.txt>`_\n",
        "a/links.md": "# Links\n\n![none](none.png)\n\n[off](off.md)\n",
    }
    rst = page_of(
        ".. mat:autosidecar:: /a/links.rst\n\n.. mat:autosidecar:: /a/links.md\n"
    )
    page = build(make_app, tmp_path, rst, files=files)
    folder = Path(page.app.srcdir) / "src" / "a"
    found = [
        (str(each.sidecar), each.image, each.target, each.path, each.line)
        for each in page.records.missing["index"]
    ]
    assert sorted(found, key=str) == sorted(
        [
            ("/a/links.rst", True, "gone.png", folder / "links.rst", 4),
            ("/a/links.rst", False, "away.txt", folder / "links.rst", 6),
            ("/a/links.rst", False, "lost.txt", folder / "part.txt", 2),
            ("/a/links.md", True, "none.png", folder / "links.md", 3),
            ("/a/links.md", False, "off.md", folder / "links.md", 5),
        ],
        key=str,
    )


# --- Reading the file -------------------------------------------------------


def test_a_file_that_cannot_be_read_is_a_warning_and_the_page_is_read_again(
    make_app, tmp_path, monkeypatch
):
    real = Path.read_bytes

    def read_bytes(path: Path) -> bytes:
        if path.name == "titled.rst":
            raise PermissionError(13, "Permission denied")
        return real(path)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    page = build(make_app, tmp_path, page_of(".. mat:autosidecar:: /a/titled.rst\n"))
    assert page.lines() == [
        "src/a/titled.rst:1: WARNING: [sphinxcontrib-matlabdomain] /a/titled.rst "
        "cannot be read (Permission denied). [mat.parse_error]"
    ]
    assert page.described() == []
    assert page.titles() == ["Page"]
    assert "index" in page.app.env.reread_always
    assert page.sidecar("/a/titled.rst") in page.records.rendered["index"]


@pytest.mark.parametrize(
    ("data", "text", "warned"),
    [
        pytest.param(
            b"Gr\xc3\xbc\xc3\x9f\n====\n",
            "Gr\u00fc\u00df",
            [],
            id="utf-8",
        ),
        pytest.param(
            b"\xef\xbb\xbfGr\xc3\xbc\xc3\x9f\n====\n",
            "Gr\u00fc\u00df",
            [],
            id="utf-8-mark",
        ),
        pytest.param(
            b"Title\n=====\n\nGr\xfc\xdf.\n",
            "Title",
            [
                "src/a/bad.rst:4: WARNING: [sphinxcontrib-matlabdomain] /a/bad.rst "
                "is not valid UTF-8; the invalid bytes are replaced. [mat.encoding]"
            ],
            id="invalid",
        ),
        pytest.param(
            "Gr\u00fc\u00df\n====\n".encode("utf-16"),
            "Gr\u00fc\u00df",
            [],
            id="utf-16-mark",
        ),
    ],
)
def test_a_sidecar_doc_is_utf_8(make_app, tmp_path, data, text, warned):
    page = build(
        make_app,
        tmp_path,
        page_of(".. mat:autosidecar:: /a/bad.rst\n"),
        files={"a/bad.rst": data},
    )
    assert page.titles()[1] == text
    assert page.lines() == warned
    if warned:
        assert "Gr\ufffd\ufffd." in page.tree.astext()


# --- Markdown ---------------------------------------------------------------


def test_links_of_a_markdown_sidecar_doc(make_app, tmp_path):
    # Each link has a class, an id and a title of its own, which it keeps as
    # it does on a Markdown page (attrs_inline).
    files = {
        "a/links.md": (
            '# Links\n\n[*the* title](titled.rst "T1"){#l1 .c1}, [](titled.rst), '
            '[](f.m "T3"){#l3 .c3}, [data](data.csv "T4"){#l4 .c4}, [](data.csv), '
            '[](../a/), [web](https://example.org "T6"){#l6 .c6}, [gone](gone.md), '
            '[jump](#links "T8"){#l8 .c8}\n'
        ),
        "a/data.csv": "1,2\n",
    }
    rst = page_of(
        ".. mat:autosidecar:: /a/titled.rst\n\n.. mat:autosidecar:: /a/links.md\n\n"
        ".. mat:autofunction:: /a/f.m\n\n.. mat:folder:: /a/\n"
    )
    extra = "myst_heading_anchors = 2\nmyst_enable_extensions = ['attrs_inline']"
    page = build(make_app, tmp_path, rst, files=files, extra=extra)
    paragraph = page.tree.ids["links"][1]
    shown = [
        (
            child.tagname,
            child.astext(),
            child.get("refuri") or child.get("refid", ""),
            child["ids"],
            [name for name in child["classes"] if name.startswith("c")],
            child.get("reftitle"),
        )
        for child in paragraph.children
        if not isinstance(child, nodes.Text)
    ]
    titled = "mat-sidecar-/a/titled.rst"
    assert shown == [
        ("reference", "the title", titled, ["l1"], ["c1"], "T1"),
        ("reference", "Title", titled, [], [], None),
        ("reference", "f", "mat-/a/f.m", ["l3"], ["c3"], "T3"),
        ("download_reference", "data", "", ["l4"], ["c4"], "T4"),
        ("download_reference", "data.csv", "", [], [], None),
        ("reference", "/a/", "mat-/a/", [], [], "/a/"),
        ("reference", "web", "https://example.org", ["l6"], ["c6"], "T6"),
        ("reference", "gone", "gone.md", [], [], None),
        ("reference", "jump", "links", ["l8"], ["c8"], "T8"),
    ]
    assert page.lines() == [
        "src/a/links.md:3: WARNING: 'myst' cross-reference target not found: "
        "'gone.md' [myst.xref_missing]"
    ]


def test_a_warning_of_myst_names_the_sidecar_doc_and_its_line(make_app, tmp_path):
    files = {"a/roles.md": "# Roles\n\nText.\n\n{nosuch}`x`\n"}
    page = build(
        make_app, tmp_path, page_of(".. mat:autosidecar:: /a/roles.md\n"), files=files
    )
    assert page.lines() == [
        'src/a/roles.md:5: WARNING: Unknown interpreted text role "nosuch". '
        "[myst.role_unknown]"
    ]


def test_the_word_count_and_the_slugs_are_not_the_page_s(make_app, tmp_path):
    rst = page_of(".. mat:autosidecar:: /a/guide.md\n")
    page = build(
        make_app,
        tmp_path,
        rst,
        extra="myst_heading_anchors = 2",
    )
    metadata = page.app.env.metadata["index"]
    assert "wordcount" not in metadata
    assert set(metadata["myst_slugs"]) == {"guide", "usage"}
    assert sidecars._SLUGS not in page.app.env.get_doctree("index").attributes


def test_a_slug_of_the_page_wins_over_one_of_a_sidecar_doc(make_app, tmp_path):
    markdown = "# Page\n\n## Usage\n\n```{mat:autosidecar} /a/guide.md\n```\n"
    page = build(
        make_app,
        tmp_path,
        markdown,
        extra="myst_heading_anchors = 2",
        suffix=".md",
    )
    slugs = page.app.env.metadata["index"]["myst_slugs"]
    assert slugs["usage"][1] == "usage"
    assert slugs["guide"][1] == "guide"


def test_a_role_with_a_fragment_finds_the_heading_of_a_markdown_sidecar_doc(
    make_app, tmp_path
):
    files = {"a/to.md": "# To\n\nSee [the use](guide.md#usage).\n"}
    rst = page_of(".. mat:autosidecar:: /a/guide.md\n\n.. mat:autosidecar:: /a/to.md\n")
    page = build(make_app, tmp_path, rst, files=files, extra="myst_heading_anchors = 2")
    link = page.tree.ids["to"].next_node(nodes.reference)
    assert link["refid"] == "usage"


def test_merge_slugs_keeps_the_page_s_own():
    one, two = Path("x/one.md"), Path("y/two.md")
    kept = {
        one: {"a": (1, "side-a", "A"), "b": (2, "side-b", "B")},
        two: {"b": (3, "two-b", "B")},
    }
    doctree = nodes.document(None, None)  # type: ignore[arg-type]
    doctree[sidecars._SLUGS] = kept
    env = SimpleNamespace(
        docname="index", metadata={"index": {"myst_slugs": {"a": (5, "own", "A")}}}
    )
    sidecars.merge_slugs(SimpleNamespace(env=env), doctree)  # type: ignore[arg-type]
    assert env.metadata["index"]["myst_slugs"] == {
        "a": (5, "own", "A"),
        "b": (2, "side-b", "B"),
    }
    assert env.metadata["index"][domain.SIDECAR_SLUGS] == kept
    assert sidecars._SLUGS not in doctree.attributes
    sidecars.merge_slugs(SimpleNamespace(env=env), doctree)  # type: ignore[arg-type]
    assert len(env.metadata["index"]["myst_slugs"]) == 2


def test_a_fragment_finds_the_heading_of_its_own_sidecar_doc(make_app, tmp_path):
    # a/guide.md is rendered again last: links go to its first rendering. A
    # fragment alone is of the file it is written in, or of the sidecar doc
    # that includes that file.
    files = {
        "b/guide.md": (
            "# Other guide\n\n[here](#usage)\n\n```{include} part.txt\n```\n\n"
            "## Usage\n"
        ),
        "b/part.txt": "[in part](#usage)\n",
        "a/to.md": "# To\n\n[go a](guide.md#usage), [go b](../b/guide.md#usage)\n",
    }
    rst = page_of(
        ".. mat:autosidecar:: /a/guide.md\n\n.. mat:autosidecar:: /b/guide.md\n\n"
        ".. mat:autosidecar:: /a/to.md\n\n.. mat:autosidecar:: /a/guide.md\n"
    )
    page = build(make_app, tmp_path, rst, files=files, extra="myst_heading_anchors = 2")
    go_a, go_b = page.tree.ids["to"].findall(nodes.reference)
    here, in_part = page.tree.ids["other-guide"].findall(nodes.reference)
    usage_a = page.tree.ids["guide"].next_node(nodes.section)
    usage_b = page.tree.ids["other-guide"].next_node(nodes.section)
    assert go_a["refid"] == usage_a["ids"][0]
    assert go_b["refid"] == usage_b["ids"][0]
    assert go_a["refid"] != go_b["refid"]
    assert here["refid"] == in_part["refid"] == usage_b["ids"][0]


def test_a_fragment_alone_in_a_file_with_a_hash_in_its_name_is_myst_s(
    make_app, tmp_path
):
    # No link target names the file, so the link is left as MyST makes it.
    files = {"b/c#d.md": "# Hash\n\n[here](#usage)\n"}
    rst = page_of(
        ".. mat:autosidecar:: /a/guide.md\n\n.. mat:autosidecar:: /b/c#d.md\n"
    )
    page = build(make_app, tmp_path, rst, files=files, extra="myst_heading_anchors = 2")
    here = page.tree.ids["hash"].next_node(nodes.reference)
    assert here["refuri"] == "#usage"


def test_importing_the_module_does_not_import_myst():
    code = (
        "import sys\nimport sphinxcontrib.matlab.sidecars\n"
        "import sphinxcontrib.matlab.extension\n"
        "print('myst_parser' in sys.modules)\n"
    )
    # Without the variables of coverage: a measured child writes data that
    # the run's own data cannot be combined with on some releases.
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("COV_CORE", "COVERAGE"))
    }
    found = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    assert found.stdout.strip() == "False"


# --- Keeping sidecar docs out of Sphinx's documents -------------------------


@pytest.mark.parametrize(
    ("path", "pattern"),
    [
        pytest.param("a/b.rst", "a/b.rst", id="plain"),
        pytest.param("a*/b.rst", "a[*]/b.rst", id="star"),
        pytest.param("a?/b.md", "a[?]/b.md", id="question-mark"),
        pytest.param("x[1]/b.rst", "x[][]1]/b.rst", id="brackets"),
    ],
)
def test_a_pattern_matches_its_own_path(path, pattern):
    from sphinx.util.matching import Matcher

    assert sidecars._pattern(path) == pattern
    assert Matcher([pattern])(path)
    assert not Matcher([pattern])(path.replace("b", "c"))


def test_the_exclusion_adds_each_sidecar_doc_and_each_other_project(make_app, tmp_path):
    files = {"other/conf.py": "", "other/x.rst": "X\n=\n", "z[1]/odd.rst": "Odd\n===\n"}
    page = build(
        make_app,
        tmp_path,
        page_of("Text.\n"),
        files=files,
        extra="exclude_patterns = ['_build']",
    )
    patterns = page.app.config.exclude_patterns
    assert patterns == [
        "_build",
        "src/a/guide.md",
        "src/a/plain.rst",
        "src/a/titled.rst",
        "src/a/two.rst",
        "src/z[][]1]/odd.rst",
        "src/other",
    ]
    assert not [name for name in page.app.env.found_docs if name.startswith("src")]
    again = make_app("html", srcdir=page.app.srcdir)
    assert again.config.exclude_patterns == patterns


def test_the_exclusion_adds_nothing_for_a_root_outside_the_source_folder(
    make_app, tmp_path
):
    (tmp_path / "code").mkdir()
    (tmp_path / "code" / "notes.rst").write_text("Notes\n=====\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "conf.py").write_text(
        CONF.format(
            extra="matlab_src_code_project_root = '../code'\n"
            "matlab_src_search_path = ['/']"
        ),
        encoding="utf-8",
    )
    (docs / "index.rst").write_text(
        page_of(".. mat:autosidecar:: /notes.rst\n"), encoding="utf-8"
    )
    app = make_app("html", srcdir=docs)
    before = list(app.config.exclude_patterns)
    app.build()
    assert app.config.exclude_patterns == before
    assert [
        str(each.reference) for each in domain.of(app.env).records.described["index"]
    ] == ["/notes.rst"]


def test_without_suffixes_the_exclusion_does_nothing(make_app, tmp_path):
    page = build(
        make_app,
        tmp_path,
        page_of("Text.\n"),
        extra="matlab_src_sidecar_suffixes = []",
    )
    assert "src/a/titled" in page.app.env.found_docs
    assert not any(p.startswith("src") for p in page.app.config.exclude_patterns)


@pytest.mark.parametrize(
    ("extensions", "myst_version", "message"),
    [
        (
            '["sphinxcontrib.matlab"]',
            None,
            "matlab_src_sidecar_suffixes has '.md': add 'myst_parser' to extensions "
            "(pip install sphinxcontrib-matlabdomain[markdown]).",
        ),
        (
            '["sphinxcontrib.matlab", "myst_parser"]',
            "5.1.0",
            "matlab_src_sidecar_suffixes has '.md': it needs myst-parser 5.2 or a "
            "later 5.x release, and 5.1.0 is loaded "
            "(pip install sphinxcontrib-matlabdomain[markdown]).",
        ),
        (
            '["sphinxcontrib.matlab", "myst_parser"]',
            "4.0.1",
            "matlab_src_sidecar_suffixes has '.md': it needs myst-parser 5.2 or a "
            "later 5.x release, and 4.0.1 is loaded "
            "(pip install sphinxcontrib-matlabdomain[markdown]).",
        ),
    ],
    ids=["without myst", "myst 5.1", "myst 4"],
)
def test_markdown_without_a_supported_myst_is_an_error(
    make_app, tmp_path, monkeypatch, extensions, myst_version, message
):
    if myst_version is not None:
        import myst_parser

        monkeypatch.setattr(myst_parser, "__version__", myst_version)
    (tmp_path / "src").mkdir()
    (tmp_path / "conf.py").write_text(
        CONF.format(extra="").replace(
            '["sphinxcontrib.matlab", "myst_parser"]', extensions
        ),
        encoding="utf-8",
    )
    (tmp_path / "index.rst").write_text("Page\n====\n", encoding="utf-8")
    with pytest.raises(ConfigError) as raised:
        make_app("html", srcdir=tmp_path)
    assert str(raised.value) == message


@pytest.mark.parametrize(
    ("version", "older"),
    [
        ("4.0.1", True),
        ("5.1.0", True),
        ("5.2.0", False),
        ("5.2.1", False),
        ("5.10.0", False),
        ("6.0", False),
        ("unknown version", False),
    ],
)
def test_the_myst_floor_compares_numbers(version, older):
    assert sidecars._older_than_floor(version) is older


def test_rest_sidecar_docs_need_no_myst(make_app, tmp_path):
    (tmp_path / "src" / "a").mkdir(parents=True)
    (tmp_path / "src" / "a" / "n.rst").write_text("N\n=\n", encoding="utf-8")
    conf = CONF.format(extra="").replace(', "myst_parser"', "")
    (tmp_path / "conf.py").write_text(
        conf.replace('[".md", ".rst"]', '[".rst"]'), encoding="utf-8"
    )
    (tmp_path / "index.rst").write_text(
        page_of(".. mat:autosidecar:: /a/n.rst\n"), encoding="utf-8"
    )
    app = make_app("html", srcdir=tmp_path)
    app.build()
    assert "myst_parser" not in app.extensions
    assert [
        str(each.reference) for each in domain.of(app.env).records.described["index"]
    ] == ["/a/n.rst"]


def test_a_root_on_another_drive_is_a_warning_and_adds_nothing(
    make_app, tmp_path, monkeypatch
):
    monkeypatch.setattr(sidecars, "_same_drive", lambda *_: False)
    page = build(make_app, tmp_path, page_of("Text.\n"))
    root = (Path(page.app.srcdir) / "src").as_posix()
    assert (
        "WARNING: [sphinxcontrib-matlabdomain] matlab_src_code_project_root "
        f"{root} is on another drive than the Sphinx source directory: relative "
        "paths in sidecar docs (images, downloads, includes) cannot be resolved. "
        "[mat.sidecar]"
    ) in page.warnings
    assert not any(p.startswith("src") for p in page.app.config.exclude_patterns)


@pytest.mark.skipif(sys.platform != "win32", reason="drives are Windows' own")
def test_drives_are_compared_without_case():
    assert sidecars._same_drive(Path("c:/a"), Path("C:/b"))
    assert not sidecars._same_drive(Path("C:/a"), Path("D:/a"))


def test_the_same_drive_on_one_system():
    here = Path(os.getcwd())
    assert sidecars._same_drive(here, here / "below")


LINKS = pytest.mark.skipif(
    sys.platform == "win32", reason="links need rights on Windows"
)


@LINKS
def test_a_root_linked_into_the_source_folder_is_excluded(make_app, tmp_path):
    (tmp_path / "code").mkdir()
    (tmp_path / "code" / "n.rst").write_text("N\n=\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "src").symlink_to(tmp_path / "code", target_is_directory=True)
    (docs / "conf.py").write_text(CONF.format(extra=""), encoding="utf-8")
    (docs / "index.rst").write_text(page_of("Text.\n"), encoding="utf-8")
    app = make_app("html", srcdir=docs)
    assert "src/n.rst" in app.config.exclude_patterns


@LINKS
def test_a_root_whose_real_path_is_in_the_source_folder_is_excluded(make_app, tmp_path):
    (tmp_path / "docs" / "src").mkdir(parents=True)
    (tmp_path / "docs" / "src" / "n.rst").write_text("N\n=\n", encoding="utf-8")
    (tmp_path / "alias").symlink_to(tmp_path / "docs" / "src", target_is_directory=True)
    conf = CONF.format(extra="matlab_src_code_project_root = '../alias'")
    (tmp_path / "docs" / "conf.py").write_text(conf, encoding="utf-8")
    (tmp_path / "docs" / "index.rst").write_text(page_of("Text.\n"), encoding="utf-8")
    app = make_app("html", srcdir=tmp_path / "docs")
    assert "src/n.rst" in app.config.exclude_patterns


def test_a_changed_sidecar_doc_reads_its_page_again(make_app, tmp_path):
    rst = ".. toctree::\n\n   other\n\n.. mat:autosidecar:: /a/titled.rst\n"
    files = {"../other.rst": "Other\n=====\n\n:mat:sidecar:`/a/titled.rst`\n"}
    page = build(make_app, tmp_path, page_of(rst), files=files, extra="nitpicky = True")
    assert page.lines() == []
    titled = tmp_path / "src" / "a" / "titled.rst"
    titled.write_text("Renamed\n=======\n\nLonger text.\n", encoding="utf-8")
    app = make_app("html", srcdir=tmp_path)
    read: list[str] = []
    app.connect("source-read", lambda _app, name, _source: read.append(name))
    app.build()
    assert read == ["index"]
    # A second application in one process sets up its extensions again, and
    # Sphinx warns of each registration; that is the test's, not the build's.
    warned = app.warning.getvalue().splitlines()
    assert [line for line in warned if "already registered" not in line] == []
    other = (app.outdir / "other.html").read_text(encoding="utf-8")
    assert "Renamed" in other
