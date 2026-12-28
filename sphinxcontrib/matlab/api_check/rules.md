# `api_check.rules`

## Purpose

`rules` decides what the **API check** checks, what each finding says, how the two reports read, and when the check fails. The check's builder walks the project, parses the files, reads the pages and writes the reports. It holds no rule and words no finding.

The module hides:

- the rule names and their severities, and the section labels;
- which objects count as public;
- the words and the order of the reports;
- the exit rule.

It checks parsed **objects** by their object class, and **sidecar docs** by what the builder found out about them. It reads no file and no config table, and gives nothing to a logger.

## Layer and imports

Layer 15, in the package `api_check`, below `api_check.builder` (the contract "api_check: the builder over the rules", which arrives with the builder).

- Imports: `help_text`, `model`, `naming`, `walk` (the type `MissingFolder`); also only the standard library (`re`, `json`, `collections.abc`, `dataclasses`, `enum`, `pathlib`, `types`, `typing`).
- Imports no Sphinx and no docutils (the contract "The project model does not import Sphinx or docutils").
- Called by: `api_check.builder` (everything below); `quickstart.command` (`RULES`, for the `conf.py` it writes).
- Calls at run time what it does not import: `ignored`, a callable the builder passes in. It tells whether a `matlab_api_check_ignore_patterns` pattern matches the text of a **path reference**.

## Public interface

The builder uses the module in four steps. Each step returns data, and the module keeps no state between them.

1. **Config.** `config_messages(config)` says what is wrong with two values, beyond what the config table checks. `settings(config)` gives the rules in effect.
2. **One file.** `before_parse(target, ignored)` gives the **outcome** of a file that is not checked, or `None`. After `None`, the builder parses the file and calls `check_file`.
3. **One sidecar doc.** `check_sidecar(sidecar, settings, ignored)` gives its outcome.
4. **The report.** `report(settings, object_types, outcomes, selection)` puts all outcomes together, in any order. The builder adds the listed folders that do not exist. The `Report` says whether the check `failed` and gives the text and JSON reports.

The check fails when a finding is an error, when an entry of the file selection matched nothing (unless `matlab_api_check_ignore_unmatched` is true), when a selected file or any folder could not be read, when a selected file is not parsed, or when a folder of `matlab_src_search_path` or `matlab_src_off_path_folders` does not exist. It does not depend on `-W`.

### Rules, severities and sections

```python
RULES: tuple[str, ...]
SEVERITIES: tuple[str, ...]  # ("error", "warning", "ignore")
DEFAULT_SEVERITIES: Mapping[str, str]
SECTIONS: tuple[str, ...]  # ("inputs", "outputs", "name-value", "example")
BUILTIN_LABELS: str  # "<built-in>"
SUBTYPE: str  # "api_check"
```

`RULES` holds the rule names in report order. Every rule takes every severity:

- `error`: a finding is reported as an error, and the check fails.
- `warning`: a finding is reported as a warning, and does not fail the check.
- `ignore`: the rule gives no finding. Its objects are still counted as checked.

| Rule                   | Default | Checked on                                                    | Passes when                                                                                                            |
| ---------------------- | ------- | ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `description`          | error   | `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject` | `help_text.summary` of its help text is not empty                                                                      |
| `method-description`   | error   | `Method`                                                      | the same                                                                                                               |
| `property-description` | warning | `Property`                                                    | its help text is not empty                                                                                             |
| `event-description`    | warning | `Event`                                                       | its help text is not empty                                                                                             |
| `inputs`               | error   | `FunctionObject`, `Method`                                    | it has no inputs, or the help text has an inputs section, or every input has a comment                                 |
| `outputs`              | error   | `FunctionObject`, `Method`                                    | the same for the outputs and the outputs section                                                                       |
| `name-value`           | error   | `FunctionObject`, `Method`                                    | the same for the name-value arguments and the name-value section                                                       |
| `example`              | warning | `FunctionObject`, `ClassObject`, `ScriptObject`               | the help text has an example section, or a line `.. rubric::` followed by `Example`, `Examples` or `Usage` in any case |
| `method-example`       | warning | `Method`, except a constructor                                | the same                                                                                                               |
| `sidecar-documented`   | error   | a sidecar doc                                                 | a `mat:autosidecar` renders it on a page that is the root document, that a toctree includes, or that is an orphan      |
| `sidecar-links`        | error   | a sidecar doc                                                 | the builder found no missing link target and no missing image in it                                                    |

