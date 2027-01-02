"""``quickstart.command``: the run of ``scmd quickstart``, by its spec.

Replies are queued for ``input``, git runs in a temporary repository, and
``uv`` is a made-up program on ``PATH``. The runs on the fixtures with
``--quiet`` are the CH-QSTART scenarios of ``characterization``.
"""

import io
import os
import runpy
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from test_api_check_builder import powershell, shell_env
from test_quickstart_write import RECORDER, program, recorded

from sphinxcontrib.matlab import cli, config
from sphinxcontrib.matlab.apidoc.command import main as apidoc
from sphinxcontrib.matlab.command import EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import FileTypeError
from sphinxcontrib.matlab.quickstart import command, detect
from sphinxcontrib.matlab.quickstart import report as report_module

FUNCTION = "function y = f(x)\n% F Doubles x.\ny = 2 * x;\nend\n"


@pytest.fixture(autouse=True)
def alone(tmp_path, monkeypatch):
    """Keep a test from what this system sets up.

    Git finds no repository above ``tmp_path`` and no configuration, pytest-cov
    stays out of the made-up programs, and the install is a version of PyPI.
    """
    empty = tmp_path / "gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in list(os.environ):
        if name in ("GIT_DIR", "GIT_WORK_TREE") or name.startswith(
            ("COV_CORE", "COVERAGE")
        ):
            monkeypatch.delenv(name)
    installed(monkeypatch, "version", "sphinxcontrib-matlabdomain==1.0.0")


def installed(monkeypatch, form, requirement):
    install = detect.Install(form, requirement)
    monkeypatch.setattr(detect, "_install", lambda _dist: install)


@pytest.fixture
def root(tmp_path, monkeypatch):
    """Return a project of one function, which is the working folder."""
    folder = tmp_path / "proj"
    put(folder, {"f.m": FUNCTION})
    monkeypatch.chdir(folder)
    return folder


def put(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")


def git(root, *args):
    identity = ("-c", "user.name=Ada", "-c", "user.email=ada@example.invalid")
    subprocess.run(["git", *identity, *args], cwd=root, check=True, capture_output=True)


def repository(root, files=None):
    """Make ``root`` a git repository with ``files`` committed."""
    put(root, files or {})
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "first")


def replies(monkeypatch, *given):
    """Queue the replies; return the questions that were asked.

    Once the queue is empty a reply is empty, which takes the default. A reply
    that is an exception is raised.
    """
    queue = list(given)
    asked = []

    def reply(prompt):
        asked.append(prompt)
        answer = queue.pop(0) if queue else ""
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr("builtins.input", reply)
    return asked


def run(*argv, types=None):
    return command.main(list(argv), types or file_types())


def conf(root, docs="docs") -> dict[str, Any]:
    """Return the names that the written ``conf.py`` sets."""
    return runpy.run_path(str(root / docs / "conf.py"))


def snapshot(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.parts
    }


# --- The questions -------------------------------------------------------------


def test_the_questions_and_their_defaults(root, monkeypatch, capsys):
    # For the module only: coverage calls importlib's own find_spec at any time.
    util = SimpleNamespace(find_spec=lambda _name: True)
    monkeypatch.setattr(detect, "importlib", SimpleNamespace(util=util))
    asked = replies(monkeypatch)
    assert run() == EXIT_OK
    assert asked == [
        "> Project name [proj]: ",
        "> Author names [The proj authors]: ",
        f"> MATLAB release the code targets [{detect.facts(root).version}]: ",
        "> API pages per namespace or per folder [namespace]: ",
        "> Folders and files not to document (patterns relative to ROOT, "
        "comma-separated) [none]: ",
        "> Markdown pages with MyST [Y/n]: ",
        "> Markdown notes next to the code as API pages (0 found) [y/N]: ",
        "> Make files through uv or plain [plain]: ",
        "> A build guide for contributors (BUILDING_DOCS.md) [Y/n]: ",
        "> API pages committed, or generated before each build [commit]: ",
        "> HTML theme [furo]: ",
        "> Save the answers to a file [y/N]: ",
    ]
    out = capsys.readouterr().out
    assert "1 file indexed" in out
    assert "Saved" not in out
    assert conf(root)["project"] == "proj"
    # The pages are those scmd apidoc writes from the new conf.py.
    assert apidoc(["--conf-dir", "docs", "--check"], file_types()) == EXIT_OK


def test_each_reply_is_checked_and_taken(root, monkeypatch, capsys):
    put(
        root,
        {
            "x,y/g.m": FUNCTION,
            "build/h.m": FUNCTION,
            "notes.md": "Notes.\n",
            "docs/old.txt": "",
        },
    )
    asked = replies(
        monkeypatch,
        # The docs folder, in use: an empty reply asks again.
        "",
        "doc",
        "  My toolbox ",
        "Ada",
        "R2000a",
        "R2024b",
        "both",
        "folder",
        "../x, build/",
        "/x?y/, build/",
        "maybe",
        "YES",
        "",
        "uv",
        "no",
        "generate",
        "alabaster",
        "yes",
        "",
    )
    assert run() == EXIT_OK
    out = capsys.readouterr().out
    for line in (
        "docs is in use: it has files but no conf.py.",
        "* matlab_version R2000a is older than the oldest supported release R2024a.",
        "* group must be 'namespace' or 'folder', not 'both'.",
        "* exclude: '../x' leaves ",
        "* Answer y or n.",
        "1 file indexed",
        "Saved the answers: --answers",
    ):
        assert line in out
    assert "> Markdown notes next to the code as API pages (1 found) [Y/n]: " in asked
    values = conf(root, "doc")
    assert values["project"] == "My toolbox"
    assert values["matlab_src_exclude_patterns"][-2:] == ["/x?y/", "build/"]
    assert values["html_theme"] == "alabaster"
    assert not (root / "doc" / "BUILDING_DOCS.md").exists()
    with (root / "scmd-quickstart.toml").open("rb") as stream:
        saved = tomllib.load(stream)
    assert saved == {
        "project": "My toolbox",
        "author": "Ada",
        "matlab_version": "R2024b",
        "group": "folder",
        "theme": "alabaster",
        "exclude": ["/x?y/", "build/"],
        "markdown": True,
        "sidecars": True,
        "make": "uv",
        "guide": False,
        "api_pages": "generate",
        "napoleon_custom_sections": [],
    }


