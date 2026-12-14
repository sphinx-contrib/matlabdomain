"""The documentation in ``docs/`` builds without a warning (decision 31)."""

import shutil
from pathlib import Path

import pytest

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
