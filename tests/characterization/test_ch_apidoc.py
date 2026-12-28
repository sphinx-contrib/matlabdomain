"""CH-APIDOC: scmd apidoc.

Each run is ``scmd apidoc -c src`` (plus flags) in a folder below
``tmp_path`` whose ``src/`` is a copy of the fixture: the Sphinx source
folder, ``conf.py`` and, as in ``roots/test_apidoc_basics``, the MATLAB root
(``matlab_src_code_project_root = "."``); the pages go to ``src/api/``
(``matlab_apidoc_output_dir = "api"``). The copy becomes ``<src>`` in the
output and the run's folder ``<cwd>``; the run time in the summary line
becomes ``<time>``. The example (CH-APIDOC-06) runs ``-c docs`` in its copy
instead, ``docs/`` being ``<src>``. A scenario of several runs keeps each
run's files in a case folder named for the run.
"""

import os
import shutil

import pytest

from characterization.charsnap import (
    PROJECTS,
    build,
    copy_project,
    fixture_path,
    run_cli,
    scenario,
    skip_unless_posix,
    tree_files,
    write_files,
)
from sphinxcontrib.matlab import owned_files

BASICS = "roots/test_apidoc_basics"
#: The run time at the end of the summary line ("..., 0.01 s.").

#: The root page that puts the generated pages in the build.
_INDEX = """\
API
===

.. toctree::

   api/index
"""
#: The four mat.not_callable warnings of the basics fixture: left out where a
#: scenario runs it several times and is not about them.
_QUIET = 'suppress_warnings = ["mat.not_callable"]'
_MLAPP = PROJECTS / "test_data" / "Application.mlapp"


def _conf(fixture, *lines):
    """Return ``{"conf.py": ...}``: the fixture's conf.py with ``lines`` added."""
    base = (fixture_path(fixture) / "conf.py").read_text(encoding="utf-8")
    return {"conf.py": base + "".join(f"{line}\n" for line in lines)}


def _basics(folder, *lines, files=None):
    """Copy ``test_apidoc_basics`` to ``folder/src`` and return the copy.

    ``lines`` are added to its conf.py, after ``matlab_apidoc_output_dir = "api"``.
    """
    return copy_project(
        BASICS,
        folder,
        files={
            **_conf(BASICS, 'matlab_apidoc_output_dir = "api"', *lines),
            **(files or {}),
        },
    )


def _apidoc(src, *flags, case=""):
    """Run ``scmd apidoc <flags> -c src`` in the folder of ``src``.

    Return its files to snapshot, below ``case/`` unless ``case`` is empty.
    """
    run = run_cli(["apidoc", *flags, "-c", src.name], src.parent, [(src, "<src>")])
    prefix = f"{case}/" if case else ""
    return {prefix + name: text for name, text in run.files().items()}


def _listing(folder):
    """Return the relative paths of the files below ``folder``, one per line."""
    return "".join(f"{name.removeprefix('files/')}\n" for name in tree_files(folder))


def _pick(folder, *names, prefix=""):
    """Return ``{prefix + "files/<name>": text}`` of the named files.

    They are the files below ``folder``.
    """
    found = tree_files(folder)
    return {f"{prefix}files/{name}": found[f"files/{name}"] for name in names}


def _prefixed(case, files):
    """Return ``files`` with their names below ``case/``."""
    return {f"{case}/{name}": text for name, text in files.items()}


@scenario(
    "CH-APIDOC-01",
    fixture=BASICS,
    intent="namespace grouping (default) of a project with namespaces, class "
    "folders, private, keyword and odd-named folders, a script and an app: what "
    "scmd apidoc prints, the pages it writes, and a Sphinx build of them (its "
    "warnings, the root page and the nmpkg page)",
    note="apidoc/ is the scmd apidoc run, sphinx-build/ the sphinx build after it",
)
def test_ch_apidoc_01_namespace_pages(tmp_path, snapshot):
    """The basics fixture with an ``index.rst`` whose toctree holds ``api/index``.

    ``matlab_apidoc_output_dir`` is ``"api"``; ``nitpicky`` is on in its conf.
    """
    src = _basics(tmp_path, files={"index.rst": _INDEX})
    files = {
        **_apidoc(src, case="apidoc"),
        **_prefixed("apidoc", tree_files(src / "api")),
    }
    result = build(src, tmp_path, pages=["api/index", "api/nmpkg"])
    assert result.exit == 0
    files.update(
        _prefixed(
            "sphinx-build",
            {
                **result.pages(),
                "warnings.txt": result.warnings(),
            },
        )
    )
    snapshot(files)


