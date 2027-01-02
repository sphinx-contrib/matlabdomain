"""``api_check.builder``: the run of the API check.

Every test builds a small project with Sphinx in process: ``project`` writes
it, ``run`` builds it and gives the application, its status output and its
warnings. The characterization scenarios CH-APICHECK-01 to 06 show the
reports and the exit status on larger projects; these tests show what the
scenarios do not: what is parsed in a serial and a ``-j`` build and with a
selection, the reason of each unmatched entry, the pages of a sidecar doc,
the selection as read, and the errors of the config.
"""

import base64
import io
import json
import logging
import os
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
import sphinx
from project_folders import every_folder
from sphinx.application import Sphinx
from sphinx.errors import ConfigError, SphinxWarning
from sphinx.util.docutils import docutils_namespace, patch_docutils
from sphinx.util.parallel import parallel_available

from sphinxcontrib.matlab.api_check import builder, rules
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType

BUILDER = "matlab-api-check"

HELP = "%{0} Do {0}.\n%\n% Example:\n%   {0}()\n"

CODE = {
    "shown.m": "function shown()\n" + HELP.format("shown") + "end\n",
    "hidden.m": "function hidden()\n" + HELP.format("hidden") + "end\n",
    "@Box/Box.m": "classdef Box\n" + HELP.format("Box") + "end\n",
    "@Box/open.m": "function open(obj)\n" + HELP.format("open") + "end\n",
    "sub/deep.m": "function deep()\n" + HELP.format("deep") + "end\n",
    "notes.txt": "Not MATLAB.\n",
}

CONF = (
    "extensions = ['sphinxcontrib.matlab']\n"
    "from project_folders import every_folder\n"
    "matlab_src_code_project_root = 'code'\n"
    "matlab_src_search_path = every_folder('code')\n"
    "exclude_patterns = ['code']\n"
)

INDEX = "Title\n=====\n\n.. mat:autofunction:: /shown.m\n"


def project(
    root: Path,
    code: Mapping[str, str] | None = None,
    pages: Mapping[str, str] | None = None,
    conf: str = CONF,
) -> Path:
    """Write the project below ``root/docs``; return that folder."""
    source = root / "docs"
    files = {
        **{f"code/{name}": text for name, text in (code or CODE).items()},
        **{f"{name}.rst": text for name, text in (pages or {"index": INDEX}).items()},
        "conf.py": conf,
    }
    for name, text in files.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return source


def run(  # noqa: PLR0913 - the parts of one build
    source: Path,
    out: Path,
    conf: Mapping[str, object] | None = None,
    *,
    builder_name: str = BUILDER,
    parallel: int = 0,
    fresh: bool = False,
    stop: bool = False,
    doctrees: Path | None = None,
) -> tuple[Sphinx, str, str]:
    """Build ``source`` into ``out``; return the application, status and warnings.

    With ``stop`` the build stops at its first warning: ``-W`` without
    ``--keep-going`` on Sphinx 8.0, ``--exception-on-warning`` from 8.1 on.
    The doctrees are in ``doctrees``, else beside ``out``. Sphinx's logger
    gets back the handlers it had, so a stopped build's handler, which raises
    at a warning, does not reach the tests after it.
    """
    status, warning = io.StringIO(), io.StringIO()
    stopping: dict[str, Any] = {}
    if stop:
        old = tuple(map(int, sphinx.version_info[:2])) < (8, 1)
        stopping = {"warningiserror" if old else "exception_on_warning": True}
    logger = logging.getLogger("sphinx")
    handlers = logger.handlers[:]
    try:
        with patch_docutils(source), docutils_namespace():
            app = Sphinx(
                source,
                source,
                out,
                doctrees or out.parent / f"{out.name}-doctrees",
                builder_name,
                confoverrides=dict(conf or {}),
                status=status,
                warning=warning,
                freshenv=fresh,
                parallel=parallel,
                **stopping,
            )
            app.build()
    finally:
        logger.handlers = handlers
    clean = re.compile(r"\x1b\[[0-9;]*m")
    return app, clean.sub("", status.getvalue()), clean.sub("", warning.getvalue())


def report(out: Path) -> dict[str, Any]:
    """Return the JSON report of a build."""
    return json.loads((out / rules.REPORT_JSON).read_text(encoding="utf-8"))


