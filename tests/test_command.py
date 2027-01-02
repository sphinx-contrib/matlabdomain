"""Tests of `command`: what the ``scmd`` commands share.

The tests call the parts as a command does, without one of the commands
(``scmd apidoc`` is tested in ``test_apidoc_command.py``): a parser with the
version flag, `read_conf` on a ``conf.py`` in a temporary folder, and
`count_warnings` around records given to Sphinx's loggers, `reporting.warn`
among them.
"""

import argparse
import logging
import os
import re
from io import StringIO
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.errors import ConfigError
from sphinx.util.docutils import docutils_namespace
from sphinx.util.logging import getLogger
from toy_file_type import Toy

from sphinxcontrib.matlab.command import (
    EXIT_OK,
    EXIT_PROBLEMS,
    EXIT_USAGE,
    Directories,
    WarningCount,
    add_directory_arguments,
    add_version_flag,
    count_warnings,
    counted,
    directories,
    fail,
    read_conf,
)
from sphinxcontrib.matlab.config import table
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.package_version import version
from sphinxcontrib.matlab.reporting import warn

TESTS = Path(__file__).parent
M_ONLY = FileTypes([MFileType()])
ESCAPE = "\x1b"


def conf_folder(tmp_path: Path, text: str) -> Path:
    folder = tmp_path / "docs"
    folder.mkdir(exist_ok=True)
    (folder / "conf.py").write_text(text, encoding="utf-8")
    return folder


# --- Exit codes, the error line, counting ------------------------------------


def test_the_exit_codes():
    assert (EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE) == (0, 1, 2)
    parser = argparse.ArgumentParser(prog="scmd x")
    with pytest.raises(SystemExit) as info:
        parser.parse_args(["--no-such-flag"])
    assert info.value.code == EXIT_USAGE


@pytest.mark.parametrize(
    ("arguments", "code"),
    [
        pytest.param(
            ("scmd apidoc", "the configuration directory 'docs' has no conf.py."),
            EXIT_USAGE,
            id="usage",
        ),
        pytest.param(
            ("scmd skills install", "a copy failed.", EXIT_PROBLEMS),
            EXIT_PROBLEMS,
            id="problems",
        ),
    ],
)
def test_fail_prints_one_line_on_stderr(capsys, arguments, code):
    assert fail(*arguments) == code
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"{arguments[0]}: error: {arguments[1]}\n"


def test_fail_prints_a_message_of_several_lines_as_it_is(capsys):
    fail("scmd apidoc", "first\n\nTraceback (most recent call last):\n  x")
    assert capsys.readouterr().err == (
        "scmd apidoc: error: first\n\nTraceback (most recent call last):\n  x\n"
    )


@pytest.mark.parametrize(
    ("number", "noun", "text"),
    [
        (0, "page", "0 pages"),
        (1, "page", "1 page"),
        (2, "warning", "2 warnings"),
    ],
)
def test_counted(number, noun, text):
    assert counted(number, noun) == text


@pytest.mark.parametrize("flag", ["-V", "--version"])
@pytest.mark.parametrize("prog", ["scmd", "scmd apidoc"])
def test_the_version_flag(capsys, monkeypatch, flag, prog):
    # FORCE_COLOR asks argparse for colour on Python 3.14 and later.
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    parser = argparse.ArgumentParser(prog=prog)
    add_version_flag(parser)
    with pytest.raises(SystemExit) as info:
        parser.parse_args([flag])
    assert info.value.code == EXIT_OK
    out, err = capsys.readouterr()
    assert (out, err) == (f"{prog} {version()}\n", "")
    assert ESCAPE not in out