#: The pages of the separate run kept in CH-APIDOC-02: the root page, a
#: namespace page, the Global page and the pages of a class, a function listed
#: by path and an app.
_SEPARATE_PAGES = (
    "index.rst",
    "nmpkg.rst",
    "global.rst",
    "+nmpkg/@NmCls/NmCls.m.rst",
    "alpha/nm_shared.m.rst",
    "Application.mlapp.rst",
)


@scenario(
    "CH-APIDOC-02",
    fixture=BASICS,
    intent='matlab_apidoc_group = "folder" and, in namespace grouping, '
    "matlab_apidoc_separate = True: the pages each writes (folder pages that "
    "mirror the folder tree, escaped folder names, the root folder's page "
    "root.rst; one page per file listed in toctrees of the namespace pages)",
    note="folder/ and separate/ are the two runs; separate/ keeps six of its 21 "
    "pages (stdout lists all)",
)
def test_ch_apidoc_02_folder_and_separate(tmp_path, snapshot):
    """The basics fixture with two settings, each in its own folder.

    ``matlab_apidoc_group = "folder"``, then ``matlab_apidoc_separate = True``.
    """
    files = {}
    for case, line in (
        ("folder", 'matlab_apidoc_group = "folder"'),
        ("separate", "matlab_apidoc_separate = True"),
    ):
        src = _basics(tmp_path / case, line)
        files.update(_apidoc(src, case=case))
        api = src / "api"
        if case == "folder":
            files.update(_prefixed(case, tree_files(api)))
        else:
            # stdout lists every page; a few of them show the kinds of page
            files.update(_pick(api, *_SEPARATE_PAGES, prefix=f"{case}/"))
    snapshot(files)


_STALE_PAGE = ".. Generated by scmd apidoc.\n\nOld\n===\n"
_HAND_PAGE = "Notes\n=====\n\nWritten by hand.\n"


@scenario(
    "CH-APIDOC-03",
    fixture=BASICS,
    intent="-n (dry run) and -k (check) on a project without pages and after "
    "pages went stale (an edited, a deleted and an old marked page, a "
    "hand-written file): what each lists, that nothing is written, exit codes "
    "0 and 1 and the 'out of date' message, and -k on current pages",
    note="cases in run order; mat.not_callable suppressed",
)
def test_ch_apidoc_03_dry_run_and_check(tmp_path, snapshot):
    """``-n`` and ``-k`` on one copy of the basics fixture.

    They run before the first
    run, a run, then edits below ``api/`` (``nmpkg.rst`` gets a line,
    ``a.b.rst`` is deleted, a marked ``old.rst`` and an unmarked
    ``notes.rst`` are added), ``-n`` and ``-k`` again, a run and ``-k``.
    """
    src = _basics(tmp_path, _QUIET)
    api = src / "api"
    files = {
        **_apidoc(src, "-n", case="fresh-dry-run"),
        **_apidoc(src, "-k", case="fresh-check"),
    }
    assert not api.exists()
    _apidoc(src, "-q")
    nmpkg = (api / "nmpkg.rst").read_text(encoding="utf-8")
    write_files(
        api,
        {
            "nmpkg.rst": nmpkg + "\nAn edit.\n",
            "old.rst": _STALE_PAGE,
            "notes.rst": _HAND_PAGE,
        },
    )
    (api / "a.b.rst").unlink()
    before = tree_files(api)
    files.update(_apidoc(src, "-n", case="stale-dry-run"))
    files.update(_apidoc(src, "--check", case="stale-check"))
    assert tree_files(api) == before
    _apidoc(src, "-q")
    files.update(_apidoc(src, "-k", case="current-check"))
    snapshot(files)


@scenario(
    "CH-APIDOC-04",
    fixture=BASICS,
    intent="running again: unchanged pages kept, pages of a deleted namespace "
    "removed (or kept with matlab_apidoc_remove_old = False), a renamed "
    "namespace's pages, a page without its marker line kept with a warning "
    "and overwritten by -f; the files left in api/",
    note="each case is a run on its own copy after a first run; output.txt "
    "lists the files in api/ after it; mat.not_callable suppressed",
)
def test_ch_apidoc_04_rerun(tmp_path, snapshot):
    """Runs after a first run of the basics fixture.

    A second run; ``+a/``
    deleted, with and without ``remove_old`` (a hand-written ``notes.rst`` in
    ``api/``); ``+a/`` renamed ``+z/``; the marker line of ``global.rst``
    deleted, a run and a run with ``-f``.
    """
    files = {}

    def first(case, *lines):
        src = _basics(tmp_path / case, _QUIET, *lines)
        _apidoc(src, "-q")
        return src

    def record(case, src, *flags):
        files.update(_apidoc(src, *flags, case=case))
        files[f"{case}/output.txt"] = _listing(src / "api")

    src = first("rerun")
    record("rerun", src)

    for case, lines in (
        ("remove-old", ()),
        ("remove-old-off", ("matlab_apidoc_remove_old = False",)),
    ):
        src = first(case, *lines)
        write_files(src / "api", {"notes.rst": _HAND_PAGE})
        shutil.rmtree(src / "+a")
        record(case, src)

    src = first("renamed")
    (src / "+a").rename(src / "+z")
    record("renamed", src)

    src = first("unmarked")
    page = src / "api" / "global.rst"
    edited = page.read_text(encoding="utf-8").split("\n", 2)[2]
    page.write_text(edited, encoding="utf-8", newline="")
    record("unmarked", src)
    assert page.read_text(encoding="utf-8") == edited
    record("force", src, "-f")
    snapshot(files)


