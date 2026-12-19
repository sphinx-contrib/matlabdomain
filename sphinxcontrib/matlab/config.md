# `config`

## Purpose

The one table of `matlab_*` config values: for each its name, default, types, what a change rebuilds, the runs that use it and a check of the value alone. The table is made of the core's rows, the rows of the tools' values and the rows the **file types** bring, so a build and `scmd` know the same names and check them the same way. The module also holds the names that 1.0 removed, and it turns a checked config into the `walk.ProjectSettings` that the index stage, the page code and the tools read.

It hides which run uses which value, the order of the checks, the wording of every config error, and what Sphinx's own type check already reports. No other module raises an error about the value of a `matlab_*` setting alone.

## Layer and imports

Layer 8.

- Imports: `walk`, `reporting`, `filetype`, `model`, `naming`; also `sphinx.errors` and the standard library (`copy`, `difflib`, `os`, `re`, `collections.abc`, `dataclasses`, `enum`, `pathlib`, `types`, `typing`).
- The type hints below name `sphinx.config.Config` and `sphinx.application.Sphinx`; they are imported for type checking only.
- `check_names` reads the names of `conf.py` from Sphinx's private `Config._raw_config`: from Sphinx 8.0 to master, Sphinx has no public list of the names `conf.py` set that are no registered value. If Sphinx renames it, the unit tests of `check_names` fail on the oldest and the newest supported Sphinx.
- It imports no tool. A check that needs a tool's own words stays in the tool, which reports it through `bad_value`.
- Called by Sphinx, through the two callbacks of `checks`: `config-inited` and `builder-inited`.
- Called by: `extension.setup_with` (`table`, `register`, `checks`); `domain` (`project_settings`, for `domain.of(env)`); `command.read_conf` (`table`, `register`, `check_names`); `apidoc.command` (`check_start`, `check_builder`, `project_settings`); `html_output` and `api_check.builder` (`runs_of`, `bad_value`); `quickstart.command` (the defaults of the rows it writes into a new `conf.py`).
- Calls at run time what it does not import: the `check` of each `filetype.Setting`, which comes with the `FileTypes` it is given, and the `add` function given to `register`.

## Public interface

### Runs, rows and the table

```python
class Run(Enum):
    PAGES = "pages"  # every sphinx-build
    HTML = "html"  # a build whose builder writes HTML pages
    API_CHECK = "api-check"  # sphinx-build -b matlab-api-check
    APIDOC = "apidoc"  # scmd apidoc


API_CHECK_BUILDER: str  # "matlab-api-check"


def runs_of(builder: object) -> frozenset[Run]: ...
```

`runs_of` gives the runs of a build from its builder: always `PAGES`; `HTML` when the builder's `format` is `"html"`, its name does not start with `epub`, and its class's `out_suffix`, `type(builder).out_suffix`, is `".html"`. An HTML builder keeps `.html` on its class and takes `html_file_suffix` on the instance, so `html_file_suffix = ".htm"` is an HTML run too; a builder with a suffix of its own (`json`, `pickle`, `websupport`, and a serializing builder of another package) has it on its class and is not, whatever `html_file_suffix` says. EPUB has `.html` on its class and `.xhtml` on the instance, so the name rule stays; `API_CHECK` when its name is `API_CHECK_BUILDER`. It reads attributes only. `html_output` and `api_check.builder` use it, so the three agree on what an HTML build is.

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
- `table`: the core's rows, then the tools' rows, then one row for each `Setting` of `file_types.settings()`, in that order. A file type's row has `rebuild` `"env"` and the runs `PAGES` and `APIDOC`. Its check first tests that the value's type is one of `Setting.types` (any type when that is empty), then calls `Setting.check` and puts the name and `: ` before its message.

```python
@dataclass(frozen=True)
class Removed:
    advice: str
    replacement: str | None = None


REMOVED: Mapping[str, Removed]
```

