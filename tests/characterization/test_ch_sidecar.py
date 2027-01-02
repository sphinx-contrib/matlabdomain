"""CH-SIDECAR: sidecar docs.

The fixture ``sidecar-basic`` has its project root ``src/`` inside the Sphinx
source directory, ``.md`` and ``.rst`` sidecar docs beside a function
(``util/``), in a namespace (``+demo/``) and with an image, a data file and
links (``media/``); each scenario builds ``index`` and only the pages it is
about, through ``exclude_patterns``. ``sidecar-include`` has sidecar docs that
include files (``.. include::``, ``{eval-rst}`` with ``.. include::``, MyST's
``{include}``), with an unknown role on known lines, to show where the
warnings are reported.
"""

from collections.abc import Mapping
from importlib.metadata import version
from pathlib import Path

import pytest

from characterization.charsnap import Build, build, copy_project, scenario, tree_files

#: The release of myst-parser, as numbers.
MYST = tuple(int(part) for part in version("myst-parser").split(".")[:2])

#: The pages of ``sidecar-basic`` besides ``index``.
BASIC_PAGES = ("api", "roles", "demo", "warn", "media")
#: The pages of ``sidecar-include`` besides ``index``.
INCLUDE_PAGES = ("rst-include", "eval-rst-include", "myst-include")


def _build(
    fixture: str,
    all_pages: tuple[str, ...],
    tmp_path: Path,
    pages: tuple[str, ...],
    conf: Mapping[str, object] | None = None,
) -> Build:
    """Build ``fixture`` with ``index`` and ``pages`` only, with ``-n``.

    The other pages are in ``exclude_patterns``.
    """
    src = copy_project(fixture, tmp_path)
    others = [f"{name}.rst" for name in all_pages if name not in pages]
    return build(
        src,
        tmp_path,
        conf={"exclude_patterns": others, **(conf or {})},
        nitpicky=True,
        pages=pages,
    )


def _basic(
    tmp_path: Path, *pages: str, conf: Mapping[str, object] | None = None
) -> Build:
    """Build ``sidecar-basic`` with ``index`` and ``pages``."""
    return _build("sidecar-basic", BASIC_PAGES, tmp_path, pages, conf)


def _include(tmp_path: Path, page: str) -> Build:
    """Build ``sidecar-include`` with ``index`` and ``page``."""
    return _build("sidecar-include", INCLUDE_PAGES, tmp_path, (page,))


@scenario(
    "CH-SIDECAR-01",
    fixture="sidecar-basic",
    intent="an .rst sidecar doc beside a function, rendered by mat:autosidecar "
    "after mat:autofolder (which lists nothing) and mat:autofunction; "
    ":mat:sidecar: from another page by path reference (title as text) and "
    "with text links to the page, by file name only, through :mat:obj: and "
    ":ref: to its section warn under -n; no inventory entry for it",
    defects=("CHF-17",),
)
def test_ch_sidecar_01_rst_sidecar(tmp_path, snapshot):
    """A reST sidecar doc on one page, and roles to it on another.

    ``api.rst`` documents ``util/`` and ``scale`` and renders
    ``util/notes.rst``; ``roles.rst`` links to it.
    """
    result = _basic(tmp_path, "api", "roles")
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-SIDECAR-02",
    fixture="sidecar-basic",
    intent="a Markdown sidecar doc in a namespace folder: MyST roles "
    "{mat:func} by name and by path, {mat:sidecar} to itself (a link to its "
    "section), an {eval-rst} block with reST roles, an undocumented name "
    "warned at its sidecar line, under -n",
)
def test_ch_sidecar_02_markdown_sidecar(tmp_path, snapshot):
    """``demo.rst`` documents ``demo.run`` and renders ``+demo/guide.md``."""
    result = _basic(tmp_path, "demo")
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-SIDECAR-03",
    fixture="sidecar-include",
    intent="an .rst sidecar doc with .. include::: an unknown role before "
    "the include, one in the included file and one after the include are "
    "each reported at their own file and line (inc.rst:3, guide.rst:8)",
    defects=("LOC-1",),
)
def test_ch_sidecar_03_rst_include(tmp_path, snapshot):
    """Unknown roles before, in and after an include of a reST sidecar doc.

    ``guide/guide.rst`` has an unknown role on line 4, includes ``inc.rst``
    (one on its line 3) and has one on line 8.
    """
    result = _include(tmp_path, "rst-include")
    snapshot({**result.pages(), "warnings.txt": result.warnings()})


@scenario(
    "CH-SIDECAR-04",
    fixture="sidecar-include",
    intent="a Markdown sidecar doc with an {eval-rst} block that has .. "
    "include::: unknown roles before, in and after the block, in the "
    "included file and after the include are each reported at their own "
    "file and line",
    defects=("LOC-2",),
)
def test_ch_sidecar_04_eval_rst_include(tmp_path, snapshot):
    """Unknown roles around and in an ``{eval-rst}`` block that includes a file.

    ``guide/mdguide.md`` has unknown roles on lines 3, 6, 10 and 13; the
    block (lines 5 to 11) includes ``inc.rst`` (one on its line 3).
    """
    result = _include(tmp_path, "eval-rst-include")
    snapshot({**result.pages(), "warnings.txt": result.warnings()})


