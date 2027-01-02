"""Tests of `unlisted_folders`: ``scmd unlisted-folders``.

Each test writes a small project into a temporary folder, which is the working
folder, and runs the command on its ``docs`` folder. `walk.unlisted_folders`
decides which folders are named; its table is in ``test_walk.py``. Printed
paths are compared with ``/`` on every system.
"""

import ast
import io
import os
import sys
from pathlib import Path

import pytest

from sphinxcontrib.matlab import config
from sphinxcontrib.matlab.command import EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE, read_conf
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.index import build
from sphinxcontrib.matlab.unlisted_folders import main

CODE = ("code/a.m", "code/tools/t.m", "code/tools/+pk/b.m", "code/extra/x/e.m")
CONF = 'matlab_src_code_project_root = "../code"\nmatlab_src_search_path = []\n'
EVERY = ['    "/",', '    "/extra/x/",', '    "/tools/",']


@pytest.fixture(autouse=True)
def _working_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def project(root: Path, conf: str = CONF, files: tuple[str, ...] = CODE) -> Path:
    for name in files:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("function f\nend\n", encoding="utf-8")
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "conf.py").write_text(conf, encoding="utf-8")
    return docs


def run(capsys, *argv: str) -> tuple[int, list[str], str]:
    code = main([*argv], file_types())
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


def pasted(lines: list[str]) -> list[str]:
    """Return the folders of printed lines, read as Python does."""
    return [ast.literal_eval(line.strip().removesuffix(",")) for line in lines]


@pytest.mark.parametrize(
    ("lists", "printed"),
    [
        pytest.param("matlab_src_search_path = []\n", EVERY, id="empty-search-path"),
        pytest.param(
            "matlab_src_search_path = ['/', '/tools/']\n",
            ['    "/extra/x/",'],
            id="some-listed",
        ),
        pytest.param(
            "matlab_src_search_path = ['/tools/']\n"
            "matlab_src_off_path_folders = ['/', '/extra/x/']\n",
            [],
            id="all-listed",
        ),
        pytest.param(
            "matlab_src_search_path = []\n"
            "matlab_src_exclude_patterns = ['extra', 'tools/']\n",
            ['    "/",'],
            id="excluded",
        ),
        # A folder of sidecar docs only, printed when their suffix is set.
        pytest.param(
            "matlab_src_search_path = ['/', '/tools/', '/extra/x/']\n",
            [],
            id="sidecar-docs-without-suffix",
        ),
        pytest.param(
            "matlab_src_search_path = ['/', '/tools/', '/extra/x/']\n"
            "matlab_src_sidecar_suffixes = ['.md']\n",
            ['    "/guides/",'],
            id="sidecar-docs",
        ),
    ],
)
def test_the_folders_in_no_list_are_printed_to_paste(tmp_path, capsys, lists, printed):
    conf = 'matlab_src_code_project_root = "../code"\n' + lists
    project(tmp_path, conf)
    (tmp_path / "code" / "guides").mkdir()
    (tmp_path / "code" / "guides" / "intro.md").write_text(
        "# Intro\n", encoding="utf-8"
    )
    code, out, err = run(capsys, "docs")
    assert out == printed
    if printed:
        assert code == EXIT_PROBLEMS
        assert err == (
            f"scmd unlisted-folders: {len(printed)} "
            f"folder{'s' if len(printed) > 1 else ''} in no list; "
            "paste the lines into matlab_src_search_path or "
            "matlab_src_off_path_folders in docs/conf.py.\n"
        )
    else:
        assert (code, err) == (EXIT_OK, "")


