"""CH-QSTART: scmd quickstart.

Each scenario runs ``scmd quickstart`` on a copy of a fixture below
``tmp_path`` and snapshots what it prints and writes. The environment is
fixed, not the package: git finds no repository above the copy
(``GIT_CEILING_DIRECTORIES``) and reads no user configuration (so no git
author), the answers file gives ``project``, ``author`` and ``markdown``
(MyST being installed is not detected), the copyright year becomes
``<year>`` (the run time is the harness's ``<time>``). How matlabdomain
itself is installed (editable, a wheel, an index) is left out of the report's
lines (``_INSTALL``).
"""

import os
import re
import shutil

import pytest

from characterization.charsnap import (
    PROJECTS,
    build,
    copy_project,
    run_cli,
    scenario,
    skip_unless_posix,
    tree_files,
    write_files,
)

_ANSWERS = 'project = "Quickstart test"\nauthor = "Test Author"\nmarkdown = true\n'
_PATTERNS = [
    (r'copyright = "\d{4},', 'copyright = "<year>,'),
    # The guide names the running version as the lowest.
    (
        r'"sphinxcontrib-matlabdomain>=[^"\s]+"',
        '"sphinxcontrib-matlabdomain>=<version>"',
    ),
]


def _without_matlabdomain(match):
    """Drop the matlabdomain requirement from an install line of the report."""
    return re.sub(
        r' "?sphinxcontrib-matlabdomain(?:[<>=~!][^"\s]*| @ [^"\n]+)?"?', "", match[0]
    )


#: How this run's matlabdomain is installed (editable from ``uv sync``, a wheel
#: under tox, an index) changes the report's install lines, not what the
#: command does with the project: they become ``<install>``, and the
#: matlabdomain requirement leaves the ``pip install`` and ``uv add`` lines.
_INSTALL = [
    (
        r"(?s)matlabdomain is installed as:\s.*?\((?:editable|version|url|vcs)\)",
        "matlabdomain is installed as: <install>",
    ),
    (r"(?m)^ *pip install -e [^\n]*\n", ""),
    (r"(?m)^ *uv add [^\n]*--editable [^\n]*\n", ""),
    (r"(?m)^ *(?:pip install|uv add) [^\n]*$", _without_matlabdomain),
]
_APP = PROJECTS / "test_data" / "Application.mlapp"


@pytest.fixture(autouse=True)
def no_git_env(tmp_path, monkeypatch):
    """Keep git from what this system sets up.

    It finds no repository above ``tmp_path`` and no user configuration, which
    would give the default author, ``user.name``.
    """
    empty = tmp_path / "gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in ("GIT_DIR", "GIT_WORK_TREE"):
        monkeypatch.delenv(name, raising=False)


def _project(tmp_path, name="roots/test_quickstart", files=None):
    """Copy the fixture ``name`` to ``tmp_path/proj``, and write an answers file.

    Return the copy and ``tmp_path/answers.toml``.
    """
    root = copy_project(name, tmp_path, dest="proj", files=files)
    answers = tmp_path / "answers.toml"
    answers.write_text(_ANSWERS, encoding="utf-8")
    return root, answers


def _quickstart(root, tmp_path, *argv, prefix=""):
    """Run ``scmd quickstart .

    <argv>`` in ``root``; return its exit, stdout and stderr files for a snapshot,
    below ``prefix``.
    """
    run = run_cli(["quickstart", ".", *argv], root, [(tmp_path, "<tmp>")])
    return {
        prefix + name: _substituted(text, [*_PATTERNS, *_INSTALL])
        for name, text in run.files().items()
    }


def _substituted(text, patterns):
    for pattern, replacement in patterns:
        text = re.sub(pattern, replacement, text)
    return text


def _files(root):
    """Return the relative paths of the files below ``root``."""
    return {
        path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
    }


def _new_files(root, before):
    """Return the files below ``root`` not in ``before``, one per line."""
    return "".join(f"{name}\n" for name in sorted(_files(root) - before))


def _docs(root, prefix="files/docs/", names=None):
    """Return the normalized files of ``root/docs`` (or only ``names``)."""
    found = tree_files(root / "docs", prefix=prefix)
    if names is not None:
        found = {key: found[key] for key in (prefix + name for name in names)}
    return {key: _substituted(text, _PATTERNS) for key, text in found.items()}


@scenario(
    "CH-QSTART-01",
    fixture="roots/test_quickstart",
    intent="-q -a answers outside git: the report (detected releases, "
    "submodules, project path, inventory, help headings, copyright blocks, next "
    "steps, with their Windows form), and the docs folder it writes (conf.py, "
    "index.rst, Makefile, make.bat, BUILDING_DOCS.md, API pages, and a "
    ".gitignore and a .gitattributes of its own, also outside git)",
    note="make.bat is written with CRLF, shown as LF",
)
def test_ch_qstart_01_answers_no_git(tmp_path, snapshot):
    """A copy of ``roots/test_quickstart``, which is no git repository.

    Answers for the project name, author and Markdown; every other is detected.
    """
    root, answers = _project(tmp_path)
    before = _files(root)
    files = _quickstart(root, tmp_path, "-q", "-a", str(answers))
    assert (root / "docs" / "make.bat").read_bytes().count(b"\r\n") > 0
    snapshot({**files, "output.txt": _new_files(root, before), **_docs(root)})


@scenario(
    "CH-QSTART-02",
    fixture="roots/test_quickstart",
    intent="-n dry run: the same report with 'Would create' and 'Would add to' "
    "lines and a 'Run again without -n' step; no file is written",
)
def test_ch_qstart_02_dry_run(tmp_path, snapshot):
    """The same copy and answers as CH-QSTART-01, with ``-n``."""
    root, answers = _project(tmp_path)
    before = _files(root)
    files = _quickstart(root, tmp_path, "-q", "-n", "-a", str(answers))
    snapshot({**files, "output.txt": _new_files(root, before)})


