"""``embedded``: text of project files rendered into a page.

Every test builds a small project with Sphinx's test application.
``embedded_probe`` stands in for the documenters and ``sidecars``: it parses
help text and whole files into the page with ``embedded``.
"""

import os
import re
from pathlib import Path

import pytest
from docutils import nodes
from sphinx.addnodes import download_reference, pending_xref

from sphinxcontrib.matlab import embedded
from sphinxcontrib.matlab.naming import ROOT

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d4944415478da63f8ffff3f0005fe02fea7d6a4f40000000049454e44ae426082"
)

PROJECT: dict[str, str | bytes] = {
    "tools/f.m": "function f\n% F The f.\nend\n",
    "tools/img/pic.png": PNG,
    "tools/parts/part.txt": (
        "Part text.\n\n"
        ".. image:: img/pic.png\n\n"
        ".. include:: nested.txt\n\n"
        "A `broken <gone.txt>`_ link.\n\n"
        ".. image:: img/none.png\n\n"
        ".. unknown-in-part::\n"
    ),
    "tools/parts/nested.txt": "Nested text.\n",
    "tools/parts/img/pic.png": PNG,
    "tools/data.csv": "a,b\n",
    "tools/guide.md": "# Guide\n",
    "self.rst": "Self.\n\n.. probe-file:: self.rst\n",
    "tools/g.m": "function g\nend\n",
    "@K/K.m": "classdef K\nend\n",
    "tools/links.txt": (
        "-> guide.md\n"
        "-> guide.md#part Read the guide\n"
        "-> f.m\n"
        "-> f.m The f\n"
        "-> data.csv\n"
        "-> data.csv The data\n"
        "-> ../tools/\n"
        "-> .. The project\n"
        "-> ../@K/ The class\n"
        "-> gone.txt\n"
        "-> https://example.org/x.png\n"
        "-> #here\n"
        "-> /docs/a.txt\n"
        "plain text\n"
    ),
    "tools/many.rst": "".join(f"`d{i} <data.csv>`_\n" for i in range(15)),
    "tools/links.rst": (
        "`The guide <guide.md>`_, `<f.m>`_, `data <data.csv>`_, "
        "`gone <gone.txt>`_, `web <https://example.org>`_.\n\n"
        "By name: guide_, `the f`_, top_; anonymous: data__, web__.\n\n"
        ".. _guide: guide.md\n.. _the f: f.m\n\n"
        "__ data.csv\n__ https://example.org\n\n.. _top:\n\nTop.\n"
    ),
    "tools/unpaired.rst": "one__ and two__.\n\n__ data.csv\n",
}

CONF = """\
import sys
sys.path.insert(0, {tests!r})
from sphinxcontrib.matlab import extension
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
import embedded_probe
from project_folders import every_folder
extensions = ['myst_parser']
matlab_src_code_project_root = 'code'
matlab_src_search_path = every_folder('code')
matlab_src_sidecar_suffixes = ['.md', '.rst']
exclude_patterns = ['code/**']
{extra}
def setup(app):
    embedded_probe.setup(app)
    return extension.setup_with(
        app, FileTypes([MFileType()]), extension.pages()
    )
"""

TESTS = str(Path(__file__).resolve().parent)


@pytest.fixture(autouse=True)
def _working_folder(tmp_path, monkeypatch):
    """Build from a folder that shares its first folder with the project.

    docutils then gives an included file by its path from there, as in a
    build of a project below the home folder.
    """
    monkeypatch.chdir(tmp_path)


def write(source: Path, page: str, conf: str = "", files=None) -> None:
    for name, text in (PROJECT if files is None else files).items():
        target = source / "code" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            target.write_bytes(text)
        else:
            target.write_text(text, encoding="utf-8")
    (source / "index.rst").write_text(page, encoding="utf-8")
    (source / "conf.py").write_text(
        CONF.format(tests=TESTS, extra=conf), encoding="utf-8"
    )


