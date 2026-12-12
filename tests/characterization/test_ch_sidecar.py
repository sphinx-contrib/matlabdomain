"""CH-SIDECAR: sidecar docs.

The fixture ``sidecar-basic`` has its project root ``src/`` inside the Sphinx
source folder, ``.md`` and ``.rst`` sidecar docs beside a function
(``util/``), in a namespace (``+demo/``) and with an image, a data file and
links (``media/``); each scenario builds ``index`` and only the pages it is
about, through ``exclude_patterns``. ``sidecar-include`` has sidecar docs that
include files (``.. include::``, ``{eval-rst}`` with ``.. include::``, MyST's
``{include}``), with an unknown role on known lines, to show where the
warnings are reported.
"""

from characterization.charsnap import build, copy_project, scenario, tree_files

#: The pages of ``sidecar-basic`` besides ``index``.
BASIC_PAGES = ("api", "roles", "demo", "warn", "media")
#: The pages of ``sidecar-include`` besides ``index``.
INCLUDE_PAGES = ("rst-include", "eval-rst-include", "myst-include")


def _build(fixture, all_pages, tmp_path, pages, conf=None, nitpicky=True):
    """Build ``fixture`` with ``index`` and ``pages`` only (the others in
    ``exclude_patterns``), ``-n`` by default.
    """
    src = copy_project(fixture, tmp_path)
    others = [f"{name}.rst" for name in all_pages if name not in pages]
    return build(
        src,
        tmp_path,
        conf={"exclude_patterns": others, **(conf or {})},
        nitpicky=nitpicky,
        pages=list(pages),
    )


def _basic(tmp_path, *pages, conf=None):
    return _build("sidecar-basic", BASIC_PAGES, tmp_path, pages, conf)


def _include(tmp_path, page):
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
    """``api.rst`` documents ``util/`` and ``scale`` and renders
    ``util/notes.rst``; ``roles.rst`` links to it.
    """
    result = _basic(tmp_path, "api", "roles")
    assert result.exception is None
    snapshot(
        {
            **result.pages(["api", "roles"]),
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
    assert result.exception is None
    snapshot(
        {
            **result.pages(["demo"]),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-SIDECAR-03",
    fixture="sidecar-include",
    intent="an .rst sidecar doc with .. include::: an unknown role before "
    "the include is at its line, one in the included file (inc.rst:3) and "
    "one after the include (line 8) are reported at later lines of the "
    "sidecar doc",
    defects=("LOC-1",),
)
def test_ch_sidecar_03_rst_include(tmp_path, snapshot):
    """``guide/guide.rst`` has an unknown role on line 4, includes
    ``inc.rst`` (one on its line 3) and has one on line 8.
    """
    result = _include(tmp_path, "rst-include")
    assert result.exception is None
    snapshot({**result.pages(["rst-include"]), "warnings.txt": result.warnings()})


@scenario(
    "CH-SIDECAR-04",
    fixture="sidecar-include",
    intent="a Markdown sidecar doc with an {eval-rst} block that has .. "
    "include::: unknown roles before, in and after the block are at their "
    "lines; one in the included file and one after the include are reported "
    "at later lines of the sidecar doc",
    defects=("LOC-2",),
)
def test_ch_sidecar_04_eval_rst_include(tmp_path, snapshot):
    """``guide/mdguide.md``: unknown roles on lines 3, 6, 10 and 13, the
    block (lines 5 to 11) includes ``inc.rst`` (one on its line 3).
    """
    result = _include(tmp_path, "eval-rst-include")
    assert result.exception is None
    snapshot({**result.pages(["eval-rst-include"]), "warnings.txt": result.warnings()})


@scenario(
    "CH-SIDECAR-05",
    fixture="sidecar-include",
    intent="a Markdown sidecar doc with MyST's {include} of a .md file: the "
    "MyST unknown-role warning in the included file (part.md:3) names the "
    "sidecar doc and line 4; those before and after are at their lines",
    defects=("LOC-3",),
    note="myst-parser 5.1.0: the line is also +1 (MyST #1165)",
)
def test_ch_sidecar_05_myst_include(tmp_path, snapshot):
    """``guide/mdinc.md``: unknown roles on lines 3 and 8, ``{include}`` of
    ``part.md`` (one on its line 3) on line 5.
    """
    result = _include(tmp_path, "myst-include")
    assert result.exception is None
    snapshot({**result.pages(["myst-include"]), "warnings.txt": result.warnings()})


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
    """``warn.rst`` renders four references; built with the suffixes
    configured and with ``[]`` (with ``api`` and ``roles`` too).
    """
    files = {}
    for case, conf in (("configured", None), ("not-configured", [])):
        pages = ("api", "roles", "warn")
        extra = {} if conf is None else {"matlab_src_sidecar_suffixes": conf}
        result = _basic(tmp_path / case, *pages, conf=extra)
        assert result.exception is None
        shown = ["warn"] if conf is None else ["api", "roles", "warn"]
        for name in shown:
            files[f"{case}/pages/{name}.txt"] = result.pages([name])[
                f"pages/{name}.txt"
            ]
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
    """``media.rst`` renders ``media/tour.rst`` and ``media/walk.md``;
    ``api.rst`` renders ``util/notes.rst``, the target of a link.
    """
    result = _basic(tmp_path, "api", "media")
    assert result.exception is None
    snapshot(
        {
            **result.pages(["media"]),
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
    "included file are reported with the sidecar's path and the included "
    "file's line; the html build's own warnings for comparison",
    defects=("E2E-F5",),
)
def test_ch_sidecar_08_links_in_an_included_file(tmp_path, snapshot):
    """``guide/guide.rst`` has a missing link (line 4), includes
    ``parts/part.txt`` (line 6) and shows a missing image (line 8);
    ``part.txt`` has a missing link (line 5) and a missing image (line 7).
    Built with ``matlab-api-check`` and with ``html``.
    """
    files = {}
    for builder in ("matlab-api-check", "html"):
        case = "api-check" if builder != "html" else "html"
        src = copy_project("sidecar-links", tmp_path / case)
        result = build(src, tmp_path / case, builder=builder, pages=())
        assert result.exception is None
        files[f"{case}/exit.txt"] = f"{result.exit}\n"
        files[f"{case}/warnings.txt"] = result.warnings()
        if builder != "html":
            report = tree_files(result.outdir)["files/api-check.txt"]
            files[f"{case}/files/api-check.txt"] = result.norm(report)
    snapshot(files)
