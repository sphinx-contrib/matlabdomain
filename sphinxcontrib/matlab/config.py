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
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from sphinx.errors import ConfigError

from sphinxcontrib.matlab.filetype import FileType, FileTypeError, FileTypes
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    FolderKind,
    MatlabVersion,
    PathReference,
    bringing_folder,
    placement,
)
from sphinxcontrib.matlab.output_names import is_page_name
from sphinxcontrib.matlab.reporting import warn_all
from sphinxcontrib.matlab.walk import (
    CHANGES_SETTING,
    DEFAULT_EXCLUDE,
    OFF_PATH_SETTING,
    SEARCH_PATH_SETTING,
    SIDECAR_SUFFIXES,
    Disk,
    PatternError,
    ProjectSettings,
    SearchPathChange,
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
    UNLISTED_FOLDERS = "unlisted-folders"
    """``scmd unlisted-folders``."""


API_CHECK_BUILDER = "matlab-api-check"
"""The name of the builder of the API check."""

_USERS = {
    Run.PAGES: "sphinx-build",
    Run.HTML: "HTML builds",
    Run.API_CHECK: "the matlab-api-check builder",
    Run.APIDOC: "scmd apidoc",
    Run.UNLISTED_FOLDERS: "scmd unlisted-folders",
}

# The commands that check the config, each with its own name in a warning.
_COMMANDS = (Run.APIDOC, Run.UNLISTED_FOLDERS)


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
            f"use {_ROOT} (relative to the Sphinx source directory) and list the "
            f"folders to document in {SEARCH_PATH_SETTING} and {OFF_PATH_SETTING}",
            _ROOT,
        ),
        "matlab_src_include_patterns": Removed(
            f"list the folders of MATLAB's search path in {SEARCH_PATH_SETTING}, and "
            f"the other folders to document in {OFF_PATH_SETTING}"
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
        "matlab_link_shadowed_files_to_chooser_pages": Removed(
            "a MATLAB name now links the file that MATLAB's search path chooses, and "
            "no chooser page lists the files of one name; link a shadowed file by its "
            "path reference, and set matlab_warn_shadowed = True to be told of each "
            "such name"
        ),
    }
)
"""The names 1.0 removed (ADR 0004, and ADR 0006 for the include patterns and the
chooser pages of a shared name).

None is registered with Sphinx."""

EXPORT = """\
root = "<the project root>";
here = cd(root); root = string(pwd); cd(here);
folders = split(string(path), pathsep);
inside = startsWith(folders + filesep, root + filesep, IgnoreCase=ispc);
below = extractAfter(folders(inside), strlength(root));
for folder = below(~contains(below, filesep + "."))' + filesep
    names = string({dir(root + folder).name});
    if any(endsWith(names, [".m" ".mlapp"]) | startsWith(names, ["+" "@"]) ...
            | names == "private")
        fprintf('    "%s",\\n', strrep(folder, filesep, "/"))
    end
end
"""
"""MATLAB code that prints the entries of ``matlab_src_search_path``.

``path`` holds resolved folders, so links in the root are resolved too. It
drops the folders outside the root, those below a name that starts with ``.``
and those that bring no MATLAB code."""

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


class _EntryError(ValueError):
    """An entry of the folder settings that is no path reference."""


def _path_of(entry: object, *, folder: bool) -> PathReference:
    """Return the reference of an entry: a folder's, or a file's.

    A folder may lack its final ``/``. The disk is not looked at.
    """
    what = "'/tools/'" if folder else "'/tools/' or '/tools/f.m'"
    if not isinstance(entry, str) or not entry:
        raise _EntryError(f"{entry!r} is not a path such as {what}.")
    if "\\" in entry:
        raise _EntryError(f"{entry!r} must use '/' as the separator.")
    if not entry.startswith("/"):
        raise _EntryError(f"{entry!r} must start with '/', the project root.")
    names = entry[1:].removesuffix("/").split("/") if entry != "/" else []
    depth = 0
    for name in names:
        depth += {"..": -1, ".": 0, "": 0}.get(name, 1)
        if depth < 0:
            raise _EntryError(f"{entry!r} is outside {_ROOT}.")
    if not {"", ".", ".."}.isdisjoint(names):
        raise _EntryError(f"{entry!r} must be written without '.', '..' and '//'.")
    reference = ROOT
    for name in names if folder else names[:-1]:
        reference = reference.with_folder(name)
    return reference if folder else reference.with_file(names[-1])


_FOLDER_KINDS = {
    FolderKind.NAMESPACE: "a namespace folder",
    FolderKind.CLASS: "a class folder",
    FolderKind.PRIVATE: "a private folder",
}


def _folder_of(entry: object) -> PathReference:
    """Return the reference of a folder that MATLAB's search path can hold."""
    reference = _path_of(entry, folder=True)
    last = placement(reference).last
    if last is not None and last.kind in _FOLDER_KINDS:
        raise _EntryError(
            f"{entry!r} is {_FOLDER_KINDS[last.kind]}, which MATLAB refuses on its "
            f"path; {bringing_folder(reference)} brings its files."
        )
    if last is not None and last.name == "resources":
        raise _EntryError(
            f"{entry!r} is a resources folder, which MATLAB refuses on its path."
        )
    return reference


