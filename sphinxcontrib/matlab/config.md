# `config`

## Purpose

`config` holds the one table of `matlab_*` config values. Each row gives a value's name, default, types, what a change rebuilds, the runs that use it and a check of the value alone. A **run** is one kind of process that reads the config: every `sphinx-build`, an HTML build, the `matlab-api-check` build, or `scmd apidoc` or `scmd unlisted-folders`, commands of the package's command-line tool `scmd` ("Runs, rows and the table" lists them). In a build, `extension.setup_with` registers every row with Sphinx and connects the two callbacks this module makes. At `config-inited` they refuse unknown and removed names and check every row that is not tied to a builder: the values every build uses, and the values only `scmd apidoc` uses, which a build warns about. At `builder-inited` they check the rows that only some builders use. The module also turns a checked config into the `walk.ProjectSettings` that the index stage (the step at `builder-inited` that walks the project and names its files), the page code and the tools read. The `scmd` tools use the same table, so a build and `scmd` know the same names and check them the same way.

The module promises three things:

- **Every run knows every name.** A `matlab_*` name that is not a row is a `ConfigError` in every run, whatever its value. The names that 1.0 removed are among them; the module keeps them with their advice. "Errors and warnings" gives the order of these errors and their wording, also for a name given with `-D`.
- **A run stops only for a value it uses.** A bad value that this run uses is a `ConfigError`. A bad value it does not use is one `mat.config` warning. One exception: in a build, a bad value that Sphinx's own type check already warns about gets no warning from here; `scmd apidoc` warns either way ("Registering and checking" shows both cases for `matlab_stable_urls`). This module gives at most one message per bad value: an error or a warning, never both.
- **Settings by value.** `project_settings` writes nothing and gives equal results for equal inputs; the result compares by value and can be pickled.

It hides which run uses which value, the order of the checks, the wording of every config error, and what Sphinx's own type check already reports. No other module raises an error about the value of a `matlab_*` setting alone.

The table holds the core's rows, the rows of `scmd apidoc`, and one row for each setting of the **file types**; the `.m` file type brings none. Then the rows of the API check, built in PR 15.

## Layer and imports