def build(make_app, source: Path, page: str, conf: str = "", **kwargs):
    write(source, page, conf)
    app = make_app("html", srcdir=source, **kwargs)
    app.build()
    return app


def warnings_of(app) -> list[str]:
    text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    text = text.replace(Path(app.srcdir).as_posix(), "SRC")
    text = text.replace(str(Path(app.srcdir)), "SRC")
    return [line.replace("\\", "/") for line in text.splitlines() if line.strip()]


def html(app) -> str:
    return (Path(app.outdir) / "index.html").read_text(encoding="utf-8")


def paragraphs(app) -> list[str]:
    doctree = app.env.get_doctree("index")
    return [node.astext() for node in doctree.findall(nodes.paragraph)]


HELP = """\
Title
=====

.. probe-help:: tools/f.m
   :line: 10

   Help with an image:

   .. image:: img/pic.png

   And an include:

   .. include:: parts/part.txt

   After the include.

   .. unknown-after::
"""


def test_paths_in_help_text_and_in_what_it_includes_resolve_from_their_files(
    make_app, tmp_path
):
    """CH-HELP-10, E2E-F4, CHF-30: each path from the folder of its own file."""
    app = build(make_app, tmp_path, HELP)
    page = html(app)
    assert page.count('src="_images/pic') == 2
    assert (Path(app.outdir) / "_images" / "pic.png").exists()
    assert (Path(app.outdir) / "_images" / "pic1.png").exists()
    assert "Nested text." in page
    assert 'src="code/tools/parts/img/none.png"' in page
    assert paragraphs(app)[-2:] == [
        "missing link gone.txt part.txt:7",
        "missing image img/none.png part.txt:9",
    ]


def test_a_warning_names_the_file_and_line_it_is_about(make_app, tmp_path):
    """LOC-1: in an included file, and after the include.

    docutils names the included file by its path from the working folder,
    as it does for a file that a page includes; Sphinx names it by its
    absolute path.
    """
    app = build(make_app, tmp_path, HELP)
    assert [
        line for line in warnings_of(app) if "WARNING" in line or "ERROR" in line
    ] == [
        "code/tools/parts/part.txt:11: ERROR: Unknown directive type "
        '"unknown-in-part".',
        "SRC/code/tools/f.m:docstring of /tools/f.m:20: ERROR: Unknown directive "
        'type "unknown-after".',
        "SRC/code/tools/parts/part.txt:9: WARNING: image file not readable: "
        "code/tools/parts/img/none.png [image.not_readable]",
    ]


@pytest.mark.parametrize(
    ("page", "warning"),
    [
        pytest.param(
            ".. probe-file:: self.rst\n",
            "SRC/code/self.rst:3: WARNING: [sphinxcontrib-matlabdomain] /self.rst is "
            "already being rendered here and cannot be rendered inside itself "
            "[mat.directive]",
            id="sidecar",
        ),
        pytest.param(
            ".. probe-help:: tools/f.m\n   :line: 5\n\n   F.\n\n"
            "   .. probe-help:: tools/g.m\n\n      G.\n\n"
            "      .. probe-help:: tools/f.m\n\n         F again.\n",
            "SRC/code/tools/g.m:5: WARNING: [sphinxcontrib-matlabdomain] the help "
            "text of /tools/f.m is already being rendered here and cannot be rendered "
            "inside itself [mat.directive]",
            id="help-text",
        ),
    ],
)
def test_a_text_that_is_being_rendered_is_refused(make_app, tmp_path, page, warning):
    app = build(make_app, tmp_path, page)
    assert warnings_of(app) == [warning]
    assert paragraphs(app)[-1] == "refused"