@pytest.fixture
def parsed(monkeypatch) -> list[str]:
    """Count each parse of a ``.m`` file in this process, by its path reference."""
    found: list[str] = []
    parse = MFileType.parse

    def counting(self, file, classified, settings):
        found.append(str(file.reference))
        return parse(self, file, classified, settings)

    monkeypatch.setattr(MFileType, "parse", counting)
    return found


# --- What is parsed ----------------------------------------------------------


@pytest.mark.parametrize(
    ("selection", "expected", "checked"),
    [
        pytest.param(
            None,
            ["/@Box/Box.m", "/@Box/open.m", "/hidden.m", "/shown.m", "/sub/deep.m"],
            (3, 1, 1),
            id="all",
        ),
        pytest.param(
            ["/hidden.m"],
            ["/@Box/Box.m", "/hidden.m", "/shown.m"],
            (1, 0, 0),
            id="one-file",
        ),
        # A method file selected, its class file not: the class is parsed with
        # every method file of its folder, and only the method is checked.
        pytest.param(
            ["/@Box/open.m"],
            ["/@Box/Box.m", "/@Box/open.m", "/shown.m"],
            (0, 0, 1),
            id="method-file",
        ),
        pytest.param([], ["/@Box/Box.m", "/shown.m"], (0, 0, 0), id="none"),
    ],
)
def test_each_file_is_parsed_once_in_a_serial_build(
    tmp_path, parsed, selection, expected, checked
):
    """``shown.m`` is parsed by its page, the others by the check, none twice.

    The index parses ``Box.m``, a class with method files, for its properties.
    """
    source = project(tmp_path)
    run(source, tmp_path / "out", {"matlab_api_check_files": selection})
    assert sorted(parsed) == expected
    counts = report(tmp_path / "out")["summary"]["checked"]
    assert (counts["function"], counts["class"], counts["method"]) == checked


def test_a_property_and_a_method_file_of_one_name_are_both_checked(tmp_path):
    code = {
        "@Box/Box.m": "classdef Box\n% BOX A box.\nproperties\nopen\nend\nend\n",
        "@Box/open.m": "function open(box)\nend\n",
        # A class that inherits both has nothing of its own to check.
        "Sub.m": "classdef Sub < Box\n% SUB A box.\nend\n",
    }
    source = project(tmp_path, code, {"index": "Title\n=====\n"})
    _, _, warnings = run(source, tmp_path / "out")
    assert warnings.count("[mat.property_and_method]") == 1
    found = {
        (each["reference"], each["name"], each["rule"])
        for each in report(tmp_path / "out")["findings"]
        if each["rule"].endswith("description")
    }
    assert found == {
        ("/@Box/Box.m.open", "Box.open", "property-description"),
        ("/@Box/open.m", "Box.open", "method-description"),
    }


def test_a_parallel_build_parses_in_the_main_process_and_reports_the_same(
    tmp_path, monkeypatch
):
    if not parallel_available:  # pragma: no cover - Windows has no fork
        pytest.skip("needs fork")
    log = tmp_path / "parses.txt"
    parse = MFileType.parse

    def logging_parse(self, file, classified, settings):
        # A file, not a list: a worker's list would stay in the worker.
        with log.open("a", encoding="utf-8") as stream:
            stream.write(f"{os.getpid()} {file.reference}\n")
        return parse(self, file, classified, settings)

    monkeypatch.setattr(MFileType, "parse", logging_parse)
    # Sphinx 8.0 reads in parallel only more than five pages.
    names = [f"page{n}" for n in range(6)]
    pages = {
        "index": INDEX + "\n.. toctree::\n\n" + "".join(f"   {n}\n" for n in names)
    }
    pages.update({n: f"{n}\n=====\n\nText.\n" for n in names})
    pages["page0"] += "\n.. mat:autofunction:: /hidden.m\n"
    source = project(tmp_path, pages=pages)

    def parses() -> tuple[list[str], list[str]]:
        lines = [line.split(" ", 1) for line in log.read_text("utf-8").splitlines()]
        log.unlink()
        main = sorted(ref for pid, ref in lines if int(pid) == os.getpid())
        return main, sorted(ref for pid, ref in lines if int(pid) != os.getpid())

    run(source, tmp_path / "serial")
    serial, _ = parses()
    run(source, tmp_path / "parallel", parallel=2)
    main, workers = parses()
    # The workers parse what their pages render; no object comes back, so the
    # main process parses every file the check takes, those of pages too.
    assert set(workers) == {"/hidden.m", "/shown.m"}
    assert main == serial
    for name in (rules.REPORT_TXT, rules.REPORT_JSON):
        assert (tmp_path / "parallel" / name).read_bytes() == (
            tmp_path / "serial" / name
        ).read_bytes()


