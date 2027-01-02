"""``config``: the table of ``matlab_*`` values, by its spec ``config.md``.

Most tests read a Sphinx `Config` made without an application, with the
table registered through its ``add``, as ``scmd`` does. The callbacks, the
runs of real builders and what is left to Sphinx's own type check are read
through a Sphinx application whose ``conf.py`` registers the table and
connects the callbacks, as ``extension`` does. The made-up file type of the
test suite brings the rows of a file type.
"""

import os
import pickle
import re
import tempfile
from contextlib import suppress
from pathlib import Path
from types import SimpleNamespace

import pytest
import toy_file_type
from sphinx.config import Config
from sphinx.errors import ConfigError
from toy_file_type import COLOUR, Toy

from sphinxcontrib.matlab.apidoc.pages import GROUPS
from sphinxcontrib.matlab.config import (
    _GROUPS,
    API_CHECK_BUILDER,
    EXPORT,
    REMOVED,
    Removed,
    Row,
    Run,
    Table,
    bad_value,
    check_builder,
    check_names,
    check_start,
    project_settings,
    register,
    runs_of,
    table,
)
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes, Setting
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import DEFAULT_VERSION, MatlabVersion
from sphinxcontrib.matlab.naming import ROOT as TOP
from sphinxcontrib.matlab.walk import (
    DEFAULT_EXCLUDE,
    ProjectSettings,
    SearchPathChange,
)


def _size(value: object) -> str | None:
    """Return the message for a bad value of ``matlab_toy_size``."""
    if isinstance(value, int) and value >= 1:
        return None
    return f"{value!r} must be 1 or more."


SIZE = Setting("matlab_toy_size", 1, (), _size)


class Sized(Toy):
    """The made-up file type with a setting of any type and its own check."""

    settings = (COLOUR, SIZE)


M_ONLY = FileTypes([MFileType()])
WITH_TOY = FileTypes([MFileType(), Sized()])

PAGES = frozenset({Run.PAGES})
HTML = frozenset({Run.PAGES, Run.HTML})
APIDOC = frozenset({Run.APIDOC})
UNLISTED = frozenset({Run.UNLISTED_FOLDERS})
SOURCES = frozenset({Run.PAGES, Run.APIDOC, Run.UNLISTED_FOLDERS})

ROOT = "matlab_src_code_project_root"
ROOT_DEFAULT = ProjectSettings(root=None)


def make_config(
    values: dict | None = None,
    overrides: dict | None = None,
    file_types: FileTypes = WITH_TOY,
) -> Config:
    """Return a config of ``conf.py`` values and ``-D`` values, with the table."""
    config = Config(dict(values or {}), dict(overrides or {}))
    register(config.add, table(file_types))
    return config


def _make_link(folder: Path) -> bool:
    (folder / "link").symlink_to(folder, target_is_directory=True)
    return True


def _can_link() -> bool:
    works = False
    with tempfile.TemporaryDirectory() as folder, suppress(OSError):
        works = _make_link(Path(folder))
    return works


# Windows makes a symbolic link only with a right that not every account has.
NEEDS_LINK = pytest.mark.skipif(
    not _can_link(), reason="needs the right to make a symbolic link"
)


# --- Runs, rows and the table -----------------------------------------------

# The runs of the rows of the source: every build and the two commands.
SOURCE_RUNS = {"pages", "apidoc", "unlisted-folders"}
CORE = [
    (ROOT, None, (), "env", SOURCE_RUNS),
    ("matlab_src_search_path", None, (), "env", SOURCE_RUNS),
    ("matlab_src_off_path_folders", [], (list, tuple), "env", SOURCE_RUNS),
    ("matlab_src_search_path_changes", {}, (dict,), "env", SOURCE_RUNS),
    (
        "matlab_src_exclude_patterns",
        list(DEFAULT_EXCLUDE),
        (list, tuple),
        "env",
        SOURCE_RUNS,
    ),
    ("matlab_src_sidecar_suffixes", [], (list, tuple), "env", SOURCE_RUNS),
    ("matlab_src_fallback_encoding", None, (), "env", SOURCE_RUNS),
    ("matlab_version", "R2026b", (), "env", SOURCE_RUNS),
    ("matlab_show_property_default_value", True, (bool,), "env", {"pages"}),
    ("matlab_show_property_specs", True, (bool,), "env", {"pages"}),
    ("matlab_auto_link", None, (), "env", {"pages"}),
    ("matlab_class_signature", False, (bool,), "env", {"pages"}),
    ("matlab_add_namespace_names", True, (bool,), "env", {"pages"}),
    ("matlab_inherited_members", False, (bool,), "env", {"pages"}),
    (
        "matlab_external_names",
        [
            r"handle|dynamicprops",
            r"(matlab|Simulink|event|meta)\..+",
            r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
            r"function_handle|table|timetable|datetime|duration|calendarDuration",
            r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
        ],
        (list, tuple),
        "html",
        {"pages"},
    ),
    ("matlab_warn_shadowed", False, (bool,), "env", {"pages"}),
    ("matlab_stable_urls", True, (bool,), "html", {"html"}),
]

APIDOC_ROWS = [
    ("matlab_apidoc_output_dir", None, (str, type(None)), "", {"apidoc", "html"}),
    ("matlab_apidoc_separate", False, (bool,), "", {"apidoc"}),
    ("matlab_apidoc_maxdepth", 2, (int,), "", {"apidoc"}),
    ("matlab_apidoc_tocfile", "index", (str,), "", {"apidoc"}),
    ("matlab_apidoc_templatedir", None, (str, type(None)), "", {"apidoc"}),
    ("matlab_apidoc_remove_old", True, (bool,), "", {"apidoc"}),
    ("matlab_apidoc_group", "namespace", (str,), "", {"apidoc"}),
    ("matlab_apidoc_page_size", 100, (int,), "", {"apidoc"}),
    ("matlab_apidoc_private", False, (bool,), "", {"apidoc"}),
]


API_CHECK_ROWS = [
    ("matlab_api_check_rules", {}, (dict,), "", {"api-check"}),
    ("matlab_api_check_ignore_patterns", [], (list, tuple), "", {"api-check"}),
    ("matlab_api_check_files", None, (), "", {"api-check"}),
    ("matlab_api_check_files_from", None, (), "", {"api-check"}),
    ("matlab_api_check_ignore_unmatched", False, (bool,), "", {"api-check"}),
    ("matlab_api_check_section_labels", {}, (dict,), "", {"api-check"}),
]


def test_the_core_rows_then_the_rows_of_the_tools():
    rows = table(M_ONLY).rows
    assert [
        (row.name, row.default, row.types, row.rebuild, {run.value for run in row.runs})
        for row in rows
    ] == CORE + APIDOC_ROWS + API_CHECK_ROWS


