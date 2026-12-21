# `api_check.rules`

## Purpose

The rules of the **API check**: what is checked, what a finding says, how findings and counts become the two reports, and when the check fails. It checks parsed **objects** by their object class, and **sidecar docs** by what the builder found out about them.

It hides the rule names and their severities, the section labels, which objects count as public, the words and the order of the reports, and the exit rule. `api_check.builder` walks the project, parses, reads the pages and writes files; it holds no rule and words no finding. This module reads no file and no config table, and gives nothing to a logger.

## Layer and imports

Layer 15, in the package `api_check`, below `api_check.builder` (the contract "api_check: the builder over the rules").

- Imports: `help_text`, `model`, `naming`; also only the standard library (`re`, `json`, `collections.abc`, `dataclasses`, `enum`, `pathlib`, `types`, `typing`).
- Imports no Sphinx and no docutils (the contract "The project model does not import Sphinx or docutils").
- Called by: `api_check.builder` (everything below); `quickstart.command` (`RULES`, for the `conf.py` it writes).
- Calls at run time what it does not import: `ignored`, a callable the builder passes in. It tells whether a `matlab_api_check_ignore_patterns` pattern matches the text of a **path reference**.

## Public interface

### Rules, severities and sections

```python
RULES: tuple[str, ...]
SEVERITIES: tuple[str, ...]  # ("error", "warning", "ignore")
DEFAULT_SEVERITIES: Mapping[str, str]
SECTIONS: tuple[str, ...]  # ("inputs", "outputs", "name-value", "example")
BUILTIN_LABELS: str  # "<built-in>"
SUBTYPE: str  # "api_check"
```

`RULES` holds the rule names in report order. Every rule takes every severity, so `"warning"` is a severity of every rule.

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

- **Severities.** `error`: a finding is reported as an error and the check fails. `warning`: a finding is reported as a warning and does not fail the check. `ignore`: the rule gives no finding; its objects are still counted as checked.
- **Inputs, outputs, name-value arguments.** They are read from `model.Signature`. A name-value argument is a field of an input (`Argument.fields`), named as written (`opts.Mode`). The inputs are the other entries of `inputs` whose name is not `~`; `varargin` counts. The outputs are all of `outputs`; `varargout` counts. For a method that is neither static nor a constructor, the first input is the object and is left out. A constructor has no outputs to check. A comment is `Argument.help_text` that is not empty.
- **Sections.** Whether a help text has a section is `help_text.has_section(text, labels, names)`. `labels` are the regular expressions of the section in effect; `names` are the lower-case names of all inputs and outputs of the object, and empty for the example section. A space in a label below stands for any run of white space.

| Section      | Built-in labels                                                                                                                                                                                                                     |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `inputs`     | `inputs?(?:\(s\))?`, `input (?:arguments?\|parameters?)`, `arguments?`, `param(?:eter)?s?`, `required (?:inputs?\|arguments?)`, `optional (?:inputs?\|arguments?\|parameters?)`, `input arguments? \(name[-/\s]?value arguments?\)` |
| `outputs`    | `outputs?(?:\(s\))?`, `output (?:arguments?\|parameters?)`, `returns?`, `return (?:values?\|arguments?)`                                                                                                                            |
| `name-value` | `options?`, `optional (?:inputs?\|arguments?\|parameters?)`, `(?:optional )?name[-/\s]?value (?:arguments?\|pairs?\|pair arguments?\|parameters?\|options?)`, `input arguments? \(name[-/\s]?value arguments?\)`                    |
| `example`    | `examples?(?:\(s\))?(?: \d+)?`, `usage`, `example usage`, `usage examples?(?:\(s\))?`                                                                                                                                               |

### The config

```python
class CheckConfig(Protocol):
    matlab_api_check_rules: object
    matlab_api_check_section_labels: object


@dataclass(frozen=True)
class ConfigMessage:
    setting: str
    message: str


def config_messages(config: CheckConfig) -> tuple[ConfigMessage, ...]: ...
```

What is wrong with the two values, beyond what the config table checks: at most one message for each setting, the first problem found, `matlab_api_check_rules` first. `config` is Sphinx's `Config` or any object with the two attributes. A value that is no `dict` gives no message: the table has reported it. The builder gives each message to `config.bad_value(table, m.setting, m.message, runs)` at `builder-inited`, in every build, so the API check stops and any other build gets one `mat.config` warning.

```python
@dataclass(frozen=True)
class Settings:
    severities: tuple[tuple[str, str], ...]
    labels: tuple[tuple[str, tuple[str, ...]], ...]
    headings: tuple[tuple[str, str | None], ...]

    def severity(self, rule: str) -> str: ...


def settings(config: CheckConfig) -> Settings: ...
```