def test_a_build_that_reads_no_page_writes_the_reports_of_a_clean_one(tmp_path):
    source = project(tmp_path)
    run(source, tmp_path / "out")
    first = {
        name: (tmp_path / "out" / name).read_bytes()
        for name in (rules.REPORT_TXT, rules.REPORT_JSON)
    }
    _, status, _ = run(source, tmp_path / "out")
    assert "0 changed" in status
    for name, text in first.items():
        assert (tmp_path / "out" / name).read_bytes() == text


@pytest.mark.parametrize(
    ("fresh", "logged"), [(False, False), (True, True)], ids=["shared", "fresh"]
)
def test_an_html_build_on_the_doctrees_of_the_check_logs_no_page_warning_again(
    tmp_path, fresh, logged
):
    """The guide: without ``-E``, HTML ``-W`` does not see the page's warning."""
    source = project(tmp_path, pages={"index": INDEX + "\n.. no-such-directive::\n"})
    doctrees = tmp_path / "doctrees"
    _, _, checked = run(source, tmp_path / "check", doctrees=doctrees)
    assert "no-such-directive" in checked
    _, status, html = run(
        source, tmp_path / "html", builder_name="html", doctrees=doctrees, fresh=fresh
    )
    assert ("no-such-directive" in html) == logged
    assert ("0 added, 0 changed" in status) != fresh


# --- The selection -----------------------------------------------------------


@pytest.mark.parametrize(
    ("entry", "why"),
    [
        ("gone.m", rules.Why.MISSING),
        ("notes.txt", rules.Why.NOT_INDEXED),
        ("sub", rules.Why.FOLDER),
        ("sub/", rules.Why.NO_MATCH),
        ("none/", rules.Why.NO_MATCH),
        ("zz*.m", rules.Why.NO_MATCH),
        ("zz?.m", rules.Why.NO_MATCH),
        ("[z].m", rules.Why.NO_MATCH),
    ],
)
def test_the_reason_of_an_unmatched_entry(tmp_path, entry, why):
    code = {name: text for name, text in CODE.items() if name != "sub/deep.m"}
    code["sub/notes.txt"] = "Not MATLAB.\n"
    source = project(tmp_path, code)
    app, _, warnings = run(
        source, tmp_path / "out", {"matlab_api_check_files": [entry]}
    )
    assert report(tmp_path / "out")["summary"]["selection"]["unmatched"] == [
        {"entry": entry, "reason": why.value}
    ]
    assert f"selection entry {entry!r} matches no" in warnings
    assert app.statuscode == 1


def test_a_listed_folder_that_does_not_exist_fails_the_check(tmp_path):
    values = {
        "matlab_src_search_path": ["/", "/sub/", "/old/"],
        "matlab_src_off_path_folders": ["/sub/gone/"],
        "matlab_api_check_rules": dict.fromkeys(rules.RULES, "ignore"),
    }
    app, _, warnings = run(project(tmp_path), tmp_path / "out", values)
    assert app.statuscode == 1
    assert report(tmp_path / "out")["summary"]["missing_folders"] == [
        {"folder": "/old/", "setting": "matlab_src_search_path"},
        {"folder": "/sub/gone/", "setting": "matlab_src_off_path_folders"},
    ]
    assert warnings.count("[mat.config]") == 2


