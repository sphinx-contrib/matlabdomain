"""``extension``: what ``setup_with`` registers and connects, by its spec.

Each test builds with a ``conf.py`` whose own ``setup`` calls ``setup_with``
with the file types it wants: ``.m`` alone, or ``.m`` and the made-up file
type of the test suite (``toy_file_type.Toy``), as another extension would.
"""

import io
import re
from pathlib import Path

import pytest
from sphinx.errors import ConfigError, ExtensionError
from toy_file_type import Toy

from sphinxcontrib.matlab import config, extension, package_version
from sphinxcontrib.matlab.filetype import FileTypes, Setting
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType

M_AND_TOY = "FileTypes([MFileType(), Toy()])"
M_ALONE = "FileTypes([MFileType()])"

PROJECT = {
    "greet.m": "function greet\n% GREET Say hello.\nend\n",
    "bad-name.m": "function bad\nend\n",
    "box.toy": "gadget\nA box.\n- Lid\n",
    "notes.toy": "not a gadget\n",
}


def write_project(source: Path, file_types: str, conf: str = "") -> None:
    """Write a project in ``source/code`` and a conf.py that sets it up."""
    for name, text in PROJECT.items():
        target = source / "code" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "from sphinxcontrib.matlab import extension\n"
        "from sphinxcontrib.matlab.filetype import FileTypes\n"
        "from sphinxcontrib.matlab.filetypes.m.file_type import MFileType\n"
        "from toy_file_type import Toy\n"
        "matlab_src_code_project_root = 'code'\n"
        f"{conf}\n"
        "def setup(app):\n"
        f"    return extension.setup_with(app, {file_types})\n",
        encoding="utf-8",
    )


def make(make_app, source: Path, file_types: str, conf: str = "", **kwargs):
    """Return an application of the project in ``source``."""
    write_project(source, file_types, conf)
    return make_app("html", srcdir=source, **kwargs)


def warnings_of(app) -> list[str]:
    """Return the warning lines an application printed, sorted, without colour."""
    return sorted(re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue()).splitlines())


def expected(source: Path, toy: bool) -> list[str]:
    """Return the warning lines of the index stage of `PROJECT`, sorted."""
    code = (source / "code").as_posix()
    lines = [
        f"{code}/bad-name.m:1: WARNING: [sphinxcontrib-matlabdomain] bad-name.m is "
        "not callable in MATLAB R2026a (its name 'bad-name' is not a valid MATLAB "
        "identifier); it is documented by its path reference. [mat.not_callable]"
    ]
    if toy:
        lines.append(
            f"{code}/notes.toy:1: WARNING: [sphinxcontrib-matlabdomain] notes.toy is "
            "no gadget [mat.toy]"
        )
    return sorted(lines)


def test_a_build_indexes_the_files_of_every_file_type(make_app, tmp_path):
    # The made-up file type beside .m: its files are classified and named.
    app = make(make_app, tmp_path / "docs", M_AND_TOY)
    assert warnings_of(app) == expected(tmp_path / "docs", toy=True)


def test_each_warning_is_given_once_in_every_build(make_app, tmp_path):
    source = tmp_path / "docs"
    first = make(make_app, source, M_AND_TOY)
    first.build()
    # Sphinx's test application keeps docutils' directives until its cleanup.
    first.cleanup()
    again = make_app("html", srcdir=source)
    again.build()
    assert warnings_of(first) == warnings_of(again) == expected(source, toy=True)


def test_two_applications_share_nothing(make_app, tmp_path):
    alone = make(make_app, tmp_path / "alone", M_ALONE)
    alone.build()
    alone.cleanup()
    both = make(make_app, tmp_path / "both", M_AND_TOY)
    both.build()
    assert "matlab_toy_colour" not in alone.config
    assert both.config.matlab_toy_colour == "red"
    assert warnings_of(alone) == expected(tmp_path / "alone", toy=False)
    assert warnings_of(both) == expected(tmp_path / "both", toy=True)


def test_every_value_of_the_table_is_registered(make_app, tmp_path):
    app = make(make_app, tmp_path / "docs", M_AND_TOY)
    names = config.table(FileTypes([MFileType(), Toy()])).names()
    assert "matlab_toy_colour" in names
    assert [name for name in names if name not in app.config] == []


def test_a_setting_of_a_file_type_is_checked(make_app, tmp_path):
    with pytest.raises(ConfigError) as info:
        make(make_app, tmp_path / "docs", M_AND_TOY, "matlab_toy_colour = 1")
    assert str(info.value) == "matlab_toy_colour must be str, not 1."


def test_the_builder_values_are_checked_before_the_index_stage(make_app, tmp_path):
    warning = io.StringIO()
    with pytest.raises(ConfigError, match=r"^matlab_stable_urls must be bool"):
        make(
            make_app,
            tmp_path / "docs",
            M_AND_TOY,
            "matlab_stable_urls = 'yes'",
            warning=warning,
        )
    assert "[mat." not in warning.getvalue()


def test_no_documenter_of_the_package_is_in_sphinxs_registry(make_app, tmp_path):
    app = make(make_app, tmp_path / "docs", M_AND_TOY)
    assert "sphinx.ext.autodoc" in app.extensions
    modules = {cls.__module__ for cls in app.registry.documenters.values()}
    assert [name for name in modules if name.startswith("sphinxcontrib.")] == []


def test_the_metadata_of_the_extension(make_app, tmp_path):
    source = tmp_path / "docs"
    source.mkdir()
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "extensions = ['sphinxcontrib.matlab']\n", encoding="utf-8"
    )
    app = make_app("html", srcdir=source)
    found = app.extensions["sphinxcontrib.matlab"]
    assert found.version == package_version.version()
    assert found.parallel_read_safe is True
    assert found.parallel_write_safe is True
    assert app.warning.getvalue() == ""


class Clash(Toy):
    """A file type whose setting has the name of a core row."""

    settings = (Setting("matlab_version", "x", (str,)),)


def test_a_refused_file_type_registers_nothing(make_app, tmp_path):
    source = tmp_path / "docs"
    source.mkdir()
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text("", encoding="utf-8")
    app = make_app("html", srcdir=source)
    message = (
        "sphinxcontrib.matlab: Clash: the setting 'matlab_version' "
        "is taken by the package."
    )
    with pytest.raises(ExtensionError, match=f"^{re.escape(message)}$"):
        extension.setup_with(app, FileTypes([MFileType(), Clash()]))
    assert "sphinx.ext.autodoc" not in app.extensions
    assert "matlab_src_code_project_root" not in app.config