@scenario(
    "CH-SIDECAR-05",
    fixture="sidecar-include",
    intent="a Markdown sidecar doc with MyST's {include} of a .md file: the "
    "MyST unknown-role warning in the included file names part.md and its "
    "line 3; those before and after are at their lines",
    defects=("LOC-3",),
    note="before myst-parser 5.2 the line in part.md is one too high (MyST #1165)",
)
@pytest.mark.skipif(
    MYST < (5, 2),
    reason="the snapshot is of myst-parser 5.2 and later (MyST #1165)",
)
def test_ch_sidecar_05_myst_include(tmp_path, snapshot):
    """Unknown roles around and in a file included with MyST's ``{include}``.

    ``guide/mdinc.md`` has unknown roles on lines 3 and 8, and ``{include}``
    of ``part.md`` (one on its line 3) on line 5.
    """
    result = _include(tmp_path, "myst-include")
    snapshot({**result.pages(), "warnings.txt": result.warnings()})


@scenario(
    "CH-SIDECAR-06",
    fixture="sidecar-basic",
    intent="mat.sidecar: a sidecar doc without a heading (file name as "
    "title), mat:autosidecar of a missing file, a code file and a MATLAB "
    "name; with matlab_src_sidecar_suffixes = [] the files below the root "
    "become Sphinx documents outside any toctree, every mat:autosidecar "
    "warns and :mat:sidecar: does not resolve",
)
def test_ch_sidecar_06_sidecar_warnings(tmp_path, snapshot):
    """``warn.rst`` renders four references.

    Built with the suffixes configured and with ``[]`` (with ``api`` and
    ``roles`` too).
    """
    files = {}
    for case, conf in (("configured", None), ("not-configured", [])):
        pages = ("api", "roles", "warn")
        extra = {} if conf is None else {"matlab_src_sidecar_suffixes": conf}
        result = _basic(tmp_path / case, *pages, conf=extra)
        shown = ["warn"] if conf is None else ["api", "roles", "warn"]
        for name in shown:
            files[f"{case}/pages/{name}.txt"] = result.pages()[f"pages/{name}.txt"]
        files[f"{case}/output.txt"] = result.output_files("**/*.html")
        files[f"{case}/warnings.txt"] = result.warnings()
    snapshot(files)


@scenario(
    "CH-SIDECAR-07",
    fixture="sidecar-basic",
    intent="images, a figure, a download and links (to a sidecar doc, a code "
    "file, a data file, a missing file) in an .rst and an .md sidecar doc "
    "resolve from the sidecar's folder; a missing image is reported at the "
    "sidecar's line, a missing .rst link target is silent",
    defects=("CHF-35",),
)
def test_ch_sidecar_07_paths_and_links(tmp_path, snapshot):
    """Images, a download and links in a reST and a Markdown sidecar doc.

    ``media.rst`` renders ``media/tour.rst`` and ``media/walk.md``;
    ``api.rst`` renders ``util/notes.rst``, the target of a link.
    """
    result = _basic(tmp_path, "api", "media")
    snapshot(
        {
            # myst-parser before 5 leaves a link it cannot resolve with refid.
            "pages/media.txt": result.pages()["pages/media.txt"].replace(
                '<reference refid="gone.md">', '<reference refuri="gone.md">'
            ),
            "output.txt": result.output_files("_images/*")
            + result.output_files("_downloads/**/*"),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-SIDECAR-08",
    fixture="sidecar-links",
    intent="matlab-api-check's sidecar-links rule on a sidecar doc that "
    "includes a file: a missing link target and a missing image in the "
    "included file are reported at the included file's path and line; the "
    "html build's own warnings for comparison",
    defects=("E2E-F5",),
)
def test_ch_sidecar_08_links_in_an_included_file(tmp_path, snapshot):
    """A sidecar doc that includes a file, built with the API check and html.

    ``guide/guide.rst`` has a missing link (line 4), includes
    ``parts/part.txt`` (line 6) and shows a missing image (line 8);
    ``part.txt`` has a missing link (line 5) and a missing image (line 7).
    """
    files = {}
    for builder, case in (("matlab-api-check", "api-check"), ("html", "html")):
        src = copy_project("sidecar-links", tmp_path / case)
        result = build(src, tmp_path / case, builder=builder, pages=())
        files[f"{case}/exit.txt"] = f"{result.exit}\n"
        files[f"{case}/warnings.txt"] = result.warnings()
        if builder != "html":
            report = tree_files(result.outdir)["files/api-check.txt"]
            files[f"{case}/files/api-check.txt"] = result.norm(report)
    snapshot(files)