def test_the_file_types_bring_rows_after_the_package():
    rows = table(WITH_TOY).rows
    package = len(CORE) + len(APIDOC_ROWS) + len(API_CHECK_ROWS)
    assert rows[:package] == table(M_ONLY).rows
    assert [
        (row.name, row.default, row.types, row.rebuild, row.runs)
        for row in rows[package:]
    ] == [
        ("matlab_toy_colour", "red", (str,), "env", SOURCES),
        ("matlab_toy_size", 1, (), "env", SOURCES),
    ]


def test_the_invariants_of_the_table():
    rows = table(WITH_TOY)
    names = rows.names()
    assert all(name.startswith("matlab_") for name in names)
    assert len(set(names)) == len(names)
    assert not set(names) & set(REMOVED)
    assert {removed.replacement for removed in REMOVED.values()} - {None} <= set(
        table(FileTypes([])).names()
    )
    assert [row.name for row in rows.rows if row.at_builder] == [
        "matlab_stable_urls",
        "matlab_apidoc_output_dir",
        *(name for name, *_ in API_CHECK_ROWS),
    ]
    assert all(
        row.check is not None and row.check(row.default) is None for row in rows.rows
    )
    assert table(FileTypes([MFileType(), Sized()])) == rows
    assert rows.row("matlab_version") is rows.rows[7]
    with pytest.raises(KeyError):
        rows.row("matlab_src_dir")


def test_the_removed_names():
    assert dict(REMOVED) == {
        "matlab_src_dir": Removed(
            "use matlab_src_code_project_root (relative to the Sphinx source "
            "directory) and list the folders to document in matlab_src_search_path "
            "and matlab_src_off_path_folders",
            "matlab_src_code_project_root",
        ),
        "matlab_src_include_patterns": Removed(
            "list the folders of MATLAB's search path in matlab_src_search_path, "
            "and the other folders to document in matlab_src_off_path_folders"
        ),
        "matlab_keep_package_prefix": Removed(
            "objects are referenced by path (which keeps '+') and signatures show "
            "MATLAB names (without '+')"
        ),
        "matlab_short_links": Removed("signatures show MATLAB names by default"),
        "matlab_src_encoding": Removed(
            "use matlab_src_fallback_encoding, which is used only for files that "
            "are not valid UTF-8",
            "matlab_src_fallback_encoding",
        ),
        "matlab_link_shadowed_files_to_chooser_pages": Removed(
            "a MATLAB name now links the file that MATLAB's search path chooses, and "
            "no chooser page lists the files of one name; link a shadowed file by its "
            "path reference, and set matlab_warn_shadowed = True to be told of each "
            "such name"
        ),
    }


@pytest.mark.parametrize(
    ("runs", "at_builder"),
    [
        pytest.param({Run.HTML}, True, id="html"),
        pytest.param({Run.API_CHECK}, True, id="api-check"),
        pytest.param({Run.HTML, Run.APIDOC}, True, id="html-apidoc"),
        pytest.param({Run.PAGES, Run.HTML}, False, id="pages-html"),
        pytest.param({Run.APIDOC}, False, id="apidoc"),
    ],
)
def test_at_builder(runs, at_builder):
    assert Row("matlab_x", None, (), "", frozenset(runs)).at_builder is at_builder


def test_a_setting_of_a_file_type_may_not_take_a_name_of_the_package():
    class Taken(Toy):
        settings = (Setting("matlab_version", "R2026a", (str,)),)

    class Toy2(Toy):
        extensions = (".toy2",)
        settings = (Setting("matlab_src_dir", None, ()),)

    with pytest.raises(FileTypeError) as info:
        table(FileTypes([Taken()]))
    assert (
        str(info.value)
        == "Taken: the setting 'matlab_version' is taken by the package."
    )
    Toy2.__name__ = Toy2.__qualname__ = "Toy"
    with pytest.raises(FileTypeError) as info:
        table(FileTypes([toy_file_type.Toy(), Toy2()]))
    assert str(info.value) == (
        "test_config.Toy: the setting 'matlab_src_dir' is taken by the package."
    )


def build_app(make_app, tmp_path: Path, conf: str = "", buildername: str = "text"):
    """Return a Sphinx application whose conf.py registers the table and checks."""
    source = tmp_path / "docs"
    source.mkdir(exist_ok=True)
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "from sphinxcontrib.matlab import config\n"
        "from sphinxcontrib.matlab.filetype import FileTypes\n"
        "from sphinxcontrib.matlab.filetypes.m.file_type import MFileType\n"
        f"{conf}\n"
        "def setup(app):\n"
        "    file_types = FileTypes([MFileType()])\n"
        "    config.register(app.add_config_value, config.table(file_types))\n"
        "    start, builder = config.checks(file_types)\n"
        "    app.connect('config-inited', start)\n"
        "    app.connect('builder-inited', builder)\n",
        encoding="utf-8",
    )
    return make_app(buildername, srcdir=source)


def warning_lines(app) -> list[str]:
    """Return the lines of warnings an application printed, without colour."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    return text.splitlines()


# Every builder Sphinx 8.0 and 9.x register, with the coverage and doctest
# builders of its own extensions. An HTML builder keeps ".html" on its class
# and takes html_file_suffix on the instance; json and pickle have a suffix of
# their own on the class; EPUB has ".html" on its class and is no HTML run.
HTML_BUILDERS = ["html", "dirhtml", "singlehtml", "applehelp", "devhelp"]
HTML_BUILDERS += ["htmlhelp", "qthelp"]
OTHER_BUILDERS = ["json", "pickle", "epub", "changes", "coverage", "doctest"]
OTHER_BUILDERS += ["dummy", "gettext", "latex", "linkcheck", "man", "pseudoxml"]
OTHER_BUILDERS += ["texinfo", "text", "xml"]


@pytest.mark.parametrize(
    "suffix",
    [None, ".htm", "", ".fjson"],
    ids=["suffix-unset", "suffix-htm", "suffix-empty", "suffix-fjson"],
)
@pytest.mark.parametrize(
    ("buildername", "runs"),
    [
        *(pytest.param(name, {Run.PAGES, Run.HTML}, id=name) for name in HTML_BUILDERS),
        *(pytest.param(name, {Run.PAGES}, id=name) for name in OTHER_BUILDERS),
    ],
)
def test_the_runs_of_a_builder(make_app, tmp_path, buildername, runs, suffix):
    conf = "extensions = ['sphinx.ext.coverage', 'sphinx.ext.doctest']\n"
    conf += "applehelp_bundle_id = 'org.example.docs'\n"
    if suffix is not None:
        conf += f"html_file_suffix = {suffix!r}\n"
    app = build_app(make_app, tmp_path, conf, buildername)
    assert runs_of(app.builder) == runs


class SerializingBuilder:
    """A serializing builder of another package, such as ``websupport``.

    Its suffix is on its class; ``html_file_suffix = ".html"`` sets the
    instance's.
    """

    name = "websupport"
    format = "html"
    out_suffix = ".fpickle"

    def __init__(self):
        self.out_suffix = ".html"


class OtherHtmlBuilder:
    """An HTML builder of another package, with ``html_file_suffix = ".htm"``."""

    name = "other"
    format = "html"
    out_suffix = ".html"

    def __init__(self):
        self.out_suffix = ".htm"


@pytest.mark.parametrize(
    ("builder", "runs"),
    [
        # The builder arrives with the API check; runs_of reads attributes only.
        pytest.param(
            SimpleNamespace(name=API_CHECK_BUILDER, format="", out_suffix=""),
            {Run.PAGES, Run.API_CHECK},
            id="api-check",
        ),
        pytest.param(object(), {Run.PAGES}, id="no-attributes"),
        pytest.param(SerializingBuilder(), {Run.PAGES}, id="serializing"),
        pytest.param(OtherHtmlBuilder(), {Run.PAGES, Run.HTML}, id="other-html"),
    ],
)
def test_the_runs_of_a_builder_of_another_package(builder, runs):
    assert runs_of(builder) == runs


def test_register_gives_each_caller_its_own_default():
    calls: list[tuple] = []
    rows = table(WITH_TOY)
    register(lambda *call: calls.append(call), rows)
    register(lambda *call: calls.append(call), rows)
    first, second = calls[: len(rows.rows)], calls[len(rows.rows) :]
    assert (
        first
        == second
        == [(row.name, row.default, row.rebuild, row.types) for row in rows.rows]
    )
    defaults = [
        (one[1], two[1], row.default)
        for one, two, row in zip(first, second, rows.rows, strict=True)
        if isinstance(row.default, list)
    ]
    assert len(defaults) == 5
    assert all(a is not b and a is not c for a, b, c in defaults)


# --- The checks of values ---------------------------------------------------


def _regex_error(pattern: str) -> str:
    """Return Python's text of the error of a pattern, which varies by version."""
    with pytest.raises(re.error) as info:
        re.compile(pattern)
    return str(info.value)