@pytest.mark.skipif(
    sys.platform == "win32" or os.geteuid() == 0,
    reason="needs a mode that denies access: not Windows, not root",
)
def test_a_folder_that_cannot_be_read_fails_the_run_until_it_is_excluded(
    tmp_path, capsys
):
    conf = CONF.replace("[]", "['/', '/tools/', '/extra/x/']")
    docs = project(tmp_path, conf, files=(*CODE, "code/closed/c.m"))
    closed = tmp_path / "code" / "closed"
    closed.chmod(0)
    try:
        code, out, err = run(capsys, "docs")
        (docs / "conf.py").write_text(
            conf + "matlab_src_exclude_patterns = ['closed']\n", encoding="utf-8"
        )
        excluded = run(capsys, "docs")
    finally:
        closed.chmod(0o755)
    assert (code, out) == (EXIT_PROBLEMS, [])
    assert err.splitlines()[-1] == (
        "scmd unlisted-folders: /closed/ cannot be read, so the folders below it "
        "are not known; make it readable, or exclude it in "
        "matlab_src_exclude_patterns."
    )
    assert excluded == (EXIT_OK, [], "")


@pytest.mark.parametrize("setting", ["search_path", "off_path_folders"])
def test_pasting_the_lines_makes_the_next_run_print_nothing(tmp_path, capsys, setting):
    # The subfolder of a class folder holds no file that R2026b can call; the
    # code of a namespace folder below another one has its name (CHF-72).
    odd = [
        "code/api-\u8cc7/f.m",
        "code/it's/f.m",
        "code/tools/@C/sub/f.m",
        "code/tools/@C/helpers/+n/g.m",
    ]
    if os.name != "nt":  # Windows refuses a quote in a name
        odd.append('code/say "hi"/f.m')
    docs = project(tmp_path, files=(*CODE, *odd))
    code, out, _ = run(capsys, "docs")
    assert code == EXIT_PROBLEMS
    quoted = [] if os.name == "nt" else ['/say "hi"/']
    assert pasted(out) == [
        "/",
        "/api-\u8cc7/",
        "/extra/x/",
        "/it's/",
        *quoted,
        "/tools/",
        "/tools/@C/helpers/",
    ]
    lines = "\n".join(out)
    (docs / "conf.py").write_text(
        'matlab_src_code_project_root = "../code"\n'
        "matlab_src_search_path = []\n"
        f"matlab_src_{setting} = [\n{lines}\n]\n",
        encoding="utf-8",
    )
    assert run(capsys, "docs") == (EXIT_OK, [], "")
    # The files of the pasted folders are in the project, and callable.
    conf = read_conf(Path("docs"), file_types())
    settings = config.project_settings(conf, docs.resolve(), file_types())
    index = build(settings, file_types())
    assert {w.subtype for w in index.warnings()} == set()
    assert len(index.files) == len(CODE) + len(odd) - 1


@pytest.mark.parametrize("encoding", ["cp1252", "ascii", "utf-8"])
def test_a_name_that_stdout_cannot_encode_is_printed_as_a_python_escape(
    tmp_path, monkeypatch, encoding
):
    project(tmp_path, files=("code/api-\u8cc7/f.m",))
    stream = io.TextIOWrapper(io.BytesIO(), encoding=encoding)
    # Undone here: at teardown it would give back the stream that capsys closed.
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", stream)
        assert main(["docs"], file_types()) == EXIT_PROBLEMS
    stream.flush()
    lines = stream.buffer.getvalue().decode(encoding).splitlines()
    name = "api-\u8cc7" if encoding == "utf-8" else "api-\\u8cc7"
    assert lines == [f'    "/{name}/",']
    assert pasted(lines) == ["/api-\u8cc7/"]


def test_a_folder_that_no_list_can_hold_is_not_printed(tmp_path, capsys):
    files = ["code/resources/r.m", "code/a/resources/s.m"]
    if os.name != "nt":
        files.append("code/back\\slash/f.m")
    project(tmp_path, files=tuple(files))
    assert run(capsys, "docs") == (EXIT_OK, [], "")