The names 1.0 removed (ADR 0004). `advice` is what to do instead, as a clause; `replacement` is the one value that took its place, when there is one. A removed name is not registered with Sphinx.

| Name                         | `advice`                                                                                                                                                       | `replacement`                  |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------ |
| `matlab_src_dir`             | `use matlab_src_code_project_root (relative to the Sphinx source directory) and, to select files, matlab_src_include_patterns and matlab_src_exclude_patterns` | `matlab_src_code_project_root` |
| `matlab_keep_package_prefix` | `objects are referenced by path (which keeps '+') and signatures show MATLAB names (without '+')`                                                              | none                           |
| `matlab_short_links`         | `signatures show MATLAB names by default`                                                                                                                      | none                           |

### The rows

The core's rows. All but the last are checked at `config-inited`; `matlab_stable_urls` is checked at `builder-inited`.

| Setting                                       | Default                                                                                                                               | Types           | Rebuild | Runs          | Check                                      |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | --------------- | ------- | ------------- | ------------------------------------------ |
| `matlab_src_code_project_root`                | `None`                                                                                                                                | `()`            | env     | pages, apidoc | a `str` or `None`                          |
| `matlab_src_include_patterns`                 | `["**/*"]` (`walk.DEFAULT_INCLUDE`)                                                                                                   | `list`, `tuple` | env     | pages, apidoc | patterns                                   |
| `matlab_src_exclude_patterns`                 | `["README.*", "CHANGES.*", "CHANGELOG.*", "LICENSE.*", "CONTRIBUTING.*", "CODE_OF_CONDUCT.*", "SECURITY.*"]` (`walk.DEFAULT_EXCLUDE`) | `list`, `tuple` | env     | pages, apidoc | patterns                                   |
| `matlab_src_sidecar_suffixes`                 | `[]`                                                                                                                                  | `list`, `tuple` | env     | pages, apidoc | each one of `walk.SIDECAR_SUFFIXES`        |
| `matlab_src_encoding`                         | `None`                                                                                                                                | `()`            | env     | pages, apidoc | `None` or a text codec Python knows        |
| `matlab_version`                              | `"R2026a"` (`naming.DEFAULT_VERSION`)                                                                                                 | `()`            | env     | pages, apidoc | `MatlabVersion.parse`                      |
| `matlab_show_property_default_value`          | `True`                                                                                                                                | `bool`          | env     | pages         | exact type                                 |
| `matlab_show_property_specs`                  | `True`                                                                                                                                | `bool`          | env     | pages         | exact type                                 |
| `matlab_auto_link`                            | `None`                                                                                                                                | `()`            | env     | pages         | `None`, `"basic"` or `"all"`               |
| `matlab_class_signature`                      | `False`                                                                                                                               | `bool`          | env     | pages         | exact type                                 |
| `matlab_add_namespace_names`                  | `True`                                                                                                                                | `bool`          | env     | pages         | exact type                                 |
| `matlab_inherited_members`                    | `False`                                                                                                                               | `bool`          | env     | pages         | exact type                                 |
| `matlab_external_names`                       | the five expressions below                                                                                                            | `list`, `tuple` | html    | pages         | a list of `str`, each a regular expression |
| `matlab_link_shadowed_files_to_chooser_pages` | `False`                                                                                                                               | `bool`          | env     | pages         | exact type                                 |
| `matlab_stable_urls`                          | `True`                                                                                                                                | `bool`          | html    | html          | exact type                                 |

```python
[
    r"handle|dynamicprops",
    r"(matlab|Simulink|event|meta)\..+",
    r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
    r"function_handle|table|timetable|datetime|duration|calendarDuration",
    r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
]
```

The rows of the **API check**. All have the rebuild `""` and the run api-check, and all are checked at `builder-inited`. The table checks what the value alone shows. Left to the tool: the rule names and severities of `matlab_api_check_rules` and the section names and labels of `matlab_api_check_section_labels` (`api_check.rules.config_messages`, reported by `api_check.builder` at `builder-inited` in every build); reading the file of `matlab_api_check_files_from`; and whether an entry selects a file.