def test_a_file_that_is_not_parsed_is_logged_as_the_error_that_fails_the_check(
    tmp_path,
):
    """With no finding, the log still says why the check failed."""
    code = {**CODE, "NotZip.mlapp": "Not a zip container.\n"}
    app, _, warnings = run(project(tmp_path, code), tmp_path / "out")
    assert app.statuscode == 1
    assert "Findings: 0 errors, 0 warnings" in (
        tmp_path / "out" / rules.REPORT_TXT
    ).read_text(encoding="utf-8")
    where, error = next(
        line for line in warnings.splitlines() if "is not checked" in line
    ).split(": ERROR: ")
    assert where.replace("\\", "/").endswith("/code/NotZip.mlapp:1")
    assert error.startswith(
        "[sphinxcontrib-matlabdomain] /NotZip.mlapp: is not parsed, so it is not "
        "checked [not_parsed]"
    )


def test_without_a_project_root_every_entry_is_unmatched(tmp_path):
    conf = "extensions = ['sphinxcontrib.matlab']\n"
    source = project(tmp_path, pages={"index": "Title\n=====\n"}, conf=conf)
    run(source, tmp_path / "out", {"matlab_api_check_files": ["shown.m"]})
    unmatched = report(tmp_path / "out")["summary"]["selection"]["unmatched"]
    assert unmatched == [{"entry": "shown.m", "reason": rules.Why.NO_ROOT.value}]


def entries_of(app: Sphinx) -> tuple[str, ...] | None:
    return cast(builder.ApiCheckBuilder, app.builder).entries


@pytest.mark.parametrize(
    ("files", "listing", "expected"),
    [
        pytest.param(None, None, None, id="no-selection"),
        pytest.param([], None, (), id="empty-list"),
        pytest.param("", None, (), id="empty-str"),
        pytest.param(None, "", (), id="empty-file"),
        # What -D "matlab_api_check_files=x?y.m,utils/" gives.
        pytest.param("x?y.m,utils/", None, ("x?y.m", "utils/"), id="commas"),
        pytest.param("/a.m, /utils/", None, ("a.m", "utils/"), id="leading-slash"),
        pytest.param("a.m,\nb.m , ,", None, ("a.m", "b.m"), id="commas-and-lines"),
        pytest.param(
            ("a.m", "./a.m", "b/../b.m"), None, ("a.m", "b.m"), id="duplicates"
        ),
        pytest.param(
            ["a.m"],
            "﻿  b.m  \n\nx,y.m\nc.m,d.m\n/a.m\r\n",
            ("a.m", "b.m", "x,y.m", "c.m,d.m"),
            id="list-then-file",
        ),
    ],
)
def test_the_selection_as_read(tmp_path, monkeypatch, files, listing, expected):
    """A line of the file is one entry: a comma separates nothing there."""
    monkeypatch.chdir(tmp_path)
    conf: dict[str, object] = {"matlab_api_check_files": files}
    if listing is not None:
        # Relative to the working folder, not to the Sphinx source directory.
        (tmp_path / "changed.txt").write_text(listing, encoding="utf-8")
        conf["matlab_api_check_files_from"] = "changed.txt"
    app, _, _ = run(project(tmp_path), tmp_path / "out", conf)
    assert entries_of(app) == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        pytest.param(None, "cannot read 'changed.txt': ", id="missing"),
        pytest.param(
            b"a.m\n\xff\n", "cannot read 'changed.txt': 'utf-8' codec", id="not-utf8"
        ),
        pytest.param(
            b"a.m\nC:/abs.m\n", "'C:/abs.m' must be relative to", id="bad-line"
        ),
    ],
)
def test_a_file_of_entries_that_cannot_be_read_stops_the_check(
    tmp_path, monkeypatch, data, message
):
    monkeypatch.chdir(tmp_path)
    if data is not None:
        (tmp_path / "changed.txt").write_bytes(data)
    source = project(tmp_path)
    conf = {"matlab_api_check_files_from": "changed.txt"}
    with pytest.raises(ConfigError, match=re.escape(message)) as raised:
        run(source, tmp_path / "out", conf)
    assert str(raised.value).startswith("matlab_api_check_files_from: ")
    assert not (tmp_path / "out" / rules.REPORT_TXT).exists()
    # Another build reads no file of entries.
    app, _, warnings = run(source, tmp_path / "html", conf, builder_name="html")
    assert app.statuscode == 0
    assert "matlab_api_check_files_from" not in warnings