Layer 8 of the 17 in the [module map](../../docs/developer-guide/architecture.md#layers); a module imports only from lower layers.

- Imports: `walk`, `reporting`, `filetype`, `model`, `output_names`, `naming`; also `sphinx.errors` and the standard library (`copy`, `difflib`, `os`, `re`, `collections.abc`, `dataclasses`, `enum`, `pathlib`, `types`, `typing`).
- The type hints below name `sphinx.config.Config` and `sphinx.application.Sphinx`; they are imported for type checking only.
- `check_names` reads the names of `conf.py` from Sphinx's private `Config._raw_config`: from Sphinx 8.0 to master, Sphinx has no public list of the names `conf.py` set that are no registered value. If Sphinx renames it, the unit tests of `check_names` fail on the oldest and the newest supported Sphinx.
- It imports no tool. A check that needs a tool's own words stays in the tool, which reports it through `bad_value`.
- Called by Sphinx, through the two callbacks of `checks`: `config-inited` and `builder-inited`.
- Called by, in PR 1: `extension.setup_with` (`table`, `register`, `checks`); `extension`'s index-stage callback at `builder-inited` (`project_settings`), until `domain` takes the index stage in PR 4.
- Called by, in PR 13: `command.read_conf` (`table`, `register`, `check_names`).
- Called by, from later PRs: `domain` (PR 4: `project_settings`, for `domain.of(env)`); `html_output` (PR 7: `runs_of`, `bad_value`); `apidoc.command` (PR 14, built: `check_start`, `check_builder`, `project_settings`); `api_check.builder` (PR 16: `runs_of`, `bad_value`); `quickstart.command` (PR 19: the defaults of the rows it writes into a new `conf.py`).
- Calls at run time what it does not import: the `check` of each `filetype.Setting`, which comes with the `FileTypes` it is given, and the `add` function given to `register`.

## Public interface

A build uses the module in three steps:

1. **`setup()`.** `extension.setup_with` calls `table(file_types)` and `register(app.add_config_value, table)`, then connects the two callbacks of `checks(file_types)`.
2. **`config-inited`.** The first callback runs `check_names`, `check_start` and `project_settings`, for their errors, then reports the warnings of `check_start`.
3. **`builder-inited`.** The second callback runs `check_builder` with the runs of the builder and reports its warnings. Then the index stage calls `project_settings` again, for the value: in PR 1 `extension`'s own callback, from PR 4 `domain`.

A tool takes the same steps itself, with its own run.

### Runs, rows and the table

```python
class Run(Enum):
    PAGES = "pages"  # every sphinx-build
    HTML = "html"  # a build whose builder writes HTML pages
    API_CHECK = "api-check"  # sphinx-build -b matlab-api-check
    APIDOC = "apidoc"  # scmd apidoc
    UNLISTED_FOLDERS = "unlisted-folders"  # scmd unlisted-folders


API_CHECK_BUILDER: str  # "matlab-api-check"


def runs_of(builder: object) -> frozenset[Run]: ...
```

`runs_of` gives the runs of a build from its builder. It reads attributes only.

- `PAGES`: always.
- `HTML`: when the builder's `format` is `"html"`, its class's `out_suffix`, `type(builder).out_suffix`, is `".html"`, and its name does not start with `epub`.
- `API_CHECK`: when its name is `API_CHECK_BUILDER`.

The suffix is read from the class because an HTML builder keeps `.html` on its class and takes `html_file_suffix` on the instance. So `html_file_suffix = ".htm"` is an HTML run too. A builder with a suffix of its own (`json`, `pickle`, `websupport`, and a serializing builder of another package) has it on its class and is not an HTML run, whatever `html_file_suffix` says. EPUB has `.html` on its class and `.xhtml` on the instance, so the name rule stays.

| Builder                                                                | `runs_of`       |
| ---------------------------------------------------------------------- | --------------- |
| `html`, `dirhtml`, `singlehtml`, also with `html_file_suffix = ".htm"` | `PAGES`, `HTML` |
| `json`, `pickle`, `epub`, whatever `html_file_suffix` says             | `PAGES`         |
| `text`, `latex`, `linkcheck`                                           | `PAGES`         |

`html_output` and `api_check.builder` use `runs_of`, so the three agree on what an HTML build is.

```python
@dataclass(frozen=True)
class Row:
    name: str
    default: object
    types: tuple[type, ...]
    rebuild: Literal["env", "html", ""]
    runs: frozenset[Run]
    check: Callable[[object], str | None] | None = None

    @property
    def at_builder(self) -> bool: ...


@dataclass(frozen=True)
class Table:
    rows: tuple[Row, ...]

    def row(self, name: str) -> Row: ...
    def names(self) -> tuple[str, ...]: ...


def table(file_types: FileTypes) -> Table: ...
```

- `types` and `rebuild` are what Sphinx is given. With `()` Sphinx checks no type.
- `check` gets the value and returns the whole text of the error, which names the setting, or `None`.
- `at_builder`: the row is checked at `builder-inited`. It is true when `PAGES` is not in `runs` and `HTML` or `API_CHECK` is.
- `Table.row` raises `KeyError`.
- `table`: the core's rows, the rows of `scmd apidoc`, then one row for each `Setting` of `file_types.settings()`, in that order. The rows of the API check go after those of `scmd apidoc`. A file type's row has `rebuild` `"env"` and the runs `PAGES`, `APIDOC` and `UNLISTED_FOLDERS`, as the core's rows of the source have. Its check first tests that the value's type is one of `Setting.types` (any type when that is empty), then calls `Setting.check` and puts the name and `: ` before its message.

```python
@dataclass(frozen=True)
class Removed:
    advice: str
    replacement: str | None = None


REMOVED: Mapping[str, Removed]
```

The names 1.0 removed (in `.agents/adr/`: ADR 0004, and ADR 0006 for `matlab_src_include_patterns` and `matlab_link_shadowed_files_to_chooser_pages`). `advice` is what to do instead, as a clause; `replacement` is the one value that took its place, when there is one. A removed name is not registered with Sphinx and has no alias.

| Name                                          | `advice`                                                                                                                                                                                                                            | `replacement`                  |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------ |
| `matlab_src_dir`                              | `use matlab_src_code_project_root (relative to the Sphinx source directory) and list the folders to document in matlab_src_search_path and matlab_src_off_path_folders`                                                             | `matlab_src_code_project_root` |
| `matlab_src_include_patterns`                 | `list the folders of MATLAB's search path in matlab_src_search_path, and the other folders to document in matlab_src_off_path_folders`                                                                                              | none                           |
| `matlab_keep_package_prefix`                  | `objects are referenced by path (which keeps '+') and signatures show MATLAB names (without '+')`                                                                                                                                   | none                           |
| `matlab_short_links`                          | `signatures show MATLAB names by default`                                                                                                                                                                                           | none                           |
| `matlab_src_encoding`                         | `use matlab_src_fallback_encoding, which is used only for files that are not valid UTF-8`                                                                                                                                           | `matlab_src_fallback_encoding` |
| `matlab_link_shadowed_files_to_chooser_pages` | `a MATLAB name now links the file that MATLAB's search path chooses, and no chooser page lists the files of one name; link a shadowed file by its path reference, and set matlab_warn_shadowed = True to be told of each such name` | none                           |

### The rows

The core's rows, in table order. All but the last are checked at `config-inited`; `matlab_stable_urls` is checked at `builder-inited`.

| Setting                              | Default                               | Types           | Rebuild | Runs                            | Check                                      |
| ------------------------------------ | ------------------------------------- | --------------- | ------- | ------------------------------- | ------------------------------------------ |
| `matlab_src_code_project_root`       | `None`                                | `()`            | env     | pages, apidoc, unlisted-folders | a `str` or `None`                          |
| `matlab_src_search_path`             | `None`                                | `()`            | env     | pages, apidoc, unlisted-folders | `None`, or folders                         |
| `matlab_src_off_path_folders`        | `[]`                                  | `list`, `tuple` | env     | pages, apidoc, unlisted-folders | folders                                    |
| `matlab_src_search_path_changes`     | `{}`                                  | `dict`          | env     | pages, apidoc, unlisted-folders | changes (below)                            |
| `matlab_src_exclude_patterns`        | `walk.DEFAULT_EXCLUDE`                | `list`, `tuple` | env     | pages, apidoc, unlisted-folders | patterns                                   |
| `matlab_src_sidecar_suffixes`        | `[]`                                  | `list`, `tuple` | env     | pages, apidoc, unlisted-folders | each one of `walk.SIDECAR_SUFFIXES`        |
| `matlab_src_fallback_encoding`       | `None`                                | `()`            | env     | pages, apidoc, unlisted-folders | `None` or a text codec Python knows        |
| `matlab_version`                     | `"R2026b"` (`naming.DEFAULT_VERSION`) | `()`            | env     | pages, apidoc, unlisted-folders | `MatlabVersion.parse`                      |
| `matlab_show_property_default_value` | `True`                                | `bool`          | env     | pages                           | exact type                                 |
| `matlab_show_property_specs`         | `True`                                | `bool`          | env     | pages                           | exact type                                 |
| `matlab_auto_link`                   | `None`                                | `()`            | env     | pages                           | `None`, `"basic"` or `"all"`               |
| `matlab_class_signature`             | `False`                               | `bool`          | env     | pages                           | exact type                                 |
| `matlab_add_namespace_names`         | `True`                                | `bool`          | env     | pages                           | exact type                                 |
| `matlab_inherited_members`           | `False`                               | `bool`          | env     | pages                           | exact type                                 |
| `matlab_external_names`              | the five expressions below            | `list`, `tuple` | html    | pages                           | a list of `str`, each a regular expression |
| `matlab_warn_shadowed`               | `False`                               | `bool`          | env     | pages                           | exact type                                 |
| `matlab_stable_urls`                 | `True`                                | `bool`          | html    | html                            | exact type                                 |

```python
[
    r"handle|dynamicprops",
    r"(matlab|Simulink|event|meta)\..+",
    r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
    r"function_handle|table|timetable|datetime|duration|calendarDuration",
    r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
]
```

"Exact type" means `type(value)` is one of the row's types, so `0`, `1` and `"yes"` are not a `bool` and `True` is not an `int`. Sphinx turns `-D name=0` and `-D name=1` into `False` and `True` for a row whose type is `bool`.

The file types of 1.0 bring no row. The made-up file type of the test suite brings one.

The rows of the **API check**. All have the rebuild `""` and the run api-check, and all are checked at `builder-inited`. The table checks what the value alone shows. Left to the tool: the rule names and severities of `matlab_api_check_rules` and the section names and labels of `matlab_api_check_section_labels` (`api_check.rules.config_messages`, reported by `api_check.builder` at `builder-inited` in every build); reading the file of `matlab_api_check_files_from`; and whether an entry selects a file.

| Setting                             | Default | Types           | Check                                                                                               |
| ----------------------------------- | ------- | --------------- | --------------------------------------------------------------------------------------------------- |
| `matlab_api_check_rules`            | `{}`    | `dict`          | a `dict`                                                                                            |
| `matlab_api_check_ignore_patterns`  | `[]`    | `list`, `tuple` | patterns                                                                                            |
| `matlab_api_check_files`            | `None`  | `()`            | `None`, a list of patterns, or a `str` of them separated by commas or line breaks, as `-D` gives it |
| `matlab_api_check_files_from`       | `None`  | `()`            | `None` or a `str` that is not empty                                                                 |
| `matlab_api_check_ignore_unmatched` | `False` | `bool`          | exact type                                                                                          |
| `matlab_api_check_section_labels`   | `{}`    | `dict`          | a `dict`                                                                                            |

The rows of `scmd apidoc`, in table order. All have the rebuild `""`. `matlab_apidoc_output_dir` has the runs apidoc and html, because an HTML build removes the pages of API documents that are gone, and is checked at `builder-inited`. The others have the run apidoc and are checked at `config-inited`. Left to `apidoc.command`, because it needs the file system or holds only for the tool: the **project root** and the output folder are required, the output folder is not a file, and the template folder exists. The two values of `matlab_apidoc_group` are written here and are also what `apidoc.pages` accepts; a test keeps them equal.

| Setting                     | Default       | Types             | Check                                                     |
| --------------------------- | ------------- | ----------------- | --------------------------------------------------------- |
| `matlab_apidoc_output_dir`  | `None`        | `str`, `NoneType` | exact type                                                |
| `matlab_apidoc_separate`    | `False`       | `bool`            | exact type                                                |
| `matlab_apidoc_maxdepth`    | `2`           | `int`             | exact type; 1 or more, or -1                              |
| `matlab_apidoc_tocfile`     | `"index"`     | `str`             | exact type; a name that `output_names.is_page_name` takes |
| `matlab_apidoc_templatedir` | `None`        | `str`, `NoneType` | exact type                                                |
| `matlab_apidoc_remove_old`  | `True`        | `bool`            | exact type                                                |
| `matlab_apidoc_group`       | `"namespace"` | `str`             | exact type; `"namespace"` or `"folder"`                   |
| `matlab_apidoc_page_size`   | `100`         | `int`             | exact type; 1 or more                                     |
| `matlab_apidoc_private`     | `False`       | `bool`            | exact type                                                |

### Registering and checking

```python
def register(
    add: Callable[[str, object, Literal["env", "html", ""], tuple[type, ...]], None],
    table: Table,
) -> None: ...
```

Calls `add(name, default, rebuild, types)` for every row, each with a deep copy of its default, so no two callers share a default object. `add` is `app.add_config_value` in a build and the `add` method of the `Config` that `command.read_conf` made in a tool. `rebuild` is typed as the three texts, not `str`: Sphinx types the parameter of `add_config_value` as the texts it knows, so a `Callable` that took any `str` would not accept it.

```python
def check_names(config: Config, table: Table) -> None: ...
```

Raises one `ConfigError` for the names that start with `matlab_` and are not a row of the table: for the unknown names, all in one error, if there are any; else for the removed ones. It looks at the names of `conf.py`, the names an extension loaded earlier set on the `Config` object, and the names given with `-D`. Every run calls it. A name is refused whatever its value, so a removed name set to `None` is refused too. A name that starts with `matlab` but not `matlab_` is left alone.

For example, `matlab_srcdir = "src"` in `conf.py` gives:

```text
matlab_srcdir is not a configuration value (did you mean matlab_src_code_project_root, which replaces matlab_src_dir?). Correct or delete these names in conf.py (a helper variable must not start with matlab_).
```

The closest name is the removed `matlab_src_dir`, so the hint names its replacement. "Errors and warnings" gives every form.

```python
def check_start(
    config: Config, table: Table, runs: frozenset[Run] = frozenset({Run.PAGES})
) -> tuple[ProjectWarning, ...]: ...


def check_builder(
    config: Config, table: Table, runs: frozenset[Run]
) -> tuple[ProjectWarning, ...]: ...
```

`check_start` checks the rows that are not `at_builder`, `check_builder` those that are, each in table order. `runs` is the runs of this process: a build's are `PAGES` at `config-inited` and `runs_of(app.builder)` at `builder-inited`; a tool calls both with its own run. For each bad value:

- If one of `runs` uses the row, they raise `ConfigError` with the text of the row's check. The first bad value in table order wins.
- If no run in `runs` uses it, they return one `mat.config` warning.
- In a build (`PAGES` in `runs`), a value that no run in `runs` uses and whose type Sphinx's own check (`check_confval_types`) warns about gets no warning from here.

Take `matlab_stable_urls`, whose only run is `HTML`:

| `conf.py`                    | Builder | Result                                                                                                                     |
| ---------------------------- | ------- | -------------------------------------------------------------------------------------------------------------------------- |
| `matlab_stable_urls = 0`     | `html`  | `ConfigError` at `builder-inited`: `matlab_stable_urls must be bool, not 0.`                                               |
| `matlab_stable_urls = 0`     | `text`  | one `mat.config` warning: `matlab_stable_urls must be bool, not 0. It is used only by HTML builds; this build ignores it.` |
| `matlab_stable_urls = "yes"` | `text`  | Sphinx's own type warning, and none from here                                                                              |

Sphinx gives no type warning for `0`, because `int` is a base class of `bool`, so this module gives one. This module gives each bad value one message of its own, never two. Sphinx's type warning comes at `config-inited` whatever the builder, so with `matlab_stable_urls = "yes"` and the `html` builder, Sphinx warns and then the build stops with this module's `ConfigError`.

```python
def bad_value(
    table: Table, name: str, message: str, runs: frozenset[Run]
) -> ProjectWarning: ...
```

For a check that a tool keeps: raises `ConfigError(message)` when one of `runs` uses the row `name`, and returns the same `mat.config` warning as above when none does. It raises `KeyError` for a name that is not a row.

```python
def project_settings(
    config: Config, folder: Path, file_types: FileTypes
) -> ProjectSettings: ...
```

The settings of the **project**, from a config whose values passed `check_start`. `folder` is the Sphinx source directory; for a command it is the one the command is given (`command.Directories.source`), also when `--conf-dir` names another configuration directory. It raises `ConfigError` for source settings that do not fit each other or the files. It writes nothing and gives equal results for equal inputs, so the `config-inited` callback calls it for its errors and the index stage calls it again for the value. What the `walk.ProjectSettings` it returns holds:

- `root`: the absolute project root. A relative `matlab_src_code_project_root` is relative to `folder`, never the working folder; the path is normalized and links are not resolved. `None` when the setting is `None`: then no file is indexed, and hand-written directives still work.
- `search_path`, `off_path_folders`: the folders, as references, in the order of the lists.
- `search_path_changes`: `(reference, walk.SearchPathChange)` for each entry. A key without a final `/` is a folder when one of the lists has that folder or when it is the root, else a file.
- `exclude`: the patterns as `walk.normalize_pattern` returns them, as tuples.
- `sidecar_suffixes`: the configured suffixes, each once, in the order of `walk.SIDECAR_SUFFIXES`.
- `source_folder`: `folder`.
- `fallback_encoding`: `matlab_src_fallback_encoding` as written; `None` when none is configured.
- `version`: the `MatlabVersion` of `matlab_version`.
- `own`: `(name, value)` for every `Setting` of the file types, in table order. A `list` is stored as a `tuple`, also a list inside a list or a tuple, so the values compare and pickle the same whether `conf.py` wrote a list or a tuple. Only an exact `list` or `tuple` is converted: a subclass of either, a dict and everything in it, and a list found again inside itself (a cycle) are kept as given.
- `read_settings(file_type) -> ReadSettings`: `fallback_encoding`, `version` and the pairs of `own` for that file type's settings.

```python
EXPORT: str


def folder_list(name: str, value: object) -> tuple[PathReference, ...]: ...
def check_folders(
    root: Path,
    search_path: Sequence[PathReference],
    off_path: Sequence[PathReference],
    changes: Mapping[PathReference, SearchPathChange] = MappingProxyType({}),
) -> None: ...
```

- `EXPORT`: the MATLAB code that prints the folders of the search path below a root, as the lines of the setting's list. The error for a missing search path shows it, `quickstart.write` puts it in a new `conf.py`, and a test compares it with the copy in `docs/user-guide/search-path.rst` and with the one whose MATLAB run is recorded in `tests/matlab_runs/matlab-checks-21.md`.
- `folder_list`: the folders of one list, checked without the disk. It raises `ValueError` with the whole message, which starts with `name`. The rows use it, and `quickstart.command` for the lists of an answers file.
- `check_folders`: the checks of the two lists and the changes against each other and against the disk ("Errors and warnings"). `project_settings` and `quickstart.command` call it.

```python
def checks(
    file_types: FileTypes,
) -> tuple[Callable[[Sphinx, Config], None], Callable[[Sphinx], None]]: ...
```

The two callbacks, for `extension.setup_with` to connect. Both use `table(file_types)`.

1. `config-inited`: `check_names`; `check_start` with the run `PAGES`; `project_settings(config, app.srcdir, file_types)`; then the warnings of `check_start` go to `reporting.warn_all`.
2. `builder-inited`, before the index stage: `check_builder` with `runs_of(app.builder)`; its warnings go to `reporting.warn_all`.

## Invariants

- Every row's name starts with `matlab_`, no two rows have one name, and no row's name is in `REMOVED`. Every `replacement` in `REMOVED` is a row of the core.
- `table` returns equal tables for equal file types. The module keeps no table and no other state.
- Every row is checked in exactly one of the two steps. The rows checked at `builder-inited` are `matlab_stable_urls`, `matlab_apidoc_output_dir` and the six `matlab_api_check_*` rows.
- Every row's default passes its own check.
- A check reads the config and changes no value. `register` never gives two callers the same default object.
- For one bad value, a step either raises or returns exactly one warning, never both, and never raises for a row that no run in `runs` uses.
- Every `ConfigError` raised here is one line that names the setting and says what the value must be or what to do.
- A test compares what the module leaves to Sphinx's type check with the warnings Sphinx gives, on a table of values, for the oldest and the newest supported Sphinx.
- `project_settings` returns a value that compares by value and can be pickled, and that holds no list but those kept as given: inside a subclass of `list` or `tuple`, inside a dict, or a list found again inside itself (a cycle).
- The module names no file type and no extension of one, and imports no tool.
- Nothing here is recursive: nested lists are converted with an explicit stack.

## Errors and warnings

A `ConfigError` stops `sphinx-build` with exit status 2. Sphinx 8.0 and 8.1 print it in two lines, `Configuration error:` and the message. Sphinx 8.2 and later (the suite runs 9.2) print it inside the report they print for every error that stops a build, their own config errors included; the message is the last line of the Traceback section. That is kept and documented (CHF-01, wontfix). There is no clean way around it: a callback that printed the message and exited itself would bypass Sphinx's error handling. `scmd` prints `<command>: error: <message>` and exits with 2 (`command`).

A CHF-nn ID, here and in "Scenarios", is an issue that the characterization suite found: `.scratch/characterization/issues/NN-*.md`. "ready" or "wontfix" after it is the issue's triage status.

Names, from `check_names`. `<hint>` is empty when no row and no removed name is close to the unknown name (`difflib.get_close_matches`, one match).

| Condition                                                                                                                                      | Type                     | Message                                                                                                                                                                                   |
| ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| unknown names, sorted                                                                                                                          | `ConfigError`            | `<name> is not a configuration value<hint>; <name> is not a configuration value<hint>. Correct or delete these names in conf.py (a helper variable must not start with matlab_).`         |
| the closest name is a row                                                                                                                      |                          | `<hint>` is ` (did you mean <row>?)`                                                                                                                                                      |
| the closest name is removed and has a replacement (CHF-02)                                                                                     |                          | `<hint>` is ` (did you mean <replacement>, which replaces <removed>?)`                                                                                                                    |
| the closest name is removed and has none (CHF-02)                                                                                              |                          | `<hint>` is ` (<removed> was removed: <advice>)`                                                                                                                                          |
| removed names, in the order of `REMOVED`                                                                                                       | `ConfigError`            | `<name> was removed: <advice>.` for each, joined with a space, then ` Remove it from conf.py.`, or ` Remove them from conf.py.` for several                                               |
| a name given with `-D` (CHF-03)                                                                                                                |                          | the name is written `-D <name>`; the last sentence is then `Correct or delete these names (a helper variable in conf.py must not start with matlab_).`, or `Remove it.` or `Remove them.` |
| `table`: a file type's setting has the name of a row of the package (the core's and `scmd apidoc`'s, and the API check's) or of a removed name | `filetype.FileTypeError` | `<FileType>: the setting '<name>' is taken by the package.`                                                                                                                               |

