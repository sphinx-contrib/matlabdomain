"""``config``: the one table of ``matlab_*`` config values.

For each value its name, default, types, what a change rebuilds, the runs
that use it and a check of the value alone. The table is made of the core's
rows and the rows the file types bring, so a build and ``scmd`` know the same
names and check them the same way. The module also holds the names that 1.0
removed, and it turns a checked config into the `ProjectSettings` that the
index stage, the page code and the tools read.

It hides which run uses which value, the order of the checks, the wording of
every config error, and what Sphinx's own type check already reports.
"""

import copy
import difflib
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from sphinx.errors import ConfigError

from sphinxcontrib.matlab.filetype import FileType, FileTypeError, FileTypes
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import DEFAULT_VERSION, MatlabVersion
from sphinxcontrib.matlab.reporting import warn_all
from sphinxcontrib.matlab.walk import (
    DEFAULT_EXCLUDE,
    DEFAULT_INCLUDE,
    SIDECAR_SUFFIXES,
    PatternError,
    ProjectSettings,
    Selection,
    is_within,
    normalize_pattern,
    split_patterns,
)

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config

# --- Runs, rows and the table -----------------------------------------------


class Run(Enum):
    """A kind of run that reads the config."""

    PAGES = "pages"
    """Every ``sphinx-build``."""
    HTML = "html"
    """A build whose builder writes ``.html`` pages."""
    API_CHECK = "api-check"
    """``sphinx-build -b matlab-api-check``."""
    APIDOC = "apidoc"
    """``scmd apidoc``."""


API_CHECK_BUILDER = "matlab-api-check"
"""The name of the builder of the API check."""

_USERS = {
    Run.PAGES: "sphinx-build",
    Run.HTML: "HTML builds",
    Run.API_CHECK: "the matlab-api-check builder",
    Run.APIDOC: "scmd apidoc",
}


def runs_of(builder: object) -> frozenset[Run]:
    """Return the runs of a build from its builder.

    Parameters
    ----------
    builder : object
        The builder; only its attributes ``name`` and ``format`` and its
        class's ``out_suffix`` are read.

    Returns
    -------
    frozenset of Run
        Always `Run.PAGES`; `Run.HTML` when the builder writes HTML pages:
        its ``format`` is ``"html"``, its name does not start with ``epub``
        and its class's ``out_suffix`` is ``".html"``. The class's, because
        ``html_file_suffix`` changes only the instance's, while a builder
        with a suffix of its own, such as ``json``, has it on its class.
        `Run.API_CHECK` for the builder of the API check.
    """
    name = getattr(builder, "name", "")
    runs = {Run.PAGES}
    if (
        getattr(builder, "format", None) == "html"
        and getattr(type(builder), "out_suffix", None) == ".html"
        and not name.startswith("epub")
    ):
        runs.add(Run.HTML)
    if name == API_CHECK_BUILDER:
        runs.add(Run.API_CHECK)
    return frozenset(runs)


@dataclass(frozen=True)
class Row:
    """One ``matlab_*`` config value.

    Attributes
    ----------
    name : str
        The name; it starts with ``matlab_``.
    default : object
        The value when the project gives none.
    types : tuple of type
        The types Sphinx is given; with ``()`` Sphinx checks no type.
    rebuild : {"env", "html", ""}
        What a change rebuilds, as Sphinx is given it.
    runs : frozenset of Run
        The runs that use the value.
    check : callable or None
        Gets the value and returns the whole text of the error, which names
        the setting, or `None` for a good value.
    """

    name: str
    default: object
    types: tuple[type, ...]
    rebuild: Literal["env", "html", ""]
    runs: frozenset[Run]
    check: Callable[[object], str | None] | None = None

    @property
    def at_builder(self) -> bool:
        """Whether the row is checked at ``builder-inited``.

        It is when no page build uses it and an HTML build or the API check
        does, so the builder tells whether the run uses it.
        """
        return Run.PAGES not in self.runs and bool(
            self.runs & {Run.HTML, Run.API_CHECK}
        )


@dataclass(frozen=True)
class Table:
    """The rows of the config, in order.

    Attributes
    ----------
    rows : tuple of Row
        The rows.
    """

    rows: tuple[Row, ...]

    def row(self, name: str) -> Row:
        """Return the row of a name.

        Raises
        ------
        KeyError
            For a name that is no row.
        """
        for row in self.rows:
            if row.name == name:
                return row
        raise KeyError(name)

    def names(self) -> tuple[str, ...]:
        """Return the names of the rows, in order."""
        return tuple(row.name for row in self.rows)


