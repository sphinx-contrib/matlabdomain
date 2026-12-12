"""CH-INCR: incremental and parallel builds.

The fixture ``incr-project`` keeps the Sphinx source folder (``docs/``) and
the project root (``code/``) apart, so adding a sidecar doc does not change
``exclude_patterns``. Its pages: ``lib`` (``mat:autofolder:: lib/`` with
``:members:``), ``tools`` (``scale`` by name), ``shape`` (a class with a
property default), ``notes`` (a hand-written ``mat:autosidecar`` of
``old/notes.rst``) and ``links`` (roles to all of them, and to ``gamma``,
which the project does not have at first).

Each scenario builds the project (``clean/``), edits it and builds again
into the same output and doctree folders (``incremental/``: the docnames
re-read in ``read.txt``), and builds the edited project in fresh folders.
The test asserts that the incremental build gives the same pages (resolved
doctrees), inventory, HTML files and list of output files as that clean
build; where they differ the clean build is snapshotted too
(``edited-clean/``).

As in ``tests/test_incremental_equals_clean.py``, the copied project's files
are a minute old and every edit changes the size of the files it writes and
sets their modification time to now, so no edit hides behind an unchanged
``(mtime_ns, size)`` key. A moved file keeps its size and gets a new path and
time.
"""

import dataclasses
import os
import time
from collections.abc import Callable
from pathlib import Path

from characterization.charsnap import Build, build, copy_project, scenario

FIXTURE = "incr-project"
#: The help text of ``lib/alpha.m`` after the edit: longer, new words.
NEW_ALPHA = """\
function alpha(x)
% ALPHA Show a value, with new and longer help.
%   alpha(x) shows x on the screen.
disp(x)
end
"""
GAMMA = """\
function gamma(x)
% GAMMA Show a value three times.
disp(x)
end
"""

Edit = Callable[[Path], object]


def _touch(path):
    """Set the modification time of ``path`` to now."""
    now = time.time_ns()
    os.utime(path, ns=(now, now))