@scenario(
    "CH-APIDOC-05",
    fixture=BASICS,
    intent="matlab_apidoc_private = True (private/ files on the page of the "
    "folder above), matlab_apidoc_page_size = 4 (Global split into ranged "
    'pages), matlab_apidoc_maxdepth = 1 and matlab_apidoc_tocfile = "global" '
    "(the root page takes global.rst, the Global page becomes ~67lobal.rst)",
    note="one case per value, each a run on its own copy; only the pages a "
    "value changes are kept, except for page-size; mat.not_callable suppressed",
)
def test_ch_apidoc_05_page_settings(tmp_path, snapshot):
    """The basics fixture with one of four apidoc values set per case."""
    files = {}
    cases = (
        ("private", "matlab_apidoc_private = True", ("global.rst", "nmpkg.rst")),
        ("page-size", "matlab_apidoc_page_size = 4", None),
        ("maxdepth", "matlab_apidoc_maxdepth = 1", ("index.rst",)),
        ("tocfile", 'matlab_apidoc_tocfile = "global"', None),
    )
    for case, line, kept in cases:
        src = _basics(tmp_path / case, _QUIET, line)
        files.update(_apidoc(src, case=case))
        api = src / "api"
        if case == "tocfile":
            files[f"{case}/output.txt"] = _listing(api)
            files.update(_pick(api, "global.rst", prefix=f"{case}/"))
        elif kept is None:
            files.update(_prefixed(case, tree_files(api)))
        else:
            files.update(_pick(api, *kept, prefix=f"{case}/"))
    snapshot(files)


@scenario(
    "CH-APIDOC-06",
    fixture="apidoc-example",
    intent="the example project with its edited templates "
    '(matlab_apidoc_templatedir = "../templates": root page title, no '
    ":undoc-members:) and Markdown and reST sidecar docs: the pages it writes "
    "from scratch",
    note="the fixture is the example of big-update without its generated "
    "docs/api/; <src> is its docs/ folder",
)
def test_ch_apidoc_06_templatedir(tmp_path, snapshot):
    """A copy of the example project, run with ``-c docs`` from the copy."""
    example = copy_project("apidoc-example", tmp_path, dest="example")
    docs = example / "docs"
    files = _apidoc(docs)
    files.update(tree_files(docs / "api"))
    snapshot(files)


@scenario(
    "CH-APIDOC-07",
    fixture="apidoc-config",
    intent='conf.py errors: matlab_apidoc_maxdepth = 0, group "namespaces", '
    'page_size = 0, tocfile "sub/index" and "index.rst", unknown names '
    "(matlab_apidoc_seperate, matlab_zzz), removed matlab_src_dir and a missing "
    "output dir stop it with 'scmd apidoc: error:' and exit 2, writing nothing; a "
    "bad value only the build uses (matlab_auto_link) is one mat.config warning "
    "and the run goes on",
    note="one case per conf.py",
)
def test_ch_apidoc_07_config_errors(tmp_path, snapshot):
    """The one-function project with a line added to conf.py per case.

    For the missing output dir, that line is deleted.
    """
    cases = {
        "maxdepth": ["matlab_apidoc_maxdepth = 0"],
        "group": ['matlab_apidoc_group = "namespaces"'],
        "page-size": ["matlab_apidoc_page_size = 0"],
        "tocfile": ['matlab_apidoc_tocfile = "sub/index"'],
        "tocfile-suffix": ['matlab_apidoc_tocfile = "index.rst"'],
        "unknown": ["matlab_apidoc_seperate = True", "matlab_zzz = 1"],
        "removed": ['matlab_src_dir = "."'],
        "build-only": ['matlab_auto_link = "some"'],
    }
    files = {}
    for case, lines in cases.items():
        src = copy_project(
            "apidoc-config", tmp_path / case, files=_conf("apidoc-config", *lines)
        )
        files.update(_apidoc(src, case=case))
        assert (src / "api").exists() == (case == "build-only")
    src = copy_project("apidoc-config", tmp_path / "no-output-dir")
    conf = (src / "conf.py").read_text(encoding="utf-8")
    write_files(
        src, {"conf.py": conf.replace('matlab_apidoc_output_dir = "api"\n', "")}
    )
    files.update(_apidoc(src, case="no-output-dir"))
    snapshot(files)


