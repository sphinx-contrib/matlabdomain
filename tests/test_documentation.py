"""The documentation in ``docs/`` builds without a warning (decision 31)."""

import re
import shutil
import textwrap
from pathlib import Path

import pytest

from sphinxcontrib.matlab import config, file_type_list

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("parallel", [0, 2])
def test_the_docs_build_without_warnings(make_app, tmp_path, parallel):
    # A copy, so the build writes nothing into the checkout.
    shutil.copytree(
        ROOT / "docs", tmp_path / "docs", ignore=shutil.ignore_patterns("_build")
    )
    app = make_app(srcdir=tmp_path / "docs", freshenv=True, parallel=parallel)
    app.build(force_all=True)
    assert app.config.nitpicky
    assert app.warning.getvalue() == ""
    assert (app.outdir / "developer-guide" / "architecture.html").is_file()


def test_the_configuration_page_documents_every_value_of_the_core():
    # The page and the config table list the same values, in one order, with
    # the same defaults; the removed names are in its table of removed values.
    page = (ROOT / "docs" / "reference" / "configuration.rst").read_text(
        encoding="utf-8"
    )
    documented = re.findall(r"^\.\. confval:: (\S+)$", page, re.MULTILINE)
    rows = config.table(file_type_list.file_types())
    assert documented == list(rows.names())
    # Each directive's block: its line and the blank or indented lines after.
    blocks = dict(
        re.findall(r"^\.\. confval:: (\S+)\n((?:(?:   .*)?\n)*)", page, re.MULTILINE)
    )
    for row in rows.rows:
        block = blocks[row.name]
        if row.name == "matlab_external_names":
            # Too long for the line; the block shows it in a code block.
            assert isinstance(row.default, list)
            for expression in row.default:
                assert f'r"{expression}"' in block, row.name
        else:
            default = repr(row.default).replace("'", '"')
            assert f"   :default: ``{default}``" in block, row.name
    for name in config.REMOVED:
        assert f"   * - ``{name}``" in page, name


def test_the_export_of_the_docs_is_the_one_that_was_run():
    # matlab-checks-21.md records what MATLAB printed for this code.
    record = (ROOT / "tests/matlab_runs/matlab-checks-21.md").read_text("utf-8")
    assert f"```matlab\n{config.EXPORT}```\n" in record
    page = (ROOT / "docs/user-guide/search-path.rst").read_text("utf-8")
    assert textwrap.indent(config.EXPORT, "   ") in page


@pytest.mark.parametrize(
    "encoding",
    [
        "utf-8",
        # As Out-File -Encoding utf8 of Windows PowerShell 5.1 writes it.
        pytest.param("utf-8-sig", id="byte-order-mark"),
    ],
)
def test_the_docs_read_a_long_list_from_a_file(tmp_path, encoding):
    page = (ROOT / "docs/user-guide/search-path.rst").read_text("utf-8")
    code = textwrap.dedent(page.rpartition(".. code-block:: python\n")[2])
    printed = '    "/",\n    "/a, b/",\n\n    "/caf\u00e9/",\n'
    (tmp_path / "search_path.txt").write_text(printed, encoding)
    values = {"__file__": str(tmp_path / "conf.py")}
    exec(code, values)
    assert values["matlab_src_search_path"] == ["/", "/a, b/", "/caf\u00e9/"]


# The id of an issue file's feature, where it is not the feature's name.
ISSUE_IDS = {"characterization": "chf"}


def issue_id(path):
    """Return the id of ``.scratch/<feature>/issues/NN-*.md``: ``chf-NN``."""
    feature = path.parent.parent.name
    number = re.findall(r"^\d*", path.name)[0]
    return f"{ISSUE_IDS.get(feature, feature)}-{number}"


def is_open_known_issue(path):
    """Whether the header says ``Known issue: yes`` and not ``Status: done``."""
    header = path.read_text(encoding="utf-8").split("\n## ", 1)[0]
    marked = re.search(r"^Known issue: yes$", header, re.MULTILINE)
    return bool(marked) and not re.search(r"^Status: done$", header, re.MULTILINE)


def test_the_known_issues_page_has_an_entry_for_each_open_known_issue():
    page = (ROOT / "docs" / "reference" / "known-issues.rst").read_text(
        encoding="utf-8"
    )
    entries = re.findall(r"^\.\. _known-issue-(\S+):$", page, re.MULTILINE)
    issues = {path: issue_id(path) for path in ROOT.glob(".scratch/*/issues/*.md")}
    known = {each for path, each in issues.items() if is_open_known_issue(path)}
    assert set(entries) == known