**Arguments** are read from `model.Signature`:

- A **name-value argument** is a field of an input (`Argument.fields`), named as written (`opts.Mode`).
- The **inputs** are the other entries of `inputs` whose name is not `~`. `varargin` counts.
- The **outputs** are all of `outputs`. `varargout` counts.
- A method that is neither static nor a constructor has its object as the first input, which is left out.
- A constructor has no outputs to check.
- An argument has a **comment** when `Argument.help_text` is not empty.

**Sections.** A help text has a section when `help_text.has_section(text, labels, names)` says so. `labels` are the regular expressions of the section in effect. `names` are the lower-case names of all inputs and outputs of the object, and empty for the example section. A space in a label below stands for any run of white space.

| Section      | Built-in labels                                                                                                                                                                                                                     |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `inputs`     | `inputs?(?:\(s\))?`, `input (?:arguments?\|parameters?)`, `arguments?`, `param(?:eter)?s?`, `required (?:inputs?\|arguments?)`, `optional (?:inputs?\|arguments?\|parameters?)`, `input arguments? \(name[-/\s]?value arguments?\)` |
| `outputs`    | `outputs?(?:\(s\))?`, `output (?:arguments?\|parameters?)`, `returns?`, `return (?:values?\|arguments?)`                                                                                                                            |
| `name-value` | `options?`, `optional (?:inputs?\|arguments?\|parameters?)`, `(?:optional )?name[-/\s]?value (?:arguments?\|pairs?\|pair arguments?\|parameters?\|options?)`, `input arguments? \(name[-/\s]?value arguments?\)`                    |
| `example`    | `examples?(?:\(s\))?(?: \d+)?`, `usage`, `example usage`, `usage examples?(?:\(s\))?`                                                                                                                                               |

### The config

```python
@dataclass(frozen=True)
class ConfigMessage:
    setting: str
    message: str


def config_messages(config: object) -> tuple[ConfigMessage, ...]: ...
```

`config` is Sphinx's `Config` or any object with the attributes `matlab_api_check_rules` and `matlab_api_check_section_labels`. `config_messages` says what is wrong with the two values, beyond what the config table checks:

- At most one message for each setting, the first problem found, `matlab_api_check_rules` first.
- A value that is no `dict` gives no message: the table has reported it.

The builder gives each message to `config.bad_value(table, m.setting, m.message, runs)` at `builder-inited`, in every build. So the API check stops, and any other build gets one `mat.config` warning.

```python
@dataclass(frozen=True)
class Settings:
    severities: tuple[tuple[str, str], ...]
    labels: tuple[tuple[str, tuple[str, ...]], ...]
    headings: tuple[tuple[str, str | None], ...]

    def severity(self, rule: str) -> str: ...


def settings(config: object) -> Settings: ...
```

`settings` gives the rules as one check applies them. It raises `ValueError` when `config_messages(config)` is not empty.

- `severities`: every rule of `RULES`, in that order, with `DEFAULT_SEVERITIES` overridden by `matlab_api_check_rules`.
- `labels`: every section of `SECTIONS` with the regular expressions in effect.
- `headings`: for each section, the heading a finding suggests (CHF-42).

`matlab_api_check_section_labels` sets the labels and headings of each section it names. A section it does not name keeps its built-in labels.

- A named section has exactly the labels given. Each is lower-cased, its runs of white space become one, and it matches as plain text.
- The entry `BUILTIN_LABELS`, in any case, adds the built-in ones.
- `[]` gives no label, so no heading starts the section.

The heading a finding suggests is `Inputs:`, `Outputs:`, `Name-Value Arguments:` or `Example:` when the built-in labels are in effect: the section is not named, or its list has `BUILTIN_LABELS`. Otherwise it is the first configured label other than `BUILTIN_LABELS`, as written with one space between its words, and a colon. It is `None` for a section without labels.