EXCLUDE = "matlab_src_exclude_patterns"
PATH = "matlab_src_search_path"
OFF_PATH = "matlab_src_off_path_folders"
CHANGES = "matlab_src_search_path_changes"

BAD_VALUES = [
    (ROOT, 3, f"{ROOT} must be a str or None, not 3."),
    (PATH, "/a/", f"{PATH} must be a list of folders, not '/a/'."),
    (OFF_PATH, {"/a/"}, f"{OFF_PATH} must be a list of folders, not {{'/a/'}}."),
    (PATH, [3], f"{PATH}: 3 is not a path such as '/tools/'."),
    (OFF_PATH, [""], f"{OFF_PATH}: '' is not a path such as '/tools/'."),
    (PATH, ["/a\\b/"], f"{PATH}: '/a\\\\b/' must use '/' as the separator."),
    (PATH, ["a/"], f"{PATH}: 'a/' must start with '/', the project root."),
    (PATH, ["/../a/"], f"{PATH}: '/../a/' is outside {ROOT}."),
    (OFF_PATH, ["/a/../../b/"], f"{OFF_PATH}: '/a/../../b/' is outside {ROOT}."),
    (
        PATH,
        ["/a/../b"],
        f"{PATH}: '/a/../b' must be written without '.', '..' and '//'.",
    ),
    (PATH, ["//a/"], f"{PATH}: '//a/' must be written without '.', '..' and '//'."),
    (
        PATH,
        ["/a/+geom/"],
        f"{PATH}: '/a/+geom/' is a namespace folder, which MATLAB refuses on its "
        "path; /a/ brings its files.",
    ),
    (
        OFF_PATH,
        ["/@C"],
        f"{OFF_PATH}: '/@C' is a class folder, which MATLAB refuses on its path; / "
        "brings its files.",
    ),
    (
        PATH,
        ["/a/+p/private/"],
        f"{PATH}: '/a/+p/private/' is a private folder, which MATLAB refuses on its "
        "path; /a/ brings its files.",
    ),
    (
        PATH,
        ["/a/resources"],
        f"{PATH}: '/a/resources' is a resources folder, which MATLAB refuses on its "
        "path.",
    ),
    (PATH, ["/a/", "/b/", "/a"], f"{PATH}: /a/ is in the list twice."),
    (CHANGES, [], f"{CHANGES} must be a dict, not []."),
    (
        CHANGES,
        {3: {}},
        f"{CHANGES}: 3 is not a path such as '/tools/' or '/tools/f.m'.",
    ),
    (
        CHANGES,
        {"/+p/": {}},
        f"{CHANGES}: '/+p/' is a namespace folder, which MATLAB refuses on its path; "
        "/ brings its files.",
    ),
    (
        CHANGES,
        {"/private": {}},
        f"{CHANGES}: '/private' is a private folder, which MATLAB refuses on its "
        "path; / brings its files.",
    ),
    (
        CHANGES,
        {"/a/": {}, "/b/../a": {}},
        f"{CHANGES}: '/b/../a' must be written without '.', '..' and '//'.",
    ),
    *(
        (
            CHANGES,
            {"/a.m": value},
            f"{CHANGES}['/a.m'] must be a dict with the keys 'top', 'bottom' and "
            f"'current_folder', each optional, not {value!r}.",
        )
        for value in (["/b/"], {"Top": []})
    ),
    (
        CHANGES,
        {"/a.m": {"top": "/b/"}},
        f"{CHANGES}['/a.m']: 'top' must be a list of folders, not '/b/'.",
    ),
    (
        CHANGES,
        {"/a.m": {"bottom": ["/b/", "/b/"]}},
        f"{CHANGES}['/a.m']: 'bottom': /b/ is in the list twice.",
    ),
    (
        CHANGES,
        {"/a.m": {"top": ["/b/", "/c/"], "bottom": ["/c/"]}},
        f"{CHANGES}['/a.m']: /c/ is in both 'top' and 'bottom'.",
    ),
    (
        CHANGES,
        {"/a.m": {"current_folder": "/@C/"}},
        f"{CHANGES}['/a.m']: 'current_folder': '/@C/' is a class folder, which MATLAB "
        "refuses on its path; / brings its files.",
    ),
    (EXCLUDE, "*.m", f"{EXCLUDE} must be a list of glob patterns."),
    (EXCLUDE, 5, f"{EXCLUDE} must be a list of glob patterns."),
    (EXCLUDE, [""], f"{EXCLUDE}: '' is not a glob pattern."),
    (EXCLUDE, ["[z-a]"], f"{EXCLUDE}: '[z-a]' is not a glob pattern."),
    (EXCLUDE, ["a\\b"], f"{EXCLUDE}: 'a\\\\b' must use '/' as the separator."),
    (EXCLUDE, ["//a"], f"{EXCLUDE}: '//a' must be relative to {ROOT}."),
    (EXCLUDE, [".."], f"{EXCLUDE}: '..' leaves {ROOT}."),
    (EXCLUDE, ["."], f"{EXCLUDE}: '.' names nothing below {ROOT}."),
    (
        "matlab_src_exclude_patterns",
        ("a/*", 3),
        "matlab_src_exclude_patterns: 3 is not a glob pattern.",
    ),
    (
        "matlab_src_sidecar_suffixes",
        ".md",
        "matlab_src_sidecar_suffixes must be a list of suffixes such as ['.md'].",
    ),
    (
        "matlab_src_sidecar_suffixes",
        [".md", ".txt"],
        "matlab_src_sidecar_suffixes: '.txt' is not a sidecar suffix; use '.md', "
        "'.rst'.",
    ),
    (
        "matlab_src_fallback_encoding",
        "nope",
        "matlab_src_fallback_encoding 'nope' is not a known text encoding.",
    ),
    (
        "matlab_src_fallback_encoding",
        "rot13",
        "matlab_src_fallback_encoding 'rot13' is not a known text encoding.",
    ),
    (
        "matlab_src_fallback_encoding",
        "utf\0",
        "matlab_src_fallback_encoding 'utf\\x00' is not a known text encoding.",
    ),
    (
        "matlab_src_fallback_encoding",
        8,
        "matlab_src_fallback_encoding 8 is not a known text encoding.",
    ),
    (
        "matlab_version",
        "2026a",
        "matlab_version must look like 'R2026a' or 'R2025b'; got '2026a'.",
    ),
    (
        "matlab_version",
        "R2023b",
        "matlab_version R2023b is older than the oldest supported release R2024a.",
    ),
    (
        "matlab_version",
        "R2027a",
        "matlab_version R2027a is newer than the newest supported release R2026b.",
    ),
    (
        "matlab_show_property_specs",
        "yes",
        "matlab_show_property_specs must be bool, not 'yes'.",
    ),
    (
        "matlab_show_property_specs",
        0,
        "matlab_show_property_specs must be bool, not 0.",
    ),
    ("matlab_class_signature", None, "matlab_class_signature must be bool, not None."),
    (
        "matlab_auto_link",
        "some",
        "matlab_auto_link must be None, 'basic' or 'all', not 'some'.",
    ),
    (
        "matlab_auto_link",
        True,
        "matlab_auto_link must be None, 'basic' or 'all', not True.",
    ),
    ("matlab_external_names", "x", "matlab_external_names must be a list, not 'x'."),
    ("matlab_external_names", ["x", 3], "matlab_external_names: 3 must be a str."),
    (
        "matlab_external_names",
        ["("],
        "matlab_external_names: '(' is not a regular expression "
        f"({_regex_error('(')}).",
    ),
    ("matlab_toy_colour", 3, "matlab_toy_colour must be str, not 3."),
    ("matlab_toy_size", 0, "matlab_toy_size: 0 must be 1 or more."),
    ("matlab_toy_size", "big", "matlab_toy_size: 'big' must be 1 or more."),
]