def test_a_config_message_stops_the_check_and_warns_in_another_build(tmp_path):
    source = project(tmp_path)
    conf = {"matlab_api_check_rules": {"nope": "warning"}}
    with pytest.raises(ConfigError, match="matlab_api_check_rules"):
        run(source, tmp_path / "out", conf)
    _, _, warnings = run(source, tmp_path / "html", conf, builder_name="html")
    assert "matlab_api_check_rules" in warnings
    assert "[mat.config]" in warnings


# --- The pages of a sidecar doc ----------------------------------------------


def test_the_pages_of_a_sidecar_doc(tmp_path, monkeypatch):
    """``root``, ``in_toctree`` and ``orphan`` of each page that renders it."""
    code = {"guide.rst": "Guide\n=====\n\nText.\n"}
    side = ".. mat:autosidecar:: /guide.rst\n"
    pages = {
        "index": "Title\n=====\n\n" + side + "\n.. toctree::\n\n   listed\n",
        "listed": "Listed\n======\n\n" + side,
        "lone": ":orphan:\n\nLone\n====\n\n" + side,
        "stray": "Stray\n=====\n\n" + side,
    }
    conf = CONF + "matlab_src_sidecar_suffixes = ['.rst']\n"
    source = project(tmp_path, code, pages, conf)
    seen: list[rules.Sidecar] = []
    check = rules.check_sidecar

    def spy(sidecar, settings, ignored):
        seen.append(sidecar)
        return check(sidecar, settings, ignored)

    monkeypatch.setattr(rules, "check_sidecar", spy)
    run(source, tmp_path / "out", {"suppress_warnings": ["toc.not_included"]})
    assert [(p.name, p.root, p.in_toctree, p.orphan) for p in seen[0].pages] == [
        ("index", True, False, False),
        ("listed", False, True, False),
        ("lone", False, False, True),
        ("stray", False, False, False),
    ]


# --- The log, the reports and the exit status --------------------------------


#: A class with a syntax error at line 5, which only its parse finds.
BROKEN = (
    "classdef {0}\n%{0} Broken.\nmethods\n  function r = f(obj)\n"
    "    r = (1;\n  end\nend\nend\n"
)

BROKEN_METHOD = "function open(obj)\n%open Broken.\nr = (1;\nend\n"


def test_parse_warnings_are_logged_once_and_only_for_files_no_page_renders(tmp_path):
    code = {
        "shown.m": BROKEN.format("shown"),
        "hidden.m": BROKEN.format("hidden"),
        "@Box/Box.m": CODE["@Box/Box.m"],
        "@Box/open.m": BROKEN_METHOD,
    }
    source = project(tmp_path, code)
    _, _, warnings = run(source, tmp_path / "out")
    lines = [line for line in warnings.splitlines() if "[mat.invalid_matlab]" in line]
    # shown.m's is the domain's, at env-updated; hidden.m's is the check's,
    # before its findings. open.m's comes with Box.m's object too, and is
    # logged with open.m's own.
    assert sorted(line.split(": WARNING")[0].rsplit("/", 1)[1] for line in lines) == [
        "hidden.m:5",
        "open.m:3",
        "shown.m:5",
    ]
    findings = warnings.index("hidden.m (hidden): has no")
    assert warnings.index("hidden.m has a syntax error") < findings


def test_a_parse_warning_of_a_file_that_is_not_selected_is_not_logged(tmp_path):
    code = {**CODE, "@Box/Box.m": BROKEN.format("Box")}
    source = project(tmp_path, code)
    selected = {"matlab_api_check_files": ["@Box/open.m"]}
    _, _, warnings = run(source, tmp_path / "out", selected)
    # Box.m is parsed for its method file, which is checked; Box.m is not.
    assert "[mat.invalid_matlab]" not in warnings
    _, _, warnings = run(source, tmp_path / "all")
    assert "Box.m has a syntax error" in warnings


def test_suppress_warnings_hides_the_records_but_not_the_reports(tmp_path):
    code = {**CODE, "hidden.m": "function hidden()\nend\n"}
    source = project(tmp_path, code)
    conf = {"matlab_api_check_files": ["hidden.m", "gone.m"]}
    shown, _, warnings = run(source, tmp_path / "shown", conf)
    hidden, _, quiet = run(
        source, tmp_path / "hidden", {**conf, "suppress_warnings": ["mat.api_check"]}
    )
    assert "[mat.api_check]" in warnings
    assert "[mat.api_check]" not in quiet
    assert shown.statuscode == hidden.statuscode == 1
    for name in (rules.REPORT_TXT, rules.REPORT_JSON):
        assert (tmp_path / "shown" / name).read_bytes() == (
            tmp_path / "hidden" / name
        ).read_bytes()