For example, `{"inputs": ["Eingaben"]}` accepts `Eingaben:` and no longer `Inputs:`, and suggests `Eingaben:`. `{"inputs": ["<built-in>", "Eingaben"]}` accepts both and suggests `Inputs:`. `{"inputs": []}` accepts no label and suggests none. A `.. rubric:: Example` line still passes the example rules then.

### What the builder gives

```python
@dataclass(frozen=True)
class Target:
    reference: PathReference
    path: Path
    object_type: ObjectType | None = None
    matlab_name: str | None = None
    member_separator: str = ""
    listed: bool = True
    callable: bool = True
    unreadable: bool = False
    selected: bool = True
```

`Target` is one project file, from its record in the index: its reference, absolute path, **classification** (`None` for none), **MATLAB name**, member separator, and the record's `listed`, `callable` and `unreadable`. `selected` is false when `matlab_api_check_files` or `matlab_api_check_files_from` is set and no entry selects the file. Whether an entry selects a file is the builder's to decide.

```python
@dataclass(frozen=True)
class SidecarPage:
    name: str
    root: bool = False
    in_toctree: bool = False
    orphan: bool = False


@dataclass(frozen=True)
class MissingTarget:
    image: bool
    target: str
    path: Path
    line: int | None = None


@dataclass(frozen=True)
class Sidecar:
    reference: PathReference
    path: Path
    pages: tuple[SidecarPage, ...] = ()
    missing: tuple[MissingTarget, ...] = ()
    selected: bool = True
```

`Sidecar` is one sidecar doc.

- `pages`: the pages on which a `mat:autosidecar` rendered it, each with three facts of the environment: it is the root document, a toctree includes it, its metadata says `orphan`.
- `missing`: the relative links, downloads and images in it whose file does not exist, found when it was rendered. `image` tells an image from a link, `target` is the target as written, and `path` and `line` are the file the target is written in and its line there. That file is the sidecar doc or a file it includes (E2E-F5). This module does not look for a target itself.

```python
class Why(Enum):
    NO_ROOT = "matlab_src_code_project_root is not set"
    NO_MATCH = "no indexed file matches it"
    FOLDER = "it is a folder; end it with '/' to select the files below it"
    NOT_INDEXED = "the project does not index it (excluded, not a MATLAB file or sidecar doc, or another letter case)"
    MISSING = "no such file below the project root"


@dataclass(frozen=True)
class Unmatched:
    entry: str
    why: Why

    def message(self) -> str: ...


@dataclass(frozen=True)
class Selection:
    entries: tuple[str, ...]
    unmatched: tuple[Unmatched, ...] = ()
    ignore_unmatched: bool = False
```

`Selection` is the selection of files, when one is set: the normalized entries without duplicates, the entries that selected no file or sidecar doc, each with the reason, and the value of `matlab_api_check_ignore_unmatched`.

The builder looks at the disk and picks the first `Why` that holds, in this order:

1. no **project root**;
2. the entry has a wildcard (`*`, `?`, `[`) or ends in `/`;
3. it is a folder;
4. it exists;
5. it does not.

The value of a `Why` is the reason as the reports print it. `message()` is `selection entry <repr of entry> matches no indexed file or sidecar doc: <reason>`, for the builder's log.

### The checks

```python
IGNORED: str  # "ignored"
HIDDEN: str  # "hidden"
UNREADABLE: str  # "unreadable"
NOT_PARSED: str  # "not_parsed"
NOT_SELECTED: str  # "not_selected"


@dataclass(frozen=True)
class Finding:
    reference: PathReference
    matlab_name: str | None
    object_type: str
    rule: str
    severity: str  # "error" or "warning"
    message: str
    path: Path
    line: int | None = None

    def text(self) -> str: ...
    def warning(self) -> ProjectWarning: ...


@dataclass(frozen=True)
class Unchecked:
    reference: PathReference
    path: Path
    reason: str  # UNREADABLE or NOT_PARSED

    def message(self) -> str: ...
    def text(self) -> str: ...
    def warning(self) -> ProjectWarning: ...


@dataclass(frozen=True)
class Outcome:
    findings: tuple[Finding, ...] = ()
    checked: tuple[tuple[str, int], ...] = ()
    not_checked: tuple[tuple[str, int], ...] = ()
    without_rules: ObjectType | None = None
    file: bool = True
    unchecked: Unchecked | None = None


def unreadable_folder(reference: PathReference, path: Path) -> Outcome: ...
```