@dataclass(frozen=True)
class Removed:
    """A name that 1.0 removed.

    Attributes
    ----------
    advice : str
        What to do instead, as a clause.
    replacement : str or None
        The one value that took its place, when there is one.
    """

    advice: str
    replacement: str | None = None


_ROOT = "matlab_src_code_project_root"
_INCLUDE = "matlab_src_include_patterns"
_EXCLUDE = "matlab_src_exclude_patterns"
_SUFFIXES = "matlab_src_sidecar_suffixes"
_ENCODING = "matlab_src_fallback_encoding"
_VERSION = "matlab_version"
_AUTO_LINK = "matlab_auto_link"
_EXTERNAL_NAMES = "matlab_external_names"
_TOCFILE = "matlab_apidoc_tocfile"
_GROUP = "matlab_apidoc_group"
_CHECK_RULES = "matlab_api_check_rules"
_CHECK_IGNORE = "matlab_api_check_ignore_patterns"
_CHECK_FILES = "matlab_api_check_files"
_CHECK_FROM = "matlab_api_check_files_from"
_CHECK_UNMATCHED = "matlab_api_check_ignore_unmatched"
_CHECK_LABELS = "matlab_api_check_section_labels"

# The values of matlab_apidoc_group; apidoc.pages.GROUPS holds the same, and a
# test keeps them equal.
_GROUPS = ("namespace", "folder")

REMOVED: Mapping[str, Removed] = MappingProxyType(
    {
        "matlab_src_dir": Removed(
            f"use {_ROOT} (relative to the Sphinx source directory) and, to "
            f"select files, {_INCLUDE} and {_EXCLUDE}",
            _ROOT,
        ),
        "matlab_keep_package_prefix": Removed(
            "objects are referenced by path (which keeps '+') and signatures "
            "show MATLAB names (without '+')"
        ),
        "matlab_short_links": Removed("signatures show MATLAB names by default"),
        "matlab_src_encoding": Removed(
            f"use {_ENCODING}, which is used only for files that are not valid UTF-8",
            _ENCODING,
        ),
    }
)
"""The names 1.0 removed (ADR 0004); none is registered with Sphinx."""

# --- The checks of the rows -------------------------------------------------


def _type_names(types: tuple[type, ...]) -> str:
    """Return the names of types joined with ``or``; ``None`` for `NoneType`."""
    return " or ".join(
        "None" if kind is type(None) else kind.__name__ for kind in types
    )


@dataclass(frozen=True)
class _ExactType:
    """The check that ``type(value)`` is one of the types."""

    name: str
    types: tuple[type, ...]

    def __call__(self, value: object) -> str | None:
        if type(value) in self.types:
            return None
        return f"{self.name} must be {_type_names(self.types)}, not {value!r}."


@dataclass(frozen=True)
class _Patterns:
    """The check of a list of glob patterns."""

    name: str

    def __call__(self, value: object) -> str | None:
        if not isinstance(value, list | tuple):
            return f"{self.name} must be a list of glob patterns."
        for pattern in value:
            try:
                normalize_pattern(pattern)
            except PatternError as error:
                return f"{self.name}: {error}"
        return None


@dataclass(frozen=True)
class _FileTypeCheck:
    """The check of a file type's setting: its types, then its own check."""

    name: str
    types: tuple[type, ...]
    check: Callable[[object], str | None] | None

    def __call__(self, value: object) -> str | None:
        if self.types and type(value) not in self.types:
            return f"{self.name} must be {_type_names(self.types)}, not {value!r}."
        message = None if self.check is None else self.check(value)
        return None if message is None else f"{self.name}: {message}"


def _check_root(value: object) -> str | None:
    if value is None or isinstance(value, str):
        return None
    return f"{_ROOT} must be a str or None, not {value!r}."


def _check_suffixes(value: object) -> str | None:
    if not isinstance(value, list | tuple):
        return f"{_SUFFIXES} must be a list of suffixes such as ['.md']."
    for suffix in value:
        if suffix not in SIDECAR_SUFFIXES:
            known = ", ".join(map(repr, SIDECAR_SUFFIXES))
            return f"{_SUFFIXES}: {suffix!r} is not a sidecar suffix; use {known}."
    return None


