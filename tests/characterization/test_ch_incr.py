"""CH-INCR: incremental and parallel builds.

The fixture ``incr-project`` keeps the Sphinx source directory (``docs/``) and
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
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from sphinx.util.parallel import parallel_available

from characterization.charsnap import Build, build, copy_project, scenario

FIXTURE = "incr-project"
#: The pages of the fixture.
PAGES = ("index", "lib", "tools", "shape", "notes", "links")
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


def _touch(path: Path) -> None:
    """Set the modification time of ``path`` to now."""
    now = time.time_ns()
    os.utime(path, ns=(now, now))


def _write(root: Path, path: str, text: str) -> None:
    """Write ``text`` to ``root/path`` with the time of now."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="")
    _touch(target)


def _move(root: Path, old: str, new: str) -> None:
    """Move ``root/old`` to ``root/new``.

    The new path and both folders get the time of now.
    """
    target = root / new
    target.parent.mkdir(parents=True, exist_ok=True)
    (root / old).rename(target)
    for path in (target, target.parent, (root / old).parent):
        _touch(path)


def _remove(root: Path, path: str) -> None:
    """Delete ``root/path``; its folder gets the time of now."""
    (root / path).unlink()
    _touch((root / path).parent)


def _project(folder: Path, edit: Edit | None = None) -> Path:
    """Copy ``incr-project`` to ``folder/src`` and return its ``docs/``.

    Every file is set a minute old, then ``edit`` is applied.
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
    """An HTML build and what it wrote.

    The files are read right after it: a later build into the same output
    folder overwrites them.
    """

    build: Build
    inventory: str
    output: str
    html: dict[str, str]


def _html_build(docs: Path, folder: Path, **options: object) -> _Html:
    """Build HTML (see ``charsnap.build``) and read what it wrote."""
    result = build(docs, folder, pages=PAGES, **options)  # type: ignore[arg-type]
    return _Html(
        result,
        result.inventory(),
        # Sphinx keeps the .buildinfo of a changed config as .buildinfo.bak,
        # from some release on: not a file of the extension.
        result.output_files().replace(".buildinfo.bak\n", ""),
        {
            name: (result.outdir / f"{name}.html").read_text(encoding="utf-8")
            for name in result.doctrees
        },
    )


def _incremental(
    tmp_path: Path,
    edit: Edit,
    conf: Mapping[str, object] | None = None,
    *,
    before: Edit | None = None,
    nitpicky: bool = False,
    jobs: int = 1,
) -> tuple[_Html, _Html]:
    """Build the project, apply ``edit`` and build HTML again.

    Both builds are in ``tmp_path/incremental``; ``conf`` is given to the
    build after the edit, and ``before`` changes the project before the first
    build. Return ``(first, incremental)``.
    """
    folder = tmp_path / "incremental"
    docs = _project(folder, before)
    first = _html_build(docs, folder, nitpicky=nitpicky, jobs=jobs)
    edit(docs.parent)
    again = _html_build(
        docs, folder, conf=conf, fresh=False, nitpicky=nitpicky, jobs=jobs
    )
    return first, again


def _clean(
    tmp_path: Path,
    edit: Edit,
    conf: Mapping[str, object] | None = None,
    *,
    nitpicky: bool = False,
    jobs: int = 1,
) -> _Html:
    """Build the edited project in fresh folders ``tmp_path/edited-clean``."""
    folder = tmp_path / "edited-clean"
    docs = _project(folder, edit)
    return _html_build(docs, folder, conf=conf, nitpicky=nitpicky, jobs=jobs)


def _differences(one: _Html, two: _Html) -> list[str]:
    """Return what differs between two HTML builds of one project.

    ``pages/<name>.txt``, ``objects.inv``, ``html/<name>`` and ``output files``.
    """
    pages_one = one.build.pages()
    compared = [
        *(
            (name, pages_one.get(name), text)
            for name, text in two.build.pages().items()
        ),
        ("objects.inv", one.inventory, two.inventory),
        *(
            (f"html/{name}", one.html.get(name), text)
            for name, text in two.html.items()
        ),
        ("output files", one.output, two.output),
    ]
    return [name for name, first, second in compared if first != second]


def _case(
    case: str,
    run: _Html,
    pages: Sequence[str] = (),
    *,
    inventory: bool = False,
    read: bool = False,
    output: bool = False,
) -> dict[str, str]:
    """Return the files of one build for a snapshot, below ``case/``."""
    result = run.build
    files = {"warnings.txt": result.warnings()}
    shown = result.pages()
    files.update({f"pages/{name}.txt": shown[f"pages/{name}.txt"] for name in pages})
    if inventory:
        files["objects.inv.txt"] = run.inventory
    if read:
        files["read.txt"] = "".join(f"{name}\n" for name in result.read)
    if output:
        files["output.txt"] = run.output
    return {f"{case}/{name}": text for name, text in files.items()}


def _equal_scenario(
    tmp_path: Path,
    edit: Edit,
    pages: Sequence[str],
    *,
    inventory: bool = False,
    before: Edit | None = None,
) -> dict[str, str]:
    """Build, edit, build again; return the snapshot files.

    The incremental build must equal a clean build of the edited project.
    ``before`` changes the project before every build.
    """

    def both(root: Path) -> None:
        if before is not None:
            before(root)
        edit(root)

    first, again = _incremental(tmp_path, edit, before=before)
    assert _differences(again, _clean(tmp_path, both)) == []
    return {
        **_case("clean", first, pages, inventory=inventory),
        **_case("incremental", again, pages, inventory=inventory, read=True),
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
    "the three pages with auto directives for code and the autosidecar page "
    "are re-read, and so is the roles page, which names a member of a class; "
    "its role to the new function now links; output and inventory equal a clean "
    "build",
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


def _list_util(root: Path) -> None:
    conf = root / "docs" / "conf.py"
    text = conf.read_text(encoding="utf-8")
    assert '"/tools/"]' in text
    conf.write_text(text.replace('"/tools/"]', '"/tools/", "/util/"]'), "utf-8")


def _remove_and_move(root: Path) -> None:
    _remove(root, "code/lib/beta.m")
    _move(root, "code/tools/scale.m", "code/util/scale.m")


@scenario(
    "CH-INCR-03",
    fixture=FIXTURE,
    intent="remove a .m file from an autofolder and move another to a new "
    "folder (same name): the three auto pages for code and the autosidecar "
    "page are re-read, and so is the roles page, which names a member of a "
    "class: it loses the removed function's link and follows the moved one by "
    "name; output and inventory equal a clean build",
)
def test_ch_incr_03_remove_and_rename(tmp_path, snapshot):
    """A file is removed and another moves to a new folder.

    ``code/lib/beta.m`` is removed; ``code/tools/scale.m`` becomes
    ``code/util/scale.m`` (``tools`` renders it by name, ``links`` names it
    by name and by its old path). The search path lists both folders from the
    start, so the edit changes no setting.
    """
    snapshot(
        _equal_scenario(
            tmp_path,
            _remove_and_move,
            ["lib", "tools", "links"],
            inventory=True,
            before=_list_util,
        )
    )


@scenario(
    "CH-INCR-04",
    fixture=FIXTURE,
    intent="change an env config value (matlab_show_property_default_value) "
    "or an html one (matlab_stable_urls) with -D: every page re-read against "
    "none; pages and output files equal a clean build, so turning stable "
    "addresses off removes the stable address files, mat/refs.js and 404.html "
    "of the first build",
    defects=("CHF-32",),
)
def test_ch_incr_04_config_change(tmp_path, snapshot):
    """A build again with a config value changed.

    One clean build each, then ``-D matlab_show_property_default_value=0``
    (case ``env``) or ``-D matlab_stable_urls=0`` (case ``html``).
    """

    def unchanged(_root: Path) -> None:
        return None

    env_conf = {"matlab_show_property_default_value": False}
    first, env = _incremental(tmp_path / "env", unchanged, conf=env_conf)
    assert _differences(env, _clean(tmp_path / "env", unchanged, env_conf)) == []
    html_conf = {"matlab_stable_urls": False}
    _, html = _incremental(tmp_path / "html", unchanged, conf=html_conf)
    html_clean = _clean(tmp_path / "html", unchanged, html_conf)
    # CHF-32: the files only stable addresses write are removed.
    assert _differences(html, html_clean) == []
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
    "mat:autosidecar renders: the page is read again, warns that the folder "
    "has a conf.py, renders nothing, and :mat:sidecar: no longer links; the "
    "output equals a clean build",
    defects=("E2E-F6", "CHF-33"),
)
def test_ch_incr_05_conf_py_beside_a_sidecar_doc(tmp_path, snapshot):
    """A ``conf.py`` is added beside a rendered sidecar doc.

    ``code/old/conf.py`` is added next to ``code/old/notes.rst``, which
    ``notes`` renders and ``links`` names with ``:mat:sidecar:``.
    """

    def add_conf(root: Path) -> None:
        _write(root, "code/old/conf.py", 'project = "old"\n')

    first, again = _incremental(tmp_path, add_conf)
    clean = _clean(tmp_path, add_conf)
    # E2E-F6: the incremental build reads the page again.
    assert _differences(again, clean) == []
    pages = ["notes", "links"]
    snapshot(
        {
            **_case("clean", first, pages),
            **_case("incremental", again, pages, read=True),
        }
    )


def _parallel_files(case: str, run: _Html, pages: Sequence[str]) -> dict[str, str]:
    """Return the pages, inventory and sorted warnings of ``run``."""
    shown = run.build.pages()
    return {
        f"{case}/warnings.txt": run.build.warnings(sort=True),
        f"{case}/objects.inv.txt": run.inventory,
        **{f"{case}/pages/{name}.txt": shown[f"pages/{name}.txt"] for name in pages},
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
    """The help text edit of CH-INCR-01, serially and with ``-j 2``.

    Under ``-n`` (a warning for ``gamma``), each build in its own folders.
    """

    def edit(root: Path) -> None:
        _write(root, "code/lib/alpha.m", NEW_ALPHA)

    serial = _incremental(tmp_path / "serial", edit, nitpicky=True)
    parallel = _incremental(tmp_path / "parallel", edit, nitpicky=True, jobs=2)
    pages = ["lib", "links"]
    # Sphinx reads and writes -j in processes of their own where it can
    # (#147); on Windows it builds serially.
    assert parallel_available is (sys.platform != "win32")
    for one, two in ((serial[0], parallel[0]), (serial[1], parallel[1])):
        assert _differences(one, two) == []
        assert one.build.warnings(sort=True) == two.build.warnings(sort=True)
    snapshot(
        {
            **_parallel_files("clean", serial[0], pages),
            **_parallel_files("incremental", serial[1], pages),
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
    """The help text edit of CH-INCR-01, then two other builders.

    ``matlab-api-check`` and ``text`` write to their own output folders and
    share ``doctrees`` with the html builds.
    """
    folder = tmp_path / "incremental"
    docs = _project(folder)
    first = _html_build(docs, folder)
    _write(docs.parent, "code/lib/alpha.m", NEW_ALPHA)
    others = {
        builder: build(docs, folder, builder=builder, pages=(), fresh=False)
        for builder in ("matlab-api-check", "text")
    }
    # The file system's clock, which the pages' times come from.
    marker = folder / "started"
    marker.touch()
    started = marker.stat().st_mtime_ns
    again = _html_build(docs, folder, fresh=False)
    edit = lambda root: _write(root, "code/lib/alpha.m", NEW_ALPHA)  # noqa: E731
    assert _differences(again, _clean(tmp_path, edit)) == []
    # Nothing read, but the output was out of step: every page is written.
    outdir = again.build.outdir
    assert all(
        (outdir / f"{name}.html").stat().st_mtime_ns >= started
        for name in again.build.doctrees
    )

    def read(result: Build) -> dict[str, str]:
        return {
            "warnings.txt": result.warnings(),
            "read.txt": "".join(f"{name}\n" for name in result.read),
        }

    snapshot(
        {
            **_case("clean", first, ["lib"]),
            **{
                f"api-check/{k}": v for k, v in read(others["matlab-api-check"]).items()
            },
            **{f"text/{k}": v for k, v in read(others["text"]).items()},
            **_case("incremental", again, ["lib"], read=True),
        }
    )


MANUAL = """\
Manual
======

