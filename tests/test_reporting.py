"""``reporting``: records for Sphinx's logger, by its spec ``reporting.md``.

The records are read two ways: as the records a handler on Sphinx's logger
namespace ``sphinx`` receives, without a Sphinx application, and as the text
a Sphinx application prints, with ``suppress_warnings`` and
``show_warning_types``.
"""

import logging
import re
from collections.abc import Iterator
from pathlib import Path, PureWindowsPath
from typing import NamedTuple

import pytest
from sphinx.util.logging import is_suppressed_warning

from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.reporting import ERROR_SUBTYPES, PREFIX, warn, warn_all


class Records(logging.Handler):
    """The records that Sphinx's loggers give, in order."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture
def records() -> Iterator[list[logging.LogRecord]]:
    """Collect the records of Sphinx's logger namespace during one test."""
    handler = Records()
    logger = logging.getLogger("sphinx")
    logger.addHandler(handler)
    try:
        yield handler.records
    finally:
        logger.removeHandler(handler)


def test_the_constants():
    assert PREFIX == "[sphinxcontrib-matlabdomain]"
    assert frozenset({"folder_name"}) == ERROR_SUBTYPES


class _LineError(NamedTuple):
    """A row of `test_the_location` whose line `warn` refuses."""

    line: int


@pytest.mark.parametrize(
    ("path", "line", "location"),
    [
        pytest.param("f.m", 3, "f.m:3", id="path-and-line"),
        pytest.param("f.m", None, "f.m:1", id="path-no-line"),
        pytest.param("code", None, "code:1", id="folder"),
        pytest.param(None, None, None, id="no-path"),
        pytest.param(None, 4, None, id="line-no-path"),
        pytest.param("f.m", 0, _LineError(0), id="line-zero"),
        pytest.param("f.m", -2, _LineError(-2), id="line-negative"),
        pytest.param(None, 0, _LineError(0), id="line-zero-no-path"),
    ],
)
def test_the_location(records, tmp_path, path, line, location):
    full = None if path is None else tmp_path / path
    warning = ProjectWarning("parse_error", "bad", full, line)
    if isinstance(location, _LineError):
        # A line below 1 is a fault of the caller, like a relative path.
        with pytest.raises(ValueError) as info:
            warn(warning)
        message = f"The line of a warning must be 1 or more: {location.line}."
        assert str(info.value) == message
        assert records == []
    else:
        warn(warning)
        (record,) = records
        expected = None if location is None else f"{tmp_path.as_posix()}/{location}"
        assert record.location == expected  # pyright: ignore[reportAttributeAccessIssue]: Sphinx's extra


def test_a_windows_path_has_slashes(records):
    path = PureWindowsPath("C:\\code\\f.m")
    # A Windows path on every system; reporting reads only PurePath methods.
    warn(ProjectWarning("parse_error", "bad", path, 3))  # pyright: ignore[reportArgumentType]: see above
    assert records[0].location == "C:/code/f.m:3"  # pyright: ignore[reportAttributeAccessIssue]: Sphinx's extra


def test_a_relative_path_is_refused(records):
    with pytest.raises(ValueError) as info:
        warn(ProjectWarning("parse_error", "bad", Path("code") / "f.m", 3))
    assert str(info.value) == "The path of a warning must be absolute: code/f.m."
    assert records == []


@pytest.mark.parametrize(
    ("subtype", "error", "level", "kind"),
    [
        pytest.param("parse_error", False, logging.WARNING, "mat", id="warning"),
        pytest.param("api_check", True, logging.ERROR, "mat", id="error"),
        pytest.param("folder_name", False, logging.ERROR, "", id="folder-name"),
        pytest.param("folder_name", True, logging.ERROR, "", id="folder-name-error"),
    ],
)
def test_the_level_type_and_subtype(records, subtype, error, level, kind):
    warn(ProjectWarning(subtype, "bad"), error=error)
    (record,) = records
    assert record.levelno == level
    assert getattr(record, "type", "") == kind
    assert getattr(record, "subtype", "") == (subtype if kind else "")


def test_a_record_of_error_subtypes_cannot_be_hidden(records):
    warn(ProjectWarning("folder_name", "bad"))
    warn(ProjectWarning("parse_error", "bad"), error=True)
    hidden = [
        is_suppressed_warning(
            getattr(record, "type", ""),
            getattr(record, "subtype", ""),
            ["mat", "mat.folder_name"],
        )
        for record in records
    ]
    assert hidden == [False, True]