| Setting                             | Default | Types           | Check                                                                                                                     |
| ----------------------------------- | ------- | --------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `matlab_api_check_rules`            | `{}`    | `dict`          | a `dict`                                                                                                                  |
| `matlab_api_check_ignore_patterns`  | `[]`    | `list`, `tuple` | patterns                                                                                                                  |
| `matlab_api_check_files`            | `None`  | `()`            | `None`, a list of patterns, or a `str` of them separated by commas or line breaks outside double quotes, as `-D` gives it |
| `matlab_api_check_files_from`       | `None`  | `()`            | `None` or a `str` that is not empty                                                                                       |
| `matlab_api_check_ignore_unmatched` | `False` | `bool`          | exact type                                                                                                                |
| `matlab_api_check_section_labels`   | `{}`    | `dict`          | a `dict`                                                                                                                  |

The rows of `scmd apidoc`. All have the rebuild `""`. `matlab_apidoc_output_dir` has the runs apidoc and html, because an HTML build removes the pages of API documents that are gone, and is checked at `builder-inited`; the others have the run apidoc and are checked at `config-inited`. Left to `apidoc.command`, because it needs the file system or holds only for the tool: the **project root** and the output folder are required, the output folder is not a file, and the template folder exists. The two values of `matlab_apidoc_group` are written here and are also what `apidoc.pages` accepts; a test keeps them equal.

| Setting                     | Default       | Types             | Check                                    |
| --------------------------- | ------------- | ----------------- | ---------------------------------------- |
| `matlab_apidoc_output_dir`  | `None`        | `str`, `NoneType` | exact type                               |
| `matlab_apidoc_separate`    | `False`       | `bool`            | exact type                               |
| `matlab_apidoc_maxdepth`    | `4`           | `int`             | exact type; 1 or more, or -1             |
| `matlab_apidoc_tocfile`     | `"index"`     | `str`             | exact type; not empty, no `/` and no `\` |
| `matlab_apidoc_templatedir` | `None`        | `str`, `NoneType` | exact type                               |
| `matlab_apidoc_remove_old`  | `True`        | `bool`            | exact type                               |
| `matlab_apidoc_group`       | `"namespace"` | `str`             | exact type; `"namespace"` or `"folder"`  |
| `matlab_apidoc_page_size`   | `100`         | `int`             | exact type; 1 or more                    |
| `matlab_apidoc_private`     | `False`       | `bool`            | exact type                               |

"Exact type" means `type(value)` is one of the row's types, so `0`, `1` and `"yes"` are no `bool` and `True` is no `int`. Sphinx turns `-D name=0` and `-D name=1` into `False` and `True` for a row whose type is `bool`.

The file types of 1.0 bring no row. The made-up file type of the test suite brings one.

### Registering and checking

```python
def register(
    add: Callable[[str, object, Literal["env", "html", ""], tuple[type, ...]], None],
    table: Table,
) -> None: ...
```

Calls `add(name, default, rebuild, types)` for every row, each with a deep copy of its default. `rebuild` is typed as the three texts, not `str`: Sphinx types the parameter of `add_config_value` as the texts it knows, so a `Callable` that took any `str` would not accept it. `add` is `app.add_config_value` in a build and the `add` method of the `Config` that `command.read_conf` made in a tool.

```python
def check_names(config: Config, table: Table) -> None: ...
```

Raises `ConfigError` for a name that starts with `matlab_` and is no row of the table: first for the unknown names, all in one error, then for the removed ones. It looks at the names of `conf.py`, the names an extension loaded earlier set on the `Config` object, and the names given with `-D`. Every run calls it. A name is refused whatever its value; on `big-update` a removed name set to `None` passed, because removed names were registered values there, which is also why the hint could name one (CHF-02).

```python
def check_start(
    config: Config, table: Table, runs: frozenset[Run] = frozenset({Run.PAGES})
) -> tuple[ProjectWarning, ...]: ...