def test_a_saved_answers_file_gives_the_same_run(root, monkeypatch, capsys):
    name = 'A "quoted" \\ name\x7f'
    replies(monkeypatch, name, "", "", "", "", "n", "", "", "", "", "y", "a.toml")
    assert run() == EXIT_OK
    first = snapshot(root / "docs")
    assert (
        (root / "a.toml")
        .read_text(encoding="utf-8")
        .startswith(
            "# Answers of scmd quickstart: --answers FILE reads them back.\nproject = "
        )
    )
    shutil.rmtree(root / "docs")
    asked = replies(monkeypatch)
    assert run("-q", "-a", "a.toml") == EXIT_OK
    assert asked == []
    assert snapshot(root / "docs") == first
    assert conf(root)["project"] == name


def test_the_napoleon_question(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    block = "function f\n% F Does.\n%\n% Gadgets:\n%   one\nend\n"
    put(root, {f"f{n}.m": block for n in range(detect.SECTION_FILES)})
    monkeypatch.chdir(root)
    asked = replies(monkeypatch)
    assert run("-n") == EXIT_OK
    assert "> Use these napoleon_custom_sections [Y/n]: " in asked
    out = capsys.readouterr().out
    assert "Help headings in 10 or more files, and their variants:\n" in out
    for reply, sections in (("y", ["Gadgets"]), ("n", [])):
        # The second run writes over the file of the first.
        replies(monkeypatch, *[""] * 11, reply, "y", "out.toml", "y")
        assert run("-n") == EXIT_OK
        with (root / "out.toml").open("rb") as stream:
            found = tomllib.load(stream)["napoleon_custom_sections"]
        assert [entry if isinstance(entry, str) else entry[0] for entry in found] == (
            sections
        )
    # A quiet run takes them without showing them.
    asked = replies(monkeypatch)
    capsys.readouterr()
    assert run("-q") == EXIT_OK
    assert asked == []
    assert "Help headings in 10" not in capsys.readouterr().out
    assert conf(root)["napoleon_custom_sections"] == ["Gadgets"]


@pytest.mark.parametrize(
    ("group", "most", "theme", "pages"),
    [
        # Five files of one folder are two API pages: the root page and that of
        # Global.
        pytest.param("namespace", 1, "shibuya", 2, id="above"),
        pytest.param("namespace", 2, "furo", 2, id="at-the-limit-with-more-files"),
        # Five folders are six pages by folder, and two by namespace.
        pytest.param("folder", 5, "shibuya", 6, id="by-the-answer-folder"),
    ],
)
def test_the_theme_by_the_number_of_api_pages(
    root, monkeypatch, capsys, group, most, theme, pages
):
    # By folder, each of the four files is in a folder of its own.
    folder = "{n}/" if group == "folder" else ""
    files = {f"{folder.format(n=n)}g{n}.m": f"function g{n}()\nend\n" for n in range(4)}
    put(root, files)
    put(root, {"a.toml": f'group = "{group}"\n'})
    monkeypatch.setattr(detect, "LARGE_PROJECT_PAGES", most)
    monkeypatch.setattr(report_module, "LARGE_PROJECT_PAGES", most)
    asked = replies(monkeypatch)
    assert run("-n", "-a", "a.toml") == EXIT_OK
    assert f"> HTML theme [{theme}]: " in asked
    out = capsys.readouterr().out
    assert "5 files indexed" in out
    assert (f"suggested for {pages} API pages" in out) == (theme == "shibuya")


# --- The answers file -----------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param(None, "No such file or directory.", id="missing"),
        pytest.param("folder", "--answers a.toml: it is a folder.", id="a-folder"),
        pytest.param(b"project = ", "Invalid value", id="no-toml"),
        pytest.param(b"project = '\xff'", "can't decode byte", id="not-utf-8"),
        pytest.param(b"a = " + b"1" * 5000, "Exceeds the limit", id="long-int"),
        pytest.param(b"a = " + b"[" * 100_000, "recursion", id="nested-too-deep"),
        pytest.param(
            b"b = 1\na = 2", "unknown keys a, b; the keys are project,", id="keys"
        ),
        pytest.param(
            b"markdown = 1", "markdown must be true or false, not 1.", id="bool"
        ),
        pytest.param(
            b"make = 'x'", "make must be 'uv' or 'plain', not 'x'.", id="choice"
        ),
        pytest.param(b"project = ' '", "project must be a text, not ' '.", id="blank"),
        pytest.param(b"theme = 1", "theme must be a text, not 1.", id="text"),
        pytest.param(
            b"matlab_version = 'x'",
            "matlab_version must look like 'R2026a' or 'R2025b'; got 'x'.",
            id="version",
        ),
        pytest.param(
            b"exclude = 'a'", "exclude must be a list of glob patterns.", id="list"
        ),
        pytest.param(
            b"exclude = [1]", "exclude: 1 is not a glob pattern.", id="pattern"
        ),
        pytest.param(
            b"napoleon_custom_sections = 'a'",
            "napoleon_custom_sections must be a list, not 'a'.",
            id="sections",
        ),
        pytest.param(
            b"napoleon_custom_sections = [['a']]",
            "must be a list of headings and [heading, style] pairs, not ['a'].",
            id="one-of-a-pair",
        ),
        pytest.param(
            b"napoleon_custom_sections = [['a', 1]]",
            "[heading, style] pairs, not ['a', 1].",
            id="pair-of-no-texts",
        ),
        pytest.param(
            b"markdown = false\nsidecars = true",
            "sidecars = true needs markdown = true.",
            id="sidecars-without-markdown",
        ),
        pytest.param(
            b"search_path = 'a'",
            "search_path must be a list of folders, not 'a'.",
            id="search-path",
        ),
        pytest.param(
            b"off_path_folders = ['/+p/']",
            "off_path_folders: '/+p/' is a namespace folder, which MATLAB refuses on "
            "its path; / brings its files.",
            id="off-path-folders",
        ),
        pytest.param(
            b"search_path = ['/']\noff_path_folders = ['/']",
            "/ is in both search_path and off_path_folders.",
            id="in-both-lists",
        ),
        pytest.param(
            b"search_path = ['/gone/x/', '/SRC/']",
            "search_path: /SRC/ is /src/ on disk; write it in the same letter case.",
            id="a-folder-in-another-case",
        ),
    ],
)
def test_a_bad_answers_file(root, capsys, content, message):
    put(root, {"src/h.m": FUNCTION})
    if content == "folder":
        (root / "a.toml").mkdir()
    elif content is not None:
        (root / "a.toml").write_bytes(content)
    before = snapshot(root)
    assert run("-q", "-a", "a.toml") == EXIT_USAGE
    err = capsys.readouterr().err
    assert err.startswith("scmd quickstart: error: ")
    assert message in err
    assert snapshot(root) == before