A `Finding` is one thing a rule found. `text()` is `<reference> (<MATLAB name>): <message> [<rule>]`, without the parentheses when there is no MATLAB name. `warning()` is `ProjectWarning(SUBTYPE, text(), path, line)`. The builder gives it to `reporting.warn`, with `error=True` when `severity` is `"error"`.

An `Outcome` is what one file or sidecar doc adds to the report: its findings, the objects counted as checked by column, those not checked by reason, and the object type of a file whose object class has no rules. `file` is false for what is not a file of the `Selected:` line. `unchecked` is set for a file or folder that fails the check without a finding: one counted as `UNREADABLE` or `NOT_PARSED`. `unreadable_folder(reference, path)` is the outcome of a folder that could not be read: one `UNREADABLE`, `file` false, and its `Unchecked` (CHF-44). The builder adds it once for each such folder record, whatever the selection and the ignore patterns.

`Unchecked.message()` is `<reference>: cannot be read, so it is not checked [unreadable]`, or `is not parsed` and `[not_parsed]`. `Unchecked.text()` is the line of the text report, `<path>: error: <message>`, with `/` in the path on every system. `Unchecked.warning()` is a `ProjectWarning` of the subtype `SUBTYPE` with that message and the path, and no line; the builder logs it as an error, so the log of a check that fails without a finding names its reason.

**Object types and columns.** `Finding.object_type` is the name of the object type of what the finding is about, and the counts of **Checked** have a column for each:

- a file's object: the name of its object type (`function`, `class`, `script`, `application`), and its column;
- a `Method`: the name of its object type, `method` or `staticmethod`. Both are counted in the column `method`;
- a `Property`: `attribute`, the name of `model.ATTRIBUTE`, which also covers enumeration members. They are not checked, so the column `attribute` counts properties only, and the text report says "properties";
- an `Event`: `event`;
- a sidecar doc: `sidecar`.

#### `before_parse`

```python
def before_parse(target: Target, ignored: Callable[[str], bool]) -> Outcome | None: ...
```

Decides, without the parsed object, whether a file is checked. The first of these that holds gives the outcome. `None` means the builder parses the file and calls `check_file`.

1. `target.selected` is false: one `NOT_SELECTED`.
2. `ignored(str(target.reference))`: one `IGNORED`. The ignore patterns come before the reasons that fail the check, so they are the way out for a file that cannot be read or parsed.
3. `target.unreadable`: one `UNREADABLE`, with its `Unchecked`.
4. The file has a classification, and is not `listed` (`Contents.m` and the other files MATLAB reads by name) or not **callable** (`bad-name.m`): one `HIDDEN`. No folder listing shows such a file.
5. The file has no classification: one `NOT_PARSED`, with its `Unchecked`.
6. The object class of its object type is none of `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject`, nor derived from one: `without_rules` is the object type.

Callable files in a **private folder** are checked like any other.

#### `check_file`

```python
def check_file(
    target: Target,
    object: Object,
    warnings: Sequence[ProjectWarning],
    settings: Settings,
    ignored: Callable[[str], bool],
    owner: ClassObject | None = None,
    *,
    unreadable: bool,
) -> Outcome: ...
```