def test_lines_of_the_page_are_parsed_as_sphinx_parses_them(make_app, tmp_path):
    """An include in a line of the page resolves from the page's folder."""
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   .. include:: parts/part.txt\n"
        "   --page--\n"
        "   .. include:: code/tools/parts/nested.txt\n\n"
        "   A `page link <page.txt>`_.\n"
    )
    app = build(make_app, tmp_path, page)
    assert "Part text." in html(app)
    assert "Nested text." in html(app)
    assert 'href="page.txt"' in html(app)
    assert "missing link page.txt" not in " ".join(paragraphs(app))


def test_a_nested_call_resolves_its_paths_once(make_app, tmp_path):
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   .. probe-help:: tools/g.m\n\n"
        "      .. image:: img/pic.png\n"
    )
    app = build(make_app, tmp_path, page)
    (image,) = app.env.get_doctree("index").findall(nodes.image)
    assert image["uri"] == "code/tools/img/pic.png"
    assert warnings_of(app) == []


@pytest.mark.parametrize(
    ("written", "uri", "missing"),
    [
        ("img/pic.*", "code/tools/img/pic.*", []),
        ("img/none.*", "code/tools/img/none.*", ["missing image img/none.* f.m:1"]),
        ("/code/tools/img/pic.png", "code/tools/img/pic.png", []),
        ("https://example.org/x.png", "https://example.org/x.png", []),
    ],
    ids=["any-suffix", "any-suffix-missing", "from-the-sphinx-source-directory", "url"],
)
def test_an_image_path(make_app, tmp_path, written, uri, missing):
    page = f".. probe-help:: tools/f.m\n\n   .. image:: {written}\n"
    app = build(make_app, tmp_path, page)
    (image,) = app.env.get_doctree("index").findall(nodes.image)
    assert image["uri"] == uri
    assert [p for p in paragraphs(app) if p.startswith("missing")] == missing


def test_every_link_of_many_calls_on_a_page_is_resolved(make_app, tmp_path):
    page = ".. probe-file:: tools/many.rst\n\n" * 25
    app = build(make_app, tmp_path, page)
    doctree = app.env.get_doctree("index")
    assert len(list(doctree.findall(download_reference))) == 25 * 15
    assert not [node for node in doctree.findall(nodes.reference) if "refuri" in node]


def test_a_nested_call_on_the_same_file_reports_a_missing_link_once(make_app, tmp_path):
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   A `gone <gone.txt>`_ link.\n\n"
        "   .. probe-help:: tools/f.m\n"
        "      :member: area\n\n"
        "      A `gone too <gone2.txt>`_ link.\n"
    )
    app = build(make_app, tmp_path, page)
    assert [p for p in paragraphs(app) if p.startswith("missing")] == [
        "missing link gone2.txt f.m:1",
        "missing link gone.txt f.m:1",
    ]


def test_the_target_of_an_image_is_left_as_written(make_app, tmp_path):
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   .. figure:: img/pic.png\n"
        "      :target: data.csv\n"
    )
    app = build(make_app, tmp_path, page)
    doctree = app.env.get_doctree("index")
    (image,) = doctree.findall(nodes.image)
    assert image["uri"] == "code/tools/img/pic.png"
    (reference,) = doctree.findall(nodes.reference)
    assert reference["refuri"] == "data.csv"


def test_a_file_the_page_includes_is_parsed_as_sphinx_parses_it(make_app, tmp_path):
    """Its lines are not embedded text: an image in them is the page's."""
    write(tmp_path, ".. include:: sub/inc.txt\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "inc.txt").write_text(
        ".. probe-help:: tools/f.m\n\n   F.\n   --page--\n\n   .. image:: pic.png\n",
        encoding="utf-8",
    )
    app = make_app("html", srcdir=tmp_path)
    app.build()
    (image,) = app.env.get_doctree("index").findall(nodes.image)
    assert image["uri"] == "pic.png"


