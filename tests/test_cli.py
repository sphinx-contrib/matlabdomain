"""Tests of `cli`: ``scmd``, the one program of the package.

The command ``apidoc`` is tested in ``test_apidoc_command.py``. These tests
replace its row of the table with a command that records what it was given, so
they show what `cli` itself does: the name, the arguments it hands on, the
file types it makes and the lines it prints.
"""

import runpy
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from sphinxcontrib.matlab import cli
from sphinxcontrib.matlab.command import EXIT_OK, EXIT_USAGE
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.package_version import version


@pytest.fixture
def given(monkeypatch):
    """Replace ``apidoc`` with a command that records its arguments."""
    calls: list[tuple[list[str], FileTypes, str]] = []

    def apidoc(rest, types, prog):
        calls.append((list(rest), types, prog))
        return 7

    monkeypatch.setitem(
        cli.COMMANDS, "apidoc", ("Generate API pages.", cli._with_file_types(apidoc))
    )
    return calls


def test_the_rest_of_the_command_line_goes_to_the_command_unchanged(given):
    rest = ["--conf-dir", "ci", "docs", "-n", "--", "-h", "-V", "apidoc"]
    assert cli.main(["apidoc", *rest]) == 7
    ((got, types, prog),) = given
    assert (got, prog) == (rest, "scmd apidoc")
    assert isinstance(types, FileTypes)


def test_the_file_types_are_made_once_for_a_command_that_takes_them(given, monkeypatch):
    made = []
    monkeypatch.setattr(cli, "file_types", lambda: made.append(1) or FileTypes([]))
    cli.main(["apidoc"])
    assert len(made) == 1


def test_file_types_that_cannot_be_made_are_an_error_line(given, monkeypatch, capsys):
    def refuse():
        raise FileTypeError("Toy: bad.")

    monkeypatch.setattr(cli, "file_types", refuse)
    assert cli.main(["apidoc"]) == EXIT_USAGE
    assert capsys.readouterr().err == "scmd apidoc: error: Toy: bad.\n"
    assert given == []


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        pytest.param([], "the following arguments are required: command", id="none"),
        pytest.param(["nope"], "argument command: invalid choice: 'nope'", id="bad"),
        pytest.param(["ap"], "argument command: invalid choice: 'ap'", id="short"),
        pytest.param(
            ["nope", "-c"], "argument command: invalid choice: 'nope'", id="with-rest"
        ),
        pytest.param(["--nope", "apidoc"], "unrecognized arguments: --nope", id="opt"),
        pytest.param(
            ["--vers"],
            "the following arguments are required: command",
            id="abbreviation-without-a-command",
        ),
        pytest.param(
            ["--nope"],
            "the following arguments are required: command",
            id="opt-without-a-command",
        ),
    ],
)
def test_a_missing_or_unknown_command_is_a_usage_error(given, capsys, argv, message):
    with pytest.raises(SystemExit) as stop:
        cli.main(argv)
    assert stop.value.code == EXIT_USAGE
    err = capsys.readouterr().err
    assert err.startswith(
        "usage: scmd [-h] [-V] {apidoc,quickstart,skills,unlisted-folders} ...\n"
    )
    assert f"scmd: error: {message}" in err
    assert given == []


def test_a_double_dash_does_not_pass_the_rest_on_to_the_command_s_parser(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["apidoc", "docs", "-n", "--", "-h"])
    assert stop.value.code == EXIT_USAGE
    assert capsys.readouterr().err.endswith(
        "scmd apidoc: error: unrecognized arguments: -- -h\n"
    )


@pytest.mark.parametrize("flag", ["-V", "--version"])
def test_the_version_is_the_programs(given, capsys, flag):
    with pytest.raises(SystemExit) as stop:
        cli.main([flag])
    assert stop.value.code == EXIT_OK
    assert capsys.readouterr().out == f"scmd {version()}\n"
    assert given == []


def test_skills_runs_without_the_file_types(monkeypatch, capsys):
    made = Mock()
    monkeypatch.setattr(cli, "file_types", made)
    assert cli.main(["skills", "list"]) == EXIT_OK
    assert capsys.readouterr().out.startswith("setting-up-a-project\n")
    made.assert_not_called()


@pytest.mark.parametrize(
    "argv",
    [
        ["-h"],
        ["apidoc", "-h"],
        ["skills", "-h"],
        ["skills", "install", "-h"],
        ["unlisted-folders", "-h"],
    ],
)
def test_no_help_text_holds_a_colour_code(capsys, monkeypatch, argv):
    # Python 3.14 colours argparse's texts when the environment asks for it.
    monkeypatch.setenv("PYTHON_COLORS", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    with pytest.raises(SystemExit):
        cli.main(argv)
    assert "\x1b" not in capsys.readouterr().out


def test_the_version_of_a_command_is_answered_by_the_command(given):
    assert cli.main(["apidoc", "-V"]) == 7
    assert given[0][0] == ["-V"]


def test_the_help_lists_the_commands(given, capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    with pytest.raises(SystemExit) as stop:
        cli.main(["-h"])
    assert stop.value.code == EXIT_OK
    out = capsys.readouterr().out
    assert out.startswith(
        "usage: scmd [-h] [-V] {apidoc,quickstart,skills,unlisted-folders} ...\n"
    )
    assert "Generate API pages." in out
    assert "Set up documentation." in out
    assert "List or install the agent skills." in out
    assert "List the folders with MATLAB code in no list." in out


@pytest.mark.parametrize(
    ("argv0", "name"),
    [
        ("scmd", "scmd"),
        ("/home/x/bin/scmd", "scmd"),
        ("/home/x/bin/sphinxcontrib-matlabdomain", "sphinxcontrib-matlabdomain"),
        ("C:\\x\\sphinxcontrib-matlabdomain.exe", "sphinxcontrib-matlabdomain"),
        ("C:\\sphinxcontrib-matlabdomain\\Scripts\\scmd.exe", "scmd"),
        ("/home/x/sphinxcontrib-matlabdomain/.venv/bin/scmd", "scmd"),
    ],
)
def test_the_name_is_scmd_unless_it_was_started_as_the_long_name(
    given, monkeypatch, argv0, name
):
    monkeypatch.setattr(sys, "argv", [argv0, "apidoc", "-q"])
    assert cli.main() == 7
    assert given[0][::2] == (["-q"], f"{name} apidoc")


def test_the_name_is_scmd_when_the_arguments_are_given(given, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["sphinxcontrib-matlabdomain"])
    cli.main(["apidoc"])
    assert given[0][2] == "scmd apidoc"


@pytest.mark.filterwarnings("ignore:'sphinxcontrib.matlab.cli' found in sys.modules")
def test_the_module_run_as_a_program_exits_with_the_code(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["scmd", "apidoc", "none"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_module("sphinxcontrib.matlab.cli", run_name="__main__")
    assert stop.value.code == EXIT_USAGE
    assert capsys.readouterr().err == (
        "scmd apidoc: error: the Sphinx source directory 'none' is not a folder.\n"
    )


def test_an_apidoc_run_through_scmd_writes_the_pages(tmp_path, monkeypatch, capsys):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "conf.py").write_text(
        'matlab_src_code_project_root = "../code"\nmatlab_src_search_path = ["/"]\n'
        'matlab_apidoc_output_dir = "api"\n',
        encoding="utf-8",
    )
    (tmp_path / "code").mkdir()
    (tmp_path / "code" / "a.m").write_text("function a\nend\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["apidoc", "docs", "-q"]) == EXIT_OK
    assert Path("docs/api/global.rst").is_file()