# The three kinds of project: what conf.py lists, and whether it says that the
# order is a guess. The last file is an answers file with the two lists.
TOML = '[folders]\npath = ["tools", "src"]\n'
PRJ = '<Info Ref="{}" Type="Relative"/>'


@pytest.mark.parametrize(
    ("files", "path", "off_path", "guess"),
    [
        pytest.param(
            {"matlab.toml": TOML}, ["/", "/tools/", "/src/"], [], False, id="toml"
        ),
        pytest.param(
            {
                "resources/project/a.xml": PRJ.format("tools"),
                "resources/project/b.xml": PRJ.format("src"),
            },
            ["/src/", "/tools/"],
            [],
            False,
            id="prj",
        ),
        pytest.param(
            {}, ["/", "/data/", "/src/", "/tools/"], [], True, id="no-project"
        ),
        pytest.param(
            {
                "matlab.toml": TOML,
                "a.toml": 'search_path = ["/src", "/"]\noff_path_folders = ["/data"]\n',
            },
            ["/src/", "/"],
            ["/data/"],
            False,
            id="the-answers-file",
        ),
        pytest.param(
            {"matlab.toml": TOML, "a.toml": 'off_path_folders = ["/tools/"]\n'},
            ["/", "/src/"],
            ["/tools/"],
            False,
            id="off-the-path-by-the-answers-file",
        ),
    ],
)
def test_the_search_path_of_conf_py(root, files, path, off_path, guess):
    code = {f"{name}/{name}_f.m": FUNCTION for name in ("src", "tools", "data")}
    put(root, code | files)
    answers = ("-a", "a.toml") if "a.toml" in files else ()
    assert run("-q", *answers) == EXIT_OK
    values = conf(root)
    assert values["matlab_src_search_path"] == path
    assert values["matlab_src_off_path_folders"] == off_path
    text = (root / "docs" / "conf.py").read_text(encoding="utf-8")
    assert ("This order is a guess" in text) == guess
    # The written project builds: the pages are those of its search path.
    assert apidoc(["--conf-dir", "docs", "--check"], file_types()) == EXIT_OK


def test_the_saved_answers_keep_the_lists_of_the_answers_file(root, monkeypatch):
    # A pair of napoleon_custom_sections is a list in the list.
    sections = '["Notes", ["Outputs", "params_style"]]'
    answers = f'search_path = ["/src/"]\nnapoleon_custom_sections = {sections}\n'
    put(root, {"src/g.m": FUNCTION, "a.toml": answers})
    replies(monkeypatch, *[""] * 11, "y", "b.toml")
    assert run("-a", "a.toml") == EXIT_OK
    with (root / "b.toml").open("rb") as stream:
        saved = tomllib.load(stream)
    assert saved["search_path"] == ["/src/"]
    assert "off_path_folders" not in saved
    assert saved["napoleon_custom_sections"] == ["Notes", ["Outputs", "params_style"]]
    assert '    ["Outputs", "params_style"],\n' in (root / "b.toml").read_text("utf-8")


def test_an_answers_file_with_a_byte_order_mark(root):
    (root / "a.toml").write_bytes(b'\xef\xbb\xbfproject = "Marked"\n')
    assert run("-q", "-a", "a.toml") == EXIT_OK
    assert conf(root)["project"] == "Marked"


def test_a_reply_that_is_no_text_is_asked_again(root, monkeypatch, capsys):
    bad = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
    put(root, {"docs/x": ""})
    asked = replies(monkeypatch, bad, "doc", bad, *[""] * 11, "y", bad, "a.toml")
    assert run("-n") == EXIT_OK
    assert asked[0] == asked[1] == "> Sphinx source folder, relative to ROOT: "
    assert asked[2] == asked[3] == "> Project name [proj]: "
    assert capsys.readouterr().out.count("* 'utf-8' codec") == 3
    assert (root / "a.toml").exists()