A dotted name given with `-D`, such as `-D matlab_foo.bar=1`, is reported as the `conf.py` name `matlab_foo`, without `-D`: Sphinx's `Config.__init__` moves a dotted override into the values of `conf.py` before the extension sees it.

Values, from the rows' checks. Each is a `ConfigError` in a run that uses the row.

| Rows                                       | Condition                                                                                                                      | Message                                                                                                                                                                                                                                                                     |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| exact type                                 | another type                                                                                                                   | `<name> must be <types>, not <repr>.` with the type names joined by the word `or` and `None` for `NoneType`                                                                                                                                                                 |
| `matlab_src_code_project_root`             | not a `str` and not `None`                                                                                                     | `<name> must be a str or None, not <repr>.`                                                                                                                                                                                                                                 |
| folders                                    | not a list or tuple                                                                                                            | `<name> must be a list of folders, not <repr>.`                                                                                                                                                                                                                             |
| folders                                    | an entry is no path: not a `str`, or empty; with a backslash; without `/` at its start; above the root; with `.`, `..` or `//` | `<name>: <repr> ` and: `is not a path such as '/tools/'.`, `must use '/' as the separator.`, `must start with '/', the project root.`, `is outside matlab_src_code_project_root.`, `must be written without '.', '..' and '//'.`                                            |
| folders                                    | a `+`, `@` or `private` folder                                                                                                 | `<name>: <repr> is <a namespace folder, a class folder or a private folder>, which MATLAB refuses on its path; <the folder that brings it> brings its files.`                                                                                                               |
| folders                                    | a `resources` folder                                                                                                           | `<name>: <repr> is a resources folder, which MATLAB refuses on its path.`                                                                                                                                                                                                   |
| folders                                    | a folder twice, with or without its final `/`                                                                                  | `<name>: <folder> is in the list twice.`                                                                                                                                                                                                                                    |
| changes                                    | not a `dict`                                                                                                                   | `<name> must be a dict, not <repr>.`                                                                                                                                                                                                                                        |
| changes                                    | a key that is no path, or that is a folder MATLAB refuses                                                                      | the messages of a folder; the first has `such as '/tools/' or '/tools/f.m'`                                                                                                                                                                                                 |
| changes                                    | an entry that is no `dict`, or has another key                                                                                 | `<name>[<key>] must be a dict with the keys 'top', 'bottom' and 'current_folder', each optional, not <repr>.`                                                                                                                                                               |
| changes                                    | a folder in `top`, `bottom` or `current_folder`                                                                                | the messages of a folder, after `<name>[<key>]: '<top, bottom or current_folder>': `                                                                                                                                                                                        |
| changes                                    | a folder in both `top` and `bottom`                                                                                            | `<name>[<key>]: <folder> is in both 'top' and 'bottom'.`                                                                                                                                                                                                                    |
| patterns                                   | a `str`, or not a list or tuple                                                                                                | `<name> must be a list of glob patterns.`                                                                                                                                                                                                                                   |
| patterns, `matlab_api_check_files` (PR 15) | `walk.normalize_pattern` refuses an entry                                                                                      | `<name>: ` and its message: `<repr> is not a glob pattern.`, `<repr> must use '/' as the separator.`, `<repr> must be relative to matlab_src_code_project_root.`, `<repr> leaves matlab_src_code_project_root.`, `<repr> names nothing below matlab_src_code_project_root.` |
| `matlab_src_sidecar_suffixes`              | a `str`, or not a list or tuple                                                                                                | `<name> must be a list of suffixes such as ['.md'].`                                                                                                                                                                                                                        |
|                                            | another suffix                                                                                                                 | `<name>: <repr> is not a sidecar suffix; use '.md', '.rst'.`                                                                                                                                                                                                                |
| `matlab_src_fallback_encoding`             | not a `str`, or not a text codec Python knows                                                                                  | `<name> <repr> is not a known text encoding.`                                                                                                                                                                                                                               |
| `matlab_version`                           | `MatlabVersion.parse` raises                                                                                                   | `<name> ` and its message: `must look like 'R2026a' or 'R2025b'; got <repr>.`, `<version> is older than the oldest supported release R2024a.`, `<version> is newer than the newest supported release R2026b.`                                                               |
| `matlab_auto_link`                         | another value                                                                                                                  | `<name> must be None, 'basic' or 'all', not <repr>.`                                                                                                                                                                                                                        |
| `matlab_external_names`                    | a `str`, or not a list or tuple                                                                                                | `<name> must be a list, not <repr>.`                                                                                                                                                                                                                                        |
|                                            | an entry that is not a `str`                                                                                                   | `<name>: <repr> must be a str.`                                                                                                                                                                                                                                             |
|                                            | an entry that does not compile                                                                                                 | `<name>: <repr> is not a regular expression (<re.error>).`                                                                                                                                                                                                                  |
| `matlab_api_check_rules` (PR 15)           | not a `dict`                                                                                                                   | `<name> must be a dict of rule -> severity.`                                                                                                                                                                                                                                |
| `matlab_api_check_section_labels` (PR 15)  | not a `dict`                                                                                                                   | `<name> must be a dict of section -> labels.`                                                                                                                                                                                                                               |
| `matlab_api_check_files` (PR 15)           | not `None`, a list, a tuple or a `str`                                                                                         | `<name> must be None, a list of paths or glob patterns, or a string of them separated by commas.`                                                                                                                                                                           |
| `matlab_api_check_files_from` (PR 15)      | not `None` and not a `str`, or empty                                                                                           | `<name> must be None or the path of a file.`                                                                                                                                                                                                                                |
| `matlab_apidoc_maxdepth`                   | less than 1 and not -1                                                                                                         | `<name> must be 1 or more, or -1 for no limit, not <value>.`                                                                                                                                                                                                                |
| `matlab_apidoc_page_size`                  | less than 1                                                                                                                    | `<name> must be 1 or more, not <value>.`                                                                                                                                                                                                                                    |
| `matlab_apidoc_tocfile`                    | no name that an API page can have as it is written: `output_names.is_page_name`                                                | `<name> <repr> must be a page name: at most 180 ASCII letters, digits and _ . + @ -. It must not end in '.', '.rst' or '.md', and not be the name of a Windows device, such as aux or aux.x.`                                                                               |
| `matlab_apidoc_group`                      | another value                                                                                                                  | `<name> must be 'namespace' or 'folder', not <repr>.`                                                                                                                                                                                                                       |
| a file type's row                          | a type that is not in `Setting.types`                                                                                          | `<name> must be <types>, not <repr>.`                                                                                                                                                                                                                                       |
|                                            | `Setting.check` returns a message                                                                                              | `<name>: <message>`                                                                                                                                                                                                                                                         |