GOOD_VALUES = [
    (ROOT, "code"),
    (EXCLUDE, ("a/*.m", "b/**")),
    (PATH, []),
    # A plain folder in a namespace, class or private folder can be on the path.
    (PATH, ("/", "/a", "/+p/b/", "/private/x/")),
    (OFF_PATH, ["/@C/examples/"]),
    (CHANGES, {"/": {}, "/a/f.m": {"top": ["/b"], "current_folder": "/b/"}}),
    ("matlab_src_sidecar_suffixes", (".rst",)),
    ("matlab_src_fallback_encoding", "latin-1"),
    ("matlab_version", "R2024a"),
    ("matlab_auto_link", "basic"),
    ("matlab_auto_link", "all"),
    ("matlab_external_names", ("a|b",)),
    ("matlab_toy_size", 7),
]


@pytest.mark.parametrize(("name", "value", "message"), BAD_VALUES)
def test_a_bad_value_that_the_run_uses_is_an_error(name, value, message):
    with pytest.raises(ConfigError) as info:
        check_start(make_config({name: value}), table(WITH_TOY))
    assert str(info.value) == message


APIDOC_BAD_VALUES = [
    (
        "matlab_apidoc_output_dir",
        3,
        "matlab_apidoc_output_dir must be str or None, not 3.",
    ),
    ("matlab_apidoc_separate", 1, "matlab_apidoc_separate must be bool, not 1."),
    ("matlab_apidoc_maxdepth", True, "matlab_apidoc_maxdepth must be int, not True."),
    ("matlab_apidoc_maxdepth", 4.0, "matlab_apidoc_maxdepth must be int, not 4.0."),
    (
        "matlab_apidoc_maxdepth",
        0,
        "matlab_apidoc_maxdepth must be 1 or more, or -1 for no limit, not 0.",
    ),
    (
        "matlab_apidoc_maxdepth",
        -2,
        "matlab_apidoc_maxdepth must be 1 or more, or -1 for no limit, not -2.",
    ),
    ("matlab_apidoc_tocfile", None, "matlab_apidoc_tocfile must be str, not None."),
    # test_output_names.py has the table of names; these are of each rule.
    *(
        (
            "matlab_apidoc_tocfile",
            name,
            f"matlab_apidoc_tocfile {name!r} must be a page name: at most 180 ASCII "
            "letters, digits and _ . + @ -. It must not end in '.', '.rst' or '.md', "
            "and not be the name of a Windows device, such as aux or aux.x.",
        )
        for name in ("", "api/index", "api\\index", "..", "a:b", "aux", "index.rst")
    ),
    (
        "matlab_apidoc_templatedir",
        Path("t"),
        f"matlab_apidoc_templatedir must be str or None, not {Path('t')!r}.",
    ),
    (
        "matlab_apidoc_remove_old",
        "no",
        "matlab_apidoc_remove_old must be bool, not 'no'.",
    ),
    ("matlab_apidoc_group", 1, "matlab_apidoc_group must be str, not 1."),
    (
        "matlab_apidoc_group",
        "Namespace",
        "matlab_apidoc_group must be 'namespace' or 'folder', not 'Namespace'.",
    ),
    (
        "matlab_apidoc_page_size",
        "100",
        "matlab_apidoc_page_size must be int, not '100'.",
    ),
    ("matlab_apidoc_page_size", 0, "matlab_apidoc_page_size must be 1 or more, not 0."),
    ("matlab_apidoc_private", None, "matlab_apidoc_private must be bool, not None."),
]

APIDOC_GOOD_VALUES = [
    ("matlab_apidoc_output_dir", "api"),
    ("matlab_apidoc_maxdepth", -1),
    ("matlab_apidoc_maxdepth", 1),
    # Finding 3 of the agent review of #380: names a page of a group may
    # have; apidoc.pages escapes the group's page, not the root page.
    ("matlab_apidoc_tocfile", "global"),
    ("matlab_apidoc_tocfile", "api"),
    ("matlab_apidoc_tocfile", "global-2"),
    ("matlab_apidoc_tocfile", "root-2"),
    ("matlab_apidoc_tocfile", "Global"),
    ("matlab_apidoc_templatedir", "_templates"),
    ("matlab_apidoc_group", "folder"),
    ("matlab_apidoc_page_size", 1),
]