@pytest.mark.parametrize("dry_run", [False, True])
def test_force_says_which_pages_it_removes(root, capsys, dry_run):
    put(root, {"+p/g.m": FUNCTION})
    assert run("-q") == EXIT_OK
    shutil.rmtree(root / "+p")
    capsys.readouterr()
    assert run("-q", "-f", *(["-n"] if dry_run else [])) == EXIT_OK
    verb = "Would remove file" if dry_run else "Removing file"
    assert f"{verb} docs/API/p.rst.\n" in capsys.readouterr().out
    assert (root / "docs" / "API" / "p.rst").exists() is dry_run


@pytest.mark.parametrize(
    ("name", "message"),
    [
        pytest.param("f.m/docs", "f.m is a file.", id="below-a-file"),
        pytest.param("d\udcff", "is not valid UTF-8.", id="not-utf-8"),
    ],
)
def test_a_docs_folder_that_cannot_be_written(root, capsys, name, message):
    repository(root)
    before = snapshot(root)
    assert run("-q", "-o", name) == EXIT_USAGE
    assert message in capsys.readouterr().err
    assert snapshot(root) == before


def test_a_docs_folder_deeper_in_the_project(root):
    assert run("-q", "-o", "site/en") == EXIT_OK
    assert conf(root, "site/en")["matlab_src_code_project_root"] == "../.."


def test_sections_of_the_answers_file_are_taken_as_they_are(root, capsys):
    put(root, {"a.toml": 'napoleon_custom_sections = ["A", ["B", "params_style"]]\n'})
    assert run("-q", "-a", "a.toml") == EXIT_OK
    assert conf(root)["napoleon_custom_sections"] == ["A", ("B", "params_style")]


# --- Stops before anything is written ------------------------------------------


@pytest.mark.parametrize(
    ("files", "argv", "message"),
    [
        pytest.param({}, ["nowhere"], "ROOT 'nowhere' is not a folder.", id="root"),
        pytest.param({}, ["-o", "."], "must be inside ROOT.", id="docs-is-root"),
        pytest.param({}, ["-o", ".."], "must be inside ROOT.", id="docs-above"),
        pytest.param(
            {"docs": "a file"},
            [],
            "docs is in use: it has files but no conf.py. Choose another folder "
            "with -o.",
            id="docs-is-a-file",
        ),
        pytest.param(
            {"docs/conf.py": ""},
            [],
            "docs/conf.py exists, so nothing is written (--force rewrites",
            id="conf",
        ),
        pytest.param(
            {".gitmodules": '[submodule "a"]\n\tpath = ../a\n'},
            [],
            ".gitmodules: ",
            id="submodule",
        ),
    ],
)
def test_a_stop(root, capsys, files, argv, message):
    put(root, files)
    before = snapshot(root)
    assert run("-q", *argv) == EXIT_USAGE
    assert message in capsys.readouterr().err
    assert snapshot(root) == before


def test_a_docs_folder_that_cannot_be_listed(root, monkeypatch, capsys):
    (root / "docs").mkdir()

    def refuse(path):
        assert Path(path) == root / "docs"
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(command.os, "listdir", refuse)
    assert run("-q") == EXIT_USAGE
    assert "cannot read " in capsys.readouterr().err


def test_a_docs_folder_on_another_drive(monkeypatch):
    def refuse(_paths):
        raise ValueError("Paths don't have the same drive")

    monkeypatch.setattr(command.os.path, "commonpath", refuse)
    assert not command._inside("D:/docs", "C:/proj")


def test_settings_of_a_file_type_that_clash(root, monkeypatch, capsys):
    def refuse(_types):
        raise FileTypeError("Toy: bad.")

    monkeypatch.setattr(config, "table", refuse)
    assert run("-q") == EXIT_USAGE
    assert capsys.readouterr().err == "scmd quickstart: error: Toy: bad.\n"


@pytest.mark.parametrize(
    ("dry_run", "project", "changed", "stops"),
    [
        (False, "uv", ("pyproject.toml", ".gitignore", ".gitattributes"), True),
        (True, "uv", ("pyproject.toml", ".gitignore", ".gitattributes"), True),
        # The run writes neither of the root's git files.
        (False, "uv", (".gitignore", ".gitattributes"), False),
        # Without a uv project, uv add never runs: the file stays as it is.
        (False, "no uv", ("pyproject.toml",), False),
        # As before the first commit: the run goes on and prints uv add.
        (False, "uv, untracked", ("pyproject.toml",), False),
    ],
    ids=["all", "all-dry-run", "root-git-files", "no-uv-project", "untracked"],
)
def test_uncommitted_changes(
    root, monkeypatch, capsys, dry_run, project, changed, stops
):
    monkeypatch.setattr(command.write, "uv_path", lambda: None)
    committed = "untracked" not in project
    files = {".gitignore": "a\n", ".gitattributes": ""}
    files |= {"pyproject.toml": ""} if committed else {}
    repository(root, files | ({} if project == "no uv" else {"uv.lock": ""}))
    # Each still TOML, so that the run reads the uv project.
    put(root, dict.fromkeys(changed, "# b\n"))
    before = snapshot(root)
    code = run("-q", *(["-n"] if dry_run else []))
    out, err = capsys.readouterr()
    message = (
        "pyproject.toml has uncommitted changes: commit or stash them first, so "
        "that git status shows exactly the edits of scmd quickstart."
    )
    if not stops:
        assert code == EXIT_OK
        assert message not in out + err
        assert (root / "docs" / "conf.py").exists()
    elif dry_run:
        assert code == EXIT_OK
        assert f"Would stop: {message}" in out
    else:
        assert code == EXIT_USAGE
        assert message in err
    if stops:
        assert snapshot(root) == before
    untracked = (
        "git does not track pyproject.toml, so git restore could not undo uv add; run:"
    )
    assert (untracked in out) is (not committed)
    for name in changed:
        assert (root / name).read_text(encoding="utf-8") == "# b\n"


