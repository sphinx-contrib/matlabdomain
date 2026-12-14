"""The documentation in ``docs/`` builds without a warning (decision 31)."""

import re
import shutil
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
