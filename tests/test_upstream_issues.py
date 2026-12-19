"""One regression test for each upstream issue the 1.0 series closes.

Rebuilt from ``big-update``'s table of upstream issues as the issues' modules
arrive. Each test builds a small project with the extension, as a user would.
"""

import warnings
from importlib import metadata
from pathlib import Path

import sphinxcontrib.matlab

PACKAGE = Path(sphinxcontrib.matlab.__file__).parent


def project(source: Path) -> Path:
    """Write a project of one ``.m`` file that loads the extension."""
    (source / "code").mkdir(parents=True)
    (source / "code" / "greet.m").write_text(
        "function greet\n% GREET Say hello.\nend\n", encoding="utf-8"
    )
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "extensions = ['sphinxcontrib.matlab']\n"
        "matlab_src_code_project_root = 'code'\n",
        encoding="utf-8",
    )
    return source


def test_issue_264_setup_returns_the_version(make_app, tmp_path):
    # #264: setup() returns the version of the package.
    app = make_app("html", srcdir=project(tmp_path / "docs"))
    extension = app.extensions["sphinxcontrib.matlab"]
    assert extension.version == metadata.version("sphinxcontrib-matlabdomain")


def test_issue_339_no_deprecation_warning_of_sphinx(make_app, tmp_path):
    # #339: the package used self.env.app, which Sphinx 11 removes. A build
    # gives no deprecation warning from the package's own code.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        app = make_app("html", srcdir=project(tmp_path / "docs"))
        app.build()
    assert [
        str(warning.message)
        for warning in caught
        if issubclass(warning.category, DeprecationWarning | PendingDeprecationWarning)
        and Path(warning.filename).is_relative_to(PACKAGE)
    ] == []