# --- Git and the dependencies ---------------------------------------------------


def ignored(root, *paths):
    """Return the paths that git ignores in ``root``, as written."""
    found = subprocess.run(
        ["git", "check-ignore", "-z", "--stdin"],
        cwd=root,
        input="\0".join(paths).encode("utf-8"),
        capture_output=True,
        check=False,
    )
    return set(found.stdout.decode("utf-8").split("\0")) - {""}


def with_crlf(root, *paths):
    """Return the paths that git gives ``eol=crlf`` in ``root``, as written."""
    found = subprocess.run(
        ["git", "check-attr", "-z", "--stdin", "eol"],
        cwd=root,
        input="\0".join(paths).encode("utf-8"),
        capture_output=True,
        check=True,
    )
    # Each path gives three parts, each ended by a NUL: the path, the
    # attribute and its value.
    parts = found.stdout.decode("utf-8").split("\0")[:-1]
    pairs = zip(parts[::3], parts[2::3], strict=True)
    return {path for path, value in pairs if value == "crlf"}


def changed_paths(root):
    """Return what ``git status`` shows in ``root``, each untracked file too."""
    found = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return {entry[3:] for entry in found.stdout.decode("utf-8").split("\0") if entry}


@pytest.mark.parametrize(
    ("dry_run", "docs"),
    [
        (False, "docs"),
        (True, "docs"),
        # The lines name no folder, so git reads nothing of its name.
        (False, "#[docs] !"),
        pytest.param(
            False,
            "a*?\\",
            marks=pytest.mark.skipif(
                sys.platform == "win32", reason="no * ? or \\ in a Windows name"
            ),
        ),
    ],
)
def test_the_lines_for_git(root, monkeypatch, capsys, dry_run, docs):
    # A batch file of the project, committed with CRLF; text=auto is unset.
    repository(root, {"build.bat": "@echo off\r\necho built\r\n"})
    # The theme, then no answers file, which a dry run would offer.
    replies(monkeypatch, *[""] * 9, "generate", "", "n")
    assert run("-o", docs, *(["-n"] if dry_run else [])) == EXIT_OK
    out = capsys.readouterr().out
    verb = "Would add to" if dry_run else "Adding to"
    for line in (
        f"{verb} {docs}/.gitignore: /_build/\n",
        f"{verb} {docs}/.gitignore: /API/\n",
        f"{verb} {docs}/.gitattributes: /make.bat text eol=crlf\n",
    ):
        assert line in out
    assert not (root / ".gitignore").exists()
    assert not (root / ".gitattributes").exists()
    pages, built = f"{docs}/API/index.rst", f"{docs}/_build/html/index.html"
    others = ("API/x.rst", "_build/x.html", f"{docs}/x/API/x.rst")
    expected = set() if dry_run else {pages, built}
    assert ignored(root, pages, built, *others) == expected
    # The make.bat of the docs folder alone gets CRLF, not one below it.
    make_bat = f"{docs}/make.bat"
    below = (f"{docs}/x/make.bat", "make.bat")
    assert with_crlf(root, make_bat, *below) == (set() if dry_run else {make_bat})
    # Git shows the docs folder alone: build.bat is left as it was committed.
    changed = changed_paths(root)
    assert "build.bat" not in changed
    assert all(path.startswith(f"{docs}/") for path in changed)
    assert bool(changed) is not dry_run
    # A second run finds the lines and adds none.
    replies(monkeypatch, *[""] * 9, "generate")
    assert run("-o", docs, "-f", "-n") == EXIT_OK
    assert ("add to " in capsys.readouterr().out) is dry_run
    # With the pages committed, -f takes out the line that ignored them; once
    # it is out, or where a dry run wrote none, nothing is said.
    steps = [(True, None)]
    if not dry_run:
        steps = [(True, "Would remove from"), (False, "Removing from"), (True, None)]
    for dry, verb in steps:
        replies(monkeypatch, *[""] * 9, "commit")
        assert run("-o", docs, "-f", *(["-n"] if dry else [])) == EXIT_OK
        out = capsys.readouterr().out
        said = [line for line in out.splitlines() if "/.gitignore: /API/" in line]
        assert said == (
            []
            if verb is None
            else [f"{verb} {docs}/.gitignore: /API/ (the API pages are committed)"]
        )
    expected = set() if dry_run else {built}
    assert ignored(root, pages, built) == expected


def made_up_uv(tmp_path, monkeypatch, status=0):
    """Put a made-up ``uv`` before the real programs; return its log."""
    folder, log = tmp_path / "bin", tmp_path / "uv.log"
    program(folder, "uv", RECORDER.format(log=str(log), status=status))
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    return log