@pytest.mark.parametrize(("name", "value", "message"), APIDOC_BAD_VALUES)
def test_scmd_apidoc_stops_for_a_bad_value_of_its_rows(name, value, message):
    rows, config = table(M_ONLY), make_config({name: value})
    with pytest.raises(ConfigError) as info:
        check_start(config, rows, APIDOC)
        check_builder(config, rows, APIDOC)
    assert str(info.value) == message


@pytest.mark.parametrize(("name", "value"), APIDOC_GOOD_VALUES)
def test_a_good_value_of_scmd_apidoc_passes(name, value):
    rows, config = table(M_ONLY), make_config({name: value})
    assert check_start(config, rows, APIDOC) == ()
    assert check_builder(config, rows, APIDOC) == ()


def test_the_groups_of_scmd_apidoc_are_those_of_the_page_model():
    assert _GROUPS == GROUPS == ("namespace", "folder")


@pytest.mark.parametrize(("name", "value"), GOOD_VALUES)
def test_a_good_value_passes(name, value):
    rows = table(WITH_TOY)
    config = make_config({name: value})
    assert check_start(config, rows) == ()
    assert check_builder(config, rows, HTML) == ()


def test_the_check_reads_the_config_and_changes_no_value():
    value = ["a/*.m"]
    config = make_config({EXCLUDE: value})
    check_start(config, table(WITH_TOY))
    assert config[EXCLUDE] is value
    assert value == ["a/*.m"]


@pytest.mark.parametrize(
    ("name", "value", "check", "runs", "message"),
    [
        pytest.param(
            "matlab_stable_urls",
            "yes",
            check_builder,
            HTML,
            "matlab_stable_urls must be bool, not 'yes'.",
            id="html-uses-stable-urls",
        ),
        pytest.param(
            "matlab_show_property_specs",
            "yes",
            check_start,
            frozenset({Run.PAGES, Run.APIDOC}),
            "matlab_show_property_specs must be bool, not 'yes'.",
            id="one-of-the-runs",
        ),
        pytest.param(
            "matlab_version",
            "R2023b",
            check_start,
            APIDOC,
            "matlab_version R2023b is older than the oldest supported release R2024a.",
            id="apidoc-uses-version",
        ),
        pytest.param(
            ROOT,
            3,
            check_start,
            UNLISTED,
            f"{ROOT} must be a str or None, not 3.",
            id="unlisted-folders-uses-the-root",
        ),
    ],
)
def test_a_step_raises_for_a_value_a_run_uses(name, value, check, runs, message):
    with pytest.raises(ConfigError) as info:
        check(make_config({name: value}), table(WITH_TOY), runs)
    assert str(info.value) == message


@pytest.mark.parametrize(
    ("values", "check", "runs", "messages"),
    [
        pytest.param(
            {"matlab_stable_urls": 0},
            check_builder,
            PAGES,
            [
                "matlab_stable_urls must be bool, not 0. It is used only by HTML "
                "builds; this build ignores it."
            ],
            id="build-shares-a-base-with-bool",
        ),
        pytest.param(
            {"matlab_stable_urls": "yes"},
            check_builder,
            PAGES,
            [],
            id="build-left-to-sphinx",
        ),
        pytest.param(
            {"matlab_stable_urls": "yes"},
            check_builder,
            APIDOC,
            [
                "matlab_stable_urls must be bool, not 'yes'. It is used only by "
                "HTML builds; scmd apidoc ignores it."
            ],
            id="apidoc",
        ),
        pytest.param(
            {"matlab_show_property_specs": "yes", "matlab_auto_link": "some"},
            check_start,
            APIDOC,
            [
                "matlab_show_property_specs must be bool, not 'yes'. It is used "
                "only by sphinx-build; scmd apidoc ignores it.",
                "matlab_auto_link must be None, 'basic' or 'all', not 'some'. It "
                "is used only by sphinx-build; scmd apidoc ignores it.",
            ],
            id="apidoc-in-table-order",
        ),
        pytest.param(
            {ROOT: 3},
            check_start,
            frozenset({Run.API_CHECK}),
            [
                f"{ROOT} must be a str or None, not 3. It is used only by "
                "sphinx-build and scmd apidoc and scmd unlisted-folders; this "
                "build ignores it."
            ],
            id="users-joined",
        ),
        pytest.param(
            {"matlab_show_property_specs": "yes", "matlab_apidoc_maxdepth": 0},
            check_start,
            UNLISTED,
            [
                "matlab_show_property_specs must be bool, not 'yes'. It is used "
                "only by sphinx-build; scmd unlisted-folders ignores it.",
                "matlab_apidoc_maxdepth must be 1 or more, or -1 for no limit, not 0. "
                "It is used only "
                "by scmd apidoc; scmd unlisted-folders ignores it.",
            ],
            id="unlisted-folders",
        ),
        pytest.param(
            {"matlab_stable_urls": "yes"},
            check_start,
            frozenset({Run.APIDOC}),
            [],
            id="other-step",
        ),
    ],
)
def test_a_bad_value_no_run_uses_is_a_warning(values, check, runs, messages):
    warnings = check(make_config(values), table(WITH_TOY), runs)
    assert warnings == tuple(ProjectWarning("config", message) for message in messages)


def test_a_build_warns_where_sphinx_cannot_tell_the_type():
    # Rows that only scmd apidoc uses: Sphinx's own check gives no warning for
    # a value of the default's type or a row without a default and types.
    rows = Table(
        (
            Row("matlab_any", None, (), "", APIDOC, _size),
            Row("matlab_typed", 1, (int,), "", APIDOC, _size),
        )
    )
    config = Config({"matlab_any": "x", "matlab_typed": 0}, {})
    register(config.add, rows)
    assert [warning.message for warning in check_start(config, rows)] == [
        "'x' must be 1 or more. It is used only by scmd apidoc; this build ignores it.",
        "0 must be 1 or more. It is used only by scmd apidoc; this build ignores it.",
    ]


def test_a_row_without_a_check_is_not_checked():
    rows = Table((Row("matlab_x", 1, (), "", PAGES),))
    config = Config({"matlab_x": "anything"}, {})
    register(config.add, rows)
    assert check_start(config, rows) == ()


def test_bad_value():
    rows = table(M_ONLY)
    name = "matlab_stable_urls"
    assert bad_value(rows, name, "It is bad.", PAGES) == ProjectWarning(
        "config", "It is bad. It is used only by HTML builds; this build ignores it."
    )
    with pytest.raises(ConfigError) as info:
        bad_value(rows, name, "It is bad.", HTML)
    assert str(info.value) == "It is bad."
    with pytest.raises(KeyError):
        bad_value(rows, "matlab_src_dir", "It is bad.", PAGES)


# --- The names --------------------------------------------------------------