Checks a parsed file. `object`, `warnings` and `unreadable` are those of `objects.ObjectStore.get(target.reference)`. `owner` is given for a method file of a **class folder** (the record's `method_of`): it is the object of that class file.

`unreadable` true gives one `UNREADABLE` with its `Unchecked`, and nothing else: the file could be read when it was indexed, but not when it was parsed (CHF-44). Else a warning of the subtype `parse_error` whose `path` is `target.path` gives one `NOT_PARSED` with its `Unchecked`, and nothing else; a damaged `.mlapp` is one. Otherwise:

| The file            | Rules                                                            | Line                             |
| ------------------- | ---------------------------------------------------------------- | -------------------------------- |
| a method of `owner` | those of a method                                                | the method's                     |
| a `FunctionObject`  | `description`, `example`, then `inputs`, `outputs`, `name-value` | `object.line`                    |
| a `ClassObject`     | `description`, `example`, then its members                       | `object.line`; members at theirs |
| a `ScriptObject`    | `description`, `example`                                         | 1                                |
| a `FileObject`      | `description`                                                    | `object.line`, may be `None`     |

- **A method file.** The method is the `Method` among `owner.members` whose `file` is `target.reference`. A file that no method of `owner` has is checked by its own object class, like any file: `objects` puts three kinds of method file into no class, such as one whose key a method of the `classdef` file already has. Beside a property of its name the method is one of the class, and both are checked. A method is checked when `model.access` says it is public and the class is not `Hidden`; otherwise the outcome is empty. Its findings carry the file's own reference, MATLAB name and path, and the method's line.
- **A class with `Hidden` true:** one `HIDDEN`. Its members are neither checked nor counted.

**Members** are the properties, then the events, then the methods, each in the order of `members`:

- Left out and not counted: a member for which `model.access(member).public` is false; a `Method` with a `file` (it is checked through its own file); a `Method` whose attribute `Abstract` is true; an `EnumerationMember`.
- A member whose reference `ignored` matches gives one `IGNORED`.
- A member's reference is `target.reference.with_member(key, target.member_separator)`. Its MATLAB name is `naming.member_name` of the class's name and the key, or `None` when the class has none.
- A `Property` has `property-description`, an `Event` `event-description`. A `Method` has `method-description`, `method-example` unless it is the constructor, then `inputs`, `outputs`, `name-value`.
- All are at the member's `line`, in the class file.
- The constructor is the method whose key is the stem of the class file. A method is static when its object type is `model.STATIC_METHOD`.

Every object whose rules are applied is counted once as checked, whatever its findings and the severities.

#### `check_sidecar`

```python
def check_sidecar(
    sidecar: Sidecar, settings: Settings, ignored: Callable[[str], bool]
) -> Outcome: ...
```

A sidecar doc that is not selected gives one `NOT_SELECTED`. One whose reference `ignored` matches gives one `IGNORED`. Any other is counted as checked.

- `sidecar-documented` gives one finding, without a line, when `pages` is empty or when no page is the root, in a toctree or an orphan.
- `sidecar-links` gives one finding for each different `MissingTarget`, at its `path` and `line`. They are ordered by line (none first), links before images, then target, then path.

So a sidecar doc that no page renders gets only the first rule's finding.

### The report

```python
REPORT_TXT: str  # "api-check.txt"
REPORT_JSON: str  # "api-check.json"


@dataclass(frozen=True)
class Report:
    findings: tuple[Finding, ...]
    errors: int
    warnings: int
    failed: bool
    unmatched: tuple[Unmatched, ...]
    severities: tuple[tuple[str, str], ...]
    checked: tuple[tuple[str, str, int], ...]  # key, plural, count
    not_checked: tuple[tuple[str, str, int], ...]  # key, words, count
    selection: Selection | None = None
    selected: int = 0
    missing_folders: tuple[MissingFolder, ...] = ()
    unchecked: tuple[Unchecked, ...] = ()

    def text(self) -> str: ...
    def json(self) -> str: ...


def report(
    settings: Settings,
    object_types: Sequence[ObjectType],
    outcomes: Iterable[Outcome],
    selection: Selection | None = None,
    missing_folders: Sequence[MissingFolder] = (),
) -> Report: ...
```

`object_types` are those of the file types, `FileTypes.object_types()`. `outcomes` are one for each file of the index, one for each sidecar doc and one `unreadable_folder` for each folder that could not be read, in any order. `unchecked` holds the `Unchecked` of every outcome, ordered by the text of the reference.

**Order of the findings.** Those of files come first, ordered by the text of the reference of their file, then those of sidecar docs, ordered by the text of their reference. Texts compare by code point. The findings of one file or sidecar doc keep their order.

**The exit rule.** `failed` is a function of the report alone. It is true when:

- a finding has the severity `error`;
- an entry is unmatched and `ignore_unmatched` is false;
- something is counted as `UNREADABLE` (CHF-44) or `NOT_PARSED`: it was not checked, so it cannot pass. An ignore pattern for the file is the way out;
- or a listed folder does not exist. Its files would else leave the check without a word, for instance after a rename.

The builder sets the exit status 1 exactly when it is true.

**Checked** has these columns, each with a key and a plural:

1. `function`, `class`, `method`, `attribute`, `event`, `script`, from `model.FUNCTION`, `CLASS`, `METHOD`, `ATTRIBUTE`, `EVENT` and `SCRIPT` (key `name`, plural `plural`);
2. each object type of `object_types` that is none of `model`'s own and whose object class has rules, in that order (`application`, `apps`);
3. `model.SIDECAR` (`sidecar`, `sidecars`).

A column is there also with the count 0.

**Not checked** has `IGNORED`, `HIDDEN`, `UNREADABLE`, `NOT_PARSED`; then, for each object type of `object_types` with a `without_rules` outcome, its `name` as key and its `plural`, in the order of `object_types`; then `NOT_SELECTED`, only with a selection. In the text a reason is printed with a space for `_`.

`selected` is the number of outcomes with `file` true and without `NOT_SELECTED`; the total of the `Selected:` line adds those with it.

#### The text report

`text()` is the content of `REPORT_TXT`:

```text
<folder>: error: the folder does not exist [<setting>]
<path>: error: <reference>: cannot be read, so it is not checked [unreadable]
<path>: error: <reference>: is not parsed, so it is not checked [not_parsed]
<entry>: <error|ignored>: matches no indexed file or sidecar doc: <reason> [selection]
<path>:<line>: <severity>: <reference> (<MATLAB name>): <message> [<rule>]

The selection is empty: no file was selected.
Selected: <n> of <total> files by <n> entries, <n> matching no file (ignored)
Checked: <n> functions, <n> classes, <n> methods, <n> properties, <n> events, <n> scripts, <n> apps, <n> sidecars
Not checked: <n> ignored, <n> hidden, <n> unreadable, <n> not parsed, <n> not selected
Findings: <n> errors, <n> warnings
  <rule> (<severity in effect>): <n> errors, <n> warnings
```

- One line for each listed folder that does not exist, in the order of the settings.
- One line for each `Unchecked`, in the order of `unchecked`.
- One line for each unmatched entry, with `ignored` when `ignore_unmatched` is true.
- One line for each finding, without `:<line>` when it has none.
- Then an empty line when there was any line.
- The two selection lines are there only with a selection, the first only when it has no entry, and ` (ignored)` only when `ignore_unmatched` is true.
- The last line is repeated for every rule of `RULES`.
- The text ends with a line break.
- `<path>` is absolute, with `/` on every system. Every count is printed with the plural word, also 1.

#### The JSON report

`json()` is the content of `REPORT_JSON`: `json.dumps` with `indent=2` and a line break at the end. It holds no path, so it is the same on every system. Keys are in this order.

| Key                                  | Value                                                                                                           | Its keys come from                                                     |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `summary.rules`                      | rule to the severity in effect                                                                                  | `RULES`                                                                |
| `summary.checked`                    | column key to count                                                                                             | the columns above: `ObjectType.name`                                   |
| `summary.not_checked`                | reason to count                                                                                                 | the five constants; `ObjectType.name` for an object type without rules |
| `summary.findings`                   | rule to `{"error": n, "warning": n}`                                                                            | `RULES`                                                                |
| `summary.errors`, `summary.warnings` | the totals                                                                                                      |                                                                        |
| `summary.missing_folders`            | only when there is one: a list of `{"folder", "setting"}`                                                       | `walk.MissingFolder`                                                   |
| `summary.selection`                  | only with a selection: `entries`, `selected`, `unmatched` (a list of `{"entry", "reason"}`), `ignore_unmatched` | `Selection`                                                            |
| `findings`                           | a list of `{"reference", "name", "object_type", "rule", "severity", "line", "message"}`                         | `Finding`: `name` the MATLAB name or `null`, `line` a number or `null` |

`object_type` is one of `function`, `class`, `script`, `application`, `method`, `staticmethod`, `attribute`, `event` and `sidecar`. The JSON report holds no `Unchecked`: it counts them under `not_checked`. A file type whose object class has no rules adds a key to `not_checked`; no file type of 1.0 does. The keys and values freeze at 1.0.0.

## Invariants

- `DEFAULT_SEVERITIES` has exactly the names of `RULES`, and each value is in `SEVERITIES`. `Settings.severities` and both `findings` summaries have every rule, in the order of `RULES`.
- Rules are chosen by `isinstance` on the object classes of `model`, and for a file before its parse by `ObjectType.object_class`. No rule reads an object type's name or an extension, and the module names no file type.
- Every file of the index gives exactly one outcome, from `before_parse` or from `check_file`. `before_parse` returns `None` only for a file that is selected, readable, classified, listed, callable, not ignored and of an object class with rules, so the check asks for the object of no other file. The class of a method file is parsed for its declaration, with the other method files of its folder (`objects`).
- A finding's severity is `error` or `warning`, never `ignore`, and is `settings.severity(rule)`.
- `Report.errors` and `Report.warnings` are the numbers of findings of each severity, and equal the sums of `summary.findings`.
- `failed` depends on nothing but the report: not on `-W`, not on the order of the outcomes.
- `report` gives equal reports for the same outcomes in any order. `text()` and `json()` hold no backslash as a path separator and no time, and `json()` holds no absolute path.
- A summary and a description agree with the pages: a description is `help_text.summary`, a section is `help_text.has_section`. This module splits no help text into lines itself, except to find the `rubric` line.
- Whether a member is public is `model.access` alone, the same rule as the class documenter's and as `objects.inherited`'s.
- The messages of `config_messages` name their setting, and each is one line.
- Every dataclass here is frozen and compares by value. The module keeps no state, and nothing in it is recursive: members are one level deep.

## Errors and warnings

Exceptions. Each is a fault of the caller, not of a project.

| Condition                                                                                                                                                   | Type         | Message                                              |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------- |
| `settings` on a config with a message                                                                                                                       | `ValueError` | the first message                                    |
| `report`: an outcome counts under a key that is no column, names an object type that is not in `object_types`, or counts `NOT_SELECTED` without a selection | `ValueError` | `'<key>' is no object type of this check.`           |
| `report`: an object type without rules is named like a reason                                                                                               | `ValueError` | `The object type '<name>' has the name of a reason.` |

Config messages, as data. The builder passes each through `config.bad_value`, which raises `ConfigError` in the API check and returns a `mat.config` warning in any other build.

| Setting                           | Condition                                       | Message                                                                                                           |
| --------------------------------- | ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `matlab_api_check_rules`          | a key that is no rule                           | `matlab_api_check_rules: unknown rule <repr>; the rules are <RULES joined with ", ">.`                            |
|                                   | a value that is no severity                     | `matlab_api_check_rules: the severity of <repr of rule> must be error, warning, ignore, not <repr>.`              |
| `matlab_api_check_section_labels` | a key that is no section                        | `matlab_api_check_section_labels: unknown section <repr>; the sections are inputs, outputs, name-value, example.` |
|                                   | a value that is a `str`, or no list or tuple    | `matlab_api_check_section_labels[<repr of section>] must be a list of labels.`                                    |
|                                   | a label that is no `str`, is blank or has a `:` | `matlab_api_check_section_labels[<repr of section>]: <repr> is not a label (text without ':').`                   |

Findings, as `Finding`. The builder reports them with the subtype `mat.api_check`, as an error or a warning by severity, at `path` and `line`. A finding without a line has the file as its location (CHF-22).

| Rule                                        | Message                                                                                                                   |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `description`, `method-description`         | `has no description: its help is empty or starts with a blank line`                                                       |
| `property-description`, `event-description` | `has no description: no comment above, after or below it`                                                                 |
| `inputs`, `outputs`, `name-value`           | `has no <section> section in its help (such as "<heading>"), and these <what> have no arguments-block comment: <names>`   |
| the same, when the section has no label     | `has no arguments-block comment for these <what>: <names> (matlab_api_check_section_labels accepts no <section> section)` |
| `example`, `method-example`                 | `has no example section in its help (such as "<heading>")`                                                                |
| the same, when the section has no label     | `has no example section in its help (such as ".. rubric:: Example")`                                                      |
| `sidecar-documented`, no page               | `is not rendered by a mat:autosidecar directive`                                                                          |
| `sidecar-documented`, pages                 | `is rendered in <page names, sorted, joined with ", ">, which no toctree includes`                                        |
| `sidecar-links`, a link or download         | `links to a missing file: <target>`                                                                                       |
| `sidecar-links`, an image                   | `shows a missing image: <target>`                                                                                         |

`<section>` is the section's name, `<heading>` its heading in `Settings.headings`, `<what>` is `inputs`, `outputs` or `name-value arguments`, and `<names>` are the names without a comment, in declaration order, joined with `, `.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                      | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-APICHECK-01 | Both reports of the worked example: the findings in order, a method file reported by its own reference with the method's MATLAB name, a private-folder function checked, the counts with `1 apps` and `1 hidden`, the whole JSON. | Changes with K7: each finding of `api-check.json` has `object_type` in place of `kind`, and `summary.checked` the key `attribute` in place of `property`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-APICHECK-02 | Severities merged over the defaults (`ignore` gives no finding, no error left: `failed` is false); ignore patterns on files and on members; a member that is not public is not counted; an ignored class counts once.             | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-APICHECK-03 | The selection lines, the unmatched entries with their reasons, `ignored` with `matlab_api_check_ignore_unmatched`, an empty selection, and the section labels replaced or extended.                                               | Changes with CHF-42 (ready): with the labels of the scenario a finding suggests `"Beispiel:"` for the example section, and the name-value finding has the text for a section without a label. The other cases are as pinned. Changes with K7: each finding of `api-check.json` has `object_type` in place of `kind`, and `summary.checked` the key `attribute` in place of `property`.                                                                                                                                                                                                                                                        |
| CH-APICHECK-04 | Two `.mlapp` files counted as not parsed; a passing file.                                                                                                                                                                         | Changes with CHF-45 (ready): the file that is no zip has no classification, which is rule 5 of `before_parse`; the count is still 2. Changes with CHF-24 (ready): the invalid `classdef` file is a `ClassObject`, so it is counted under classes and gets the rules of a class. Changes with K7: each finding of `api-check.json` has `object_type` in place of `kind`, and `summary.checked` the key `attribute` in place of `property`. Changes with K4: the two apps fail the check (exit status 1) and each has a line in `api-check.txt`; with an ignore pattern for them (`ignored`) they are counted as ignored, and the check passes. |
| CH-APICHECK-05 | `failed` for error findings, for warning findings only and for none.                                                                                                                                                              | As pinned. `-W` and Sphinx's last lines are the builder's (CHF-43, wontfix).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| CH-APICHECK-06 | A file and a folder that cannot be read.                                                                                                                                                                                          | Changes with CHF-44 (ready): the folder is counted, so the report says `2 unreadable`, and `failed` is true: exit status 1. Changes with K7: each finding of `api-check.json` has `object_type` in place of `kind`, and `summary.checked` the key `attribute` in place of `property`. The file and the folder each have a line in `api-check.txt`. With an ignore pattern for the file, and no folder that cannot be read (`ignored`), the check passes.                                                                                                                                                                                      |
| CH-CONFIG-10   | The message for the unknown rule `nope`, which an HTML build prints as one `mat.config` warning.                                                                                                                                  | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-SIDECAR-08  | `sidecar-links`: four findings, links before images at one line.                                                                                                                                                                  | Changes with E2E-F5 (ready): the two findings from the included file have that file's path with its line.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-HELP-10     | No rule looks at the links and images of a help text: one `example` finding.                                                                                                                                                      | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-INCR-07     | The findings are the same whether the pages were read in this build or not.                                                                                                                                                       | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |

No CH-FTYPE scenario runs the API check. An app in it is shown by CH-APICHECK-01 and CH-APICHECK-04; an object class without rules is shown by the made-up file type of the test suite, in a unit test of `before_parse` and `report`. Until the builder arrives, unit tests (`tests/test_api_check_rules.py`) cover all of the module: a table of signatures for the three argument rules, the rows of `big-update`'s tests of the configured labels, a table of attributes for which members are checked, each row of the config messages, and `text()` and `json()` of outcomes built by hand against literal values. The scenarios' snapshots arrive with the builder.