@pytest.mark.parametrize(
    ("case", "header"),
    [
        ("dry-run", "Would run:\n"),
        ("no-git", "Not in a git repository; run:\n"),
        ("no-uv", "uv was not found; run:\n"),
        (
            "batch-uv",
            "uv is a batch file here, not the program uv.exe that make.bat needs; "
            "install uv with its installer, then run:\n",
        ),
        # uv would look for a pyproject.toml above ROOT and edit that one.
        ("no-pyproject", "Install the docs dependencies:\n  uv init --bare\n"),
    ],
)
def test_a_uv_project_that_runs_no_uv(
    root, tmp_path, monkeypatch, capsys, case, header
):
    put(root, {"uv.lock": ""})
    if case != "no-pyproject":
        put(root, {"pyproject.toml": "[project]\n"})
    if case != "no-git":
        repository(root)
    log = made_up_uv(tmp_path, monkeypatch)
    if case == "no-uv":
        monkeypatch.setattr(command.write, "uv_path", lambda: None)
    elif case == "batch-uv" and sys.platform == "win32":
        # A real uv.cmd, first on PATH: the made-up uv of Windows is a .bat.
        bat = tmp_path / "bin" / "uv.bat"
        bat.rename(bat.with_suffix(".cmd"))
    elif case == "batch-uv":
        monkeypatch.setattr(command.write, "uv_path", lambda: str(log) + ".CMD")
    assert run("-q", *(["-n"] if case == "dry-run" else [])) == EXIT_OK
    out = capsys.readouterr().out
    assert f"{header}  uv add --frozen --group docs " in out
    assert not log.exists()


@pytest.mark.parametrize("status", [0, 1])
def test_uv_add(root, tmp_path, monkeypatch, capsys, status):
    repository(root, {"uv.lock": "", "pyproject.toml": "[project]\n"})
    log = made_up_uv(tmp_path, monkeypatch, status)
    installed(monkeypatch, "editable", "/src/matlabdomain")
    # On Windows the made-up uv is a .bat, which a run does not start, and
    # cmd.exe reads the < and > of "sphinx>=8.0" as redirections; the real uv
    # is an .exe.
    monkeypatch.setattr(command.write, "batch_file", lambda _program: False)
    monkeypatch.setattr(command.write, "requirements", lambda *_: ("furo",))
    code = run("-q")
    out, err = capsys.readouterr()
    assert "Running uv add --frozen --group docs " in out
    calls = recorded(log)
    if status:
        assert code == EXIT_PROBLEMS
        assert " failed:\nout " in err
        assert len(calls) == 1
        assert not (root / "docs").exists()
    else:
        assert code == EXIT_OK
        added = ["add", "--frozen", "--group", "docs"]
        editable = [*added, "--editable", "/src/matlabdomain"]
        assert calls[1] == [editable, str(root.resolve())]
        assert "after the commands above" not in out
        # A contributor's guide names no folder of this machine.
        guide = (root / "docs" / "BUILDING_DOCS.md").read_text(encoding="utf-8")
        assert "/src/matlabdomain" not in guide
        assert "sphinxcontrib-matlabdomain" in guide


@pytest.mark.parametrize(
    ("files", "answers", "lines"),
    [
        pytest.param(
            {}, "make = 'uv'", ["  uv init --bare", "  uv add "], id="uv-make"
        ),
        pytest.param(
            {"pyproject.toml": ""},
            "make = 'uv'",
            ["  uv add "],
            id="uv-make-with-pyproject",
        ),
        pytest.param({}, "make = 'plain'", ["  pip install "], id="plain"),
    ],
)
def test_the_dependencies_of_a_project_without_uv(root, capsys, files, answers, lines):
    put(root, {**files, "a.toml": answers})
    assert run("-q", "-a", "a.toml") == EXIT_OK
    out = capsys.readouterr().out
    body = out.split("Install the docs dependencies:\n")[1]
    for found, start in zip(body.splitlines(), lines, strict=False):
        assert found.startswith(start)


SHELL_CHANGED = "sphinxcontrib-matlabdomain @ https://host/$x.whl"


@pytest.mark.parametrize("case", ["run", "dry-run", "plain"])
@pytest.mark.parametrize(
    "place",
    [
        # The install, where it is from, and the arguments of its uv add.
        (("editable", "/src/$x"), "/src/$x", ["--editable", "/src/$x"]),
        (("url", SHELL_CHANGED), "https://host/$x.whl", [SHELL_CHANGED]),
    ],
)
def test_an_install_from_a_place_a_shell_would_change(
    root, tmp_path, monkeypatch, capsys, case, place
):
    """The command that installs it runs, but is never printed."""
    install, source, added = place
    if case != "plain":
        repository(root, {"uv.lock": "", "pyproject.toml": "[project]\n"})
    log = made_up_uv(tmp_path, monkeypatch)
    installed(monkeypatch, *install)
    # As in test_uv_add: the made-up uv of Windows is a batch file, which a
    # run does not start, and gets no < or >.
    monkeypatch.setattr(command.write, "batch_file", lambda _program: False)
    monkeypatch.setattr(command.write, "requirements", lambda *_: ("furo",))
    assert run("-q", *(["-n"] if case == "dry-run" else [])) == EXIT_OK
    out = capsys.readouterr().out
    not_printed = (
        f"  Not printed: the command that installs matlabdomain from {source}, "
        'since a shell may change its $, %, `, " or !. Install it from there '
        "yourself.\n"
    )
    uv_add = ["add", "--frozen", "--group", "docs"]
    if case == "run":
        assert f"Running the command that installs matlabdomain from {source}\n" in out
        assert recorded(log)[1][0] == [*uv_add, *added]
        assert "Not printed" not in out
    else:
        first = "  uv add --frozen --group docs furo\n" if case == "dry-run" else ""
        assert first or "  pip install furo\n" in out
        assert f"{first}{not_printed}" in out
        assert not log.exists()
    assert "--editable" not in out
    assert "pip install -e" not in out
    assert "$x" not in out.replace(source, "")


@pytest.mark.parametrize("submodules", [None, ("lib",)])
def test_git_reads_the_submodules(root, monkeypatch, submodules):
    """What git reads in .gitmodules replaces what detect reads without it."""
    put(root, {"lib/g.m": FUNCTION.replace("f(x)", "g(x)")})
    state = command.write.GitState(submodules=submodules)
    monkeypatch.setattr(command.write, "git_state", lambda _root: state)
    assert run("-q") == EXIT_OK
    pages = (root / "docs" / "API").rglob("*.rst")
    text = "".join(page.read_text(encoding="utf-8") for page in pages)
    assert ("mat:autofunction:: g\n" in text) is (submodules is None)