def _check_encoding(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        try:
            # str.encode refuses a codec that is no text encoding (rot13).
            "".encode(value)
        except (LookupError, ValueError):
            pass
        else:
            return None
    return f"{_ENCODING} {value!r} is not a known text encoding."


def _check_version(value: object) -> str | None:
    try:
        MatlabVersion.parse(value)
    except ValueError as error:
        return f"{_VERSION} {error}"
    return None


def _check_auto_link(value: object) -> str | None:
    if value is None or value in ("basic", "all"):
        return None
    return f"{_AUTO_LINK} must be None, 'basic' or 'all', not {value!r}."


def _check_external_names(value: object) -> str | None:
    if not isinstance(value, list | tuple):
        return f"{_EXTERNAL_NAMES} must be a list, not {value!r}."
    for entry in value:
        if not isinstance(entry, str):
            return f"{_EXTERNAL_NAMES}: {entry!r} must be a str."
        try:
            re.compile(entry)
        except re.error as error:
            return (
                f"{_EXTERNAL_NAMES}: {entry!r} is not a regular expression ({error})."
            )
    return None


@dataclass(frozen=True)
class _Count:
    """The check of an `int` that is 1 or more, or also -1 for no limit."""

    name: str
    unlimited: bool = False

    def __call__(self, value: object) -> str | None:
        if type(value) is not int:
            return f"{self.name} must be int, not {value!r}."
        if value >= 1 or (self.unlimited and value == -1):
            return None
        if self.unlimited:
            return f"{self.name} must be 1 or more, or -1 for no limit, not {value}."
        return f"{self.name} must be 1 or more, not {value}."


def _check_tocfile(value: object) -> str | None:
    if type(value) is not str:
        return f"{_TOCFILE} must be str, not {value!r}."
    if not value or "/" in value or "\\" in value:
        return f"{_TOCFILE} {value!r} must be a file name."
    return None


def _check_group(value: object) -> str | None:
    if type(value) is not str:
        return f"{_GROUP} must be str, not {value!r}."
    if value in _GROUPS:
        return None
    return f"{_GROUP} must be 'namespace' or 'folder', not {value!r}."


@dataclass(frozen=True)
class _Mapping:
    """The check that a value is a `dict`, whose content a tool checks."""

    name: str
    what: str

    def __call__(self, value: object) -> str | None:
        if isinstance(value, dict):
            return None
        return f"{self.name} must be a dict of {self.what}."


def _check_files(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = split_patterns(value)
    elif not isinstance(value, list | tuple):
        return (
            f"{_CHECK_FILES} must be None, a list of paths or glob patterns, "
            "or a string of them separated by commas."
        )
    return _Patterns(_CHECK_FILES)(value)


def _check_files_from(value: object) -> str | None:
    if value is None or (isinstance(value, str) and value):
        return None
    return f"{_CHECK_FROM} must be None or the path of a file."


# --- The rows of the core ---------------------------------------------------

_SOURCES = frozenset({Run.PAGES, Run.APIDOC})
_PAGES = frozenset({Run.PAGES})
_HTML = frozenset({Run.HTML})
_LISTS = (list, tuple)

_EXTERNAL_DEFAULT = [
    r"handle|dynamicprops",
    r"(matlab|Simulink|event|meta)\..+",
    r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
    r"function_handle|table|timetable|datetime|duration|calendarDuration",
    r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
]


def _flag(name: str, rebuild: Literal["env", "html"], runs: frozenset[Run]) -> Row:
    """Return the row of a `bool` value."""
    return Row(name, True, (bool,), rebuild, runs, _ExactType(name, (bool,)))


def _off(name: str) -> Row:
    """Return the row of a `bool` value of the pages that is off by default."""
    return Row(name, False, (bool,), "env", _PAGES, _ExactType(name, (bool,)))


_CORE_ROWS: tuple[Row, ...] = (
    Row(_ROOT, None, (), "env", _SOURCES, _check_root),
    Row(_INCLUDE, list(DEFAULT_INCLUDE), _LISTS, "env", _SOURCES, _Patterns(_INCLUDE)),
    Row(_EXCLUDE, list(DEFAULT_EXCLUDE), _LISTS, "env", _SOURCES, _Patterns(_EXCLUDE)),
    Row(_SUFFIXES, [], _LISTS, "env", _SOURCES, _check_suffixes),
    Row(_ENCODING, None, (), "env", _SOURCES, _check_encoding),
    Row(_VERSION, str(DEFAULT_VERSION), (), "env", _SOURCES, _check_version),
    _flag("matlab_show_property_default_value", "env", _PAGES),
    _flag("matlab_show_property_specs", "env", _PAGES),
    Row(_AUTO_LINK, None, (), "env", _PAGES, _check_auto_link),
    _off("matlab_class_signature"),
    _flag("matlab_add_namespace_names", "env", _PAGES),
    _off("matlab_inherited_members"),
    Row(
        _EXTERNAL_NAMES,
        _EXTERNAL_DEFAULT,
        _LISTS,
        "html",
        _PAGES,
        _check_external_names,
    ),
    _off("matlab_link_shadowed_files_to_chooser_pages"),
    _flag("matlab_stable_urls", "html", _HTML),
)


# --- The rows of scmd apidoc -----------------------------------------------

_APIDOC = frozenset({Run.APIDOC})
_OPTIONAL_TEXT = (str, type(None))


def _apidoc_row(name: str, default: object, types: tuple[type, ...]) -> Row:
    """Return a row that only ``scmd apidoc`` uses, checked by exact type."""
    return Row(name, default, types, "", _APIDOC, _ExactType(name, types))


_APIDOC_ROWS: tuple[Row, ...] = (
    # An HTML build removes the pages of API documents that are gone.
    Row(
        "matlab_apidoc_output_dir",
        None,
        _OPTIONAL_TEXT,
        "",
        frozenset({Run.APIDOC, Run.HTML}),
        _ExactType("matlab_apidoc_output_dir", _OPTIONAL_TEXT),
    ),
    _apidoc_row("matlab_apidoc_separate", False, (bool,)),
    Row(
        "matlab_apidoc_maxdepth",
        4,
        (int,),
        "",
        _APIDOC,
        _Count("matlab_apidoc_maxdepth", unlimited=True),
    ),
    Row(_TOCFILE, "index", (str,), "", _APIDOC, _check_tocfile),
    _apidoc_row("matlab_apidoc_templatedir", None, _OPTIONAL_TEXT),
    _apidoc_row("matlab_apidoc_remove_old", True, (bool,)),
    Row(_GROUP, "namespace", (str,), "", _APIDOC, _check_group),
    Row(
        "matlab_apidoc_page_size",
        100,
        (int,),
        "",
        _APIDOC,
        _Count("matlab_apidoc_page_size"),
    ),
    _apidoc_row("matlab_apidoc_private", False, (bool,)),
)


# --- The rows of the API check ----------------------------------------------

_API_CHECK = frozenset({Run.API_CHECK})


def _check_row(
    name: str,
    default: object,
    types: tuple[type, ...],
    check: Callable[[object], str | None],
) -> Row:
    """Return a row that only the API check uses."""
    return Row(name, default, types, "", _API_CHECK, check)


_API_CHECK_ROWS: tuple[Row, ...] = (
    _check_row(_CHECK_RULES, {}, (dict,), _Mapping(_CHECK_RULES, "rule -> severity")),
    _check_row(_CHECK_IGNORE, [], _LISTS, _Patterns(_CHECK_IGNORE)),
    _check_row(_CHECK_FILES, None, (), _check_files),
    _check_row(_CHECK_FROM, None, (), _check_files_from),
    _check_row(_CHECK_UNMATCHED, False, (bool,), _ExactType(_CHECK_UNMATCHED, (bool,))),
    _check_row(
        _CHECK_LABELS, {}, (dict,), _Mapping(_CHECK_LABELS, "section -> labels")
    ),
)


def _labels(file_types: FileTypes) -> dict[type, str]:
    """Return the name a message gives each class of the file types.

    It is the class's name, or its module and qualified name when two classes
    of the set have one name, as in the errors of `FileTypes`.
    """
    classes = list(dict.fromkeys(type(file_type) for file_type in file_types))
    names = [cls.__name__ for cls in classes]
    return {
        cls: (
            f"{cls.__module__}.{cls.__qualname__}"
            if names.count(cls.__name__) > 1
            else cls.__name__
        )
        for cls in classes
    }


def _file_type_rows(file_types: FileTypes, taken: set[str]) -> list[Row]:
    """Return one row for each setting of the file types, in order."""
    labels = _labels(file_types)
    rows: list[Row] = []
    owners: dict[str, FileType] = {
        setting.name: file_type
        for file_type in file_types
        for setting in file_type.settings
    }
    for setting in file_types.settings():
        if setting.name in taken:
            label = labels[type(owners[setting.name])]
            raise FileTypeError(
                f"{label}: the setting '{setting.name}' is taken by the package."
            )
        check = _FileTypeCheck(setting.name, setting.types, setting.check)
        rows.append(
            Row(setting.name, setting.default, setting.types, "env", _SOURCES, check)
        )
    return rows


def table(file_types: FileTypes) -> Table:
    """Return the table of the config.

    Parameters
    ----------
    file_types : FileTypes
        The file types of the run; each of their settings brings a row.

    Returns
    -------
    Table
        The core's rows, those of ``scmd apidoc`` and of the API check, then one
        for each setting of the file types, in that order.

    Raises
    ------
    FileTypeError
        When a file type's setting has the name of a row of the package or of
        a removed name.
    """
    package = (*_CORE_ROWS, *_APIDOC_ROWS, *_API_CHECK_ROWS)
    taken = {row.name for row in package} | set(REMOVED)
    return Table((*package, *_file_type_rows(file_types, taken)))


# --- Registering and checking -----------------------------------------------


def register(
    add: Callable[[str, object, Literal["env", "html", ""], tuple[type, ...]], None],
    table: Table,
) -> None:
    """Register every row of the table.

    Parameters
    ----------
    add : callable
        Called as ``add(name, default, rebuild, types)`` for each row, with a
        deep copy of its default: ``app.add_config_value`` in a build, or the
        ``add`` method of a `Config` in a tool.
    table : Table
        The rows.
    """
    for row in table.rows:
        add(row.name, copy.deepcopy(row.default), row.rebuild, row.types)


def _hint(name: str, table: Table) -> str:
    """Return the hint for an unknown name: the closest row or removed name."""
    close = difflib.get_close_matches(name, [*table.names(), *REMOVED], n=1)
    if not close:
        return ""
    removed = REMOVED.get(close[0])
    if removed is None:
        return f" (did you mean {close[0]}?)"
    if removed.replacement is not None:
        return f" (did you mean {removed.replacement}, which replaces {close[0]}?)"
    return f" ({close[0]} was removed: {removed.advice})"


def check_names(config: "Config", table: Table) -> None:
    """Refuse every ``matlab_*`` name that is no row of the table.

    It looks at the names of ``conf.py``, the names an extension set on the
    `Config` object and the names given with ``-D``. A name is refused
    whatever its value.

    Parameters
    ----------
    config : Config
        The config.
    table : Table
        The rows.

    Raises
    ------
    ConfigError
        One error: for all the unknown names when there are any, otherwise
        for the removed names.
    """
    given = set(config.overrides)
    # Sphinx has no public view of the names conf.py set.
    names = {*config._raw_config, *vars(config), *given}
    known = set(table.names())
    matlab = sorted(
        name
        for name in names
        if isinstance(name, str) and name.startswith("matlab_") and name not in known
    )

    def written(name: str) -> str:
        return f"-D {name}" if name in given else name

    unknown = [name for name in matlab if name not in REMOVED]
    if unknown:
        parts = "; ".join(
            f"{written(name)} is not a configuration value{_hint(name, table)}"
            for name in unknown
        )
        if given.intersection(unknown):
            last = (
                "Correct or delete these names (a helper variable in conf.py "
                "must not start with matlab_)."
            )
        else:
            last = (
                "Correct or delete these names in conf.py (a helper variable "
                "must not start with matlab_)."
            )
        raise ConfigError(f"{parts}. {last}")
    removed = [name for name in REMOVED if name in matlab]
    if removed:
        parts = " ".join(
            f"{written(name)} was removed: {REMOVED[name].advice}." for name in removed
        )
        them = "it" if len(removed) == 1 else "them"
        where = "" if given.intersection(removed) else " from conf.py"
        raise ConfigError(f"{parts} Remove {them}{where}.")


def _sphinx_warns(row: Row, value: object) -> bool:
    """Return whether Sphinx's ``check_confval_types`` warns about a value.

    It does unless the value has the default's type, one of the row's types,
    or a base class other than `object` in common with the default.
    """
    if row.default is None and not row.types:
        return False
    kind, default = type(value), type(row.default)
    if kind is default or kind in row.types:
        return False
    return not ({*kind.__bases__, kind} & set(default.__bases__)) - {object}


def _ignored(row: Row, message: str, runs: frozenset[Run]) -> ProjectWarning:
    """Return the warning for a bad value of a row that no run in ``runs`` uses."""
    users = " and ".join(text for run, text in _USERS.items() if run in row.runs)
    this = "scmd apidoc" if Run.APIDOC in runs else "this build"
    return ProjectWarning(
        "config", f"{message} It is used only by {users}; {this} ignores it."
    )


def _check(
    config: "Config", table: Table, runs: frozenset[Run], at_builder: bool
) -> tuple[ProjectWarning, ...]:
    """Check the rows of one step, in table order."""
    warnings: list[ProjectWarning] = []
    for row in table.rows:
        if row.at_builder is not at_builder or row.check is None:
            continue
        value = getattr(config, row.name)
        message = row.check(value)
        if message is None:
            continue
        if row.runs & runs:
            raise ConfigError(message)
        if Run.PAGES in runs and _sphinx_warns(row, value):
            continue
        warnings.append(_ignored(row, message, runs))
    return tuple(warnings)


def check_start(
    config: "Config", table: Table, runs: frozenset[Run] = frozenset({Run.PAGES})
) -> tuple[ProjectWarning, ...]:
    """Check the rows that are not checked at ``builder-inited``.

    Parameters
    ----------
    config : Config
        The config.
    table : Table
        The rows.
    runs : frozenset of Run, optional
        The runs of this process: a build's are `Run.PAGES`, a tool's its own.

    Returns
    -------
    tuple of ProjectWarning
        One ``mat.config`` warning for each bad value that no run in ``runs``
        uses. In a build, none for a value whose type Sphinx's own check
        warns about.

    Raises
    ------
    ConfigError
        For the first bad value of a row that one of ``runs`` uses.
    """
    return _check(config, table, runs, at_builder=False)


def check_builder(
    config: "Config", table: Table, runs: frozenset[Run]
) -> tuple[ProjectWarning, ...]:
    """Check the rows that are checked at ``builder-inited``.

    Parameters
    ----------
    config : Config
        The config.
    table : Table
        The rows.
    runs : frozenset of Run
        The runs of this process, for a build from `runs_of`.

    Returns
    -------
    tuple of ProjectWarning
        As for `check_start`.

    Raises
    ------
    ConfigError
        As for `check_start`.
    """
    return _check(config, table, runs, at_builder=True)


def bad_value(
    table: Table, name: str, message: str, runs: frozenset[Run]
) -> ProjectWarning:
    """Report a bad value that a tool's own check found.

    Parameters
    ----------
    table : Table
        The rows.
    name : str
        The row.
    message : str
        The whole text of the error.
    runs : frozenset of Run
        The runs of this process.

    Returns
    -------
    ProjectWarning
        The ``mat.config`` warning, when no run in ``runs`` uses the row.

    Raises
    ------
    ConfigError
        With ``message``, when one of ``runs`` uses the row.
    KeyError
        For a name that is no row.
    """
    row = table.row(name)
    if row.runs & runs:
        raise ConfigError(message)
    return _ignored(row, message, runs)


# --- The settings of the project --------------------------------------------


def _entries(value: object) -> list[object] | tuple[object, ...] | None:
    """Return a value that is a list or a tuple, not a subclass; else `None`."""
    if type(value) is list or type(value) is tuple:
        return value
    return None


def _frozen(value: object) -> object:
    """Return a value with every list, also one inside a list or tuple, a tuple.

    It keeps an explicit stack, so a deep value needs no recursion. A list or
    tuple met twice is converted once; a list that holds itself is kept in
    the result as it is, so a cycle ends.
    """
    top = _entries(value)
    if top is None:
        return value
    done: dict[int, tuple[object, ...]] = {}
    started: set[int] = set()
    stack = [(top, False)]
    while stack:
        entries, expanded = stack.pop()
        if expanded:
            done[id(entries)] = tuple(
                done.get(id(entry), entry) if _entries(entry) is not None else entry
                for entry in entries
            )
            continue
        if id(entries) in started:
            continue
        started.add(id(entries))
        stack.append((entries, True))
        stack.extend(
            (inner, False) for inner in map(_entries, entries) if inner is not None
        )
    return done[id(top)]


def _root(
    config: "Config", folder: Path, include: tuple[str, ...], exclude: tuple[str, ...]
) -> Path | None:
    """Return the absolute project root, checked against the other settings."""
    value = config[_ROOT]
    if value is None:
        if include != DEFAULT_INCLUDE or exclude not in (DEFAULT_EXCLUDE, ()):
            raise ConfigError(f"{_INCLUDE} and {_EXCLUDE} need {_ROOT}.")
        if config[_SUFFIXES]:
            raise ConfigError(f"{_SUFFIXES} needs {_ROOT}.")
        return None
    root = Path(os.path.abspath(os.path.join(folder, value)))
    if not root.is_dir():
        raise ConfigError(
            f"{_ROOT} '{root.as_posix()}' is not a folder. Set it to the folder "
            "of the MATLAB code; a relative path is relative to the Sphinx "
            "source folder."
        )
    for literal in Selection(include, exclude).literal_folders:
        path = root / literal
        if literal and path.exists() and not is_within(path, root):
            real = Path(os.path.realpath(path)).as_posix()
            raise ConfigError(
                f"{_INCLUDE}: {literal} resolves to {real}, outside {_ROOT}."
            )
    if config[_SUFFIXES] and is_within(root, folder) and is_within(folder, root):
        raise ConfigError(
            f"{_SUFFIXES} needs {_ROOT} to differ from the Sphinx source folder."
        )
    return root


def project_settings(
    config: "Config", folder: Path, file_types: FileTypes
) -> ProjectSettings:
    """Return the settings of the project, from a config that passed `check_start`.

    It writes nothing and gives equal results for equal inputs.

    Parameters
    ----------
    config : Config
        The config.
    folder : Path
        The Sphinx source folder; for a tool, the folder of ``conf.py``.
    file_types : FileTypes
        The file types, whose settings make `ProjectSettings.own`.

    Returns
    -------
    ProjectSettings
        The settings. They compare by value and can be pickled. An exact
        list, also one inside a list or tuple, is a tuple; a subclass, a
        dict and a list met again inside itself are kept as given.

    Raises
    ------
    ConfigError
        For source settings that do not fit each other or the files.
    """
    folder = Path(folder)
    include = tuple(normalize_pattern(p) for p in config[_INCLUDE])
    exclude = tuple(normalize_pattern(p) for p in config[_EXCLUDE])
    root = _root(config, folder, include, exclude)
    suffixes = config[_SUFFIXES]
    return ProjectSettings(
        root=root,
        include=include,
        exclude=exclude,
        sidecar_suffixes=tuple(s for s in SIDECAR_SUFFIXES if s in suffixes),
        source_folder=folder,
        fallback_encoding=config[_ENCODING],
        version=MatlabVersion.parse(config[_VERSION]),
        own=tuple(
            (setting.name, _frozen(config[setting.name]))
            for setting in file_types.settings()
        ),
    )


def checks(
    file_types: FileTypes,
) -> tuple[Callable[["Sphinx", "Config"], None], Callable[["Sphinx"], None]]:
    """Return the callbacks of ``config-inited`` and ``builder-inited``.

    Parameters
    ----------
    file_types : FileTypes
        The file types of the build; both callbacks use their table.

    Returns
    -------
    tuple of callable
        The ``config-inited`` callback: `check_names`, `check_start` with
        `Run.PAGES` and `project_settings`, for their errors, then the
        warnings of `check_start`. The ``builder-inited`` callback, before the
        index stage: `check_builder` with the runs of the builder, then its
        warnings.
    """

    def config_inited(app: "Sphinx", config: "Config") -> None:
        rows = table(file_types)
        check_names(config, rows)
        warnings = check_start(config, rows)
        project_settings(config, Path(app.srcdir), file_types)
        warn_all(warnings)

    def builder_inited(app: "Sphinx") -> None:
        rows = table(file_types)
        warn_all(check_builder(app.config, rows, runs_of(app.builder)))

    return config_inited, builder_inited