@pytest.mark.parametrize(
    ("text", "missing"),
    [
        (
            "   One line,\n   two lines,\n   a `gone <gone.txt>`_ link.\n",
            ["missing link gone.txt f.m:12"],
        ),
        (
            "   First `gone <gone.txt>`_ link,\n   second `gone <gone.txt>`_ link.\n",
            ["missing link gone.txt f.m:10", "missing link gone.txt f.m:11"],
        ),
        (
            "   Literal ``prefix `gone <gone.txt>`_ suffix`` text,\n"
            "   first `gone <gone.txt>`_ link,\n"
            "   second `gone <gone.txt>`_ link.\n",
            ["missing link gone.txt f.m:11", "missing link gone.txt f.m:12"],
        ),
        (
            "   :download:`data.csv` and :download:`gone.txt`,\n"
            "   then :download:`gone.txt`.\n",
            ["missing link gone.txt f.m:10", "missing link gone.txt f.m:11"],
        ),
        (
            "   A `here <data.csv>`_ link to :pep:`8`,\n"
            "   a `gone <gone.txt>`_ link.\n",
            ["missing link gone.txt f.m:11"],
        ),
    ],
    ids=["third-line", "twice", "after-a-literal", "role-text", "after-other-nodes"],
)
def test_a_missing_link_has_its_own_line_in_its_paragraph(
    make_app, tmp_path, text, missing
):
    page = ".. probe-help:: tools/f.m\n   :line: 10\n\n" + text
    app = build(make_app, tmp_path, page)
    assert [p for p in paragraphs(app) if p.startswith("missing")] == missing


def test_an_image_on_another_drive_is_left_as_written(make_app, tmp_path, monkeypatch):
    monkeypatch.setattr(embedded, "_from_srcdir", lambda *_: None)
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   .. image:: img/pic.png\n\n"
        "   .. include:: parts/nested.txt\n\n"
        "   A `download <data.csv>`_.\n"
    )
    app = build(make_app, tmp_path, page)
    (image,) = app.env.get_doctree("index").findall(nodes.image)
    assert image["uri"] == "img/pic.png"
    assert "Nested text." in html(app)
    assert 'href="data.csv"' in html(app)
    assert not [p for p in paragraphs(app) if p.startswith("missing")]