RUNNING = "sphinxcontrib-matlabdomain>=1.1.0.dev4"


@pytest.mark.parametrize(
    ("form", "requirement", "guide"),
    [
        # A folder of this machine: the running version is the lowest, so pip
        # takes no older release, which could not build the pages.
        ("url", "sphinxcontrib-matlabdomain @ file:///x.whl", RUNNING),
        ("editable", "/src/matlabdomain", RUNNING),
        (
            "url",
            "sphinxcontrib-matlabdomain @ https://host/x.whl",
            "sphinxcontrib-matlabdomain @ https://host/x.whl",
        ),
        # An address that a shell may change.
        ("url", SHELL_CHANGED, RUNNING),
    ],
)
def test_the_install_a_guide_names(root, monkeypatch, form, requirement, guide):
    installed(monkeypatch, form, requirement)
    monkeypatch.setattr(command, "version", lambda: "1.1.0.dev4+g1a2b3c4")
    assert run("-q") == EXIT_OK
    text = (root / "docs" / "BUILDING_DOCS.md").read_text(encoding="utf-8")
    assert f'pip install "sphinx>=8.0" "{guide}" ' in text
    assert "/src/matlabdomain" not in text
    assert "file:" not in text


_WINDOWS_LABELS = {
    "cmd": (
        "On Windows, where make.bat runs only its first target, in cmd.exe:",
        "On Windows:",
    ),
    "powershell": ("In PowerShell:", "On Windows:"),
}


def windows_commands(out: str, shell: str) -> list[str]:
    """Return the commands of the report's next steps for one Windows shell."""
    commands, taking = [], False
    for line in out.split("Next steps:\n", 1)[1].splitlines():
        if line.startswith("       "):
            if taking:
                commands.append(line.strip())
        else:
            taking = line.strip() in _WINDOWS_LABELS[shell]
    return commands