def check_builder(
    config: Config, table: Table, runs: frozenset[Run]
) -> tuple[ProjectWarning, ...]: ...
```

`check_start` checks the rows that are not `at_builder`, `check_builder` those that are, each in table order. For a bad value of a row that one of `runs` uses, they raise `ConfigError` with the text of the row's check. For a bad value that no run in `runs` uses, they return one `mat.config` warning. In a build (`PAGES` in `runs`), a value that no run in `runs` uses and whose type Sphinx's own check (`check_confval_types`) warns about gets no warning from here. A tool calls both with its own run.

```python
def bad_value(
    table: Table, name: str, message: str, runs: frozenset[Run]
) -> ProjectWarning: ...
```

For a check that a tool keeps: raises `ConfigError(message)` when one of `runs` uses the row `name`, and returns the same `mat.config` warning as above when none does.

```python
def project_settings(
    config: Config, folder: Path, file_types: FileTypes
) -> ProjectSettings: ...
```

The settings of the **project**, from a config whose values passed `check_start`. `folder` is the Sphinx source folder; for a tool it is the folder of `conf.py`. It raises `ConfigError` for source settings that do not fit each other or the files. It writes nothing and gives equal results for equal inputs, so the `config-inited` callback calls it for its errors and `domain` calls it again for the value. What the `walk.ProjectSettings` it returns holds:

- `root`: the absolute project root. A relative `matlab_src_code_project_root` is relative to `folder`; the path is normalized and links are not resolved. `None` when the setting is `None`: then no file is indexed, and hand-written directives still work.
- `include`, `exclude`: the patterns as `walk.normalize_pattern` returns them, as tuples.
- `sidecar_suffixes`: the configured suffixes, each once, in the order of `walk.SIDECAR_SUFFIXES`.
- `source_folder`: `folder`.
- `encoding`: `matlab_src_encoding` as written; `None` when none is configured.
- `version`: the `MatlabVersion` of `matlab_version`.
- `own`: `(name, value)` for every `Setting` of the file types, in table order. A `list` is stored as a `tuple`, also a list inside a list or a tuple, so the values compare and pickle the same whether `conf.py` wrote a list or a tuple. Only an exact `list` or `tuple` is converted: a subclass of either, a dict with what it holds, and a list met again inside itself are kept as given.
- `read_settings(file_type) -> ReadSettings`: `encoding`, `version` and the pairs of `own` for that file type's settings.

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
- `project_settings` returns a value that compares by value and can be pickled, and that holds no list but those kept as given: inside a subclass of `list` or `tuple`, inside a dict, or a list met again inside itself.
- The module names no file type and no extension of one, and imports no tool.
- Nothing here is recursive: nested lists are converted with an explicit stack.

## Errors and warnings

A `ConfigError` stops `sphinx-build` with exit status 2. Sphinx 8.0 and 8.1 print it in two lines, `Configuration error:` and the message. Sphinx 8.2 and later (the suite runs 9.2) print it inside the report they print for every error that stops a build, their own config errors included; the message is the last line of the Traceback section. That is kept and documented (CHF-01, wontfix). There is no clean way around it: a callback that printed the message and exited itself would bypass Sphinx's error handling. `scmd` prints `<command>: error: <message>` and exits with 2 (`command`).

Names, from `check_names`. `<hint>` is empty when no row and no removed name is close to the unknown name (`difflib.get_close_matches`, one match).

| Condition                                                                              | Type                     | Message                                                                                                                                                                                   |
| -------------------------------------------------------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| unknown names, sorted                                                                  | `ConfigError`            | `<name> is not a configuration value<hint>; <name> is not a configuration value<hint>. Correct or delete these names in conf.py (a helper variable must not start with matlab_).`         |
| the closest name is a row                                                              |                          | `<hint>` is ` (did you mean <row>?)`                                                                                                                                                      |
| the closest name is removed and has a replacement (CHF-02)                             |                          | `<hint>` is ` (did you mean <replacement>, which replaces <removed>?)`                                                                                                                    |
| the closest name is removed and has none (CHF-02)                                      |                          | `<hint>` is ` (<removed> was removed: <advice>)`                                                                                                                                          |
| removed names, in the order of `REMOVED`                                               | `ConfigError`            | `<name> was removed: <advice>.` for each, joined with a space, then ` Remove it from conf.py.`, or ` Remove them from conf.py.` for several                                               |
| a name given with `-D` (CHF-03)                                                        |                          | the name is written `-D <name>`; the last sentence is then `Correct or delete these names (a helper variable in conf.py must not start with matlab_).`, or `Remove it.` or `Remove them.` |
| `table`: a file type's setting has the name of a core or tool row or of a removed name | `filetype.FileTypeError` | `<FileType>: the setting '<name>' is taken by the package.`                                                                                                                               |

A dotted name given with `-D`, such as `-D matlab_foo.bar=1`, is reported as the `conf.py` name `matlab_foo`, without `-D`: Sphinx's `Config.__init__` moves a dotted override into the values of `conf.py` before the extension sees it.

Values, from the rows' checks. Each is a `ConfigError` in a run that uses the row.

| Rows                               | Condition                                 | Message                                                                                                                                                                                                                                                                     |
| ---------------------------------- | ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| exact type                         | another type                              | `<name> must be <types>, not <repr>.` with the type names joined by the word `or` and `None` for `NoneType`                                                                                                                                                                 |
| `matlab_src_code_project_root`     | no `str` and not `None`                   | `<name> must be a str or None, not <repr>.`                                                                                                                                                                                                                                 |
| patterns                           | a `str`, or no list or tuple              | `<name> must be a list of glob patterns.`                                                                                                                                                                                                                                   |
| patterns, `matlab_api_check_files` | `walk.normalize_pattern` refuses an entry | `<name>: ` and its message: `<repr> is not a glob pattern.`, `<repr> must use '/' as the separator.`, `<repr> must be relative to matlab_src_code_project_root.`, `<repr> leaves matlab_src_code_project_root.`, `<repr> names nothing below matlab_src_code_project_root.` |
| `matlab_src_sidecar_suffixes`      | a `str`, or no list or tuple              | `<name> must be a list of suffixes such as ['.md'].`                                                                                                                                                                                                                        |
|                                    | another suffix                            | `<name>: <repr> is not a sidecar suffix; use '.md', '.rst'.`                                                                                                                                                                                                                |
| `matlab_src_encoding`              | no text codec Python knows, or no `str`   | `<name> <repr> is not a known text encoding.`                                                                                                                                                                                                                               |
| `matlab_version`                   | `MatlabVersion.parse` raises              | `<name> ` and its message: `must look like 'R2026a' or 'R2025b'; got <repr>.`, `<version> is older than the oldest supported release R2024a.`                                                                                                                               |
| `matlab_auto_link`                 | another value                             | `<name> must be None, 'basic' or 'all', not <repr>.`                                                                                                                                                                                                                        |
| `matlab_external_names`            | a `str`, or no list or tuple              | `<name> must be a list, not <repr>.`                                                                                                                                                                                                                                        |
|                                    | an entry that is no `str`                 | `<name>: <repr> must be a str.`                                                                                                                                                                                                                                             |
|                                    | an entry that does not compile            | `<name>: <repr> is not a regular expression (<re.error>).`                                                                                                                                                                                                                  |
| `matlab_api_check_rules`           | no `dict`                                 | `<name> must be a dict of rule -> severity.`                                                                                                                                                                                                                                |
| `matlab_api_check_section_labels`  | no `dict`                                 | `<name> must be a dict of section -> labels.`                                                                                                                                                                                                                               |
| `matlab_api_check_files`           | not `None`, a list, a tuple or a `str`    | `<name> must be None, a list of paths or glob patterns, or a string of them separated by commas.`                                                                                                                                                                           |
| `matlab_api_check_files_from`      | not `None` and no `str`, or empty         | `<name> must be None or the path of a file.`                                                                                                                                                                                                                                |
| `matlab_apidoc_maxdepth`           | less than 1 and not -1                    | `<name> must be 1 or more, or -1 for no limit, not <value>.`                                                                                                                                                                                                                |
| `matlab_apidoc_page_size`          | less than 1                               | `<name> must be 1 or more, not <value>.`                                                                                                                                                                                                                                    |
| `matlab_apidoc_tocfile`            | empty, or with `/` or `\`                 | `<name> <repr> must be a file name.`                                                                                                                                                                                                                                        |
| `matlab_apidoc_group`              | another value                             | `<name> must be 'namespace' or 'folder', not <repr>.`                                                                                                                                                                                                                       |
| a file type's row                  | a type that is not in `Setting.types`     | `<name> must be <types>, not <repr>.`                                                                                                                                                                                                                                       |
|                                    | `Setting.check` returns a message         | `<name>: <message>`                                                                                                                                                                                                                                                         |

Settings that do not fit each other or the files, from `project_settings`, in this order. Each is a `ConfigError`. Paths are printed with `/` on every system; on `big-update` the root was printed as Python's `repr` of the system's path.

| Condition                                                                                                               | Message                                                                                                                                                             |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| no project root, and the include patterns are not the default, or the exclude patterns are neither the default nor `[]` | `matlab_src_include_patterns and matlab_src_exclude_patterns need matlab_src_code_project_root.`                                                                    |
| no project root, and sidecar suffixes are set                                                                           | `matlab_src_sidecar_suffixes needs matlab_src_code_project_root.`                                                                                                   |
| the project root is no folder                                                                                           | `matlab_src_code_project_root '<absolute path>' is not a folder. Set it to the folder of the MATLAB code; a relative path is relative to the Sphinx source folder.` |
| a folder that an include pattern names without a wildcard resolves, through a link, to a place outside the project root | `matlab_src_include_patterns: <folder> resolves to <resolved path>, outside matlab_src_code_project_root.`                                                          |
| sidecar suffixes are set and the project root is the Sphinx source folder                                               | `matlab_src_sidecar_suffixes needs matlab_src_code_project_root to differ from the Sphinx source folder.`                                                           |

That `".md"` needs `myst_parser` among the loaded extensions is checked by `sidecars`, which has the application. The warning for `inherited-members` in `autodoc_default_options` is not this module's either: it needs the name of a documenter's option.

Warnings, returned as `ProjectWarning("config", message)` without a path and a line, so they have no location. The caller gives them to `reporting`: the callbacks in a build, the command in a tool.

| Condition                                       | Subtype      | Message                                                             |
| ----------------------------------------------- | ------------ | ------------------------------------------------------------------- |
| a bad value of a row that no run in `runs` uses | `mat.config` | `<the error's text> It is used only by <users>; <this> ignores it.` |

