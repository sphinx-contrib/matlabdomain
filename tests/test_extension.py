"""``extension``: what ``setup_with`` registers and connects, by its spec.

Each test builds with a ``conf.py`` whose own ``setup`` calls ``setup_with``
with the file types it wants: ``.m`` alone, or ``.m`` and the made-up file
type of the test suite (``toy_file_type.Toy``), as another extension would.
"""

import io
import re
from dataclasses import replace
from pathlib import Path

import pytest
import toy_pages
from sphinx.application import Sphinx
from sphinx.errors import ConfigError, ExtensionError
from sphinx.util.docutils import docutils_namespace
from toy_file_type import GADGET, PART, Gadget, Toy

from sphinxcontrib.matlab import config, extension, package_version
from sphinxcontrib.matlab.api_check import builder as api_check
from sphinxcontrib.matlab.documenters import Auto, AutoDirective, MatDocumenter, Pages
from sphinxcontrib.matlab.domain import ObjectDirective
from sphinxcontrib.matlab.filetype import FileTypes, Setting
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.model import FUNCTION, FunctionObject, ObjectType

_PREFIX = "sphinxcontrib.matlab: "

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
    pages = (
        "(*extension.pages(), toy_pages.PAGES)"
        if "Toy" in file_types
        else "extension.pages()"
    )
    (source / "conf.py").write_text(
        "from sphinxcontrib.matlab import extension\n"
        "from sphinxcontrib.matlab.filetype import FileTypes\n"
        "from sphinxcontrib.matlab.filetypes.m.file_type import MFileType\n"
        "from toy_file_type import Toy\n"
        "import toy_pages\n"
        "matlab_src_code_project_root = 'code'\n"
        f"{conf}\n"
        "def setup(app):\n"
        f"    return extension.setup_with(app, {file_types}, {pages})\n",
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


def test_a_relative_root_is_relative_to_the_source_folder(tmp_path):
    # With conf.py in another folder (sphinx-build -c), the root stays
    # relative to the source folder: config/code does not exist.
    source = tmp_path / "docs"
    write_project(source, M_ALONE)
    confdir = tmp_path / "config"
    confdir.mkdir()
    (source / "conf.py").rename(confdir / "conf.py")
    warning = io.StringIO()
    with docutils_namespace():
        app = Sphinx(
            source,
            confdir,
            tmp_path / "out",
            tmp_path / "doctrees",
            "html",
            status=None,
            warning=warning,
        )
        app.build()
    lines = sorted(re.sub(r"\x1b\[[0-9;]*m", "", warning.getvalue()).splitlines())
    assert lines == expected(source, toy=False)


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


def test_the_api_check_is_registered_and_its_callbacks_come_last(make_app, tmp_path):
    app = make(make_app, tmp_path / "docs", M_AND_TOY)
    assert app.registry.builders[config.API_CHECK_BUILDER] is api_check.ApiCheckBuilder
    inited = [listener.handler for listener in app.events.listeners["builder-inited"]]
    finished = [listener.handler for listener in app.events.listeners["build-finished"]]
    assert inited[-1] is api_check.check_config
    assert finished[-1] is api_check.set_status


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
        extension.setup_with(app, FileTypes([MFileType(), Clash()]), extension.pages())
    assert "sphinx.ext.autodoc" not in app.extensions
    assert "matlab_src_code_project_root" not in app.config


# --- The checks of the page parts -------------------------------------------


class _NoClass(MatDocumenter):
    pass


class _Undeclared(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autoshiny", (GADGET,)),)


class _Stranger(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autogadget", (GADGET, FUNCTION)),)


class _SecondFunction(MatDocumenter):
    object_class = FunctionObject


class _Twin(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autogadget", (GADGET,)), Auto("autofunction", (GADGET,)))


class _Taken(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autogadget", (GADGET,)), Auto("function", (GADGET,)))


class _Listing(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autogadget", (GADGET,)), Auto("autonamespace", (GADGET,)))


class _Sidecar(MatDocumenter):
    object_class = Gadget
    autos = (Auto("autogadget", (GADGET,)), Auto("autosidecar", (GADGET,)))


def _toy_with(object_type: ObjectType) -> FileTypes:
    """Return ``.m`` and a `Toy` whose gadget type is ``object_type``."""

    class Odd(Toy):
        object_types = (object_type, PART)

    return FileTypes([MFileType(), Odd()])


def _gadget(name: str = "gadget", role: str = "gadget") -> ObjectType:
    return replace(GADGET, name=name, role=role)


GADGET_PAGES = toy_pages.PAGES


@pytest.mark.parametrize(
    ("file_types", "parts", "message"),
    [
        (
            None,
            (),
            "the object type 'gadget' of Toy has the object class Gadget, which no "
            "documenter renders; add its page part.",
        ),
        (None, (Pages((_NoClass,)),), "_NoClass has no object class."),
        (
            None,
            (Pages((_Undeclared,)),),
            "_Undeclared must declare the auto directive 'autogadget'.",
        ),
        (
            None,
            (Pages((_Stranger,)),),
            "_Stranger: 'autogadget' accepts the object type 'function', which has "
            "another object class.",
        ),
        (
            None,
            (Pages((_SecondFunction,)),),
            "FunctionDocumenter and _SecondFunction both render FunctionObject.",
        ),
        (
            None,
            (Pages((_Twin,)),),
            "FunctionDocumenter and _Twin both bring the directive mat:autofunction.",
        ),
        (
            None,
            (Pages((_Taken,)),),
            "_Taken brings the directive mat:function, which is taken.",
        ),
        (
            None,
            (Pages((_Listing,)),),
            "_Listing brings the directive mat:autonamespace, which is taken.",
        ),
        (
            None,
            (Pages((_Sidecar,)),),
            "_Sidecar brings the directive mat:autosidecar, which is taken.",
        ),
        (
            _toy_with(_gadget("folder")),
            (GADGET_PAGES,),
            "the object type 'folder' of Odd would take the directive mat:folder, "
            "which is taken.",
        ),
        (
            _toy_with(_gadget("autogizmo")),
            (GADGET_PAGES,),
            "the object type 'autogizmo' of Odd would take the directive "
            "mat:autogizmo, which is taken.",
        ),
        (
            _toy_with(_gadget(role="obj")),
            (GADGET_PAGES,),
            "the object type 'gadget' of Odd has the role 'obj', which is the "
            "domain's own.",
        ),
        (
            _toy_with(_gadget(role="enum")),
            (GADGET_PAGES,),
            "the object type 'gadget' of Odd has the role 'enum', which is the "
            "domain's own.",
        ),
    ],
)
def test_page_parts_that_do_not_fit_are_refused(
    make_app, tmp_path, file_types, parts, message
):
    source = tmp_path / "docs"
    source.mkdir()
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text("", encoding="utf-8")
    app = make_app("html", srcdir=source)
    given = file_types or FileTypes([MFileType(), Toy()])
    with pytest.raises(ExtensionError, match=f"^{re.escape(_PREFIX + message)}$"):
        extension.setup_with(app, given, (*extension.pages(), *parts))
    assert "sphinx.ext.autodoc" not in app.extensions
    assert "matlab_src_code_project_root" not in app.config
    assert "mat" not in app.registry.domains


def test_the_auto_directives_and_the_directive_of_a_documenter_are_registered(
    make_app, tmp_path
):
    app = make(make_app, tmp_path / "docs", M_AND_TOY)
    directives = {
        **app.registry.domains["mat"].directives,
        **app.registry.domain_directives["mat"],
    }
    for name in ("autofunction", "autoscript", "autodata", "autogadget", "autopart"):
        assert issubclass(directives[name], AutoDirective)
    for name in ("autofolder", "autonamespace"):
        assert directives[name].documenters[Gadget] is toy_pages.GadgetDocumenter
    assert directives["gadget"] is toy_pages.GadgetDirective
    assert directives["function"] is ObjectDirective
    assert "autoapplication" not in directives