def folder_list(name: str, value: object) -> tuple[PathReference, ...]:
    """Return the folders of a list of folders, such as the search path.

    Parameters
    ----------
    name : str
        The setting, for the message.
    value : object
        Its value.

    Returns
    -------
    tuple of PathReference
        The folders, in their order.

    Raises
    ------
    ValueError
        With the whole message, for a value that is no list or tuple, an
        entry that is no folder MATLAB's search path can hold, and a folder
        that is in the list twice.
    """
    if not isinstance(value, list | tuple):
        raise ValueError(f"{name} must be a list of folders, not {value!r}.")
    folders: dict[PathReference, None] = {}
    for entry in value:
        try:
            folder = _folder_of(entry)
        except _EntryError as error:
            raise ValueError(f"{name}: {error}") from None
        if folder in folders:
            raise ValueError(f"{name}: {folder} is in the list twice.")
        folders[folder] = None
    return tuple(folders)


@dataclass(frozen=True)
class _Folders:
    """The check of a list of folders."""

    name: str
    optional: bool = False

    def __call__(self, value: object) -> str | None:
        if value is None and self.optional:
            return None
        try:
            folder_list(self.name, value)
        except ValueError as error:
            return str(error)
        return None


_CHANGE_KEYS = ("top", "bottom", "current_folder")


def _search_path_change(where: str, value: object) -> SearchPathChange:
    """Return one entry of the changes; raise ValueError with the message."""
    if not isinstance(value, dict) or not set(value) <= set(_CHANGE_KEYS):
        raise ValueError(
            f"{where} must be a dict with the keys 'top', 'bottom' and "
            f"'current_folder', each optional, not {value!r}."
        )
    top, bottom = (
        folder_list(f"{where}: '{key}'", value.get(key, ())) for key in _CHANGE_KEYS[:2]
    )
    if both := [folder for folder in top if folder in bottom]:
        raise ValueError(f"{where}: {both[0]} is in both 'top' and 'bottom'.")
    current = value.get("current_folder")
    try:
        folder = None if current is None else _folder_of(current)
    except _EntryError as error:
        raise ValueError(f"{where}: 'current_folder': {error}") from None
    return SearchPathChange(top, bottom, folder)


def _search_path_changes(
    value: object, listed: Sequence[PathReference] = ()
) -> dict[PathReference, SearchPathChange]:
    """Return the changes by file and folder; raise ValueError with the message.

    A key without a final ``/`` is a folder when it is one of ``listed``.
    """
    if not isinstance(value, dict):
        raise ValueError(f"{CHANGES_SETTING} must be a dict, not {value!r}.")
    changes: dict[PathReference, SearchPathChange] = {}
    for key, change in value.items():
        try:
            reference = _path_of(key, folder=False) if key != "/" else ROOT
            as_folder = _path_of(key, folder=True)
            last = placement(as_folder).last
            if (
                key.endswith("/")
                or as_folder in listed
                or (last is not None and last.kind in _FOLDER_KINDS)
            ):
                reference = _folder_of(key)
        except _EntryError as error:
            raise ValueError(f"{CHANGES_SETTING}: {error}") from None
        if reference in changes:
            raise ValueError(f"{CHANGES_SETTING} has two entries for {reference}.")
        changes[reference] = _search_path_change(f"{CHANGES_SETTING}[{key!r}]", change)
    return changes


def _check_changes(value: object) -> str | None:
    try:
        _search_path_changes(value)
    except ValueError as error:
        return str(error)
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
    if is_page_name(value):
        return None
    return (
        f"{_TOCFILE} {value!r} must be a page name: at most 180 ASCII letters, "
        "digits and _ . + @ -. It must not end in '.', '.rst' or '.md', and not be "
        "the name of a Windows device, such as aux or aux.x."
    )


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

_SOURCES = frozenset({Run.PAGES, Run.APIDOC, Run.UNLISTED_FOLDERS})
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
    Row(
        SEARCH_PATH_SETTING,
        None,
        (),
        "env",
        _SOURCES,
        _Folders(SEARCH_PATH_SETTING, optional=True),
    ),
    Row(OFF_PATH_SETTING, [], _LISTS, "env", _SOURCES, _Folders(OFF_PATH_SETTING)),
    Row(CHANGES_SETTING, {}, (dict,), "env", _SOURCES, _check_changes),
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
    _off("matlab_warn_shadowed"),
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
        2,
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
    this = next((_USERS[run] for run in _COMMANDS if run in runs), "this build")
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