def _write(root, path, text):
    """Write ``text`` to ``root/path`` with the time of now."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="")
    _touch(target)


def _move(root, old, new):
    """Move ``root/old`` to ``root/new``: the new path and both folders get
    the time of now.
    """
    target = root / new
    target.parent.mkdir(parents=True, exist_ok=True)
    (root / old).rename(target)
    for path in (target, target.parent, (root / old).parent):
        _touch(path)


def _remove(root, path):
    """Delete ``root/path``; its folder gets the time of now."""
    (root / path).unlink()
    _touch((root / path).parent)


def _project(folder, edit=None):
    """Copy ``incr-project`` to ``folder/src``, set every file a minute old,
    apply ``edit`` and return the Sphinx source folder (``docs/``).
    """
    root = copy_project(FIXTURE, folder)
    stamp = time.time_ns() - 60 * 10**9
    for path in [root, *root.rglob("*")]:
        os.utime(path, ns=(stamp, stamp))
    if edit is not None:
        edit(root)
    return root / "docs"


@dataclasses.dataclass(frozen=True)
class _Html:
    """An HTML build and what it wrote, read right after it: a later build
    into the same output folder overwrites the files.
    """

    build: Build
    inventory: str
    output: str
    html: dict[str, str]


def _html_build(docs, folder, **options):
    """Build HTML (see ``charsnap.build``) and read what it wrote."""
    result = build(docs, folder, **options)
    assert result.exception is None
    return _Html(
        result,
        result.inventory(),
        result.output_files(),
        {
            name: (result.outdir / f"{name}.html").read_text(encoding="utf-8")
            for name in result.doctrees
        },
    )


def _incremental(
    tmp_path, edit, conf=None, before=None, nitpicky=False, jobs=1, on_app=None
):
    """Build the project, apply ``edit``, run ``before`` (a list of
    builders, on the same doctree folder) and build HTML again, all in
    ``tmp_path/incremental``; return ``(first, others, incremental)``.
    ``conf`` is given to the builds after the edit, ``on_app`` to the last.
    """
    folder = tmp_path / "incremental"
    docs = _project(folder)
    first = _html_build(docs, folder, nitpicky=nitpicky, jobs=jobs)
    edit(docs.parent)
    others = {}
    for builder in before or ():
        others[builder] = build(
            docs, folder, builder=builder, conf=conf, fresh=False, pages=()
        )
        assert others[builder].exception is None
    again = _html_build(
        docs,
        folder,
        conf=conf,
        fresh=False,
        nitpicky=nitpicky,
        jobs=jobs,
        on_app=on_app,
    )
    return first, others, again


def _clean(tmp_path, edit, conf=None, nitpicky=False, jobs=1):
    """Build the edited project in fresh folders ``tmp_path/edited-clean``."""
    folder = tmp_path / "edited-clean"
    docs = _project(folder, edit)
    return _html_build(docs, folder, conf=conf, nitpicky=nitpicky, jobs=jobs)


def _differences(one: _Html, two: _Html):
    """Return what differs between two HTML builds of one project:
    ``pages/<name>.txt``, ``objects.inv``, ``html/<name>`` and ``output files``.
    """
    pages_one = one.build.pages()
    found = [
        name for name, text in two.build.pages().items() if pages_one.get(name) != text
    ]
    if one.inventory != two.inventory:
        found.append("objects.inv")
    found += [
        f"html/{name}" for name, text in two.html.items() if one.html.get(name) != text
    ]
    if one.output != two.output:
        found.append("output files")
    return found


def _case(
    case, run: _Html | Build, pages=(), inventory=False, read=False, output=False
):
    """Return the files of one build for a snapshot, below ``case/``."""
    result = run.build if isinstance(run, _Html) else run
    files = {"warnings.txt": result.warnings()}
    files.update(result.pages(list(pages)))
    if inventory and isinstance(run, _Html):
        files["objects.inv.txt"] = run.inventory
    if read:
        files["read.txt"] = "".join(f"{name}\n" for name in result.read)
    if output and isinstance(run, _Html):
        files["output.txt"] = run.output
    return {f"{case}/{name}": text for name, text in files.items()}


def _equal_scenario(tmp_path, edit, pages, inventory=False):
    """Build, edit, build again; assert the incremental build equals a clean
    build of the edited project and return the snapshot files.
    """
    first, _, again = _incremental(tmp_path, edit)
    assert _differences(again, _clean(tmp_path, edit)) == []
    return {
        **_case("clean", first, pages, inventory),
        **_case("incremental", again, pages, inventory, read=True),
    }


@scenario(
    "CH-INCR-01",
    fixture=FIXTURE,
    intent="edit the help text of a function that a mat:autofolder :members: "
    "page renders: only that page is re-read, not the page with roles to it "
    "nor the sidecar doc that names it; output equals a clean build",
)
def test_ch_incr_01_help_text(tmp_path, snapshot):
    """``code/lib/alpha.m`` gets a longer help text."""
    snapshot(
        _equal_scenario(
            tmp_path, lambda root: _write(root, "code/lib/alpha.m", NEW_ALPHA), ["lib"]
        )
    )


@scenario(
    "CH-INCR-02",
    fixture=FIXTURE,
    intent="add a .m file to a folder rendered with mat:autofolder :members:: "
    "the three pages with auto directives for code are re-read (not the "
    "autosidecar page, the index or the roles page, whose role to the new "
    "function now links); output and inventory equal a clean build",
    defects=("CHF-34",),
)
def test_ch_incr_02_add_file(tmp_path, snapshot):
    """``code/lib/gamma.m`` is added; ``links`` names ``gamma`` from the start."""
    snapshot(
        _equal_scenario(
            tmp_path,
            lambda root: _write(root, "code/lib/gamma.m", GAMMA),
            ["lib", "links"],
            inventory=True,
        )
    )


def _remove_and_move(root):
    _remove(root, "code/lib/beta.m")
    _move(root, "code/tools/scale.m", "code/util/scale.m")


@scenario(
    "CH-INCR-03",
    fixture=FIXTURE,
    intent="remove a .m file from an autofolder and move another to a new "
    "folder (same name): the three auto pages for code are re-read, the roles "
    "page is not but loses the removed function's link and follows the moved "
    "one by name; "
    "output and inventory equal a clean build",
)
def test_ch_incr_03_remove_and_rename(tmp_path, snapshot):
    """``code/lib/beta.m`` is removed; ``code/tools/scale.m`` becomes
    ``code/util/scale.m`` (``tools`` renders it by name, ``links`` names it
    by name and by its old path).
    """
    snapshot(
        _equal_scenario(
            tmp_path, _remove_and_move, ["lib", "tools", "links"], inventory=True
        )
    )


@scenario(
    "CH-INCR-04",
    fixture=FIXTURE,
    intent="change an env config value (matlab_show_property_default_value) "
    "or an html one (matlab_stable_urls) with -D: every page re-read against "
    "none; pages equal a clean build, but turning stable addresses off leaves "
    "the stable address files, mat/refs.js and 404.html of the first build",
    defects=("CHF-32",),
)
def test_ch_incr_04_config_change(tmp_path, snapshot):
    """One clean build each, then ``-D matlab_show_property_default_value=0``
    (case ``env``) or ``-D matlab_stable_urls=0`` (case ``html``).
    """

    def unchanged(_root):
        return None

    env_conf = {"matlab_show_property_default_value": False}
    first, _, env = _incremental(tmp_path / "env", unchanged, conf=env_conf)
    assert _differences(env, _clean(tmp_path / "env", unchanged, env_conf)) == []
    html_conf = {"matlab_stable_urls": False}
    _, _, html = _incremental(tmp_path / "html", unchanged, conf=html_conf)
    html_clean = _clean(tmp_path / "html", unchanged, html_conf)
    # A finding: the files only stable addresses write stay behind.
    assert _differences(html, html_clean) == ["output files"]
    snapshot(
        {
            **_case("clean", first, ["shape"], output=True),
            **_case("env", env, ["shape"], read=True),
            **_case("html", html, read=True, output=True),
            **_case("html-clean", html_clean, output=True),
        }
    )


@scenario(
    "CH-INCR-05",
    fixture=FIXTURE,
    intent="add a conf.py to the folder of a sidecar doc that a hand-written "
    "mat:autosidecar renders: no page is re-read, the page still renders it "
    "and :mat:sidecar: still links to it, while a clean build warns it is not "
    "a sidecar doc, renders nothing and leaves the role unlinked",
    defects=(
        "E2E-F6",
        "CHF-33",
    ),
)
def test_ch_incr_05_conf_py_in_source_folder(tmp_path, snapshot):
    """``code/old/conf.py`` is added next to ``code/old/notes.rst``, which
    ``notes`` renders and ``links`` names with ``:mat:sidecar:``.
    """

    def add_conf(root):
        _write(root, "code/old/conf.py", 'project = "old"\n')

    first, _, again = _incremental(tmp_path, add_conf)
    clean = _clean(tmp_path, add_conf)
    # E2E-F6: the incremental build keeps the sidecar doc.
    assert _differences(again, clean) == [
        "pages/index.txt",
        "pages/links.txt",
        "pages/notes.txt",
        "html/index",
        "html/links",
        "html/notes",
    ]
    pages = ["notes", "links"]
    snapshot(
        {
            **_case("clean", first, pages),
            **_case("incremental", again, pages, read=True),
            **_case("edited-clean", clean, pages),
        }
    )


def _parallel_files(case, run: _Html, pages):
    """Return the pages, inventory and sorted warnings of ``run``."""
    return {
        f"{case}/warnings.txt": run.build.warnings(sort=True),
        f"{case}/objects.inv.txt": run.inventory,
        **{f"{case}/{name}": text for name, text in run.build.pages(pages).items()},
    }


@scenario(
    "CH-INCR-06",
    fixture=FIXTURE,
    intent="-j 2 against a serial build, clean and incremental after a help "
    "text edit (under -n): the same pages, inventory, HTML pages and sorted "
    "warnings",
    note="Sphinx builds serially on Windows; the snapshot is of the serial builds",
)
def test_ch_incr_06_parallel_equals_serial(tmp_path, snapshot):
    """The help text edit of CH-INCR-01, ``-n`` (a warning for ``gamma``);
    each build serially and with ``-j 2`` in its own folders.
    """

    def edit(root):
        _write(root, "code/lib/alpha.m", NEW_ALPHA)

    serial = _incremental(tmp_path / "serial", edit, nitpicky=True)
    parallel = _incremental(tmp_path / "parallel", edit, nitpicky=True, jobs=2)
    pages = ["lib", "links"]
    for one, two in ((serial[0], parallel[0]), (serial[2], parallel[2])):
        assert _differences(one, two) == []
        assert one.build.warnings(sort=True) == two.build.warnings(sort=True)
    snapshot(
        {
            **_parallel_files("clean", serial[0], pages),
            **_parallel_files("incremental", serial[2], pages),
        }
    )


@scenario(
    "CH-INCR-07",
    fixture=FIXTURE,
    intent="after a help text edit, matlab-api-check (re-reads the page) and "
    "text (re-reads none) on the same doctree folder, then html: html re-reads "
    "nothing, writes every page, and equals a clean html build",
)
def test_ch_incr_07_after_other_builders(tmp_path, snapshot):
    """The help text edit of CH-INCR-01; ``matlab-api-check`` and ``text``
    write to their own output folders and share ``doctrees``.
    """

    def edit(root):
        _write(root, "code/lib/alpha.m", NEW_ALPHA)

    written = []

    def record(app):
        app.connect("html-page-context", lambda _app, name, *_: written.append(name))

    first, others, again = _incremental(
        tmp_path, edit, before=["matlab-api-check", "text"], on_app=record
    )
    assert _differences(again, _clean(tmp_path, edit)) == []
    # Nothing read, but the output was out of step: every page is written.
    assert set(written) >= set(again.build.doctrees)
    snapshot(
        {
            **_case("clean", first, ["lib"]),
            **_case("api-check", others["matlab-api-check"], read=True),
            **_case("text", others["text"], read=True),
            **_case("incremental", again, ["lib"], read=True),
        }
    )