def test_the_windows_commands_of_the_report(root, capsys):
    assert run("-q") == EXIT_OK
    out = capsys.readouterr().out
    targets = [".\\make.bat clean", ".\\make.bat html"]
    called = [f"call {target}" for target in targets]
    checks = [".\\make.bat apidoc-check", ".\\make.bat matlab-api-check"]
    assert windows_commands(out, "cmd") == [
        "set SPHINXOPTS=-n",
        *called,
        "set SPHINXOPTS=",
        "set SPHINXOPTS=-n -W",
        *called,
        "set SPHINXOPTS=",
        *checks,
    ]
    assert windows_commands(out, "powershell") == [
        '$env:SPHINXOPTS = "-n"',
        *targets,
        "Remove-Item Env:SPHINXOPTS",
        '$env:SPHINXOPTS = "-n -W"',
        *targets,
        "Remove-Item Env:SPHINXOPTS",
        *checks,
    ]


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe and PowerShell")
@pytest.mark.parametrize("shell", ["cmd", "powershell", "pwsh"])
def test_the_windows_commands_of_the_report_run(root, capsys, shell):
    """The commands as printed, each shell's own, in one session of it."""
    assert run("-q") == EXIT_OK
    commands = windows_commands(
        capsys.readouterr().out, "cmd" if shell == "cmd" else "powershell"
    )
    docs = root / "docs"
    if shell == "cmd":
        # A batch file goes on after a batch file it starts only with call.
        # The builds have it as printed; the lines "On Windows:", which are
        # for PowerShell too, get it here.
        lines = [
            f"call {line}" if line.startswith(".\\") else line for line in commands
        ]
        script = "".join(f"@{line}\n@if errorlevel 1 exit /b 1\n" for line in lines)
        (docs / "run.bat").write_text(script, encoding="ascii")
        arguments = ["cmd", "/d", "/c", ".\\run.bat"]
    else:
        # Windows PowerShell 5.1 counts a native program's stderr as an error,
        # so each status is the program's own.
        script = "".join(
            f"{line}\nif ($LASTEXITCODE) {{ exit $LASTEXITCODE }}\n"
            for line in commands
        )
        arguments = powershell(shell, script)
    done = subprocess.run(
        arguments,
        cwd=docs,
        env=shell_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert (docs / "_build" / "html" / "index.html").exists()
    assert (docs / "_build" / "matlab-api-check" / "api-check.txt").exists()


# --- Endings --------------------------------------------------------------------


@pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
def test_an_interrupted_question(root, monkeypatch, capsys, error):
    replies(monkeypatch, error)
    before = snapshot(root)
    assert run() == EXIT_PROBLEMS
    out, err = capsys.readouterr()
    assert out == "\n[Interrupted.]\n"
    assert err == ""
    assert snapshot(root) == before


@pytest.mark.parametrize(
    "at", [0, 1, 2], ids=["whether", "which-file", "write-it-over"]
)
def test_the_end_of_input_at_the_save_question(root, monkeypatch, capsys, at):
    saved = root / "scmd-quickstart.toml"
    # Other content, so that the third question is asked.
    saved.write_text("# mine\n", encoding="utf-8")
    # Eleven questions come first; a dry run offers yes.
    replies(monkeypatch, *[""] * 11, *["y", ""][:at], EOFError())
    assert run("-n") == EXIT_OK
    assert "Saved" not in capsys.readouterr().out
    assert saved.read_text(encoding="utf-8") == "# mine\n"


def _saved_text(root, monkeypatch):
    """Return the answers file that a dry run with the defaults saves."""
    replies(monkeypatch, *[""] * 11, "y", "")
    assert run("-n") == EXIT_OK
    file = root / "scmd-quickstart.toml"
    text = file.read_text(encoding="utf-8")
    file.unlink()
    return text


@pytest.mark.parametrize(
    ("given", "before", "reply", "saved"),
    [
        (False, None, "", True),
        (False, "same", "", True),
        # As a Windows checkout gives a committed file: the same answers.
        (False, "crlf", "", True),
        # As Windows PowerShell 5.1 writes UTF-8: the same answers.
        (False, "bom", "", True),
        (False, "other", "", False),
        (False, "other", "n", False),
        (False, "other", "y", True),
        (True, "same", "", True),
        (True, "bom", "", True),
        (True, "other", "", False),
        (True, "other", "YES", True),
    ],
    ids=[
        "new",
        "same",
        "same-with-crlf",
        "same-with-bom",
        "other-default-no",
        "other-no",
        "other-yes",
        "answers-same",
        "answers-same-with-bom",
        "answers-other-no",
        "answers-other-yes",
    ],
)
def test_saving_over_an_answers_file(
    root, monkeypatch, capsys, given, before, reply, saved
):
    text = _saved_text(root, monkeypatch)
    # The file of --answers holds every answer, so only the saving is asked.
    file = root / ("a.toml" if given else "scmd-quickstart.toml")
    content = {
        None: None,
        "same": text,
        "crlf": text.replace("\n", "\r\n"),
        "bom": "\ufeff" + text.replace("\n", "\r\n"),
        "other": text + "# mine\n",
    }[before]
    if content is not None:
        file.write_text(content, encoding="utf-8", newline="")
    questions = replies(monkeypatch, *[""] * (0 if given else 11), "y", "", reply)
    capsys.readouterr()
    assert run("-n", *(["-a", "a.toml"] if given else [])) == EXIT_OK
    question = f"> {file.as_posix()} exists; write it over? [y/N]: "
    # Only a file with other content is asked for.
    assert (question in questions) is (before == "other")
    assert ("Saved the answers" in capsys.readouterr().out) is saved
    # Path.read_text takes newline from Python 3.13 on.
    written = file.read_bytes().decode("utf-8")
    assert written == (text if saved else content)


def fails_unnamed(monkeypatch, path: Path, method: str) -> None:
    """Make a method of `Path` fail for ``path`` with an error that names no file.

    Reading or writing a file that another program holds locked does so on
    Windows (CHF-77). Every other path goes to the method itself.
    """
    original = getattr(Path, method)

    def failing(self: Path, *rest, **options):
        if Path(os.path.abspath(self)) == path:
            raise PermissionError(13, "Permission denied")
        return original(self, *rest, **options)

    monkeypatch.setattr(Path, method, failing)


# Each row: the file, the arguments, and the method of Path that fails for it
# without a name (None: a folder in the file's place).
@pytest.mark.parametrize(
    ("name", "argv", "method"),
    [
        pytest.param("docs/index.rst", ["-f"], None, id="a-docs-file"),
        pytest.param("docs/API/global.rst", ["-f"], None, id="an-api-page"),
        # Committed pages, the default: remove_lines reads .gitignore first.
        pytest.param(
            "docs/.gitignore", ["-f"], "read_bytes", id="remove-read-names-no-file"
        ),
        pytest.param(
            "docs/.gitignore", ["-f"], "write_bytes", id="append-write-names-no-file"
        ),
        pytest.param(
            "docs/.gitattributes",
            ["-f"],
            "read_bytes",
            id="missing-read-names-no-file",
        ),
        pytest.param(
            "docs/.gitignore",
            ["-f", "-a", "a.toml"],
            "read_bytes",
            id="generated-pages-read-names-no-file",
        ),
    ],
)
def test_a_file_that_cannot_be_written(root, monkeypatch, capsys, name, argv, method):
    put(root, {"docs/conf.py": "", "a.toml": "api_pages = 'generate'"})
    if method is None:
        (root / name).mkdir(parents=True)
    else:
        fails_unnamed(monkeypatch, Path(os.path.abspath(root / name)), method)
    assert run("-q", *argv) == EXIT_PROBLEMS
    assert f"cannot write {(root / name).as_posix()} (" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("no/such.toml", " ("),
        ("f.m/a.toml", " ("),
        ("folder", ": it is a folder."),
    ],
    ids=["missing", "below-a-file", "a-folder"],
)
def test_an_answers_file_that_cannot_be_written(
    root, monkeypatch, capsys, name, reason
):
    # A folder is not offered to be written over: no question follows the name.
    (root / "folder").mkdir()
    replies(monkeypatch, *[""] * 11, "y", name)
    assert run("-n") == EXIT_PROBLEMS
    file = os.path.abspath(root / name)
    assert f"cannot write {Path(file).as_posix()}{reason}" in capsys.readouterr().err


def test_output_that_stdout_cannot_encode(tmp_path, monkeypatch):
    root = tmp_path / "api-資料"
    put(root, {"f.m": FUNCTION})
    monkeypatch.chdir(root)
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    replies(monkeypatch)
    assert run() == EXIT_OK
    sys.stdout.flush()
    assert b"Creating file docs/conf.py." in raw.getvalue()
    assert conf(root)["project"] == "api-資料"


def test_scmd_quickstart(root, capsys):
    assert cli.main(["quickstart", "-q", "-n"]) == EXIT_OK
    assert "Dry run: 6 files in docs" in capsys.readouterr().out
    with pytest.raises(SystemExit) as stop:
        cli.main(["quickstart", "--dry"])
    assert stop.value.code == EXIT_USAGE
    assert "scmd quickstart: error: " in capsys.readouterr().err