CONF = (
    "Correct or delete these names in conf.py (a helper variable must not start "
    "with matlab_)."
)
OVERRIDE = (
    "Correct or delete these names (a helper variable in conf.py must not start "
    "with matlab_)."
)
SRC_DIR = REMOVED["matlab_src_dir"].advice
SHORT = REMOVED["matlab_short_links"].advice
KEEP = REMOVED["matlab_keep_package_prefix"].advice


@pytest.mark.parametrize(
    ("values", "overrides", "attributes", "message"),
    [
        pytest.param(
            {"matlab_srcdir": "code", "matlab_zzz_qqq": 1},
            {},
            {},
            "matlab_srcdir is not a configuration value (did you mean "
            "matlab_src_code_project_root, which replaces matlab_src_dir?); "
            f"matlab_zzz_qqq is not a configuration value. {CONF}",
            id="unknown-in-conf-py",
        ),
        pytest.param(
            {},
            {"matlab_srcdir": "code"},
            {},
            "-D matlab_srcdir is not a configuration value (did you mean "
            "matlab_src_code_project_root, which replaces matlab_src_dir?). "
            f"{OVERRIDE}",
            id="unknown-with-d",
        ),
        pytest.param(
            {"matlab_versoin": "R2026a"},
            {},
            {},
            "matlab_versoin is not a configuration value (did you mean "
            f"matlab_version?). {CONF}",
            id="close-to-a-row",
        ),
        pytest.param(
            {"matlab_toy_sise": 2},
            {},
            {},
            "matlab_toy_sise is not a configuration value (did you mean "
            f"matlab_toy_size?). {CONF}",
            id="close-to-a-file-type-row",
        ),
        pytest.param(
            {"matlab_short_link": True},
            {},
            {},
            "matlab_short_link is not a configuration value (matlab_short_links "
            f"was removed: {SHORT}). {CONF}",
            id="close-to-a-removed-name",
        ),
        pytest.param(
            {},
            {},
            {"matlab_zzz_qqq": 1},
            f"matlab_zzz_qqq is not a configuration value. {CONF}",
            id="set-by-an-extension",
        ),
        pytest.param(
            {"matlab_zzz_qqq": 1, "matlab_src_dir": "code"},
            {},
            {},
            f"matlab_zzz_qqq is not a configuration value. {CONF}",
            id="unknown-before-removed",
        ),
        pytest.param(
            {"matlab_src_dir": None},
            {},
            {},
            f"matlab_src_dir was removed: {SRC_DIR}. Remove it from conf.py.",
            id="removed-whatever-its-value",
        ),
        pytest.param(
            {"matlab_src_encoding": None},
            {},
            {},
            "matlab_src_encoding was removed: use matlab_src_fallback_encoding, "
            "which is used only for files that are not valid UTF-8. Remove it from "
            "conf.py.",
            id="the-encoding-of-0x",
        ),
        pytest.param(
            {"matlab_short_links": True, "matlab_keep_package_prefix": False},
            {},
            {},
            f"matlab_keep_package_prefix was removed: {KEEP}. matlab_short_links "
            f"was removed: {SHORT}. Remove them from conf.py.",
            id="removed-in-their-order",
        ),
        pytest.param(
            {},
            {"matlab_short_links": "1"},
            {},
            f"-D matlab_short_links was removed: {SHORT}. Remove it.",
            id="removed-with-d",
        ),
        pytest.param(
            {"matlab_short_links": True},
            {"matlab_keep_package_prefix": "0"},
            {},
            f"-D matlab_keep_package_prefix was removed: {KEEP}. matlab_short_links "
            f"was removed: {SHORT}. Remove them.",
            id="removed-with-and-without-d",
        ),
    ],
)
def test_check_names_refuses(values, overrides, attributes, message):
    config = make_config(values, overrides)
    for name, value in attributes.items():
        setattr(config, name, value)
    with pytest.raises(ConfigError) as info:
        check_names(config, table(WITH_TOY))
    assert str(info.value) == message


def test_check_names_takes_the_rows_and_other_names():
    config = make_config(
        {
            "matlab_version": "R2026a",
            "matlab_toy_size": 2,
            "project": "x",
            "matlabish": 1,
        },
        {"matlab_auto_link": "all", "language": "en"},
    )
    check_names(config, table(WITH_TOY))


# --- The settings of the project --------------------------------------------


def test_the_default_settings(tmp_path):
    settings = project_settings(make_config(), tmp_path, WITH_TOY)
    assert settings == ProjectSettings(
        root=None,
        exclude=DEFAULT_EXCLUDE,
        sidecar_suffixes=(),
        source_folder=tmp_path,
        fallback_encoding=None,
        version=DEFAULT_VERSION,
        own=(("matlab_toy_colour", "red"), ("matlab_toy_size", 1)),
    )


SUB = TOP.with_folder("sub")
MORE = TOP.with_folder("more")


def test_the_settings_of_a_project(tmp_path):
    (tmp_path / "code" / "sub").mkdir(parents=True)
    values = {
        ROOT: "code/./",
        PATH: ["/sub", "/"],
        OFF_PATH: ("/more/",),
        CHANGES: {
            "/sub/f.m": {"top": ["/more"], "current_folder": "/"},
            "/more": {"bottom": ["/sub/"]},
        },
        EXCLUDE: ["sub//*.m", "none/*.m", "./**/*.m"],
        "matlab_src_sidecar_suffixes": [".rst", ".md", ".rst"],
        "matlab_src_fallback_encoding": "latin-1",
        "matlab_version": "R2025b",
        "matlab_toy_size": [1, (2, [3, []]), [[4]], {"k": [5]}],
    }
    settings = project_settings(make_config(values), tmp_path, WITH_TOY)
    assert settings == ProjectSettings(
        root=tmp_path / "code",
        search_path=(SUB, TOP),
        off_path_folders=(MORE,),
        search_path_changes=(
            (SUB.with_file("f.m"), SearchPathChange((MORE,), (), TOP)),
            (MORE, SearchPathChange((), (SUB,))),
        ),
        exclude=("sub/*.m", "none/*.m", "**/*.m"),
        sidecar_suffixes=(".md", ".rst"),
        source_folder=tmp_path,
        fallback_encoding="latin-1",
        version=MatlabVersion.parse("R2025b"),
        own=(
            ("matlab_toy_colour", "red"),
            ("matlab_toy_size", (1, (2, (3, ())), ((4,),), {"k": [5]})),
        ),
    )
    assert project_settings(make_config(values), tmp_path, WITH_TOY) == settings
    assert pickle.loads(pickle.dumps(settings)) == settings
    assert values["matlab_toy_size"] == [1, (2, [3, []]), [[4]], {"k": [5]}]
    # A dict, and the list inside it, are kept as given.
    kept = settings.own[1][1]
    assert isinstance(kept, tuple)
    assert kept[3] is values["matlab_toy_size"][3]


