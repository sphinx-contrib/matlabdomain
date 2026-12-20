"""One regression test for each upstream issue the 1.0 series closes.

Rebuilt from ``big-update``'s table of upstream issues as the issues' modules
arrive. Each test builds a small project with the extension, as a user would.
"""

import re
import warnings
from importlib import metadata
from pathlib import Path

import sphinxcontrib.matlab

PACKAGE = Path(sphinxcontrib.matlab.__file__).parent
CONF = (
    "extensions = ['sphinxcontrib.matlab']\n"
    "matlab_src_code_project_root = '.'\n"
    "primary_domain = 'mat'\n"
)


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


def build(make_app, source: Path, files: dict[str, str], rst: str, conf: str = ""):
    """Build a project of ``files`` and one page; return warnings, text and HTML.

    The text is the page's main part without its tags, with its spaces joined.
    """
    files = {**files, "conf.py": CONF + conf, "index.rst": "T\n=\n\n" + rst}
    for path, content in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    page = (app.outdir / "index.html").read_text(encoding="utf-8")
    body = page[page.index('role="main"') :]
    text = " ".join(re.sub(r"<[^>]+>", " ", body).split())
    return app.warning.getvalue(), text, page


def links(page: str) -> list[str]:
    """Return the targets of the page's internal links of a role."""
    return re.findall(r'<a class="reference internal" href="([^"]*)"[^>]*><code', page)


def test_issue_243_function_named_like_its_folder_links(make_app, tmp_path):
    # #243: :func:`foo` did not link when the function is named like its
    # folder. Both the short name and the path reference find the function.
    files = {"foo/foo.m": "function foo\n% FOO help\nend\n"}
    rst = (
        ".. mat:autofunction:: foo/foo.m\n\n"
        "See :mat:func:`foo` and :mat:func:`foo/foo.m`.\n"
    )
    warnings, text, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "FOO help" in text
    assert links(page) == ["#mat-foo/foo.m", "#mat-foo/foo.m"]


def test_issue_264_setup_returns_the_version(make_app, tmp_path):
    # #264: setup() returns the version of the package.
    app = make_app("html", srcdir=project(tmp_path / "docs"))
    extension = app.extensions["sphinxcontrib.matlab"]
    assert extension.version == metadata.version("sphinxcontrib-matlabdomain")


def test_issue_269_help_above_the_function_line(make_app, tmp_path):
    # #269: a header comment above `function` (EEGLAB style) was not the help
    # text.
    files = {
        "f.m": "%% f\n% F header help line one\n% second line\n"
        "function out = f(x)\nout = x;\nend\n"
    }
    rst = ".. mat:autofunction:: f\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "f ( x ) ¶ F header help line one second line" in text


def test_issue_271_excluded_files_are_left_out(make_app, tmp_path):
    # #271: files the project excludes were documented. Now
    # matlab_src_exclude_patterns keeps them out of the index.
    files = {
        "a.m": "function a\n% A help\nend\n",
        "tests/t.m": "function t\n% T help\nend\n",
    }
    rst = ".. mat:autofunction:: a\n\n.. mat:autofunction:: tests/t.m\n"
    conf = "matlab_src_exclude_patterns = ['tests/**']\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst, conf)
    assert "A help" in text
    assert "T help" not in text
    assert "don't know which object to document for 'tests/t.m'" in warnings
    assert warnings.count("WARNING") == 1


def test_issue_336_block_comment_after_an_argument(make_app, tmp_path):
    # #336: `%{ ... }` after an entry of an arguments block, on the same line,
    # was a parsing error.
    files = {
        "g.m": "function g(value1, value2)\n% g help\n  arguments\n    value1\n"
        '    value2 {mustBeA(value2, ["double", "single"])} %{mustBeText(value2)}\n'
        "  end\nend\n"
    }
    rst = ".. mat:autofunction:: g\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "g ( value1 , value2 ) ¶ g help" in text


def test_issue_337_folder_starting_with_an_underscore(make_app, tmp_path):
    # #337: files below a folder that starts with `_` caused failures. The
    # file is indexed under its name and its path reference, and documented.
    files = {"src/scooby/doo/_where/are/you.m": "function you\n% you help\nend\n"}
    rst = (
        ".. mat:autofunction:: you\n\n"
        "See :mat:func:`src/scooby/doo/_where/are/you.m`.\n"
    )
    warnings, text, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "you help" in text
    assert 'id="mat-src/scooby/doo/_where/are/you.m"' in page
    assert links(page) == ["#mat-src/scooby/doo/_where/are/you.m"]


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
