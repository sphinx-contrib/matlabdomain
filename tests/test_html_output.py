"""``html_output``: the stable addresses, the chooser pages and the inventory.

Every test builds a small project with Sphinx in process, into output folders
it chooses, so that two builders can share one: ``run`` gives the
application and its warnings. The project has a folder, a name of two files
(``helper``), a private file beside a public one of the same name (``g``) and
a folder name that is not ASCII. ``marked`` lists the files of an output
folder that carry the module's marker.
"""

import io
import json
import logging
import logging.handlers
import os
import re
import sys
import zlib
from collections.abc import Callable
from pathlib import Path
from types import MethodType
from typing import cast

import pytest
from sphinx.application import Sphinx
from sphinx.builders.html import _assets
from sphinx.errors import ConfigError
from sphinx.util.docutils import docutils_namespace, patch_docutils
from sphinx.util.logging import VERBOSE
from test_owned_files import LINK_KINDS, NEEDS_LINK, leave_probe, link

from sphinxcontrib.matlab import html_output, owned_files
from sphinxcontrib.matlab.owned_files import CaseRenames

CODE = {
    "tools/scale.m": "function y = scale(x)\n% SCALE Scale it.\ny = x;\nend\n",
    "a/helper.m": "function helper\nend\n",
    "b/helper.m": "function helper\nend\n",
    "c/g.m": "function g\nend\n",
    "c/private/g.m": "function g\nend\n",
    # The case twin of the two others, for a chooser page.
    "c/Helper.m": "function Helper\nend\n",
    "café/tally.m": "function tally\nend\n",
    "d/scale.m": "function scale\nend\n",
}

CONF = (
    "extensions = ['sphinxcontrib.matlab']\n"
    "from project_folders import every_folder\n"
    "matlab_src_code_project_root = 'code'\n"
    "FOLDERS = every_folder('code')\n"
    "matlab_src_search_path = sorted(FOLDERS, key=lambda each: each != '/tools/')\n"
)

INDEX = "Title\n=====\n\n.. toctree::\n\n   api\n\n* :mat:func:`scale`\n"

API = """\
API
===

.. mat:folder:: /tools/

.. mat:function:: /tools/scale.m
.. mat:function:: /a/helper.m
.. mat:function:: /b/helper.m
.. mat:function:: /c/Helper.m
.. mat:function:: /c/g.m
.. mat:function:: /c/private/g.m
.. mat:function:: /café/tally.m
"""

PAGES = {"index": INDEX, "api": API}

ADDRESS_FILES = [
    "mat/name/tally.html",
    "mat/name/g.html",
    "mat/name/Helper.html",
    "mat/name/scale.html",
    "mat/ref/a/helper.m.html",
    "mat/ref/b/helper.m.html",
    "mat/ref/c/Helper.m.html",
    "mat/ref/c/g.m.html",
    "mat/ref/c/private/g.m.html",
    "mat/ref/caf~C3~A9/tally.m.html",
    "mat/ref/tools/index.html",
    "mat/ref/tools/scale.m.html",
]

ALL_FILES = sorted(
    [
        "404.html",
        "_static/mat_urls.js",
        "mat/choosers.json",
        "mat/refs.js",
        *ADDRESS_FILES,
    ]
)


REAL_FOLDS_CASE = owned_files.folds_case


@pytest.fixture(autouse=True)
def _one_address_for_case_twins(monkeypatch):
    """Let every output folder fold case, as on Windows: there are chooser pages."""
    monkeypatch.setattr(owned_files, "folds_case", lambda *_: True)


def project(root: Path, pages=None, conf: str = "", code=None) -> Path:
    """Write the project below ``root/docs``; return that folder."""
    source = root / "docs"
    for name, text in (CODE if code is None else code).items():
        path = source / "code" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for name, text in (PAGES if pages is None else pages).items():
        path = source / f"{name}.rst"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (source / "conf.py").write_text(CONF + conf, encoding="utf-8")
    return source


def run(
    source: Path,
    out: Path,
    builder: str = "html",
    conf=None,
    *,
    doctrees: Path | None = None,
    parallel: int = 0,
    before: Callable[[Sphinx], object] | None = None,
) -> tuple[Sphinx, str]:
    """Build ``source`` into ``out``; return the application and the warnings.

    ``before`` is called with the application before it builds: to connect a
    callback that sees what the build does, or to set a value on the config
    that no module registers yet (`api`).
    """
    # Sphinx 8.2 and later keep the checksum of a static file for the whole
    # process; a second build of one test must see the file as a new process
    # would. Before 8.2 nothing is kept.
    getattr(getattr(_assets, "_file_checksum_inner", None), "cache_clear", list)()
    warning = io.StringIO()
    with patch_docutils(source), docutils_namespace():
        app = Sphinx(
            source,
            source,
            out,
            doctrees or out.parent / f"{out.name}-doctrees",
            builder,
            confoverrides=dict(conf or {}),
            status=io.StringIO(),
            warning=warning,
            parallel=parallel,
        )
        if before is not None:
            before(app)
        app.build()
    text = re.sub(r"\x1b\[[0-9;]*m", "", warning.getvalue())
    return app, text


def marked(out: Path) -> list[str]:
    """Return the files below ``out`` that carry the marker, with ``/``."""
    return sorted(
        path.relative_to(out).as_posix()
        for path in out.rglob("*")
        if not path.is_symlink()
        and path.is_file()
        and owned_files.is_owned(path, html_output.MARKER)
    )


def files_of(out: Path, paths) -> dict[str, bytes]:
    return {path: (out / path).read_bytes() for path in paths}


def inventory(out: Path) -> list[str]:
    """Return the ``mat`` lines of the inventory of ``out``."""
    body = (out / "objects.inv").read_bytes().split(b"\n", 4)[4]
    lines = zlib.decompress(body).decode("utf-8").splitlines()
    return [line for line in lines if " mat:" in line]


def on_page(pages: list[str]) -> Callable[[Sphinx], object]:
    """Return a ``before`` that collects the pages the build writes."""
    return lambda app: app.connect(
        "html-page-context", lambda _a, name, *_: pages.append(name)
    )


def on_read(pages: list[str]) -> Callable[[Sphinx], object]:
    """Return a ``before`` that collects the pages the build reads."""
    return lambda app: app.connect(
        "env-before-read-docs", lambda _a, _e, names: pages.extend(names)
    )


def api(setting: str | None) -> Callable[[Sphinx], object]:
    """Return a ``before`` that sets ``matlab_apidoc_output_dir``.

    It is set on the config, where the module reads it; `None` leaves the
    default, which is `None` too.
    """
    return lambda app: (
        setting is None or setattr(app.config, "matlab_apidoc_output_dir", setting)
    )


def text(out: Path, path: str) -> str:
    return (out / path).read_text(encoding="utf-8")


def headerlinks(out: Path, page: str) -> list[str]:
    """Return where the "¶" links of a page lead."""
    return re.findall(r'<a class="headerlink" href="([^"]*)"', text(out, page))


# --- What an HTML build writes ------------------------------------------------