def test_an_absolute_root_and_no_file_types(tmp_path):
    settings = project_settings(
        make_config({ROOT: str(tmp_path), PATH: []}, file_types=M_ONLY),
        tmp_path / "docs",
        M_ONLY,
    )
    assert (settings.root, settings.source_folder, settings.own) == (
        tmp_path,
        tmp_path / "docs",
        (),
    )


def test_a_deep_list_needs_no_recursion(tmp_path):
    deep: list = []
    for _ in range(5000):
        deep = [deep, "x"]
    value = project_settings(
        make_config({"matlab_toy_size": deep}), tmp_path, WITH_TOY
    ).own[1][1]
    depth = 0
    while value:
        assert type(value) is tuple
        value, depth = value[0], depth + 1
    assert depth == 5000


def test_a_shared_list_and_a_cycle(tmp_path):
    shared = [1, [2]]
    cycle: list = []
    cycle.append(cycle)
    values = {"matlab_toy_size": [shared, [shared], cycle]}
    value = project_settings(make_config(values), tmp_path, WITH_TOY).own[1][1]
    assert isinstance(value, tuple)
    assert value[:2] == ((1, (2,)), ((1, (2,)),))
    assert value[2][0] is cycle


def test_a_tuple_subclass_is_kept(tmp_path):
    class Pair(tuple):
        pass

    value = Pair((1, [2]))
    own = project_settings(
        make_config({"matlab_toy_size": [value]}), tmp_path, WITH_TOY
    ).own
    assert own[1][1] == (value,)
    assert isinstance(own[1][1], tuple)
    assert own[1][1][0] is value


@pytest.mark.parametrize(
    ("values", "message"),
    [
        pytest.param(
            {PATH: ["/"]}, f"{PATH} needs {ROOT}.", id="search-path-without-root"
        ),
        pytest.param(
            {OFF_PATH: ["/"]}, f"{OFF_PATH} needs {ROOT}.", id="off-path-without-root"
        ),
        pytest.param(
            {CHANGES: {"/": {}}}, f"{CHANGES} needs {ROOT}.", id="changes-without-root"
        ),
        pytest.param(
            {EXCLUDE: ["x"]},
            f"{EXCLUDE} needs {ROOT}.",
            id="exclude-without-root",
        ),
        pytest.param(
            {"matlab_src_sidecar_suffixes": [".md"]},
            f"matlab_src_sidecar_suffixes needs {ROOT}.",
            id="sidecars-without-root",
        ),
        pytest.param(
            {ROOT: "missing"},
            f"{ROOT} '{{tmp}}/docs/missing' is not a folder. Set it to the folder of "
            "the MATLAB code; a relative path is relative to the Sphinx source "
            "directory.",
            id="root-no-folder",
        ),
        pytest.param(
            {ROOT: "../docs/f.m"},
            f"{ROOT} '{{tmp}}/docs/f.m' is not a folder. Set it to the folder of "
            "the MATLAB code; a relative path is relative to the Sphinx source "
            "directory.",
            id="root-a-file",
        ),
        pytest.param(
            {ROOT: ".", "matlab_src_sidecar_suffixes": [".md"]},
            f"matlab_src_sidecar_suffixes needs {ROOT} to differ from the Sphinx "
            "source directory.",
            id="sidecars-in-the-sphinx-source-directory",
        ),
        pytest.param(
            {ROOT: ".", PATH: ["/a/", "/b/"], OFF_PATH: ["/c/", "/b/"]},
            f"/b/ is in both {PATH} and {OFF_PATH}.",
            id="in-both-lists",
        ),
        pytest.param(
            {ROOT: ".", PATH: ["/a/"], CHANGES: {"/a": {}, "/a/": {}}},
            f"{CHANGES} has two entries for /a/.",
            id="two-entries-for-one-folder",
        ),
        *(
            pytest.param(
                {ROOT: ".", PATH: ["/a/"], OFF_PATH: ["/b/"], CHANGES: changes},
                f"{CHANGES}: {what} in neither {PATH} nor {OFF_PATH}.",
                id=f"changes-name-no-listed-folder-{name}",
            )
            for name, changes, what in (
                ("key", {"/x/": {}}, "/x/ is"),
                ("file", {"/a/x/f.m": {}}, "/a/x/f.m is a file of /a/x/, which is"),
                ("top", {"/a/": {"top": ["/b/", "/a/x/"]}}, "/a/x/ is"),
                ("bottom", {"/a/f.m": {"bottom": ["/"]}}, "/ is"),
                ("current", {"/a/+p/f.m": {"current_folder": "/x"}}, "/x/ is"),
            )
        ),
        pytest.param(
            {ROOT: ".", PATH: ["/a/", "/tools/sub/"]},
            f"{PATH}: /tools/sub/ is /Tools/Sub/ on disk; write it in the same letter "
            "case.",
            id="search-path-in-another-case",
        ),
        pytest.param(
            {ROOT: ".", PATH: [], OFF_PATH: ["/tools"]},
            f"{OFF_PATH}: /tools/ is /Tools/ on disk; write it in the same letter "
            "case.",
            id="off-path-folder-in-another-case",
        ),
        pytest.param(
            {ROOT: ".", PATH: ["/"], CHANGES: {"/F.m": {}}},
            f"{CHANGES}: /F.m is /f.m on disk; write it in the same letter case.",
            id="a-file-of-the-changes-in-another-case",
        ),
    ],
)
def test_settings_that_do_not_fit(tmp_path, values, message):
    (tmp_path / "docs" / "Tools" / "Sub").mkdir(parents=True)
    (tmp_path / "docs" / "f.m").touch()
    with pytest.raises(ConfigError) as info:
        project_settings(make_config(values), tmp_path / "docs", WITH_TOY)
    assert str(info.value) == message.format(tmp=tmp_path.as_posix())


def test_the_empty_exclude_patterns_need_no_root(tmp_path):
    values = {"matlab_src_exclude_patterns": []}
    assert project_settings(make_config(values), tmp_path, WITH_TOY).exclude == ()


def test_a_root_without_a_search_path_shows_the_export(tmp_path):
    (tmp_path / "code").mkdir()
    with pytest.raises(ConfigError) as info:
        project_settings(make_config({ROOT: "code"}), tmp_path, WITH_TOY)
    first, code = str(info.value).split("\n\n")
    assert first == (
        f"{PATH} is required with {ROOT}: the folders of MATLAB's search path below "
        f"the root, in MATLAB's order, such as {PATH} = ['/', '/tools/']. This MATLAB "
        "code prints them; run it with the project open and its start-up code run:"
    )
    root = (tmp_path / "code").as_posix()
    assert code.startswith(f'root = "{root}";\n')
    # The code of matlab-checks-21.md, whose run shows what it prints.
    assert EXPORT.splitlines()[1:] == code.splitlines()[1:]