def _root(config: "Config", folder: Path, exclude: tuple[str, ...]) -> Path | None:
    """Return the absolute project root, checked against the other settings."""
    value = config[_ROOT]
    if value is None:
        given = (
            (SEARCH_PATH_SETTING, config[SEARCH_PATH_SETTING]),
            (OFF_PATH_SETTING, config[OFF_PATH_SETTING]),
            (CHANGES_SETTING, config[CHANGES_SETTING]),
            (_EXCLUDE, exclude not in (DEFAULT_EXCLUDE, ())),
            (_SUFFIXES, config[_SUFFIXES]),
        )
        for name, is_set in given:
            if is_set:
                raise ConfigError(f"{name} needs {_ROOT}.")
        return None
    root = Path(os.path.abspath(os.path.join(folder, value)))
    if not root.is_dir():
        raise ConfigError(
            f"{_ROOT} '{root.as_posix()}' is not a folder. Set it to the folder "
            "of the MATLAB code; a relative path is relative to the Sphinx "
            "source directory."
        )
    if config[_SUFFIXES] and is_within(root, folder) and is_within(folder, root):
        raise ConfigError(
            f"{_SUFFIXES} needs {_ROOT} to differ from the Sphinx source directory."
        )
    if config[SEARCH_PATH_SETTING] is None:
        code = EXPORT.replace("<the project root>", root.as_posix())
        raise ConfigError(
            f"{SEARCH_PATH_SETTING} is required with {_ROOT}: the folders of MATLAB's "
            "search path below the root, in MATLAB's order, such as "
            f"{SEARCH_PATH_SETTING} = ['/', '/tools/']. This MATLAB code prints them; "
            "run it with the project open and its start-up code run:\n\n"
            f"{code}"
        )
    return root


def _check_on_disk(root: Path, listed: Mapping[str, Sequence[PathReference]]) -> None:
    """Refuse a path in another letter case than on disk, or outside the root."""
    disk = Disk(root)
    for setting, references in listed.items():
        for reference in references:
            found = disk.locate(reference)
            if found.other_case is not None:
                raise ConfigError(
                    f"{setting}: {reference} is {found.other_case} on disk; write it "
                    "in the same letter case."
                )
            if reference.is_folder and found.exists and not is_within(found.path, root):
                real = Path(os.path.realpath(found.path)).as_posix()
                raise ConfigError(
                    f"{setting}: {reference} resolves to {real}, outside {_ROOT}."
                )


def check_folders(
    root: Path,
    search_path: Sequence[PathReference],
    off_path: Sequence[PathReference],
    changes: Mapping[PathReference, SearchPathChange] = MappingProxyType({}),
) -> None:
    """Check the folder settings against each other and against the disk.

    Parameters
    ----------
    root : Path
        The absolute project root.
    search_path, off_path : sequence of PathReference
        The folders of the two lists.
    changes : mapping of PathReference to SearchPathChange, optional
        The changes by file and folder.

    Raises
    ------
    ConfigError
        For a folder in both lists, an entry of the changes that names
        something in neither, a path in another letter case than on disk, and
        a folder that a link puts outside the root.
    """
    for folder in search_path:
        if folder in off_path:
            raise ConfigError(
                f"{folder} is in both {SEARCH_PATH_SETTING} and {OFF_PATH_SETTING}."
            )
    listed = (*search_path, *off_path)
    for key, change in changes.items():
        current = () if change.current_folder is None else (change.current_folder,)
        for folder in (key, *change.top, *change.bottom, *current):
            bringing = folder if folder.is_folder else bringing_folder(folder)
            if bringing not in listed:
                of = "" if folder.is_folder else f"is a file of {bringing}, which "
                raise ConfigError(
                    f"{CHANGES_SETTING}: {folder} {of}is in neither "
                    f"{SEARCH_PATH_SETTING} nor {OFF_PATH_SETTING}."
                )
    _check_on_disk(
        root,
        {
            SEARCH_PATH_SETTING: search_path,
            OFF_PATH_SETTING: off_path,
            CHANGES_SETTING: tuple(key for key in changes if not key.is_folder),
        },
    )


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
        The Sphinx source directory; for a command, the one it is given.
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
    exclude = tuple(normalize_pattern(p) for p in config[_EXCLUDE])
    root = _root(config, folder, exclude)
    search_path: tuple[PathReference, ...] = ()
    off_path: tuple[PathReference, ...] = ()
    changes: dict[PathReference, SearchPathChange] = {}
    if root is not None:
        search_path = folder_list(SEARCH_PATH_SETTING, config[SEARCH_PATH_SETTING])
        off_path = folder_list(OFF_PATH_SETTING, config[OFF_PATH_SETTING])
        try:
            changes = _search_path_changes(
                config[CHANGES_SETTING], (*search_path, *off_path)
            )
        except ValueError as error:  # two entries for one listed folder
            raise ConfigError(str(error)) from None
        check_folders(root, search_path, off_path, changes)
    suffixes = config[_SUFFIXES]
    return ProjectSettings(
        root=root,
        search_path=search_path,
        off_path_folders=off_path,
        search_path_changes=tuple(changes.items()),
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