def test_an_html_build_writes_every_file_of_the_stable_addresses(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    _, warnings = run(source, out)
    assert warnings == ""
    assert marked(out) == ALL_FILES
    assert text(out, "mat/ref/tools/scale.m.html") == (
        "<!DOCTYPE html>\n"
        "<!-- sphinxcontrib-matlabdomain stable address -->\n"
        '<html><head><meta charset="utf-8">\n'
        "<title>scale</title>\n"
        '<meta http-equiv="refresh" '
        'content="0; url=../../../api.html#mat-/tools/scale.m">\n'
        '<script>location.replace("../../../api.html#mat-/tools/scale.m")</script>\n'
        '</head><body><p><a href="../../../api.html#mat-/tools/scale.m">scale</a></p>'
        "</body></html>\n"
    )
    # A name of one object leads to it; the private g.m has no name address.
    assert "url=../../api.html#mat-/c/g.m" in text(out, "mat/name/g.html")
    assert "url=../../../api.html#mat-/tools/" in text(out, "mat/ref/tools/index.html")
    assert text(out, "mat/refs.js") == (
        "/* sphinxcontrib-matlabdomain stable address */\n"
        'window.matStableRefs = {"/a/helper.m": "", "/b/helper.m": "", '
        '"/c/Helper.m": "", "/c/g.m": "", "/c/private/g.m": "", '
        '"/caf\\u00e9/tally.m": "/caf~C3~A9/tally.m", '
        '"/tools/": "/tools/index", "/tools/scale.m": ""};\n'
    )
    chooser = text(out, "mat/name/Helper.html")
    assert (
        '<li><p><a class="reference internal" href="../../api.html#mat-/a/helper.m">'
        '<code class="xref mat docutils literal notranslate"><span class="pre">'
        "/a/helper.m</span></code></a> (function)</p></li>"
    ) in chooser
    assert "Several objects are named" in chooser
    assert '<link rel="stylesheet"' in chooser  # in the site's theme
    state = json.loads(text(out, "mat/choosers.json"))
    assert sorted(state) == [
        "builder",
        "marker",
        "matlabdomain",
        "pages",
        "sha256",
        "sphinx",
    ]
    assert (state["builder"], state["pages"]) == ("html", 1)
    assert state["marker"] == "<!-- sphinxcontrib-matlabdomain stable address -->"
    not_found = text(out, "404.html")
    assert (
        '<a id="sphinxcontrib-matlabdomain-home" data-page="index.html" href="/">'
        "Start page</a>"
    ) in not_found
    assert 'var suffix = ".html";' in not_found
    script = text(out, "_static/mat_urls.js")
    assert script.startswith("/* sphinxcontrib-matlabdomain stable address */\n")
    assert "mat_urls.js?v=" in text(out, "index.html")
    assert inventory(out) == [
        "/a/helper.m mat:function 1 mat/ref/a/helper.m.html helper",
        # What the search path does not find by its name shows its path.
        "/b/helper.m mat:function 1 mat/ref/b/helper.m.html -",
        "/c/Helper.m mat:function 1 mat/ref/c/Helper.m.html Helper",
        "/c/g.m mat:function 1 mat/ref/c/g.m.html g",
        "/c/private/g.m mat:function 1 mat/ref/c/private/g.m.html -",
        "/café/tally.m mat:function 1 mat/ref/caf~C3~A9/tally.m.html tally",
        "/tools/ mat:folder 0 mat/ref/tools/index.html -",
        "/tools/scale.m mat:function 1 mat/ref/tools/scale.m.html scale",
    ]
    links = re.findall(r'<a class="headerlink" href="([^"]*)"', text(out, "api.html"))
    assert links == [
        "#api",
        "mat/ref/tools/index.html",
        "mat/name/scale.html",
        "mat/name/Helper.html",
        "mat/ref/b/helper.m.html",
        "mat/name/Helper.html",
        "mat/name/g.html",
        "mat/ref/c/private/g.m.html",
        "mat/name/tally.html",
    ]


def test_a_dirhtml_build_writes_plain_chooser_pages(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    _, warnings = run(source, out, "dirhtml")
    assert warnings == ""
    assert marked(out) == [path for path in ALL_FILES if path != "mat/choosers.json"]
    chooser = text(out, "mat/name/Helper.html")
    assert chooser.startswith("<!DOCTYPE html>\n<!-- sphinxcontrib-matlabdomain")
    assert '<meta name="viewport"' in chooser
    assert 'href="../../api/#mat-/a/helper.m"' in chooser
    assert "url=../../../api/#mat-/tools/scale.m" in text(
        out, "mat/ref/tools/scale.m.html"
    )
    assert "<link" not in chooser
    assert re.findall(
        r'class="headerlink" href="([^"]*)"', text(out, "api/index.html")
    )[1] == ("../mat/ref/tools/index.html")


ESCAPED = {
    "a/x&y.m": "function z\nend\n",
}


def test_html_text_in_addresses_is_escaped(tmp_path):
    pages = {"index": "Title\n=====\n\n.. mat:function:: /a/x&y.m\n"}
    source = project(tmp_path, pages, code=ESCAPED)
    out = tmp_path / "out"
    run(source, out)
    redirect = text(out, "mat/ref/a/x~26y.m.html")
    # No MATLAB name: the shown name is the reference. The anchor is quoted.
    assert "<title>/a/x&amp;y.m</title>" in redirect
    assert 'href="../../../index.html#mat-/a/x%26y.m">/a/x&amp;y.m</a>' in redirect


# --- Which build does what ----------------------------------------------------


STABLE = sorted([*ALL_FILES])


@pytest.mark.parametrize(
    ("builder", "conf", "expected"),
    [
        pytest.param("html", {}, STABLE, id="html"),
        pytest.param(
            "dirhtml",
            {},
            [path for path in STABLE if path != "mat/choosers.json"],
            id="dirhtml",
        ),
        pytest.param("html", {"matlab_stable_urls": False}, [], id="html-off"),
        pytest.param("singlehtml", {}, [], id="singlehtml"),
        pytest.param("text", {}, STABLE, id="text"),
        pytest.param("epub", {}, STABLE, id="epub"),
    ],
)
def test_a_second_build_in_the_same_folder(tmp_path, builder, conf, expected):
    """After an HTML build, a build of another kind into the same output folder.

    A build without stable addresses removes them (CHF-32); a build that is
    no HTML run leaves them. After an HTML run, the marked files are those of
    a clean build with the same builder and settings.
    """
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    assert marked(out) == STABLE
    run(source, out, builder, conf, doctrees=tmp_path / "second-doctrees")
    assert marked(out) == expected
    if builder in ("text", "epub"):
        return
    clean = tmp_path / "clean"
    run(source, clean, builder, conf)
    assert marked(clean) == expected
    assert files_of(out, expected) == files_of(clean, expected)


def test_a_build_without_stable_addresses_keeps_what_is_not_marked(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    (out / "mat" / "mine.html").write_text("mine", encoding="utf-8")
    (out / "404.html").write_text("own", encoding="utf-8")
    # A state file that an interrupted write cut short is the module's.
    (out / "mat" / "choosers.json").write_text("{\n", encoding="utf-8")
    run(source, out, conf={"matlab_stable_urls": False})
    assert marked(out) == []
    assert [p.name for p in (out / "mat").rglob("*")] == ["mine.html"]
    assert text(out, "404.html") == "own"
    assert 'href="#mat-/tools/scale.m"' in text(out, "api.html")
    assert "mat_urls.js" not in text(out, "index.html")
    assert "/tools/scale.m mat:function 1 api.html#mat-$ scale" in inventory(out)


def test_html_file_suffix_and_html_link_suffix(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    _, warnings = run(
        source, out, conf={"html_file_suffix": ".htm", "html_link_suffix": ""}
    )
    assert warnings == ""
    expected = sorted(
        [
            "404.html",
            "_static/mat_urls.js",
            "mat/choosers.json",
            "mat/refs.js",
            *(path.removesuffix(".html") + ".htm" for path in ADDRESS_FILES),
        ]
    )
    assert marked(out) == expected
    assert "url=../../../api#mat-/tools/scale.m" in text(
        out, "mat/ref/tools/scale.m.htm"
    )
    assert "/tools/ mat:folder 0 mat/ref/tools/index -" in inventory(out)
    assert 'var suffix = "";' in text(out, "_static/mat_urls.js")
    assert 'href="mat/name/scale"' in text(out, "api.htm")
    clean = tmp_path / "clean"
    run(source, clean, conf={"html_file_suffix": ".htm", "html_link_suffix": ""})
    assert files_of(out, expected) == files_of(clean, expected)


def test_two_builds_that_differ_in_the_link_suffix(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    run(source, out, conf={"html_link_suffix": "/"})
    clean = tmp_path / "clean"
    run(source, clean, conf={"html_link_suffix": "/"})
    assert marked(out) == STABLE
    assert files_of(out, STABLE) == files_of(clean, STABLE)
    # The redirect file is served at mat/ref/tools/scale.m/: one folder deeper.
    assert "url=../../../../api/#mat-/tools/scale.m" in text(
        out, "mat/ref/tools/scale.m.html"
    )
    assert 'var suffix = "/";' in text(out, "_static/mat_urls.js")
    assert 'href="../../../api/#mat-/a/helper.m"' in text(out, "mat/name/Helper.html")


def test_a_suffix_that_cannot_name_an_address_file_gives_a_warning(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    suffix = "." + "x" * 20
    _, warnings = run(source, out, conf={"html_file_suffix": suffix})
    assert warnings.splitlines() == [
        "WARNING: [sphinxcontrib-matlabdomain] no stable addresses: html_file_suffix "
        f"{suffix!r} must be at most 20 bytes of A-Z a-z 0-9 _ . + @ - ~ and not end "
        "in . [mat.stable_url]"
    ]
    assert marked(out) == []


def test_a_build_of_another_builder_gives_no_suffix_warning(tmp_path):
    source = project(tmp_path)
    _, warnings = run(source, tmp_path / "out", "singlehtml")
    assert warnings == ""


# --- Incremental builds -------------------------------------------------------


def test_an_incremental_build_writes_what_a_clean_build_writes(tmp_path):
    """A page that only describes, ``solo``, is not read again in any step."""
    pages = {
        "index": INDEX.replace("   api\n", "   api\n   solo\n"),
        "api": API.replace(".. mat:function:: /tools/scale.m\n", ""),
        "solo": "Solo\n====\n\n.. mat:function:: /tools/scale.m\n",
    }
    source = project(tmp_path, pages, "matlab_src_search_path = sorted(FOLDERS)\n")
    out = tmp_path / "out"
    _, warnings = run(source, out)
    (warned,) = warnings.splitlines()
    assert "'scale' is /d/scale.m here, which no " in warned
    stable = [path for path in STABLE if path != "mat/name/scale.html"]
    assert marked(out) == stable
    stamps = {path: (out / path).stat().st_mtime_ns for path in stable}
    # Nothing changed: no file of the module is written.
    run(source, out)
    assert {path: (out / path).stat().st_mtime_ns for path in stable} == stamps
    # helper of b/ moves to another page, and the scale that MATLAB runs is
    # described: the files follow, as in a clean build. The "¶" link of
    # tools/scale.m leads to its reference, also on solo, which is not read again.
    (source / "api.rst").write_text(
        pages["api"].replace(".. mat:function:: /b/helper.m\n", ""), encoding="utf-8"
    )
    (source / "more.rst").write_text(
        "More\n====\n\n.. mat:function:: /b/helper.m\n.. mat:function:: /d/scale.m\n",
        encoding="utf-8",
    )
    (source / "index.rst").write_text(
        pages["index"].replace("   api\n", "   api\n   more\n"), encoding="utf-8"
    )
    read: list[str] = []
    run(source, out, before=on_read(read))
    assert "solo" not in read
    clean = tmp_path / "clean"
    run(source, clean)
    moved = sorted([*STABLE, "mat/ref/d/scale.m.html"])
    assert marked(out) == marked(clean) == moved
    assert files_of(out, moved) == files_of(clean, moved)
    assert (out / "objects.inv").read_bytes() == (clean / "objects.inv").read_bytes()
    assert "url=../../../more.html#mat-/b/helper.m" in text(
        out, "mat/ref/b/helper.m.html"
    )
    for page in ("api.html", "more.html", "solo.html"):
        assert headerlinks(out, page) == headerlinks(clean, page)
    assert headerlinks(out, "solo.html") == ["#solo", "mat/ref/tools/scale.m.html"]


@pytest.mark.parametrize("changed", ["Cls.m", "Base.m"])
def test_a_class_gets_a_member_with_the_name_of_a_namespace(tmp_path, changed):
    """``Cls.sub`` is then the static method, also an inherited one, and back.

    The page ``names`` only describes the namespace, and ``role`` only links.
    """
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   names\n   role\n",
        "names": "Names\n=====\n\n.. mat:autonamespace:: Cls.sub\n",
        "role": "Role\n====\n\n* :mat:obj:`Cls.sub`\n* :mat:obj:`/+Cls/+sub/`\n",
    }
    code = {
        "Cls.m": "classdef Cls < Base\nend\n",
        "Base.m": "classdef Base\nend\n",
        "+Cls/+sub/x.m": "function x\nend\n",
    }
    settings = "nitpicky = True\n"
    source = project(tmp_path, pages, settings, code)
    out = tmp_path / "out"
    run(source, out)
    method = "\nmethods (Static)\nfunction sub()\nend\nend\nend\n"
    steps = {
        code[changed].replace("\nend\n", method): (
            "mat/ref/%2BCls/%2Bsub.html",
            "write :mat:namespace:`Cls.sub` ",
        ),
        code[changed]: ("mat/name/Cls.sub.html", "write Cls.sub "),
    }
    for number, (written, (address, hint)) in enumerate(steps.items()):
        (source / "code" / changed).write_text(written, encoding="utf-8")
        _, warnings = run(source, out)
        clean = tmp_path / f"clean{number}"
        _, expected = run(source, clean)
        assert hint in warnings
        assert hint in expected
        for page in ("names.html", "role.html"):
            assert text(out, page) == text(clean, page)
        assert headerlinks(out, "names.html") == ["#names", address]


def test_a_page_that_links_is_written_again_when_its_target_moves(tmp_path):
    """The paragraph "What is read again" of the user guide is gone with this."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   api\n   more\n   links\n",
        "api": "API\n===\n\n.. mat:function:: /tools/scale.m\n",
        "more": "More\n====\n",
        "links": "Links\n=====\n\n* :mat:func:`scale`\n",
    }
    source = project(tmp_path, pages, conf="matlab_stable_urls = False\n")
    out = tmp_path / "out"
    run(source, out)
    assert 'href="api.html#mat-/tools/scale.m"' in text(out, "links.html")
    (source / "api.rst").write_text("API\n===\n", encoding="utf-8")
    (source / "more.rst").write_text(
        "More\n====\n\n.. mat:function:: /tools/scale.m\n", encoding="utf-8"
    )
    _, warnings = run(source, out, conf={"nitpicky": True})
    assert warnings == ""
    assert 'href="more.html#mat-/tools/scale.m"' in text(out, "links.html")


def test_a_link_by_the_path_of_a_method_file_follows_the_file(tmp_path):
    """No page is read again: ``api`` and ``links`` are written by hand."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   api\n   links\n",
        "api": "API\n===\n\n.. mat:class:: K\n\n   .. mat:method:: run\n",
        "links": "Links\n=====\n\n* :mat:meth:`/@K/run.m`\n",
    }
    code = {"@K/K.m": "classdef K\nend\n"}
    source = project(tmp_path, pages, code=code)
    out = tmp_path / "out"
    link = 'href="api.html#mat-/&#64;K/K.m.run"'
    run(source, out)
    assert link not in text(out, "links.html")
    method = source / "code" / "@K" / "run.m"
    method.write_text("function run(k)\nend\n", encoding="utf-8")
    run(source, out)
    assert link in text(out, "links.html")
    method.unlink()
    run(source, out)
    assert link not in text(out, "links.html")


@pytest.mark.parametrize(
    ("matlab_file", "old", "new"),
    [("A.m", "size", "other"), ("Mid.m", "< A", ""), ("A.m", None, "size")],
)
def test_a_class_beyond_the_stop_class_moves_an_inherited_method(
    tmp_path, matlab_file, old, new
):
    """``Sub`` inherits a property and a method; the page describes the method alone.

    The path is the property's, so the method has an address only without it.
    """
    code = {
        "A.m": "classdef A\nproperties\nsize % SIZE The property.\nend\nend\n",
        "B.m": "classdef B\nmethods\nfunction size(b)\n% SIZE The method.\nend\n"
        "end\nend\n",
        "Mid.m": "classdef Mid < A\nend\n",
        "Sub.m": "classdef Sub < Mid & B\nend\n",
    }
    after = code[matlab_file].replace(old or "size", new)
    before = code.pop(matlab_file)
    if old is not None:
        code[matlab_file] = before
    pages = {
        "index": "Title\n=====\n\n.. mat:autoclass:: Sub\n   :members:\n"
        "   :inherited-members: Mid\n",
    }
    source = project(tmp_path, pages, code=code)
    out, clean = tmp_path / "out", tmp_path / "clean"
    run(source, out)
    address = "mat/ref/Sub.m.size.html"
    assert (address in marked(out)) is (old is None)
    (source / "code" / matlab_file).write_text(after, encoding="utf-8")
    run(source, out)
    run(source, clean)
    assert marked(out) == marked(clean)
    assert (address in marked(out)) is (old is not None)
    assert text(out, "index.html") == text(clean, "index.html")


@pytest.mark.parametrize("matlab_file", ["@K/size.m", "@K/K.m"])
def test_a_method_file_gets_or_loses_a_property_of_its_name(tmp_path, matlab_file):
    """The page ``role`` only links; the last build is as the first."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   api\n   role\n",
        "api": "API\n===\n\n.. mat:autoclass:: K\n   :members:\n\n"
        ".. mat:autoclass:: Sub\n   :members:\n   :inherited-members:\n",
        "role": "Role\n====\n\n* :mat:attr:`K.size`\n* :mat:meth:`K.size`\n"
        "* :mat:attr:`Sub.size`\n* :mat:meth:`Sub.size`\n",
    }
    # Where the two links to a member of Sub lead.
    links = {
        True: ["/Sub.m.size", "/&#64;K/size.m"],
        False: ["/Sub.m.size", "/Sub.m.size"],
    }
    other = {"@K/size.m": "", "@K/K.m": "classdef K\nend\n"}
    code = {
        "@K/K.m": "classdef K\nproperties\nsize % SIZE The property.\nend\nend\n",
        "@K/size.m": "function size(k)\n% SIZE The method.\nend\n",
        "Sub.m": "classdef Sub < K\nend\n",
    }
    source = project(tmp_path, pages, code=code)
    out = tmp_path / "out"
    file = source / "code" / matlab_file
    steps = [(code[matlab_file], True), (other[matlab_file], False)]
    for number, (content, beside) in enumerate([*steps, steps[0]]):
        file.write_text(content, encoding="utf-8")
        if not content:
            file.unlink()
        _, warnings = run(source, out)
        clean = tmp_path / f"clean{number}"
        _, expected = run(source, clean)
        for page in ("api.html", "role.html"):
            assert text(out, page) == text(clean, page)
        assert marked(out) == marked(clean)
        assert (out / "objects.inv").read_bytes() == (
            clean / "objects.inv"
        ).read_bytes()
        for each in (warnings, expected):
            assert ("[mat.property_and_method]" in each) is beside
        assert "mat/ref/@K/K.m.size.html" in marked(out)
        assert ("mat/ref/@K/size.m.html" in marked(out)) is beside
        anchor = "/@K/size.m" if beside else "/@K/K.m.size"
        assert f"#mat-{anchor}" in text(out, "mat/name/K.size.html")
        # In the class that inherits them the property has the path and the name.
        assert "mat/ref/Sub.m.size.html" in marked(out)
        assert '#mat-/Sub.m.size"' in text(out, "mat/name/Sub.size.html")
        found = re.findall(r'href="api\.html#mat-([^"]*)"', text(out, "role.html"))
        assert found[-2:] == links[beside]


def with_drain(name: str, superclasses: str = "", attributes: str = "") -> str:
    """Return a class with the method ``drain``."""
    return (
        f"classdef {name}{superclasses}\nmethods{attributes}\n"
        f"function drain(t)\n% DRAIN That of {name}.\nend\nend\nend\n"
    )


def by_hand(*names: str) -> str:
    """Return a page that describes ``drain`` in the content of each class."""
    return "API\n===\n\n" + "".join(
        f".. mat:class:: {name}\n\n   .. mat:method:: drain\n\n" for name in names
    )


@pytest.mark.parametrize(
    ("edit", "target"),
    [
        pytest.param({"code/Tank.m": "classdef Tank\nend\n"}, [], id="no-member"),
        pytest.param({"code/Boiler.m": None}, [], id="no-class"),
        pytest.param(
            {"code/+Boiler/drain.m": "function drain\nend\n"}, [], id="in-a-namespace"
        ),
        pytest.param({"code/Boiler.m": "function Boiler\nend\n"}, [], id="a-function"),
        pytest.param(
            {"code/Boiler.m": "classdef Boiler < Vessel & Tank & Lid\nend\n"},
            ["/Vessel.m.drain"],
            id="another-superclass",
        ),
        pytest.param(
            {
                "code/Boiler.m": "classdef Boiler < Mid\nend\n",
                "code/Mid.m": with_drain("Mid", " < Tank"),
            },
            ["/Mid.m.drain"],
            id="a-class-in-between",
        ),
        pytest.param(
            {"code/Boiler.m": with_drain("Boiler", " < Tank & Lid")},
            ["/Boiler.m.drain"],
            id="its-own-member",
        ),
        pytest.param(
            {"code/first/Boiler.m": "classdef Boiler < Vessel\nend\n"},
            ["/Vessel.m.drain"],
            id="a-file-earlier-on-the-search-path",
        ),
        pytest.param(
            {"code/Lid.m": with_drain("Lid", attributes=" (Sealed)")},
            ["/Lid.m.drain"],
            id="a-superclass-that-did-not-exist",
        ),
        pytest.param(
            {"api.rst": by_hand("Tank", "Boiler")},
            ["/Boiler.m.drain"],
            id="described-under-the-class",
        ),
        pytest.param({"api.rst": by_hand("Vessel")}, [], id="no-description"),
    ],
)
def test_a_link_to_an_inherited_member_follows_the_code(tmp_path, edit, target):
    """``links`` only links, and ``lists`` has the inherited list; there and back."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   api\n   links\n   lists\n",
        "api": by_hand("Lid", "Mid", "Tank", "Vessel"),
        "links": "Links\n=====\n\n* :mat:meth:`Boiler.drain`\n",
        "lists": "Lists\n=====\n\n.. mat:autoclass:: Boiler\n   :members:\n",
    }
    code = {
        # Lid does not exist at first.
        "Boiler.m": "classdef Boiler < Tank & Lid\nend\n",
        "Tank.m": with_drain("Tank"),
        "Vessel.m": with_drain("Vessel"),
        "first/other.m": "function other\nend\n",
    }
    conf = "matlab_src_search_path = ['/first/', '/']\n"
    source = project(tmp_path, pages, conf, code)
    out = tmp_path / "out"
    run(source, out)
    before = {
        name: path.read_text(encoding="utf-8") if path.exists() else None
        for name in edit
        for path in [source / name]
    }
    for number, (files, leads) in enumerate(
        [(edit, target), (before, ["/Tank.m.drain"])]
    ):
        for name, content in files.items():
            if content is None:
                (source / name).unlink()
            else:
                (source / name).parent.mkdir(exist_ok=True)
                (source / name).write_text(content, encoding="utf-8")
        run(source, out)
        clean = tmp_path / f"clean{number}"
        run(source, clean)
        found = re.findall(r'href="\w+\.html#mat-([^"]*)"', text(out, "links.html"))
        assert found == leads
        for page in ("api.html", "links.html", "lists.html"):
            assert text(out, page) == text(clean, page)


def test_a_link_to_a_folder_shows_whether_its_namespace_has_another(tmp_path):
    """``links`` is not read again, and no toctree has it written again."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   api\n   links\n",
        "api": "API\n===\n\n.. mat:folder:: /one/+geom/\n",
        "links": "Links\n=====\n\n* :mat:folder:`/one/+geom/`\n* :any:`/one/+geom/`\n",
    }
    code = {
        "one/+geom/f.m": "function f\nend\n",
        "two/k.m": "function k\nend\n",
    }
    settings = "matlab_src_search_path = ['/one/', '/two/']\n"
    source = project(tmp_path, pages, settings, code)
    out = tmp_path / "out"
    run(source, out)
    assert text(out, "links.html").count('title="geom"') == 2
    second = source / "code" / "two" / "+geom"

    def add() -> None:
        second.mkdir()
        (second / "g.m").write_text("function g\nend\n", encoding="utf-8")

    def remove() -> None:
        (second / "g.m").unlink()
        second.rmdir()

    for number, (edit, title) in enumerate(((add, "/one/+geom/"), (remove, "geom"))):
        edit()
        read: list[str] = []
        run(source, out, before=on_read(read))
        assert "links" not in read
        clean = tmp_path / f"clean{number}"
        run(source, clean)
        assert text(out, "links.html").count(f'title="{title}"') == 2
        for page in ("index.html", "api.html", "links.html", "mat-folderindex.html"):
            assert text(out, page) == text(clean, page)


def test_chooser_pages_that_are_current_are_not_written_again(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    chooser = out / "mat" / "name" / "Helper.html"
    stamp = chooser.stat().st_mtime_ns
    run(source, out)
    assert chooser.stat().st_mtime_ns == stamp
    # The state file is gone: the next build writes the root page and the
    # chooser pages, also on a Sphinx that collects pages only then.
    (out / "mat" / "choosers.json").unlink()
    pages: list[str] = []
    run(source, out, before=on_page(pages))
    assert sorted(pages) == [
        "genindex",
        "index",
        "mat-folderindex",
        "mat/name/Helper",
        "search",
    ]
    assert marked(out) == STABLE


def test_a_state_file_that_is_no_json_is_the_modules(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    (out / "mat" / "choosers.json").write_text("{ cut sh", encoding="utf-8")
    _, warnings = run(source, out)
    assert warnings == ""
    assert json.loads(text(out, "mat/choosers.json"))["pages"] == 1


def callbacks_after(app: Sphinx) -> html_output.Callbacks:
    """Return new callbacks that went through reading for a built ``app``."""
    found = html_output.callbacks()
    found.outdated(app, app.env, set(), set(), set())
    found.updated(app, app.env)
    return found


def test_finished_without_collected_pages_keeps_them_when_current(tmp_path):
    """Sphinx before 8.2 collects no page in a build that writes none."""
    source = project(tmp_path)
    out = tmp_path / "out"
    app, _ = run(source, out)
    chooser = out / "mat" / "name" / "Helper.html"
    themed = chooser.read_text(encoding="utf-8")
    callbacks_after(app).finished(app, None)
    assert chooser.read_text(encoding="utf-8") == themed
    # Not current: plain pages, and no state file that calls them current.
    (out / "mat" / "choosers.json").unlink()
    found = callbacks_after(app)
    (out / "mat" / "choosers.json").unlink(missing_ok=True)
    found.finished(app, None)
    assert "<link" not in chooser.read_text(encoding="utf-8")
    assert not (out / "mat" / "choosers.json").exists()


def test_a_build_that_ends_with_an_exception_writes_nothing(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    app, _ = run(source, out, conf={"matlab_stable_urls": False})
    found = callbacks_after(app)
    app.config.matlab_stable_urls = True
    found.finished(app, RuntimeError("stop"))
    assert marked(out) == []


def test_page_context_works_out_the_addresses_when_needed(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    app, _ = run(source, out)
    found = html_output.callbacks()
    context = {
        "body": '<a class="headerlink" href="#mat-/a/helper.m">x</a>'
        '<a class="headerlink" href="#mat-/unknown.m">y</a>'
    }
    found.page_context(app, "sub/page", "page.html", context, None)
    assert context["body"] == (
        '<a class="headerlink" href="../mat/name/Helper.html">x</a>'
        '<a class="headerlink" href="#mat-/unknown.m">y</a>'
    )
    empty: dict[str, object] = {}
    found.page_context(app, "index", "page.html", empty, None)
    assert empty == {}


def test_a_parallel_build_writes_what_a_serial_build_writes(tmp_path):
    from sphinx.util.parallel import parallel_available

    if not parallel_available:  # pragma: no cover - Windows has no fork
        pytest.skip("needs fork")
    source = project(tmp_path)
    serial, parallel = tmp_path / "serial", tmp_path / "parallel"
    run(source, serial)
    run(source, parallel, parallel=2)
    assert files_of(parallel, STABLE) == files_of(serial, STABLE)
    assert files_of(parallel, ["api.html", "objects.inv"]) == files_of(
        serial, ["api.html", "objects.inv"]
    )


# --- Case twins ---------------------------------------------------------------

# Names and member references that differ only in case. `helper` is a name of
# two files, and its address that of the first; `Helper` is its twin.
TWIN_CODE = {
    "src/CaseDemo.m": "function CaseDemo\nend\n",
    "fork/casedemo.m": "function casedemo\nend\n",
    "a/helper.m": "function helper\nend\n",
    "b/helper.m": "function helper\nend\n",
    "c/Helper.m": "function Helper\nend\n",
    # A file without a MATLAB name: what is in its content has none either. A
    # function, which the page describes as a class by its :reference:.
    "geom/Circle-2.m": "function Circle\nend\n",
}
TWIN_PAGE = """\
Title
=====

.. mat:function:: /src/CaseDemo.m
.. mat:function:: /a/helper.m
.. mat:function:: /b/helper.m
.. mat:function:: /c/Helper.m
.. mat:class:: /geom/Circle-2.m
   :reference: /geom/Circle-2.m

   .. mat:attribute:: Area
   .. mat:method:: area

"""
TWIN_FILES = [
    "mat/name/CaseDemo.html",
    "mat/name/Helper.html",
    "mat/ref/geom/Circle-2.m.Area.html",
    "mat/ref/geom/Circle-2.m.html",
    "mat/name/casedemo.html",
    "mat/name/helper.html",
    "mat/ref/geom/Circle-2.m.area.html",
]


def twin_project(root: Path, *, fork: bool) -> Path:
    """Write the twins' project; ``fork`` adds ``fork/casedemo.m``."""
    page = TWIN_PAGE + ".. mat:function:: /fork/casedemo.m\n\n" * fork
    page += "* :mat:func:`helper`\n"
    conf = "suppress_warnings = ['mat.not_callable']\n"
    return project(root, {"index": page}, conf, code=TWIN_CODE)


@pytest.mark.parametrize("folds", [False, True], ids=["case-kept-apart", "folds"])
def test_case_twins_keep_their_addresses_or_share_one(tmp_path, monkeypatch, folds):
    """Case twins keep their exact names, unless the output folder folds case.

    Folding is simulated where the file system keeps case apart; keeping case
    apart cannot be simulated where it folds case, so that case is skipped.
    """
    if not folds and REAL_FOLDS_CASE(tmp_path, ""):  # pragma: no cover
        pytest.skip("the file system folds case")
    asked: list[str] = []

    def folds_case(_root: Path, folder: str, *_marker) -> bool:
        asked.append(folder)
        return folds

    monkeypatch.setattr(owned_files, "folds_case", folds_case)
    out = tmp_path / "out"
    run(twin_project(tmp_path / "one", fork=False), out)
    first = text(out, "mat/name/CaseDemo.html")
    assert "url=../../index.html#mat-/src/CaseDemo.m" in first
    # What the module logs, at each level; Sphinx shows VERBOSE with -v.
    records = logging.handlers.BufferingHandler(100)
    logger = logging.getLogger(f"sphinx.{html_output.__name__}")
    monkeypatch.setattr(logger, "handlers", [records])
    source = twin_project(tmp_path / "two", fork=True)
    asked.clear()
    _, warnings = run(source, out)
    logged = [(record.levelno, record.getMessage()) for record in records.buffer]
    assert warnings == ""
    # Each folder of twins is asked once a build, the domain's links included.
    assert sorted(asked) == ["mat/name", "mat/ref/geom"]
    written = [
        path for path in marked(out) if path.startswith(("mat/name/", "mat/ref/g"))
    ]
    assert sorted(written) == sorted(TWIN_FILES[:4] if folds else TWIN_FILES)
    links = headerlinks(out, "index.html")
    message = (
        "[sphinxcontrib-matlabdomain] case twins share one stable address, as the "
        "output folder takes names that differ only in case as one: "
        "mat/name/CaseDemo.html (CaseDemo, casedemo); mat/name/Helper.html "
        "(Helper, helper); mat/ref/geom/Circle-2.m.Area.html "
        "(/geom/Circle-2.m.Area, /geom/Circle-2.m.area)"
    )
    # The names that share a chooser page have no items of their own.
    area = "Area" if folds else "area"
    assert inventory(out) == [
        "/a/helper.m mat:function 1 mat/ref/a/helper.m.html helper",
        "/b/helper.m mat:function 1 mat/ref/b/helper.m.html -",
        "/c/Helper.m mat:function 1 mat/ref/c/Helper.m.html Helper",
        "/fork/casedemo.m mat:function 1 mat/ref/fork/casedemo.m.html casedemo",
        "/geom/Circle-2.m mat:class 1 mat/ref/geom/Circle-2.m.html -",
        "/geom/Circle-2.m.Area mat:attribute 1 mat/ref/geom/Circle-2.m.Area.html -",
        f"/geom/Circle-2.m.area mat:method 1 mat/ref/geom/Circle-2.m.{area}.html -",
        "/src/CaseDemo.m mat:function 1 mat/ref/src/CaseDemo.m.html CaseDemo",
    ]
    if not folds:
        # The address of CaseDemo is as it was before casedemo came.
        assert text(out, "mat/name/CaseDemo.html") == first
        assert "url=../../index.html#mat-/fork/casedemo.m" in text(
            out, "mat/name/casedemo.html"
        )
        assert "mat/name/casedemo.html" in links
        assert logged == []
        assert REAL_FOLDS_CASE(tmp_path, "") is False
        return
    chooser = text(out, "mat/name/CaseDemo.html")
    assert "<title>CaseDemo, casedemo" in chooser
    assert (
        'Several objects are named <code class="docutils literal notranslate">'
        '<span class="pre">CaseDemo</span></code> or <code class="docutils '
        'literal notranslate"><span class="pre">casedemo</span></code>:'
    ) in chooser
    assert 'href="../../index.html#mat-/fork/casedemo.m"' in chooser
    member = text(out, "mat/ref/geom/Circle-2.m.Area.html")
    assert "Several objects have the reference" in member
    assert 'href="../../../index.html#mat-/geom/Circle-2.m.area"' in member
    assert links.count("mat/name/CaseDemo.html") == 2
    assert "mat/ref/geom/Circle-2.m.Area.html" in links
    assert '"/geom/Circle-2.m.area": "/geom/Circle-2.m.Area"' in text(
        out, "mat/refs.js"
    )
    assert 'href="mat/name/Helper.html"' in text(out, "index.html")
    assert logged == [(VERBOSE, message)]
    # A clean build, in parallel where it can be, writes the same.
    clean = tmp_path / "clean"
    from sphinx.util.parallel import parallel_available

    run(source, clean, parallel=2 if parallel_available else 0)
    assert marked(out) == marked(clean)
    assert files_of(out, marked(out)) == files_of(clean, marked(clean))


# --- The inventory ------------------------------------------------------------


NAMESPACE_CODE = {
    "a.m": "function a\nend\n",
    "x/+a/m.m": "function m\nend\n",
    "y/+a/m.m": "function m\nend\n",
}


def test_a_name_address_is_that_of_the_file_the_search_path_chooses(tmp_path):
    """An object without a file of the same name keeps the address of its page."""
    pages = {
        "index": (
            "Title\n=====\n\n.. mat:function:: a.m\n   :reference: a.m\n\n"
            ".. mat:function:: /x/+a/m.m\n"
            ".. mat:function:: /y/+a/m.m\n"
        )
    }
    source = project(tmp_path, pages, code=NAMESPACE_CODE)
    out = tmp_path / "out"
    run(source, out)
    assert inventory(out) == [
        "/x/+a/m.m mat:function 1 mat/ref/x/%2Ba/m.m.html a.m",
        "/y/+a/m.m mat:function 1 mat/ref/y/%2Ba/m.m.html -",
        "a.m mat:function 1 index.html#mat-$ -",
    ]
    target = "url=../../index.html#mat-/x/+a/m.m"
    assert target in text(out, "mat/name/a.m.html").replace("%2B", "+")


def test_an_address_that_could_not_be_written_keeps_the_page_address(
    tmp_path, monkeypatch
):
    source = project(tmp_path)
    out = tmp_path / "out"
    write = owned_files.write_if_changed

    def failing(path: Path, data, marker=None):
        if path.name == "scale.m.html":
            raise OSError(28, "No space left on device")
        return write(path, data, marker)

    monkeypatch.setattr(owned_files, "write_if_changed", failing)
    _, warnings = run(source, out)
    failed = (out / "mat/ref/tools/scale.m.html").as_posix()
    assert warnings.splitlines() == [
        f"WARNING: [sphinxcontrib-matlabdomain] cannot write {failed}: "
        "No space left on device [mat.stable_url]"
    ]
    assert "/tools/scale.m mat:function 1 api.html#mat-$ scale" in inventory(out)


def test_a_chooser_page_that_could_not_be_renamed_gives_a_warning(
    tmp_path, monkeypatch
):
    source = project(tmp_path)
    out = tmp_path / "out"

    def rename_case(root, paths, marker=None):
        return CaseRenames(failed=(("mat/name/Helper.html", "Access is denied"),))

    monkeypatch.setattr(owned_files, "rename_case", rename_case)
    _, warnings = run(source, out)
    assert warnings.splitlines() == [
        "WARNING: [sphinxcontrib-matlabdomain] cannot write "
        f"{(out / 'mat/name/Helper.html').as_posix()}: Access is denied "
        "[mat.stable_url]"
    ]


def test_a_script_that_cannot_be_written_gives_a_warning(tmp_path, monkeypatch):
    source = project(tmp_path)
    out = tmp_path / "out"

    def failing(path: Path, data, marker=None):
        raise OSError("disk gone")

    monkeypatch.setattr(owned_files, "write_if_changed", failing)
    _, warnings = run(source, out)
    assert (
        "WARNING: [sphinxcontrib-matlabdomain] cannot write "
        f"{(out / '_static/mat_urls.js').as_posix()}: disk gone [mat.stable_url]"
    ) in warnings.splitlines()


@pytest.mark.parametrize("kind", ["missing", "link"])
def test_an_inventory_that_is_missing_or_a_link_is_left(tmp_path, kind):
    source = project(tmp_path)
    out = tmp_path / "out"
    app, _ = run(source, out)
    inventory_path = out / "objects.inv"
    elsewhere = tmp_path / "elsewhere.inv"
    elsewhere.write_bytes(inventory_path.read_bytes().replace(b"mat/ref", b"x"))
    inventory_path.unlink()
    if kind == "link":
        if not hasattr(os, "symlink"):  # pragma: no cover
            pytest.skip("no links")
        try:
            inventory_path.symlink_to(elsewhere)
        except OSError:  # pragma: no cover - Windows without the right
            pytest.skip("needs the right to make a symbolic link")
    before = elsewhere.read_bytes()
    callbacks_after(app).finished(app, None)
    assert elsewhere.read_bytes() == before
    assert inventory_path.exists() is (kind == "link")


# --- Files in the way ---------------------------------------------------------


def in_the_way(path: Path) -> str:
    return (
        f"matlab_stable_urls: '{path.as_posix()}' is in the way of a file of the "
        "stable addresses, and the build does not overwrite a file it did not "
        "write. Remove or rename it (html_extra_path or html_static_path may copy "
        "it there), or set matlab_stable_urls = False."
    )


@pytest.mark.parametrize(
    ("path", "content"),
    [
        pytest.param("mat", "a file", id="mat-is-a-file"),
        pytest.param("_static/mat_urls.js", "mine", id="script"),
        pytest.param("mat/refs.js", "mine", id="refs"),
        pytest.param("mat/choosers.json", "{}", id="state"),
        pytest.param("mat/refs.js/x", "mine", id="refs-is-a-folder"),
        pytest.param("mat/ref/tools/scale.m.html", "mine", id="address-at-updated"),
        pytest.param("mat/ref", "mine", id="file-where-a-folder-goes"),
        pytest.param("mat/name/Helper.html/x", "mine", id="chooser-at-collect"),
        pytest.param("static:mat_urls.js", "mine", id="script-of-html-static-path"),
    ],
)
def test_a_file_in_the_way_is_an_error_and_nothing_is_written_over(
    tmp_path, path, content
):
    """A file in the way stops the build, wherever it is found.

    ``static:`` puts the file in a folder of ``html_static_path``, which
    Sphinx copies over the script after the pages: the last check finds it.
    """
    static = path.startswith("static:")
    source = project(tmp_path, conf="html_static_path = ['_static']\n" * static)
    out = tmp_path / "out"
    target = source / "_static" / path[7:] if static else out / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    blocker = out / ("_static/mat_urls.js" if static else path.removesuffix("/x"))
    with pytest.raises(ConfigError) as error:
        run(source, out)
    assert str(error.value) == in_the_way(blocker)
    assert target.read_text(encoding="utf-8") == content


def test_a_folder_in_the_way_of_a_plain_chooser_page_is_an_error(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    target = out / "mat" / "name" / "Helper.html" / "x"
    target.parent.mkdir(parents=True)
    target.write_text("mine", encoding="utf-8")
    with pytest.raises(ConfigError) as error:
        run(source, out, "dirhtml")
    assert str(error.value) == in_the_way(out / "mat/name/Helper.html")
    assert target.read_text(encoding="utf-8") == "mine"


@pytest.mark.parametrize(
    ("builder", "conf"),
    [
        pytest.param("html", {}, id="html"),
        pytest.param("html", {"matlab_stable_urls": False}, id="html-off"),
        pytest.param("singlehtml", {}, id="singlehtml"),
    ],
)
@pytest.mark.parametrize("folder", [False, True])
def test_a_404_page_of_the_project_stays(tmp_path, folder, builder, conf):
    source = project(tmp_path)
    out = tmp_path / "out"
    own = out / "404.html" / "index.html" if folder else out / "404.html"
    own.parent.mkdir(parents=True)
    own.write_text("<p>own</p>", encoding="utf-8")
    _, warnings = run(source, out, builder, conf)
    assert warnings == ""
    assert own.read_text(encoding="utf-8") == "<p>own</p>"


@NEEDS_LINK
def test_a_404_page_that_is_a_link_stays_and_is_not_opened(tmp_path):
    source = project(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    outside = tmp_path / "outside.html"
    outside.write_text("<!-- sphinxcontrib-matlabdomain stable address -->x")
    link(out / "404.html", outside)
    _, warnings = run(source, out)
    assert warnings == ""
    assert outside.read_text() == "<!-- sphinxcontrib-matlabdomain stable address -->x"
    assert (out / "404.html").is_symlink()
    run(source, out, conf={"matlab_stable_urls": False})
    assert (out / "404.html").is_symlink()
    assert outside.exists()


# --- Clearing and links -------------------------------------------------------


def test_stale_files_and_empty_folders_are_cleared_before_the_build_writes(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(owned_files, "folds_case", REAL_FOLDS_CASE)
    source = project(tmp_path)
    run(source, tmp_path / "clean")
    stable = marked(tmp_path / "clean")
    out = tmp_path / "out"
    stale = out / "mat" / "ref" / "tools" / "scale.m.html" / "old.html"
    stale.parent.mkdir(parents=True)
    stale.write_text("<!-- sphinxcontrib-matlabdomain stable address -->")
    (out / "mat" / "ref" / "EMPTY" / "deeper").mkdir(parents=True)
    kept = out / "mat" / "ref" / "kept" / "mine.html"
    kept.parent.mkdir(parents=True)
    kept.write_text("mine")
    # Chooser pages of an earlier version, of a name that two files share and of
    # one that finds nothing now.
    for name in ("helper", "check"):
        shared = out / "mat" / "name" / f"{name}.html"
        shared.parent.mkdir(exist_ok=True)
        shared.write_text("<!-- sphinxcontrib-matlabdomain stable address -->old")
    # A file of the module where this build needs the folder c/.
    (out / "mat" / "ref" / "c").write_text(
        "<!-- sphinxcontrib-matlabdomain stable address -->"
    )
    # The probe of owned_files.folds_case that a killed build left, and the
    # probes of a build that another process holds open, as on Windows: the
    # build clears the rest, and the next build takes them.
    with pytest.MonkeyPatch.context() as patch:
        leave_probe(patch)
        owned_files.folds_case(out, "mat/ref", html_output.MARKER)
        (probe,) = (out / "mat" / "ref").glob(".Case-*")
        _, warnings = run(source, out)
    assert warnings == ""
    assert probe.exists()
    assert not stale.exists()
    _, warnings = run(source, out)
    assert warnings == ""
    assert marked(out) == stable
    assert not (out / "mat" / "name" / "check.html").exists()
    assert files_of(out, stable) == files_of(tmp_path / "clean", stable)
    assert not probe.exists()
    assert not (out / "mat" / "ref" / "EMPTY").exists()
    assert kept.read_text() == "mine"
    # A second build that writes no page clears too: Sphinx before 8.2
    # collects no page then, and the clearing does not wait for it.
    stale.parent.with_name("OLD").mkdir()
    stale.parent.with_name("OLD").joinpath("old.html").write_text(
        "<!-- sphinxcontrib-matlabdomain stable address -->"
    )
    pages: list[str] = []
    run(source, out, before=on_page(pages))
    assert [page for page in pages if page in ("index", "api")] == []
    assert marked(out) == stable
    assert not stale.parent.with_name("OLD").exists()


@pytest.mark.parametrize("kind", LINK_KINDS)
def test_a_link_below_mat_to_an_outside_folder_is_left(tmp_path, kind):
    source = project(tmp_path)
    out = tmp_path / "out"
    run(source, out)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "old.html").write_text(
        "<!-- sphinxcontrib-matlabdomain stable address -->"
    )
    link(out / "mat" / "linked", outside, kind)
    run(source, out)
    assert (outside / "old.html").exists()
    run(source, out, conf={"matlab_stable_urls": False})
    assert (outside / "old.html").exists()
    assert os.path.lexists(out / "mat" / "linked")


@pytest.mark.parametrize("kind", LINK_KINDS)
@pytest.mark.parametrize(
    "place", ["mat", "_static", "mat/ref/tools", "mat/ref/tools/scale.m.html"]
)
def test_a_link_on_the_way_of_a_file_is_in_the_way(tmp_path, kind, place):
    source = project(tmp_path)
    out = tmp_path / "out"
    outside = tmp_path / "outside"
    outside.mkdir()
    (out / place).parent.mkdir(parents=True, exist_ok=True)
    link(out / place, outside, kind)
    with pytest.raises(ConfigError) as error:
        run(source, out)
    assert str(error.value) == in_the_way(out / place)
    assert list(outside.iterdir()) == []
    assert not (out / "api.html").exists()


@pytest.mark.parametrize("kind", LINK_KINDS)
def test_mat_as_a_link_is_not_walked_without_stable_addresses(tmp_path, kind):
    source = project(tmp_path)
    out = tmp_path / "out"
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "old.html").write_text(
        "<!-- sphinxcontrib-matlabdomain stable address -->"
    )
    out.mkdir()
    link(out / "mat", outside, kind)
    run(source, out, conf={"matlab_stable_urls": False})
    assert (outside / "old.html").exists()


# --- API pages that are gone --------------------------------------------------


MARKED_PAGE = ".. Generated by scmd apidoc.\n\nGlobal\n======\n"


@pytest.mark.parametrize(
    ("setting", "removed", "copy", "set_later"),
    [
        pytest.param("api", True, "global.rst.txt", False, id="below"),
        pytest.param(
            ".", True, "global.rst.txt", False, id="the-sphinx-source-directory"
        ),
        pytest.param(None, False, "global.rst.txt", False, id="none"),
        pytest.param("../elsewhere", False, "global.rst.txt", False, id="outside"),
        pytest.param("api", True, "global.rst", False, id="source-link-suffix-rst"),
        pytest.param("api", True, "global.rst.txt", True, id="set-later"),
    ],
)
def test_the_html_of_an_api_page_that_is_gone_is_removed(
    tmp_path, setting, removed, copy, set_later
):
    """With ``set_later``, the build that first has the setting reads no page."""
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n   :glob:\n\n   api/*\n",
        "api/global": MARKED_PAGE,
        "api/own": "Own\n===\n",
        "api/taken": MARKED_PAGE,
    }
    source = project(tmp_path, pages)
    out = tmp_path / "out"
    conf = {"html_sourcelink_suffix": ".rst" if copy == "global.rst" else ".txt"}
    if set_later:
        run(source, out, conf=conf)
    read: list[str] = []
    run(
        source,
        out,
        conf=conf,
        before=lambda app: (api(setting)(app), on_read(read)(app)),
    )
    assert (read == []) is set_later
    # The pages are known now: the same build again has nothing to write.
    wrote: list[str] = []
    run(
        source,
        out,
        conf=conf,
        before=lambda app: (api(setting)(app), on_page(wrote)(app)),
    )
    assert "index" not in wrote
    assert (out / "api" / "global.html").exists()
    assert (out / "_sources" / "api" / copy).exists()
    (source / "api" / "global.rst").unlink()
    (source / "api" / "own.rst").unlink()
    # A person took this page over: it stays a document, and its HTML stays.
    (source / "api" / "taken.rst").write_text("Taken\n=====\n", encoding="utf-8")
    run(source, out, conf=conf, before=api(setting))
    assert (out / "api" / "global.html").exists() is not removed
    assert (out / "_sources" / "api" / copy).exists() is not removed
    assert (out / "api" / "own.html").exists()
    assert (out / "api" / "taken.html").exists()


def test_the_folders_an_api_page_leaves_empty_are_removed(tmp_path):
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n   :glob:\n\n   api/*/*\n",
        "api/deep/global": MARKED_PAGE,
    }
    source = project(tmp_path, pages)
    out = tmp_path / "out"
    run(source, out, "dirhtml", before=api("api"))
    assert (out / "api" / "deep" / "global" / "index.html").exists()
    (source / "api" / "deep" / "global.rst").unlink()
    run(source, out, "dirhtml", before=api("api"))
    assert not (out / "api").exists()
    assert not (out / "_sources" / "api").exists()


@NEEDS_LINK
def test_the_html_of_an_api_page_reached_through_a_link_stays(tmp_path):
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n   :glob:\n\n   api/*\n",
        "api/global": MARKED_PAGE,
    }
    source = project(tmp_path, pages)
    out = tmp_path / "out"
    run(source, out, before=api("api"))
    outside = tmp_path / "outside"
    (out / "api").rename(outside)
    link(out / "api", outside)
    (source / "api" / "global.rst").unlink()
    run(source, out, before=api("api"))
    assert (outside / "global.html").exists()


# --- The script ---------------------------------------------------------------


def test_the_script_has_the_marker_and_the_link_suffix():
    script = html_output._script("/")
    assert script.splitlines()[0] == "/* sphinxcontrib-matlabdomain stable address */"
    assert 'var suffix = "/";' in script
    assert "sphinxcontrib-matlabdomain-home" in script
    assert "@" not in script.replace("@HOME@", "")


def test_two_setups_share_nothing():
    first, second = html_output.callbacks(), html_output.callbacks()
    assert first.updated is not second.updated
    one, other = cast(MethodType, first.updated), cast(MethodType, second.updated)
    assert one.__self__ is cast(MethodType, first.finished).__self__
    assert one.__self__ is not other.__self__


def test_no_module_level_state():
    module = sys.modules["sphinxcontrib.matlab.html_output"]
    mutable = [
        name
        for name, value in vars(module).items()
        if isinstance(value, (dict, list, set)) and not name.startswith("__")
    ]
    assert mutable == []