Settings that do not fit each other or the files, from `project_settings`, in this order. Each is a `ConfigError`. Paths are printed with `/` on every system.

| Condition                                                                                                                                                                                    | Message                                                                                                                                                                                                                                                                                                                                      |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| no project root, and one of the search path, the off-path folders, the changes, the exclude patterns (neither the default nor `[]`) and the sidecar suffixes is set; the first in this order | `<name> needs matlab_src_code_project_root.`                                                                                                                                                                                                                                                                                                 |
| the project root is not a folder                                                                                                                                                             | `matlab_src_code_project_root '<absolute path>' is not a folder. Set it to the folder of the MATLAB code; a relative path is relative to the Sphinx source directory.`                                                                                                                                                                       |
| sidecar suffixes are set and the project root is the Sphinx source directory, also when it reaches it through a link                                                                         | `matlab_src_sidecar_suffixes needs matlab_src_code_project_root to differ from the Sphinx source directory.`                                                                                                                                                                                                                                 |
| a project root, and no search path                                                                                                                                                           | `matlab_src_search_path is required with matlab_src_code_project_root: the folders of MATLAB's search path below the root, in MATLAB's order, such as matlab_src_search_path = ['/', '/tools/']. This MATLAB code prints them; run it with the project open and its start-up code run:`, an empty line, and `EXPORT` with the root filled in |
| two entries of the changes for one folder, one written without the final `/`                                                                                                                 | `matlab_src_search_path_changes has two entries for <folder>.`                                                                                                                                                                                                                                                                               |
| a folder in both lists                                                                                                                                                                       | `<folder> is in both matlab_src_search_path and matlab_src_off_path_folders.`                                                                                                                                                                                                                                                                |
| a folder that the changes name, as a key or a value, is in neither list                                                                                                                      | `matlab_src_search_path_changes: <folder> is in neither matlab_src_search_path nor matlab_src_off_path_folders.`                                                                                                                                                                                                                             |
| no listed folder brings a file that the changes name                                                                                                                                         | `matlab_src_search_path_changes: <file> is a file of <folder>, which is in neither matlab_src_search_path nor matlab_src_off_path_folders.`                                                                                                                                                                                                  |
| a folder of the lists, or a file of the changes, is on disk in another letter case                                                                                                           | `<setting>: <reference> is <reference on disk> on disk; write it in the same letter case.`                                                                                                                                                                                                                                                   |
| a folder of the lists resolves, through a link, to a place outside the project root                                                                                                          | `<setting>: <folder> resolves to <resolved path>, outside matlab_src_code_project_root.`                                                                                                                                                                                                                                                     |