def test_the_warnings_of_the_walk_and_the_config_are_printed(tmp_path, capsys):
    conf = CONF + (
        "matlab_src_off_path_folders = ['/gone/']\nmatlab_show_property_specs = 1\n"
    )
    project(tmp_path, conf, files=("code/a.m",))
    code, out, err = run(capsys, "docs")
    assert (code, out) == (EXIT_PROBLEMS, ['    "/",'])
    assert err.splitlines()[:2] == [
        "WARNING: [scmd unlisted-folders] matlab_show_property_specs must be bool, "
        "not 1. It is used only by sphinx-build; scmd unlisted-folders ignores it. "
        "[mat.config]",
        "WARNING: [sphinxcontrib-matlabdomain] matlab_src_off_path_folders: the "
        "folder /gone/ does not exist; it brings no files. [mat.config]",
    ]
    (tmp_path / "docs" / "conf.py").write_text(
        conf + "suppress_warnings = ['mat.config']\n", encoding="utf-8"
    )
    code, out, err = run(capsys, "docs")
    assert (code, out) == (EXIT_PROBLEMS, ['    "/",'])
    assert "WARNING" not in err


@pytest.mark.parametrize(
    ("conf", "message"),
    [
        pytest.param(
            None,
            "the configuration directory '{conf}' has no conf.py.",
            id="no-conf-py",
        ),
        pytest.param("x = (\n", "There is a syntax error", id="syntax-error"),
        pytest.param(
            "matlab_src_search_path = []\n",
            "matlab_src_code_project_root is required in {conf}/conf.py.",
            id="no-root",
        ),
        pytest.param(
            'matlab_src_code_project_root = "../code"\n',
            "matlab_src_search_path is required with matlab_src_code_project_root. "
            "For the first lists, set matlab_src_search_path = [] in {conf}/conf.py "
            "and run the command again.\n",
            id="no-search-path",
        ),
        pytest.param(
            CONF + "matlab_src_off_path_folders = ['/+pk/']\n",
            "matlab_src_off_path_folders: '/+pk/' is a namespace folder",
            id="bad-value",
        ),
        pytest.param(
            CONF + "matlab_src_dir = '../code'\n",
            "matlab_src_dir was removed",
            id="removed-name",
        ),
        pytest.param(
            CONF + "matlab_version = 'R2023a'\n",
            "matlab_version R2023a is older than the oldest supported release",
            id="version",
        ),
    ],
)
@pytest.mark.parametrize("conf_dir", ["docs", "ci/strict"])
def test_an_error_of_conf_py_is_an_error_line_and_exit_code_2(
    tmp_path, capsys, conf, message, conf_dir
):
    # A message that names conf.py names the one of the configuration directory.
    docs = project(tmp_path, conf or "")
    folder = tmp_path / conf_dir
    folder.mkdir(parents=True, exist_ok=True)
    (docs / "conf.py").replace(folder / "conf.py")
    if conf is None:
        (folder / "conf.py").unlink()
    code, out, err = run(capsys, "docs", "--conf-dir", conf_dir)
    assert (code, out) == (EXIT_USAGE, [])
    assert err.startswith(
        f"scmd unlisted-folders: error: {message.format(conf=conf_dir)}"
    )


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        pytest.param(
            ["docs", "x"], "unrecognized arguments: x", id="a-second-positional"
        ),
        pytest.param(
            [],
            "the following arguments are required: SPHINX_SOURCE_DIRECTORY",
            id="none",
        ),
        pytest.param(
            ["--conf-dir", "docs"],
            "the following arguments are required: SPHINX_SOURCE_DIRECTORY",
            id="only-the-conf-dir",
        ),
    ],
)
def test_the_two_folders_are_the_only_arguments(capsys, argv, message):
    with pytest.raises(SystemExit) as stop:
        main(argv, file_types())
    assert stop.value.code == EXIT_USAGE
    assert capsys.readouterr().err.endswith(f"error: {message}\n")


@pytest.mark.parametrize("conf_dir", ["ci/strict", "docs"])
def test_the_paths_start_at_the_sphinx_source_directory(tmp_path, capsys, conf_dir):
    # sphinx-build --conf-dir ci/strict docs out: the paths start at docs.
    project(tmp_path)
    conf = tmp_path / conf_dir / "conf.py"
    conf.parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs" / "conf.py").replace(conf)
    code, out, err = run(capsys, "docs", "--conf-dir", conf_dir)
    assert (code, out) == (EXIT_PROBLEMS, EVERY)
    assert err.endswith(
        "paste the lines into matlab_src_search_path or matlab_src_off_path_folders "
        f"in {conf_dir}/conf.py.\n"
    )