def test_the_epilog_names_the_output_folder_with_a_slash(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = project(tmp_path)
    app, status, _ = run(source, Path("out 100%"))
    assert app.statuscode == 0
    assert "The MATLAB API check passed; see out 100%/api-check.txt." in status
    assert app.builder.get_target_uri("index") == ""


def test_the_epilog_has_the_whole_path_on_another_drive(tmp_path, monkeypatch):
    def other_drive(path, start=os.curdir):
        raise ValueError("path is on mount 'D:', start on mount 'C:'")

    monkeypatch.setattr(
        builder, "os", SimpleNamespace(path=SimpleNamespace(relpath=other_drive))
    )
    app, _, _ = run(project(tmp_path), tmp_path / "out")
    assert cast(builder.ApiCheckBuilder, app.builder).epilog == (
        f"The MATLAB API check passed; see {(tmp_path / 'out').as_posix()}"
        "/api-check.txt."
    )


@pytest.mark.parametrize(
    ("index", "extra", "first", "written"),
    [
        pytest.param(INDEX, {}, "has no description", True, id="a-finding"),
        pytest.param(
            INDEX + "\n.. no-such-directive::\n",
            {},
            "no-such-directive",
            False,
            id="a-warning-of-a-page",
        ),
        pytest.param(
            INDEX,
            {"NotZip.mlapp": "Not a zip container.\n"},
            "is not a zip container",
            False,
            id="a-warning-of-the-index",
        ),
    ],
)
def test_a_build_that_stops_at_its_first_warning_has_the_reports_after_a_finding(
    tmp_path, index, extra, first, written
):
    """As Sphinx 8.0 does under ``-W``: index and page warnings come first."""
    code = {**CODE, "hidden.m": "function hidden()\nend\n", **extra}
    source = project(tmp_path, code, {"index": index})
    with pytest.raises(SphinxWarning, match=first):
        run(source, tmp_path / "out", stop=True)
    for name in (rules.REPORT_TXT, rules.REPORT_JSON):
        assert (tmp_path / "out" / name).is_file() == written


def test_set_status_changes_only_a_failed_check_that_ended_without_an_exception():
    failed = SimpleNamespace(failed=True)
    check = builder.ApiCheckBuilder.__new__(builder.ApiCheckBuilder)
    for app_builder, report_, exception, status in [
        (check, failed, None, 1),
        (check, failed, RuntimeError("stop"), 0),
        (check, SimpleNamespace(failed=False), None, 0),
        (check, None, None, 0),
        (SimpleNamespace(report=failed), None, None, 0),
    ]:
        if app_builder is check:
            check.report = cast(rules.Report | None, report_)
        app = SimpleNamespace(builder=app_builder, statuscode=0)
        builder.set_status(cast(Sphinx, app), exception)
        assert app.statuscode == status


# --- The command-line forms of the guide ---------------------------------------

GUIDE = Path(__file__).resolve().parent.parent / "docs" / "user-guide" / "api-check.rst"
BLOCK = re.compile(
    r"^\.\. code-block:: \S+\n   :caption: (?P<caption>.+)\n\n"
    r"(?P<body>(?:   .*\n|\n)+)",
    re.MULTILINE,
)
PROMPT = re.compile(r"^   (?:\$|PS>|>) (.*)$", re.MULTILINE)


def guide_commands(caption: str) -> list[str]:
    """Return the commands of the guide's code block with this caption."""
    text = GUIDE.read_text(encoding="utf-8")
    blocks = {m["caption"]: PROMPT.findall(m["body"]) for m in BLOCK.finditer(text)}
    return blocks[caption]


def comma_project(root: Path) -> Path:
    """Write a project with ``src/x,y.m`` and ``src/utils/``; return ``docs``."""
    help_ = "%{0} Do it.\n%\n% Example:\n%   {0}()\n"
    files = {
        "src/x,y.m": "function xy()\n" + help_.format("xy") + "end\n",
        "src/utils/u.m": "function u()\n" + help_.format("u") + "end\n",
        "src/other.m": "function other()\n" + help_.format("other") + "end\n",
        "docs/index.rst": "Title\n=====\n",
    }
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    conf = (
        "extensions = ['sphinxcontrib.matlab']\n"
        "matlab_src_code_project_root = '../src'\n"
        f"matlab_src_search_path = {every_folder(root / 'src')}\n"
    )
    (root / "docs" / "conf.py").write_text(conf, encoding="utf-8")
    return root / "docs"


def selection_of(docs: Path) -> dict[str, Any]:
    return report(docs / "_build" / BUILDER)["summary"]["selection"]


def shell_env() -> dict[str, str]:
    r"""Return an environment whose shell finds this Python's ``sphinx-build``.

    Without the variables of coverage: pytest-cov 5 would measure the build in
    its working folder, without the branch setting, and that data file cannot
    be combined with the suite's. With ``NoDefaultCurrentDirectoryInExePath``,
    as some Windows systems set it: ``cmd.exe`` then runs a batch file of the
    working folder only by a path, such as ``.\make.bat``.
    """
    scripts = str(Path(sys.executable).parent)
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("COV_CORE", "COVERAGE"))
    }
    path = scripts + os.pathsep + os.environ.get("PATH", "")
    return {**env, "PATH": path, "NoDefaultCurrentDirectoryInExePath": "1"}