def test_warn_all_gives_one_record_each_in_order(records):
    first = ProjectWarning("parse_error", "first")
    second = ProjectWarning("not_callable", "second")
    warn_all([first, second, first], prefix="[scmd apidoc]")
    # The message is the record's one argument, so a % in it is kept.
    assert [record.args for record in records] == [
        ("[scmd apidoc] first",),
        ("[scmd apidoc] second",),
        ("[scmd apidoc] first",),
    ]
    assert [getattr(record, "subtype", "") for record in records] == [
        "parse_error",
        "not_callable",
        "parse_error",
    ]


def printed(make_app, tmp_path: Path, conf: str, *warnings: tuple) -> list[str]:
    """Return the lines a Sphinx application prints for the warnings."""
    source = tmp_path / "docs"
    source.mkdir()
    (source / "conf.py").write_text(conf, encoding="utf-8")
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    app = make_app("text", srcdir=source)
    before = app.warning.getvalue()
    for warning, error, prefix in warnings:
        warn(warning, error=error, prefix=prefix)
    text = app.warning.getvalue().removeprefix(before)
    # A test application prints in colour, whatever NO_COLOR says.
    return re.sub(r"\x1b\[[0-9;]*m", "", text).splitlines()


@pytest.mark.parametrize(
    ("conf", "subtype", "how", "line", "expected"),
    [
        pytest.param(
            "",
            "parse_error",
            (False, PREFIX),
            2,
            "{path}:2: WARNING: [sphinxcontrib-matlabdomain] 50% of %s "
            "[mat.parse_error]",
            id="warning",
        ),
        pytest.param(
            "",
            "parse_error",
            (False, "[scmd apidoc]"),
            None,
            "{path}:1: WARNING: [scmd apidoc] 50% of %s [mat.parse_error]",
            id="prefix",
        ),
        pytest.param(
            "",
            "config",
            (False, PREFIX),
            None,
            "WARNING: [sphinxcontrib-matlabdomain] 50% of %s [mat.config]",
            id="no-location",
        ),
        pytest.param(
            "",
            "api_check",
            (True, PREFIX),
            5,
            "{path}:5: ERROR: [sphinxcontrib-matlabdomain] 50% of %s [mat.api_check]",
            id="error",
        ),
        pytest.param(
            "",
            "folder_name",
            (False, PREFIX),
            None,
            "{path}:1: ERROR: [sphinxcontrib-matlabdomain] 50% of %s [mat.folder_name]",
            id="folder-name",
        ),
        pytest.param(
            "suppress_warnings = ['mat', 'mat.folder_name']",
            "folder_name",
            (False, PREFIX),
            None,
            "{path}:1: ERROR: [sphinxcontrib-matlabdomain] 50% of %s [mat.folder_name]",
            id="folder-name-not-hidden",
        ),
        pytest.param(
            "suppress_warnings = ['mat']",
            "parse_error",
            (False, PREFIX),
            2,
            None,
            id="hidden-by-type",
        ),
        pytest.param(
            "suppress_warnings = ['mat.parse_error']",
            "parse_error",
            (False, PREFIX),
            2,
            None,
            id="hidden-by-subtype",
        ),
        pytest.param(
            "suppress_warnings = ['mat']",
            "api_check",
            (True, PREFIX),
            2,
            None,
            id="error-hidden",
        ),
        pytest.param(
            "show_warning_types = False",
            "parse_error",
            (False, PREFIX),
            2,
            "{path}:2: WARNING: [sphinxcontrib-matlabdomain] 50% of %s",
            id="no-types",
        ),
        pytest.param(
            "show_warning_types = False",
            "folder_name",
            (False, PREFIX),
            None,
            "{path}:1: ERROR: [sphinxcontrib-matlabdomain] 50% of %s [mat.folder_name]",
            id="no-types-folder-name",
        ),
    ],
)
def test_the_printed_text(make_app, tmp_path, conf, subtype, how, line, expected):
    path = None if subtype == "config" else tmp_path / "code" / "f.m"
    warning = ProjectWarning(subtype, "50% of %s", path, line)
    error, prefix = how
    lines = printed(make_app, tmp_path, conf, (warning, error, prefix))
    path_text = "" if path is None else path.as_posix()
    assert lines == ([] if expected is None else [expected.format(path=path_text)])