That `".md"` needs `myst_parser` 5.2 or later among the loaded extensions is checked by `sidecars`, which has the application.

Warnings are returned as `ProjectWarning("config", message)` without a path and a line, so they have no location. The caller gives them to `reporting`: the callbacks in a build, the command in a tool.

| Condition                                       | Subtype      | Message                                                             |
| ----------------------------------------------- | ------------ | ------------------------------------------------------------------- |
| a bad value of a row that no run in `runs` uses | `mat.config` | `<the error's text> It is used only by <users>; <this> ignores it.` |

`<users>` names the row's runs, joined with the word `and`, in this order: `sphinx-build`, `HTML builds`, `the matlab-api-check builder`, `scmd apidoc`, `scmd unlisted-folders`. `<this>` is `scmd apidoc` when `APIDOC` is in `runs`, `scmd unlisted-folders` when `UNLISTED_FOLDERS` is, else `this build`.

## Scenarios

Each scenario is a row of the characterization suite in `.scratch/big-update-try-2/characterization.md`. Its status says whether a CHF issue changes its snapshot.

| Scenario             | What it shows of this module                                                                                                                                                                                                                                                                                             | Status                                                                                                                                                                                                                                                                                                    |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CONFIG-01         | Unknown `matlab_*` names in `conf.py` give one `ConfigError` that names each, with a hint.                                                                                                                                                                                                                               | Changes with CHF-02 (ready): the hint for `matlab_srcdir` names `matlab_src_code_project_root`, not the removed `matlab_src_dir`. Changes with CHF-03 (ready): the same name given with `-D` is this error too, after Sphinx's own warning, with exit status 2. The crash report stays (CHF-01, wontfix). |
| CH-CONFIG-02, 03, 04 | A removed name is a `ConfigError` with its advice, whatever its value (`False` in 03).                                                                                                                                                                                                                                   | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-05         | `"yes"` and `0` are not a `bool`; a `str` is not a list of patterns. `-D name=yes` is Sphinx's own error, which the row's `bool` type brings.                                                                                                                                                                            | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-06         | The checks of `matlab_auto_link` and `matlab_version`, with two of `naming`'s texts after the setting's name.                                                                                                                                                                                                            | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-07         | A project root that is not a folder is an error with its absolute path; a relative root is relative to the Sphinx source directory, not to the working folder.                                                                                                                                                           | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-08         | No project root is not an error: `ProjectSettings.root` is `None` and nothing is indexed.                                                                                                                                                                                                                                | Changes with CHF-04 (ready): `mat.not_found` says that the project root is unset. The text is the documenters'; they read `root` from the project settings.                                                                                                                                               |
| CH-CONFIG-09         | The search path, the off-path folders and the exclude patterns reach the walk as references and normalized patterns.                                                                                                                                                                                                     | As pinned. CHF-05 (ready) changes a warning of the roles, not this module.                                                                                                                                                                                                                                |
| CH-CONFIG-10         | An HTML build with bad values it does not use: one `mat.config` warning at `config-inited` for `matlab_apidoc_maxdepth`, Sphinx's own type warning and none from here for a `str` page size, and one `mat.config` warning at `builder-inited` for the unknown rule, which `api_check.builder` words through `bad_value`. | As pinned. The rows it uses are here from PR 13 and PR 15; it passes with PR 16, which brings the rule names.                                                                                                                                                                                             |
| CH-CONFIG-11         | An unknown codec is a `ConfigError`; `None` and `"latin-1"` reach `ReadSettings.fallback_encoding` as they are.                                                                                                                                                                                                          | Stays for the codec (CHF-01, wontfix). Changes with CHF-06 (done): the fallback encoding is used only for files that are not valid UTF-8, and `matlab_src_encoding` is a removed name, a `ConfigError` that names the new one.                                                                            |
| CH-APIDOC-07         | `scmd apidoc` stops for a bad value it uses, for unknown and removed names, and gives one `mat.config` warning (`scmd apidoc ignores it`) for a bad value that only the build uses.                                                                                                                                      | As pinned. It passes with PR 14, which brings the command. The case without an output folder is `apidoc.command`'s.                                                                                                                                                                                       |
| CH-APIDOC-02, 05, 06 | The `matlab_apidoc_*` rows: `scmd apidoc` reads the values and their defaults from `conf.py` through the table.                                                                                                                                                                                                          | As pinned. The rows are here; the scenarios pass with PR 14.                                                                                                                                                                                                                                              |
| CH-APICHECK-02, 03   | The `matlab_api_check_*` rows: a `dict` of rules, lists of patterns, `matlab_api_check_files` as a `str` from `-D`, and `-D matlab_api_check_ignore_unmatched=1` as `True`.                                                                                                                                              | As pinned. The rows arrive with PR 15. CHF-42 (ready) changes the findings, not this module.                                                                                                                                                                                                              |

No scenario covers a file type's row, a removed name given with `-D`, the error of `check_builder` in a builder that uses the value, the settings that do not fit each other, a link that leaves the project root, the conversion of lists to tuples, or the two-line form of Sphinx 8.0 and 8.1. Unit tests cover them: a table of values with the expected text for each run, and the made-up file type of the test suite for the rows a file type brings. For the two-line form, `test_config_inited_stops_the_build` shows that the `ConfigError` reaches Sphinx as itself; no test pins Sphinx's own printing.

A table of `runs_of` holds every builder Sphinx 8.0 and 9.x register, with `html_file_suffix` unset, `.htm`, `""` and `.fjson`. Among the builders whose `format` is `html`, the `json`, `pickle` and `websupport` builders and the EPUB builders are never an HTML run; the others always are. A builder of another format (`latex`, `text`, `man`, `linkcheck` and the rest) never is (finding 2 of the agent review of #380, fourth and fifth rounds). A test double gives `out_suffix` on its class.