def test_the_version_flag_is_in_the_help(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    parser = argparse.ArgumentParser(prog="scmd")
    add_version_flag(parser)
    assert "-V, --version  show the version and exit" in parser.format_help()


# --- Reading conf.py ----------------------------------------------------------


def test_read_conf_gives_the_values_of_conf_py_and_the_defaults(tmp_path):
    folder = conf_folder(
        tmp_path,
        'extensions = ["no.such.extension"]\n'
        'matlab_version = "R2025b"\n'
        "matlab_apidoc_page_size = 3\n"
        'matlab_toy_colour = "blue"\n',
    )
    conf = read_conf(folder, FileTypes([MFileType(), Toy()]))
    # No extension is loaded, so a missing one is no error.
    assert conf.extensions == ["no.such.extension"]
    assert conf.matlab_version == "R2025b"
    assert conf.matlab_apidoc_page_size == 3
    assert conf.matlab_toy_colour == "blue"
    assert conf.matlab_apidoc_group == "namespace"
    assert conf.matlab_src_code_project_root is None
    # The values are not checked: that is the command's.
    folder = conf_folder(tmp_path, "matlab_apidoc_page_size = 0\n")
    assert read_conf(folder, M_ONLY).matlab_apidoc_page_size == 0


def test_conf_py_runs_in_its_folder_and_the_working_folder_stays(tmp_path):
    folder = conf_folder(
        tmp_path,
        "import os\n"
        "with open('cwd.txt', 'w', encoding='utf-8') as file:\n"
        "    file.write(os.getcwd())\n"
        "os.chdir('..')\n",
    )
    before = Path.cwd()
    read_conf(folder, M_ONLY)
    assert Path((folder / "cwd.txt").read_text(encoding="utf-8")) == folder.resolve()
    assert Path.cwd() == before


def test_a_relative_folder_is_read_from_the_working_folder(tmp_path, monkeypatch):
    conf_folder(tmp_path, "project = 'p'\n")
    monkeypatch.chdir(tmp_path)
    assert read_conf(Path("docs"), M_ONLY).project == "p"


CONF_ERRORS = [
    pytest.param(
        "x = (\n",
        "There is a syntax error in your configuration file: ",
        id="syntax-error",
    ),
    pytest.param(
        "import sys\nsys.exit(3)\n",
        "The configuration file (or one of the modules it imports) called sys.exit()",
        id="sys-exit",
    ),
    pytest.param(
        "raise RuntimeError('boom')\n",
        "There is a programmable error in your configuration file:\n\nTraceback",
        id="exception",
    ),
    pytest.param(
        "from sphinx.errors import ConfigError\nraise ConfigError('own words')\n",
        "own words",
        id="config-error",
    ),
    pytest.param(
        "matlab_srcdir = 'src'\nmatlab_versoin = 1\n",
        "matlab_srcdir is not a configuration value (did you mean "
        "matlab_src_code_project_root, which replaces matlab_src_dir?); "
        "matlab_versoin is not a configuration value (did you mean "
        "matlab_version?). Correct or delete these names in conf.py (a helper "
        "variable must not start with matlab_).",
        id="unknown-names",
    ),
    pytest.param(
        "matlab_short_links = True\n",
        "matlab_short_links was removed: signatures show MATLAB names by default. "
        "Remove it from conf.py.",
        id="removed-name",
    ),
    pytest.param(
        "suppress_warnings = 'mat.apidoc'\n",
        "suppress_warnings must be a list, not 'mat.apidoc'.",
        id="suppress-a-str",
    ),
    pytest.param(
        "suppress_warnings = None\n",
        "suppress_warnings must be a list, not None.",
        id="suppress-none",
    ),
]


@pytest.mark.parametrize(("text", "start"), CONF_ERRORS)
def test_each_error_of_conf_py_is_one_config_error(tmp_path, text, start):
    folder = conf_folder(tmp_path, text)
    before = Path.cwd()
    with pytest.raises(ConfigError) as info:
        read_conf(folder, M_ONLY)
    assert str(info.value).startswith(start)
    assert Path.cwd() == before


def test_raising_in_conf_py_leaves_the_working_folder(tmp_path):
    folder = conf_folder(tmp_path, "import os\nos.chdir('..')\nraise ValueError\n")
    before = Path.cwd()
    with pytest.raises(ConfigError):
        read_conf(folder, M_ONLY)
    assert Path.cwd() == before


@pytest.mark.parametrize("value", ["[]", "()", "set()", "['mat.apidoc']"])
def test_suppress_warnings_is_a_list_a_tuple_or_a_set(tmp_path, value):
    folder = conf_folder(tmp_path, f"suppress_warnings = {value}\n")
    assert read_conf(folder, M_ONLY).suppress_warnings == eval(value)


# --- The two folders ---------------------------------------------------------


def directory_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scmd x")
    add_directory_arguments(parser)
    return parser


@pytest.mark.parametrize(
    ("argv", "folders"),
    [
        pytest.param(["docs"], Directories(Path("docs"), Path("docs")), id="one"),
        pytest.param(
            ["docs", "--conf-dir", "ci/strict"],
            Directories(Path("docs"), Path("ci/strict")),
            id="conf-dir",
        ),
        pytest.param(
            ["-c", "ci/strict", "docs"],
            Directories(Path("docs"), Path("ci/strict")),
            id="short-form-first",
        ),
        pytest.param(["."], Directories(Path("."), Path(".")), id="dot"),
        pytest.param(
            ["docs", "--conf-dir", ""],
            Directories(Path("docs"), Path("docs")),
            id="empty-conf-dir",
        ),
    ],
)
def test_the_configuration_directory_is_the_sphinx_source_directory_by_default(
    tmp_path, monkeypatch, argv, folders
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "docs").mkdir()
    assert directories(directory_parser().parse_args(argv)) == folders


@pytest.mark.parametrize("name", ["none", "a.txt"])
def test_a_sphinx_source_directory_that_is_no_folder(tmp_path, monkeypatch, name):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.txt").write_text("", encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        directories(directory_parser().parse_args([name]))
    assert str(info.value) == f"the Sphinx source directory '{name}' is not a folder."


def test_the_help_names_the_two_folders(capsys, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    with pytest.raises(SystemExit):
        directory_parser().parse_args(["-h"])
    flat = " ".join(capsys.readouterr().out.split())
    assert flat.startswith(
        "usage: scmd x [-h] [-c CONFIGURATION_DIRECTORY] SPHINX_SOURCE_DIRECTORY"
    )
    # From Python 3.13 argparse writes the metavar once: "-c, --conf-dir X".
    for text in (
        "SPHINX_SOURCE_DIRECTORY the Sphinx source directory, where the pages are",
        "--conf-dir CONFIGURATION_DIRECTORY the configuration directory, where "
        "conf.py is (default: SPHINX_SOURCE_DIRECTORY)",
    ):
        assert text in flat


@pytest.mark.parametrize("name", ["docs", "sub/docs"])
def test_a_folder_without_conf_py(tmp_path, monkeypatch, name):
    monkeypatch.chdir(tmp_path)
    (tmp_path / name).mkdir(parents=True)
    with pytest.raises(ConfigError) as info:
        read_conf(Path(name), M_ONLY)
    assert str(info.value) == f"the configuration directory '{name}' has no conf.py."


def test_a_conf_py_that_is_a_folder(tmp_path):
    (tmp_path / "conf.py").mkdir()
    with pytest.raises(ConfigError, match=r"has no conf\.py"):
        read_conf(tmp_path, M_ONLY)


def _fixture_folders() -> list[Path]:
    """Return the folder of every conf.py of the fixtures, and of the docs."""
    folders = sorted(
        path.parent for path in (TESTS / "characterization").rglob("conf.py")
    )
    return [*folders, TESTS.parent / "docs"]


def _build_config(folder: Path, out: Path):
    """Return the config of a build of ``folder``, without -D.

    The build writes only below ``out``. As in Sphinx's own test application,
    what it registers with docutils is undone after it, and Sphinx's logger
    gets back what it had.
    """
    logger = logging.getLogger("sphinx")
    kept = (logger.handlers[:], logger.level, logger.propagate)
    try:
        with docutils_namespace():
            app = Sphinx(
                str(folder),
                str(folder),
                str(out / "html"),
                str(out / "doctrees"),
                "dummy",
                status=None,
                warning=StringIO(),
            )
    finally:
        logger.handlers, logger.propagate = kept[0], kept[2]
        logger.setLevel(kept[1])
    return app.config


@pytest.mark.parametrize(
    "folder",
    [
        pytest.param(folder, id=folder.relative_to(TESTS.parent).as_posix())
        for folder in _fixture_folders()
    ],
)
def test_read_conf_gives_what_a_build_gives(tmp_path, folder):
    types = file_types()
    conf = read_conf(folder, types)
    built = _build_config(folder, tmp_path)
    for row in table(types).rows:
        assert getattr(conf, row.name) == getattr(built, row.name), row.name
        mine, theirs = conf._options[row.name], built._options[row.name]
        assert mine.default == theirs.default, row.name
        assert mine.rebuild == theirs.rebuild, row.name
        assert mine.valid_types == theirs.valid_types, row.name


# --- Warnings without an application ----------------------------------------

_logger = getLogger("sphinxcontrib.matlab.test_command")


def _log_with_traceback():
    try:
        raise RuntimeError("detail")
    except RuntimeError:
        _logger.warning("text", type="mat", subtype="apidoc", exc_info=True)


@pytest.mark.parametrize(
    ("log", "line"),
    [
        pytest.param(
            lambda: _logger.warning(
                "text", type="mat", subtype="apidoc", location="/p/a.m:3"
            ),
            "/p/a.m:3: WARNING: text [mat.apidoc]",
            id="location-type-subtype",
        ),
        pytest.param(
            lambda: _logger.warning("text", type="mat", subtype="apidoc"),
            "WARNING: text [mat.apidoc]",
            id="no-location",
        ),
        pytest.param(
            lambda: _logger.warning("text", location="/p/a.m:1"),
            "/p/a.m:1: WARNING: text",
            id="no-type",
        ),
        pytest.param(
            lambda: _logger.warning("text", type="misc"),
            "WARNING: text [misc]",
            id="type-without-subtype",
        ),
        pytest.param(
            lambda: _logger.warning("text", subtype="only"),
            "WARNING: text",
            id="subtype-without-type",
        ),
        pytest.param(
            lambda: _log_with_traceback(),
            "WARNING: text [mat.apidoc]\nTraceback (most recent call last):\n"
            '  File "<TB>", line 0, in _log_with_traceback\n'
            '    raise RuntimeError("detail")\n'
            "RuntimeError: detail",
            id="exception-information",
        ),
        pytest.param(
            lambda: _logger.error("text", type="mat", subtype="config"),
            "ERROR: text [mat.config]",
            id="error",
        ),
        pytest.param(
            lambda: _logger.critical("text"),
            "ERROR: text",
            id="critical",
        ),
        pytest.param(
            lambda: _logger.warning("first\nsecond"),
            "WARNING: first\nsecond",
            id="several-lines",
        ),
        pytest.param(
            lambda: logging.getLogger("sphinx").warning("%s and %s", "a", "b"),
            "WARNING: a and b",
            id="sphinx-logger-itself",
        ),
    ],
)
def test_each_record_is_printed_as_a_build_prints_it(capsys, monkeypatch, log, line):
    monkeypatch.setenv("FORCE_COLOR", "1")
    with count_warnings() as counter:
        log()
    out, err = capsys.readouterr()
    err = re.sub(r'File ".*", line \d+', 'File "<TB>", line 0', err)
    assert (out, err) == ("", f"{line}\n")
    assert counter.count == 1
    assert ESCAPE not in err


def test_records_below_warning_level_and_of_other_loggers_are_dropped(capsys):
    with count_warnings() as counter:
        _logger.info("info")
        _logger.debug("debug")
        logging.getLogger("other").warning("not Sphinx's")
    assert counter == WarningCount(0)
    assert "WARNING" not in capsys.readouterr().err


def test_the_warnings_of_reporting(capsys, tmp_path):
    path = tmp_path / "a.m"
    with count_warnings() as counter:
        warn(ProjectWarning("not_callable", "a.m is not callable.", path, 2))
        warn(ProjectWarning("apidoc", "nothing."), prefix="[scmd apidoc]")
        warn(ProjectWarning("folder_name", "+a b/ is no name.", path))
    assert capsys.readouterr().err.splitlines() == [
        f"{path.as_posix()}:2: WARNING: [sphinxcontrib-matlabdomain] a.m is not "
        "callable. [mat.not_callable]",
        "WARNING: [scmd apidoc] nothing. [mat.apidoc]",
        f"{path.as_posix()}:1: ERROR: [sphinxcontrib-matlabdomain] +a b/ is no "
        "name. [mat.folder_name]",
    ]
    assert counter.count == 3


@pytest.mark.parametrize(
    ("suppress", "printed"),
    [
        pytest.param((), ["not_callable", "apidoc", "folder_name", "other"], id="none"),
        pytest.param(
            ["mat.not_callable"], ["apidoc", "folder_name", "other"], id="one"
        ),
        pytest.param(("mat",), ["folder_name", "other"], id="type"),
        pytest.param({"mat.*"}, ["folder_name", "other"], id="type-star"),
        pytest.param(
            ["misc.other"], ["not_callable", "apidoc", "folder_name"], id="other-type"
        ),
    ],
)
def test_suppress_warnings_hides_what_it_hides_in_a_build(capsys, suppress, printed):
    # The folder_name error cannot be hidden, in a build or here (CHF-07).
    with count_warnings(suppress) as counter:
        for subtype in ("not_callable", "apidoc", "folder_name"):
            warn(ProjectWarning(subtype, f"msg-{subtype}"))
        _logger.warning("msg-other", type="misc", subtype="other")
    lines = capsys.readouterr().err.splitlines()
    assert [re.search(r"msg-(\w+)", line)[1] for line in lines] == printed  # pyright: ignore[reportOptionalSubscript] - each line has one
    assert counter.count == len(printed)


def test_the_logger_is_left_as_it_was(capsys):
    logger = logging.getLogger("sphinx")
    handler = logging.NullHandler()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = True
    before = (logger.handlers[:], logger.level, logger.propagate)
    try:
        with pytest.raises(RuntimeError), count_warnings():
            assert logger.handlers != before[0]
            assert logger.propagate is False
            raise RuntimeError
        assert (logger.handlers, logger.level, logger.propagate) == before
        with count_warnings() as counter:
            _logger.warning("one")
        assert (logger.handlers, logger.level, logger.propagate) == before
        assert counter.count == 1
    finally:
        logger.removeHandler(handler)
    capsys.readouterr()


def test_a_warning_of_sphinx_while_conf_py_is_read(capsys, tmp_path):
    # Sphinx warns about language = None while it reads conf.py; a command
    # that reads conf.py inside a block prints and counts it.
    folder = conf_folder(tmp_path, "language = None\n")
    with count_warnings() as counter:
        read_conf(folder, M_ONLY)
    err = capsys.readouterr().err
    assert counter.count == 1
    assert err.startswith("WARNING: ")
    assert "language = None" in err


def test_each_block_counts_its_own(capsys):
    with count_warnings() as first:
        _logger.warning("a")
    with count_warnings() as second:
        _logger.warning("b")
        _logger.warning("c")
    assert (first.count, second.count) == (1, 2)
    assert capsys.readouterr().err == "WARNING: a\nWARNING: b\nWARNING: c\n"


def test_no_colour_whatever_the_terminal(capsys, monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(os, "isatty", lambda _fd: True)
    with count_warnings():
        _logger.warning("plain", type="mat", subtype="x", location="/a:1")
    assert ESCAPE not in capsys.readouterr().err