@scenario(
    "CH-QSTART-03",
    fixture="roots/test_quickstart",
    intent="an existing docs folder: with files but no conf.py it is 'in use' "
    "(-q stops, exit 2); with conf.py it stops without -f (exit 2, nothing "
    "changed); with -f it rewrites its files over the user's edits and keeps "
    "the user's other files",
)
def test_ch_qstart_03_existing_docs(tmp_path, snapshot):
    """Case ``in-use``: ``docs/index.md`` only.

    Then a first run writes ``docs``; the user edits ``docs/index.rst`` and adds
    ``docs/usage.rst``; case ``no-force`` runs again, case ``force`` runs with
    ``-f``.
    """
    root, answers = _project(tmp_path, files={"docs/index.md": "# MkDocs\n"})
    in_use = _quickstart(root, tmp_path, "-q", "-a", str(answers), prefix="in-use/")
    shutil.rmtree(root / "docs")
    first = _quickstart(root, tmp_path, "-q", "-a", str(answers))
    assert first["exit.txt"] == "0\n", first
    index = root / "docs" / "index.rst"
    edited = index.read_text(encoding="utf-8") + "\nMy introduction.\n"
    write_files(root, {"docs/index.rst": edited, "docs/usage.rst": "Usage\n=====\n"})
    before = _files(root)
    no_force = _quickstart(root, tmp_path, "-q", "-a", str(answers), prefix="no-force/")
    assert index.read_text(encoding="utf-8") == edited
    force = _quickstart(root, tmp_path, "-q", "-f", "-a", str(answers), prefix="force/")
    snapshot(
        {
            **in_use,
            **no_force,
            **force,
            "force/output.txt": _new_files(root, before),
            **_docs(root, "force/files/docs/", ["index.rst", "usage.rst"]),
        }
    )


def _dupes(tmp_path, files=None):
    """Return a copy of ``qstart-dupes`` with two apps, and its answers.

    The apps are ``src/thing.mlapp`` and ``src/+pkg/viewer.mlapp``, copied from
    ``test_data``.
    """
    app = _APP.read_bytes()
    extra = {"src/thing.mlapp": app, "src/+pkg/viewer.mlapp": app, **(files or {})}
    return _project(tmp_path, "qstart-dupes", files=extra)


@scenario(
    "CH-QSTART-04",
    fixture="qstart-dupes",
    intent="the report's inventory: the names whose file depends on the order "
    "of the search path list the two global helper.m of src/a/ and src/b/, and "
    "not thing.m next to the app thing.mlapp, which lie in one folder (apidoc "
    "warnings for both names on stderr), a malformed .mlapp (not a zip) left "
    "out with a warning of the index, and the count nouns (functions, classes, "
    "script, apps, namespaces)",
    defects=("FT1-R8", "CHF-45"),
)
def test_ch_qstart_04_names_in_two_folders(tmp_path, snapshot):
    """A dry run over names with several files and an app that is no zip file.

    ``src/thing.m`` and ``src/thing.mlapp``, ``src/a/helper.m`` and
    ``src/b/helper.m``, two classes, a script, two namespaces and three apps,
    the third ``src/broken.mlapp``, which is not a zip file.
    """
    root, answers = _dupes(tmp_path, {"src/broken.mlapp": b"not a zip file\n"})
    snapshot(_quickstart(root, tmp_path, "-q", "-n", "-a", str(answers)))


@scenario(
    "CH-QSTART-06",
    fixture="qstart-dupes",
    intent="the report's inventory with no read permission on thing.m and "
    "on an app: both are unreadable, each with a 'cannot be read' warning of the "
    "index, and the names whose file depends on the order of the search path "
    "are helper alone",
    defects=(
        "CHF-45",
        "CHF-46",
    ),
    note="POSIX only; split from CH-QSTART-04",
)
def test_ch_qstart_06_no_permission(tmp_path, snapshot):
    """A dry run of CH-QSTART-04's project with two files unreadable.

    It has no ``broken.mlapp``; ``src/thing.m`` and ``src/+pkg/viewer.mlapp``
    are made unreadable.
    """
    skip_unless_posix("chmod 000 makes a file unreadable")
    root, answers = _dupes(tmp_path)
    locked = [root / "src" / "thing.m", root / "src" / "+pkg" / "viewer.mlapp"]
    for path in locked:
        os.chmod(path, 0)
    if os.access(locked[0], os.R_OK):  # pragma: no cover - as root
        pytest.skip("POSIX only: running as root, chmod 000 does not lock")
    try:
        files = _quickstart(root, tmp_path, "-q", "-n", "-a", str(answers))
    finally:
        for path in locked:
            os.chmod(path, 0o644)
    snapshot(files)


@scenario(
    "CH-QSTART-05",
    fixture="roots/test_quickstart",
    intent="a nitpicky Sphinx build of the docs folder that quickstart wrote: "
    "its warnings (none) and the index page (placeholder comment, API and "
    "Contributing toctrees)",
)
def test_ch_qstart_05_build_generated(tmp_path, snapshot):
    """The docs folder of CH-QSTART-01, built with ``-n`` (as the next steps say)."""
    root, answers = _project(tmp_path)
    files = _quickstart(root, tmp_path, "-q", "-a", str(answers))
    assert files["exit.txt"] == "0\n", files
    result = build(root / "docs", tmp_path, nitpicky=True, pages=["index"])
    assert result.exit == 0
    snapshot({**result.pages(), "warnings.txt": result.warnings()})