@NEEDS_LINK
@pytest.mark.parametrize("name", [PATH, OFF_PATH])
def test_a_folder_that_a_link_puts_outside_the_root(tmp_path, name):
    (tmp_path / "elsewhere" / "deep").mkdir(parents=True)
    (tmp_path / "code" / "inside").mkdir(parents=True)
    (tmp_path / "code" / "out").symlink_to(tmp_path / "elsewhere", True)
    (tmp_path / "code" / "in").symlink_to(tmp_path / "code" / "inside", True)
    good = {ROOT: "code", PATH: [], name: ["/in/", "/inside/"]}
    assert (
        project_settings(make_config(good), tmp_path, WITH_TOY).root
        == tmp_path / "code"
    )
    bad = {ROOT: "code", PATH: [], name: ["/in/", "/out/deep/"]}
    with pytest.raises(ConfigError) as info:
        project_settings(make_config(bad), tmp_path, WITH_TOY)
    real = Path(os.path.realpath(tmp_path / "elsewhere" / "deep")).as_posix()
    assert str(info.value) == f"{name}: /out/deep/ resolves to {real}, outside {ROOT}."


@NEEDS_LINK
def test_a_root_through_a_link_is_not_the_source_folder(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "link").symlink_to(tmp_path / "docs", True)
    values = {ROOT: "link", "matlab_src_sidecar_suffixes": [".md"]}
    with pytest.raises(ConfigError, match="to differ from the Sphinx source directory"):
        project_settings(make_config(values), tmp_path / "docs", WITH_TOY)


# --- The callbacks in a build -----------------------------------------------


def test_a_build_with_good_values_has_no_warning(make_app, tmp_path):
    (tmp_path / "docs" / "code").mkdir(parents=True)
    app = build_app(make_app, tmp_path, f"{ROOT} = 'code'\n{PATH} = ['/']")
    assert warning_lines(app) == []


@pytest.mark.parametrize(
    ("conf", "overrides", "message"),
    [
        pytest.param(
            "matlab_srcdir = 'code'",
            {},
            "matlab_srcdir is not a configuration value (did you mean "
            "matlab_src_code_project_root, which replaces matlab_src_dir?). "
            f"{CONF}",
            id="names",
        ),
        pytest.param(
            "",
            {"matlab_srcdir": "code"},
            "-D matlab_srcdir is not a configuration value (did you mean "
            "matlab_src_code_project_root, which replaces matlab_src_dir?). "
            f"{OVERRIDE}",
            id="names-with-d",
        ),
        pytest.param(
            "matlab_auto_link = 'some'",
            {},
            "matlab_auto_link must be None, 'basic' or 'all', not 'some'.",
            id="value",
        ),
        pytest.param(
            f"{ROOT} = 'missing'",
            {},
            f"{ROOT} '{{tmp}}/docs/missing' is not a folder. Set it to the folder of "
            "the MATLAB code; a relative path is relative to the Sphinx source "
            "directory.",
            id="settings",
        ),
    ],
)
def test_config_inited_stops_the_build(make_app, tmp_path, conf, overrides, message):
    source = tmp_path / "docs"
    source.mkdir()
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "from sphinxcontrib.matlab import config\n"
        "from sphinxcontrib.matlab.filetype import FileTypes\n"
        f"{conf}\n"
        "def setup(app):\n"
        "    file_types = FileTypes([])\n"
        "    config.register(app.add_config_value, config.table(file_types))\n"
        "    app.connect('config-inited', config.checks(file_types)[0])\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError) as info:
        make_app("text", srcdir=source, confoverrides=overrides)
    assert str(info.value) == message.format(tmp=tmp_path.as_posix())


def test_builder_inited_stops_an_html_build(make_app, tmp_path):
    with pytest.raises(ConfigError) as info:
        build_app(make_app, tmp_path, "matlab_stable_urls = 0", "html")
    assert str(info.value) == "matlab_stable_urls must be bool, not 0."


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(0, id="int"),
        pytest.param("yes", id="str"),
        pytest.param(None, id="none"),
        pytest.param(1.5, id="float"),
        pytest.param([], id="list"),
        pytest.param(False, id="good"),
    ],
)
def test_one_warning_for_a_value_the_build_ignores(make_app, tmp_path, value):
    # What is left to Sphinx's own type check, in the Sphinx of this run.
    app = build_app(make_app, tmp_path, f"matlab_stable_urls = {value!r}")
    lines = [line for line in warning_lines(app) if "matlab_stable_urls" in line]
    ours = [line for line in lines if line.endswith("[mat.config]")]
    if value is False:
        assert lines == []
        return
    assert len(lines) == 1
    if ours:
        assert ours == [
            "WARNING: [sphinxcontrib-matlabdomain] matlab_stable_urls must be bool, "
            f"not {value!r}. It is used only by HTML builds; this build ignores it. "
            "[mat.config]"
        ]
    assert bool(ours) is (value == 0)


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        pytest.param(
            "matlab_api_check_rules",
            [],
            "matlab_api_check_rules must be a dict of rule -> severity.",
            id="rules",
        ),
        pytest.param(
            "matlab_api_check_section_labels",
            "x",
            "matlab_api_check_section_labels must be a dict of section -> labels.",
            id="labels",
        ),
        pytest.param(
            "matlab_api_check_ignore_patterns",
            "a.m",
            "matlab_api_check_ignore_patterns must be a list of glob patterns.",
            id="ignore-patterns",
        ),
        pytest.param(
            "matlab_api_check_files",
            3,
            "matlab_api_check_files must be None, a list of paths or glob "
            "patterns, or a string of them separated by commas.",
            id="files-type",
        ),
        pytest.param(
            "matlab_api_check_files",
            "a.m,../b.m",
            "matlab_api_check_files: '../b.m' leaves matlab_src_code_project_root.",
            id="files-entry-of-a-string",
        ),
        pytest.param(
            "matlab_api_check_files",
            ["../a.m"],
            "matlab_api_check_files: '../a.m' leaves matlab_src_code_project_root.",
            id="files-entry-of-a-list",
        ),
        pytest.param(
            "matlab_api_check_files_from",
            "",
            "matlab_api_check_files_from must be None or the path of a file.",
            id="files-from",
        ),
        pytest.param(
            "matlab_api_check_ignore_unmatched",
            1,
            "matlab_api_check_ignore_unmatched must be bool, not 1.",
            id="ignore-unmatched",
        ),
    ],
)
def test_a_bad_value_of_the_api_check_stops_only_it(name, value, message):
    rows = table(M_ONLY)
    config = make_config({name: value})
    with pytest.raises(ConfigError) as error:
        check_builder(config, rows, frozenset({Run.PAGES, Run.API_CHECK}))
    assert str(error.value) == message
    assert check_start(config, rows) == ()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("matlab_api_check_files", 'a.m,"b, c.m"\nsub/'),
        ("matlab_api_check_files", []),
        ("matlab_api_check_files", ("a/*.m",)),
        ("matlab_api_check_files_from", "changed.txt"),
    ],
)
def test_a_good_value_of_the_api_check_passes(name, value):
    config = make_config({name: value})
    assert check_builder(config, table(M_ONLY), frozenset({Run.API_CHECK})) == ()