The rules as one check applies them. `settings` raises `ValueError` when `config_messages(config)` is not empty.

- `severities`: every rule of `RULES`, in that order, with `DEFAULT_SEVERITIES` overridden by `matlab_api_check_rules`.
- `labels`: every section of `SECTIONS` with the regular expressions in effect. A section that `matlab_api_check_section_labels` does not name keeps its built-in labels. A section it names has exactly the labels given: each is lower-cased, its runs of white space become one, and it matches as plain text; the entry `BUILTIN_LABELS`, in any case, adds the built-in ones. `[]` gives no label, so no heading starts the section.
- `headings`: for each section, the heading a finding suggests (CHF-42, ready). With the built-in labels in effect: `Inputs:`, `Outputs:`, `Name-Value Arguments:`, `Example:`. Otherwise the first configured label other than `BUILTIN_LABELS`, as written with one space between its words, and a colon. `None` for a section without labels. On `big-update` a finding always suggested the built-in heading.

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
    unreadable: bool = False
    selected: bool = True
```

One project file, from its record in the index: its reference, absolute path, **classification** (`None` for none), **MATLAB name**, member separator, and the record's `listed` and `unreadable`. `selected` is false when `matlab_api_check_files` or `matlab_api_check_files_from` is set and no entry selects the file. Whether an entry selects a file is the builder's.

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

One sidecar doc. `pages` are the pages on which a `mat:autosidecar` rendered it, each with three facts of the environment: it is the root document, a toctree includes it, its metadata says `orphan`. `missing` are the relative links, downloads and images in it whose file does not exist, found when it was rendered: `image` tells an image from a link, `target` is the target as written, and `path` and `line` are the file the target is written in and its line there. That file is the sidecar doc or a file it includes (E2E-F5, ready). This module does not look for a target itself.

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

The selection of files, when one is set: the normalized entries without duplicates, the entries that selected no file or sidecar doc, each with the reason, and the value of `matlab_api_check_ignore_unmatched`. The builder looks at the disk and picks the first `Why` that holds, in the order above: no **project root**; the entry has a wildcard (`*`, `?`, `[`) or ends in `/`; it is a folder; it exists; it does not. The value of a `Why` is the reason as the reports print it. `message()` is `selection entry <repr of entry> matches no indexed file or sidecar doc: <reason>`, for the builder's log.

### The checks

```python
IGNORED: str  # "ignored"
HIDDEN: str  # "hidden"
UNREADABLE: str  # "unreadable"
NOT_PARSED: str  # "not_parsed"
NOT_SELECTED: str  # "not_selected"
PROPERTY: str  # "property"


@dataclass(frozen=True)
class Finding:
    reference: PathReference
    matlab_name: str | None
    group: str
    rule: str
    severity: str  # "error" or "warning"
    message: str
    path: Path
    line: int | None = None

    def text(self) -> str: ...
    def warning(self) -> ProjectWarning: ...


@dataclass(frozen=True)
class Outcome:
    findings: tuple[Finding, ...] = ()
    checked: tuple[tuple[str, int], ...] = ()
    not_checked: tuple[tuple[str, int], ...] = ()
    without_rules: ObjectType | None = None
    file: bool = True


UNREADABLE_FOLDER: Outcome
```

- `Finding.group`: what the object is counted as (below). `text()` is `<reference> (<MATLAB name>): <message> [<rule>]`, without the parentheses when there is no MATLAB name. `warning()` is `ProjectWarning(SUBTYPE, text(), path, line)`; the builder gives it to `reporting.warn` with `error=True` when `severity` is `"error"`.
- `Outcome`: what one file or sidecar doc adds to the report: its findings, the objects counted as checked by group, those not checked by reason, and the object type of a file whose object class has no rules. `file` is false for what is not a file of the `Selected:` line.
- `UNREADABLE_FOLDER`: the outcome of a folder that could not be read: one `UNREADABLE`, `file` false (CHF-44, ready). The builder adds it once for each such folder record, whatever the selection. On `big-update` such a folder was counted nowhere.

**Groups.** A file's object is counted under the name of its object type: `function`, `class`, `script`, `application`. A `Method`, static or not, is counted under `model.METHOD.name`; a `Property` under `PROPERTY`; an `Event` under `model.EVENT.name`; a sidecar doc under `model.SIDECAR.name`. `PROPERTY` is this module's own word, because the object type `attribute` also covers enumeration members, which are not checked.

```python
def before_parse(target: Target, ignored: Callable[[str], bool]) -> Outcome | None: ...
```

Decides, without the parsed object, whether a file is checked. The first of these that holds gives the outcome; `None` means the builder parses the file and calls `check_file`.

1. `target.selected` is false: one `NOT_SELECTED`.
2. `target.unreadable`: one `UNREADABLE`.
3. The file has a classification and is not `listed` (`Contents.m` and the other files MATLAB reads by name): one `HIDDEN`.
4. `ignored(str(target.reference))`: one `IGNORED`.
5. The file has no classification: one `NOT_PARSED`.
6. The object class of its object type is none of `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject`, nor derived from one: `without_rules` is the object type.

Files in a **private folder** and files that are not **callable** are checked like any other.

```python
def check_file(
    target: Target,
    object: Object,
    warnings: Sequence[ProjectWarning],
    settings: Settings,
    ignored: Callable[[str], bool],
    owner: ClassObject | None = None,
) -> Outcome: ...
```

Checks a parsed file. `object` and `warnings` are those of `objects.ObjectStore.get(target.reference)`. `owner` is given for a method file of a **class folder** (the record's `method_of`): the object of that class file.

- A warning of the subtype `parse_error` whose `path` is `target.path`: one `NOT_PARSED`, and nothing else.
- With `owner`: the method is the `Method` among `owner.members` whose `file` is `target.reference`. It is checked as a method when `model.access` says it is public and the class is not `Hidden`; otherwise the outcome is empty. Its findings carry the file's own reference, MATLAB name and path, and the method's line.
- A `FunctionObject`: `description`, `example`, then `inputs`, `outputs`, `name-value`, at `object.line`.
- A `ClassObject` whose attribute `Hidden` is true: one `HIDDEN`; its members are neither checked nor counted. Any other: `description` and `example` at `object.line`, then its members: the properties, then the events, then the methods, each in the order of `members`.
  - A member is left out, and not counted, when `model.access(member).public` is false. A `Method` is also left out when it has a `file` (it is checked through its own file) or its attribute `Abstract` is true. An `EnumerationMember` is never checked.
  - A member's reference is `target.reference.with_member(key, target.member_separator)` and its MATLAB name `naming.member_name` of the class's name and the key, or `None` when the class has none. A member whose reference `ignored` matches gives one `IGNORED`.
  - A `Property`: `property-description`. An `Event`: `event-description`. A `Method`: `method-description`, `method-example` unless it is the constructor, then `inputs`, `outputs`, `name-value`. All at the member's `line`, in the class file. The constructor is the method whose key is the stem of the class file. A method is static when its object type is `model.STATIC_METHOD`.
- A `ScriptObject`: `description` and `example`, at line 1.
- A `FileObject`: `description`, at `object.line`, which may be `None`.

Every object whose rules are applied is counted once as checked, whatever its findings and the severities.

```python
def check_sidecar(
    sidecar: Sidecar, settings: Settings, ignored: Callable[[str], bool]
) -> Outcome: ...
```

A sidecar doc that is not selected gives one `NOT_SELECTED`; one whose reference `ignored` matches gives one `IGNORED`. Any other is counted as checked. `sidecar-documented` gives one finding, without a line, when `pages` is empty or when no page is the root, in a toctree or an orphan. `sidecar-links` gives one finding for each different `MissingTarget`, at its `path` and `line`, ordered by line (none first), links before images, then target. So a sidecar doc that no page renders gets only the first rule's finding.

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

    def text(self) -> str: ...
    def json(self) -> str: ...


def report(
    settings: Settings,
    object_types: Sequence[ObjectType],
    outcomes: Iterable[Outcome],
    selection: Selection | None = None,
) -> Report: ...
```

`object_types` are those of the file types, `FileTypes.object_types()`. `outcomes` are one for each file of the index, one for each sidecar doc and one `UNREADABLE_FOLDER` for each folder that could not be read, in any order.

- `findings`: those of files first, ordered by the text of the reference of their file, then those of sidecar docs, ordered by the text of their reference. Texts compare by code point. The findings of one file or sidecar doc keep their order.
- `failed`: the exit rule, a function of the report alone. It is true when a finding has the severity `error`, when an entry is unmatched and `ignore_unmatched` is false, or when something is counted as `UNREADABLE` (CHF-44, ready). The builder sets the exit status 1 exactly when it is true. On `big-update` a file that could not be read did not fail the check.
- **Checked** has these columns, each with a key and a plural: `function`, `class`, `method`, `property`, `event`, `script`, from `model.FUNCTION`, `CLASS`, `METHOD`, `ATTRIBUTE`, `EVENT` and `SCRIPT` (key `name`, plural `plural`; the key of properties is `PROPERTY`); then each object type of `object_types` that is none of `model`'s own and whose object class has rules, in that order (`application`, `apps`); then `model.SIDECAR` (`sidecar`, `sidecars`). A column is there also with the count 0.
- **Not checked** has `IGNORED`, `HIDDEN`, `UNREADABLE`, `NOT_PARSED`; then, for each object type of `object_types` with a `without_rules` outcome, its `name` as key and its `plural`, in the order of `object_types`; then `NOT_SELECTED`, only with a selection. In the text a reason is printed with a space for `_`.
- `selected` is the number of outcomes with `file` true and without `NOT_SELECTED`; the total adds those with it.

`text()`, the content of `REPORT_TXT`. `<path>` is absolute, with `/` on every system; on `big-update` it had the system's separator. Every count is printed with the plural word, also 1.

```text
<entry>: <error|ignored>: matches no indexed file or sidecar doc: <reason> [selection]
<path>:<line>: <severity>: <reference> (<MATLAB name>): <message> [<rule>]

The selection is empty: no file was selected.
Selected: <n> of <total> files by <n> entries, <n> matching no file (ignored)
Checked: <n> functions, <n> classes, <n> methods, <n> properties, <n> events, <n> scripts, <n> apps, <n> sidecars
Not checked: <n> ignored, <n> hidden, <n> unreadable, <n> not parsed, <n> not selected
Findings: <n> errors, <n> warnings
  <rule> (<severity in effect>): <n> errors, <n> warnings
```

One line for each unmatched entry, with `ignored` when `ignore_unmatched` is true; one for each finding, without `:<line>` when it has none; then an empty line when there was any line. The two selection lines are there only with a selection, the first only when it has no entry, and ` (ignored)` only when `ignore_unmatched` is true. The last line is repeated for every rule of `RULES`. The text ends with a line break.

`json()`, the content of `REPORT_JSON`: `json.dumps` with `indent=2` and a line break at the end. It holds no path, so it is the same on every system. Keys are in this order.

| Key                                  | Value                                                                                                           | Its keys come from                                                                        |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `summary.rules`                      | rule to the severity in effect                                                                                  | `RULES`                                                                                   |
| `summary.checked`                    | column key to count                                                                                             | the columns above: `ObjectType.name`, and `PROPERTY`                                      |
| `summary.not_checked`                | reason to count                                                                                                 | the five constants; `ObjectType.name` for an object type without rules                    |
| `summary.findings`                   | rule to `{"error": n, "warning": n}`                                                                            | `RULES`                                                                                   |
| `summary.errors`, `summary.warnings` | the totals                                                                                                      |                                                                                           |
| `summary.selection`                  | only with a selection: `entries`, `selected`, `unmatched` (a list of `{"entry", "reason"}`), `ignore_unmatched` | `Selection`                                                                               |
| `findings`                           | a list of `{"reference", "name", "kind", "rule", "severity", "line", "message"}`                                | `Finding`: `kind` is `group`, `name` the MATLAB name or `null`, `line` a number or `null` |

The JSON of a project is the one `big-update` writes: `property` stays the key of properties, although the object type is named `attribute`. Two things add to it: an `UNREADABLE_FOLDER` raises `unreadable`, and a file type whose object class has no rules adds a key to `not_checked`. No file type of 1.0 does.

## Invariants

- `DEFAULT_SEVERITIES` has exactly the names of `RULES`, and each value is in `SEVERITIES`. `Settings.severities` and both `findings` summaries have every rule, in the order of `RULES`.
- Rules are chosen by `isinstance` on the object classes of `model`, and for a file before its parse by `ObjectType.object_class`. No rule reads an object type's name or an extension, and the module names no file type.
- Every file of the index gives exactly one outcome, from `before_parse` or from `check_file`. `before_parse` returns `None` only for a file that is selected, readable, classified, listed, not ignored and of an object class with rules, so the check asks for the object of no other file. The class of a method file is parsed for its declaration, with the other method files of its folder (`objects`).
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

| Condition                                                                                                        | Type         | Message                                              |
| ---------------------------------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------- |
| `settings` on a config with a message                                                                            | `ValueError` | the first message                                    |
| `check_file` with `owner`, and no member of it has the file                                                      | `ValueError` | `<reference> is no method file of the class given.`  |
| `report`: an outcome counts under a key that is no column, or names an object type that is not in `object_types` | `ValueError` | `'<key>' is no object type of this check.`           |
| `report`: an object type without rules is named like a reason                                                    | `ValueError` | `The object type '<name>' has the name of a reason.` |

Config messages, as data. The builder passes each through `config.bad_value`, which raises `ConfigError` in the API check and returns a `mat.config` warning in any other build.

| Setting                           | Condition                                       | Message                                                                                                           |
| --------------------------------- | ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `matlab_api_check_rules`          | a key that is no rule                           | `matlab_api_check_rules: unknown rule <repr>; the rules are <RULES joined with ", ">.`                            |
|                                   | a value that is no severity                     | `matlab_api_check_rules: the severity of <repr of rule> must be error, warning, ignore, not <repr>.`              |
| `matlab_api_check_section_labels` | a key that is no section                        | `matlab_api_check_section_labels: unknown section <repr>; the sections are inputs, outputs, name-value, example.` |
|                                   | a value that is a `str`, or no list or tuple    | `matlab_api_check_section_labels[<repr of section>] must be a list of labels.`                                    |
|                                   | a label that is no `str`, is blank or has a `:` | `matlab_api_check_section_labels[<repr of section>]: <repr> is not a label (text without ':').`                   |

Findings, as `Finding`. Reported by the builder with the subtype `mat.api_check`, as an error or a warning by severity, at `path` and `line`. A finding without a line has the file as its location (CHF-22, ready); on `big-update` it had none.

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

`<section>` is the section's name, `<heading>` its heading in `Settings.headings`, `<what>` is `inputs`, `outputs` or `name-value arguments`, and `<names>` are the names without a comment, in declaration order, joined with `, `. The two rows for a section without a label are new with CHF-42; the other texts are `big-update`'s.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                      | Status                                                                                                                                                                                                                                                                          |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-APICHECK-01 | Both reports of the worked example: the findings in order, a method file reported by its own reference with the method's MATLAB name, a private-folder function checked, the counts with `1 apps` and `1 hidden`, the whole JSON. | As pinned.                                                                                                                                                                                                                                                                      |
| CH-APICHECK-02 | Severities merged over the defaults (`ignore` gives no finding, no error left: `failed` is false); ignore patterns on files and on members; a member that is not public is not counted; an ignored class counts once.             | As pinned.                                                                                                                                                                                                                                                                      |
| CH-APICHECK-03 | The selection lines, the unmatched entries with their reasons, `ignored` with `matlab_api_check_ignore_unmatched`, an empty selection, and the section labels replaced or extended.                                               | Changes with CHF-42 (ready): with the labels of the scenario a finding suggests `"Beispiel:"` for the example section, and the name-value finding has the text for a section without a label. The other cases are as pinned.                                                    |
| CH-APICHECK-04 | Two `.mlapp` files counted as not parsed; a passing file.                                                                                                                                                                         | Changes with CHF-45 (ready): the file that is no zip has no classification, which is rule 5 of `before_parse`; the count is still 2. Changes with CHF-24 (ready): the invalid `classdef` file is a `ClassObject`, so it is counted under classes and gets the rules of a class. |
| CH-APICHECK-05 | `failed` for error findings, for warning findings only and for none.                                                                                                                                                              | As pinned. `-W` and Sphinx's last lines are the builder's (CHF-43, wontfix).                                                                                                                                                                                                    |
| CH-APICHECK-06 | A file and a folder that cannot be read.                                                                                                                                                                                          | Changes with CHF-44 (ready): the folder is counted, so the report says `2 unreadable`, and `failed` is true: exit status 1.                                                                                                                                                     |
| CH-CONFIG-10   | The message for the unknown rule `nope`, which an HTML build prints as one `mat.config` warning.                                                                                                                                  | As pinned.                                                                                                                                                                                                                                                                      |
| CH-SIDECAR-08  | `sidecar-links`: four findings, links before images at one line.                                                                                                                                                                  | Changes with E2E-F5 (ready): the two findings from the included file have that file's path with its line.                                                                                                                                                                       |
| CH-HELP-10     | No rule looks at the links and images of a help text: one `example` finding.                                                                                                                                                      | As pinned.                                                                                                                                                                                                                                                                      |
| CH-INCR-07     | The findings are the same whether the pages were read in this build or not.                                                                                                                                                       | As pinned.                                                                                                                                                                                                                                                                      |

No CH-FTYPE scenario runs the API check. An app in it is shown by CH-APICHECK-01 and CH-APICHECK-04; an object class without rules is shown by the made-up file type of the test suite, in a unit test of `before_parse` and `report`. The module arrives one PR before the builder, so until then unit tests cover all of it: a table of signatures for the three argument rules, the rows of `big-update`'s tests of the configured labels, a table of attributes for which members are checked, each row of the config messages, and `text()` and `json()` against the snapshots of the scenarios above, with the outcomes built by hand.