def powershell(program: str, script: str) -> list[str]:
    """Return the arguments that run a script in PowerShell, quoting nothing."""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return [program, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded]


def run_shell(arguments: list[str], cwd: Path) -> None:
    done = subprocess.run(
        arguments, cwd=cwd, env=shell_env(), capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="a POSIX shell")
def test_the_command_of_the_guide_selects_a_name_with_a_comma(tmp_path):
    docs = comma_project(tmp_path)
    (command,) = guide_commands("Any shell")
    run_shell(["sh", "-c", command], tmp_path)
    assert selection_of(docs)["entries"] == ["x?y.m", "utils/"]
    assert selection_of(docs)["unmatched"] == []


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' shells")
@pytest.mark.parametrize(
    ("program", "before"),
    [
        pytest.param("powershell", "", id="powershell-5.1"),
        pytest.param("pwsh", "", id="pwsh"),
        pytest.param(
            "pwsh",
            "$PSNativeCommandArgumentPassing = 'Legacy'\n",
            id="pwsh-legacy",
        ),
    ],
)
def test_the_command_of_the_guide_in_powershell(tmp_path, program, before):
    docs = comma_project(tmp_path)
    (command,) = guide_commands("Any shell")
    # Windows PowerShell 5.1 counts a native program's stderr as an error,
    # so the status is the program's own.
    run_shell(
        powershell(program, before + command + "\nexit $LASTEXITCODE\n"), tmp_path
    )
    assert selection_of(docs)["entries"] == ["x?y.m", "utils/"]


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe")
def test_the_command_of_the_guide_in_cmd(tmp_path):
    docs = comma_project(tmp_path)
    (command,) = guide_commands("Any shell")
    (tmp_path / "run.bat").write_text(f"@{command}\n", encoding="ascii")
    run_shell(["cmd", "/d", "/c", ".\\run.bat"], tmp_path)
    assert selection_of(docs)["entries"] == ["x?y.m", "utils/"]


@pytest.mark.skipif(sys.platform != "win32", reason="make.bat")
def test_the_make_bat_form_of_the_guide_selects_a_name_with_a_comma(tmp_path):
    """The ``make.bat`` that ``sphinx-quickstart`` writes, with ``SPHINXOPTS``."""
    quickstart = [sys.executable, "-m", "sphinx.cmd.quickstart", "-q", "-p", "demo"]
    quickstart += ["-a", "me", "--no-sep", "--batchfile", "--no-makefile", "docs"]
    run_shell(quickstart, tmp_path)
    docs = comma_project(tmp_path)
    lines = guide_commands("make.bat, from cmd.exe")
    (docs / "run.bat").write_text(
        "".join(f"@{line}\n" for line in lines), encoding="ascii"
    )
    run_shell(["cmd", "/d", "/c", ".\\run.bat"], docs)
    assert selection_of(docs)["entries"] == ["x?y.m", "utils/"]