.. mat:attribute:: Shape.Width
.. mat:method:: /Shape.m.grow
"""
GROWING = """\
classdef Shape
    % SHAPE A shape that grows.
    methods
        function grow(obj)
        end
    end
end
"""


@scenario(
    "CH-INCR-08",
    fixture=FIXTURE,
    intent="a page describes two members by hand, one that the class file does "
    "not have; an edit of the file adds that one and removes the other: the page "
    "is re-read, its descriptions and warnings change places, and so is the "
    "roles page, which names a member of the class; output and inventory equal a "
    "clean build",
)
def test_ch_incr_08_members_by_hand(tmp_path, snapshot):
    """``tools`` describes ``Width`` and ``grow``; ``Shape.m`` swaps them."""

    def by_hand(root: Path) -> None:
        _write(root, "docs/tools.rst", MANUAL)

    def swap(root: Path) -> None:
        _write(root, "code/Shape.m", GROWING)

    def both(root: Path) -> None:
        by_hand(root)
        swap(root)

    first, again = _incremental(tmp_path, swap, before=by_hand)
    clean = _clean(tmp_path, both)
    assert _differences(again, clean) == []
    assert again.build.warnings() == clean.build.warnings()
    snapshot(
        {
            **_case("clean", first, ["tools"], inventory=True),
            **_case("incremental", again, ["tools"], inventory=True, read=True),
        }
    )