`<users>` names the row's runs, joined with the word `and`, in this order: `sphinx-build`, `HTML builds`, `the matlab-api-check builder`, `scmd apidoc`. `<this>` is `scmd apidoc` when `APIDOC` is in `runs`, else `this build`.

## Scenarios

| Scenario             | What it shows of this module                                                                                                                                                                                                                                                                                             | Status                                                                                                                                                                                                                                                                                                    |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CONFIG-01         | Unknown `matlab_*` names in `conf.py` give one `ConfigError` that names each, with a hint.                                                                                                                                                                                                                               | Changes with CHF-02 (ready): the hint for `matlab_srcdir` names `matlab_src_code_project_root`, not the removed `matlab_src_dir`. Changes with CHF-03 (ready): the same name given with `-D` is this error too, after Sphinx's own warning, with exit status 2. The crash report stays (CHF-01, wontfix). |
| CH-CONFIG-02, 03, 04 | A removed name is a `ConfigError` with its advice, whatever its value (`False` in 03).                                                                                                                                                                                                                                   | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-05         | `"yes"` and `0` are no `bool`; a `str` is no list of patterns. `-D name=yes` is Sphinx's own error, which the row's `bool` type brings.                                                                                                                                                                                  | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-06         | The checks of `matlab_auto_link` and `matlab_version`, with `naming`'s two texts after the setting's name.                                                                                                                                                                                                               | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-07         | A project root that is no folder is an error with its absolute path; a relative root is relative to the Sphinx source folder, not to the working folder.                                                                                                                                                                 | Stays (CHF-01, wontfix).                                                                                                                                                                                                                                                                                  |
| CH-CONFIG-08         | No project root is no error: `ProjectSettings.root` is `None` and nothing is indexed.                                                                                                                                                                                                                                    | Changes with CHF-04 (ready): `mat.not_found` says that the project root is unset. The text is the documenters'; they read `root` from the project settings.                                                                                                                                               |
| CH-CONFIG-09         | The include and exclude patterns reach the walk normalized, as tuples.                                                                                                                                                                                                                                                   | As pinned. CHF-05 (ready) changes a warning of the roles, not this module.                                                                                                                                                                                                                                |
| CH-CONFIG-10         | An HTML build with bad values it does not use: one `mat.config` warning at `config-inited` for `matlab_apidoc_maxdepth`, Sphinx's own type warning and none from here for a `str` page size, and one `mat.config` warning at `builder-inited` for the unknown rule, which `api_check.builder` words through `bad_value`. | As pinned. It passes with PR 16, which brings the rule names.                                                                                                                                                                                                                                             |
| CH-CONFIG-11         | An unknown codec is a `ConfigError`; `None` and `"latin-1"` reach `ReadSettings.encoding` as they are.                                                                                                                                                                                                                   | Stays (CHF-01 and CHF-06, wontfix).                                                                                                                                                                                                                                                                       |
| CH-APIDOC-07         | `scmd apidoc` stops for a bad value it uses, for unknown and removed names, and gives one `mat.config` warning (`scmd apidoc ignores it`) for a bad value that only the build uses.                                                                                                                                      | As pinned. The case without an output folder is `apidoc.command`'s.                                                                                                                                                                                                                                       |
| CH-APIDOC-02, 05, 06 | The `matlab_apidoc_*` rows: `scmd apidoc` reads the values and their defaults from `conf.py` through the table.                                                                                                                                                                                                          | As pinned.                                                                                                                                                                                                                                                                                                |
| CH-APICHECK-02, 03   | The `matlab_api_check_*` rows: a `dict` of rules, lists of patterns, `matlab_api_check_files` as a `str` from `-D`, and `-D matlab_api_check_ignore_unmatched=1` as `True`.                                                                                                                                              | As pinned. CHF-42 (ready) changes the findings, not this module.                                                                                                                                                                                                                                          |

No scenario covers a file type's row, a removed name given with `-D`, the error of `check_builder` in a builder that uses the value, the settings that do not fit each other, a link that leaves the project root, the conversion of lists to tuples, or the two-line form of Sphinx 8.0 and 8.1. Unit tests cover them: a table of values with the expected text for each run and the made-up file type of the test suite for the rows a file type brings. For the two-line form, `test_config_inited_stops_the_build` shows that the `ConfigError` reaches Sphinx as itself; no test pins Sphinx's own printing. A table of `runs_of` holds every builder Sphinx 8.0 and 9.x register, with `html_file_suffix` unset, `.htm`, `""` and `.fjson`: of the builders whose `format` is `html`, `json`, `pickle`, `websupport` and the EPUB builders are never an HTML run and the others always; a builder of another format (`latex`, `text`, `man`, `linkcheck` and the rest) never is (finding 2 of the agent review of #380, fourth and fifth rounds). A test double gives `out_suffix` on its class.