def test_a_link_outside_parse_into_is_no_missing_of_a_call(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. probe-link:: gone.txt\n")
    assert paragraphs(app) == ["link None"]
    assert (Path(app.srcdir).name, "gone.txt") in {
        Path(path).parts[-2:] for path in app.env.dependencies["index"]
    }


def test_a_download_resolves_from_its_file(make_app, tmp_path):
    page = (
        ".. probe-help:: tools/f.m\n\n"
        "   :download:`data.csv` and :download:`none.csv`\n"
    )
    app = build(make_app, tmp_path, page)
    found = [
        node["reftarget"]
        for node in app.env.get_doctree("index").findall(download_reference)
    ]
    assert found == ["/code/tools/data.csv", "/code/tools/none.csv"]
    assert paragraphs(app)[-1] == "missing link none.csv f.m:1"
    assert (Path(app.outdir) / "_downloads").is_dir()


def _references(app) -> list[str]:
    found = []
    for node in app.env.get_doctree("index").findall(nodes.Element):
        if isinstance(node, pending_xref | download_reference):
            explicit = "explicit" if node.get("refexplicit") else "implicit"
            fragment = node.get("reftargetid", "")
            found.append(
                f"{node.get('reftype')} {node['reftarget']} {explicit} "
                f"{node.astext()!r} {fragment}".rstrip()
            )
    return found


def test_links_of_a_caller_s_parse(make_app, tmp_path):
    """A caller's parse calls link_node; the document's source is the file's."""
    page = ".. probe-file:: tools/links.txt\n   :parse: links\n"
    app = build(make_app, tmp_path, page)
    assert _references(app) == [
        "sidecar /tools/guide.md implicit ''",
        "sidecar /tools/guide.md explicit 'Read the guide' part",
        "obj /tools/f.m implicit 'f'",
        "obj /tools/f.m explicit 'The f'",
        "download /code/tools/data.csv explicit 'data.csv'",
        "download /code/tools/data.csv explicit 'The data'",
        "obj /tools/ implicit '/tools/'",
        "obj / explicit 'The project'",
        "obj /@K/K.m explicit 'The class'",
    ]
    assert paragraphs(app)[-5:] == [
        "-> https://example.org/x.png",
        "-> #here",
        "-> /docs/a.txt",
        "plain text",
        "missing link gone.txt links.txt:10",
    ]
    assert ("code", "tools", "gone.txt") in {
        Path(path).parts[-3:] for path in app.env.dependencies["index"]
    }


def test_rest_hyperlinks_in_a_sidecar_doc(make_app, tmp_path):
    page = ".. probe-file:: tools/links.rst\n"
    app = build(make_app, tmp_path, page)
    assert _references(app) == [
        "sidecar /tools/guide.md explicit 'The guide'",
        "obj /tools/f.m implicit 'f'",
        "download /code/tools/data.csv explicit 'data'",
        "sidecar /tools/guide.md explicit 'guide'",
        "obj /tools/f.m explicit 'the f'",
        "download /code/tools/data.csv explicit 'data'",
    ]
    assert 'href="gone.txt"' in html(app)
    assert 'href="https://example.org"' in html(app)
    doctree = app.env.get_doctree("index")
    assert "top" in {node.get("refid") for node in doctree.findall(nodes.reference)}
    assert paragraphs(app)[-1] == "missing link gone.txt links.rst:1"
    assert "Anonymous hyperlink mismatch" not in app.warning.getvalue()


def test_anonymous_links_that_do_not_pair_are_left_to_docutils(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. probe-file:: tools/unpaired.rst\n")
    assert _references(app) == []
    assert "Anonymous hyperlink mismatch" in app.warning.getvalue()


def test_what_is_changed_is_put_back_when_the_parse_raises(make_app, tmp_path):
    page = ".. probe-file:: tools/links.txt\n   :parse: raise\n"
    app = build(make_app, tmp_path, page)
    assert paragraphs(app) == ["raised the parse failed; put back True True"]


# --- The parts without a build ----------------------------------------------


def test_an_origin_gives_the_source_and_the_line_of_each_line(tmp_path):
    reference = ROOT.with_folder("tools").with_file("f.m")
    help_text = embedded.Origin(tmp_path / "f.m", [4, None], reference)
    assert (
        help_text.source == f"{(tmp_path / 'f.m').as_posix()}:docstring of /tools/f.m"
    )
    assert [help_text.line(i) for i in range(3)] == [4, 2, 3]
    whole = embedded.Origin(tmp_path / "a.md")
    assert whole.source == (tmp_path / "a.md").as_posix()
    lines = embedded.lines_from(["one", "two"], help_text)
    assert lines.items == [(help_text.source, 3), (help_text.source, 1)]


def test_a_whole_file_outside_the_root_is_named_by_its_path(tmp_path):
    outside = embedded.Origin(tmp_path / "x.md")
    assert (
        embedded._text_of(tmp_path / "root", outside) == (tmp_path / "x.md").as_posix()
    )
    assert embedded._text_of(None, outside) == (tmp_path / "x.md").as_posix()


def test_a_node_without_a_source_has_no_place():
    assert embedded._where(nodes.image()) == (None, None)


def test_a_file_on_another_drive_has_no_path_from_the_source_folder(
    monkeypatch, tmp_path
):
    def other_drive(path, start):
        raise ValueError("path is on mount 'D:', start on mount 'C:'")

    class Env:
        srcdir = tmp_path

    monkeypatch.setattr(os.path, "relpath", other_drive)
    assert embedded._from_srcdir(Env(), tmp_path / "x.png") is None  # type: ignore[arg-type]