def _dupes(tmp_path):
    """Copy ``apidoc-dupes`` with ``thing.mlapp`` next to its ``thing.m``.

    The app is the test data's.
    """
    return copy_project(
        "apidoc-dupes", tmp_path, files={"thing.mlapp": _MLAPP.read_bytes()}
    )


@scenario(
    "CH-APIDOC-08",
    fixture="apidoc-dupes",
    intent="thing.m and thing.mlapp in one folder: scmd apidoc's mat.apidoc "
    '"thing is defined by several files" warning, the app titled by name and '
    "the function by path on the Global page, and a build of the pages "
    "(warnings, Global page)",
    defects=(
        "FT1-R8",
        "CHF-41",
    ),
    note="the test copies tests/test_data/Application.mlapp as thing.mlapp",
)
def test_ch_apidoc_08_same_name_two_types(tmp_path, snapshot):
    """``thing.m`` (a function) and ``thing.mlapp`` (an app) side by side.

    The pages are generated, then built.
    """
    src = _dupes(tmp_path)
    files = {
        **_apidoc(src, case="apidoc"),
        **_prefixed("apidoc", tree_files(src / "api")),
    }
    result = build(src, tmp_path, pages=["api/global"])
    assert result.exit == 0
    files.update(
        _prefixed(
            "sphinx-build",
            {**result.pages(), "warnings.txt": result.warnings()},
        )
    )
    snapshot(files)


@scenario(
    "CH-APIDOC-09",
    fixture="apidoc-dupes",
    intent="a .m file that cannot be read (no read permission): one "
    "mat.parse_error warning of the index stage, with the file's location, "
    "exit 0, and the Global page without it",
    note="POSIX only (chmod); split from CH-APIDOC-08",
)
def test_ch_apidoc_09_unreadable_file(tmp_path, snapshot):
    """``apidoc-dupes`` (without the app) and ``locked.m`` with mode 000."""
    skip_unless_posix("a file without read permission (chmod 000)")
    src = copy_project("apidoc-dupes", tmp_path)
    locked = src / "locked.m"
    write_files(src, {"locked.m": "function locked()\n% LOCKED Hidden.\nend\n"})
    os.chmod(locked, 0)
    try:
        if os.access(locked, os.R_OK):  # pragma: no cover - running as root
            pytest.skip("the file stays readable (root)")
        files = _apidoc(src)
    finally:
        os.chmod(locked, 0o644)
    files.update(_pick(src / "api", "global.rst"))
    snapshot(files)


def _case_insensitive(folder):
    """Return True if the file system of ``folder`` does not keep case apart."""
    probe = folder / "case_probe"
    probe.write_text("", encoding="utf-8")
    try:
        return (folder / "CASE_PROBE").exists()
    finally:
        probe.unlink()


@scenario(
    "CH-APIDOC-10",
    fixture=BASICS,
    intent="on a case-insensitive file system, a page whose name differs from "
    "an existing file only by case (api/NMPKG.rst for nmpkg.rst): a run "
    "renames it ('Renaming', '1 renamed'); without its marker line it is kept "
    "with a mat.apidoc warning",
    note="split from CH-APIDOC-04; on a file system that keeps case apart "
    "the test makes two names that differ only by case count as one file "
    "(patches owned_files' same-file test); "
    "-n/-k are left out: the patch cannot give their output on a real "
    "case-insensitive file system",
)
def test_ch_apidoc_10_case_only_rename(tmp_path, snapshot, monkeypatch):
    """A page renamed by case, then a run.

    After a first run of the basics fixture, ``api/nmpkg.rst`` is renamed
    ``api/NMPKG.rst``, then a run; in ``unmarked`` its marker line is deleted
    first.
    """
    if not _case_insensitive(tmp_path):
        monkeypatch.setattr(
            "sphinxcontrib.matlab.owned_files._same_file",
            lambda a, b: a.exists() and str(a).casefold() == str(b).casefold(),
        )
    files = {}
    for case in ("marked", "unmarked"):
        src = _basics(tmp_path / case, _QUIET)
        _apidoc(src, "-q")
        api = src / "api"
        # In two steps, as apidoc renames: a Linux folder that folds case
        # takes a direct rename by case as done and changes nothing.
        owned_files._rename_case(api, "nmpkg.rst", "NMPKG.rst")
        if case == "marked":
            files.update(_apidoc(src, case="marked"))
        else:
            page = api / "NMPKG.rst"
            text = page.read_text(encoding="utf-8").split("\n", 2)[2]
            page.write_text(text, encoding="utf-8", newline="")
            files.update(_apidoc(src, case="unmarked"))
        files[f"{case}/output.txt"] = _listing(api)
    snapshot(files)
