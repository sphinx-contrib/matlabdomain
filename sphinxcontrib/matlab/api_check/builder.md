# `api_check.builder`

## Purpose

The Sphinx builder `matlab-api-check` runs the **API check**. A run reads the pages as any build does, then checks every file and **sidecar doc** of the project index with `api_check.rules`, writes the two reports into the output folder, logs each finding and sets the exit status to 1 when the check failed and the build raised nothing.

The module hides where each value that `rules` asks for comes from: the index, the parse stage, the page records, Sphinx's environment and the disk. It also hides which of Sphinx's builder methods does what, and when the config of the check is read. It holds no rule, no severity, no finding text and no report format; all of that is `api_check/rules.md`.

## Layer and imports

Layer 15, in the package `api_check`, above `api_check.rules` (the contract "api_check: the builder over the rules").

- Imports: `api_check.rules`, `domain`, `index`, `walk`, `config`, `reporting`, `model`, `naming`; also Sphinx's builders (`sphinx.builders`), `sphinx.errors.ConfigError` and `sphinx.util.logging`, for one line at info level. The type hints name `sphinx.application.Sphinx` and `docutils.nodes.document`.
- `walk` gives `normalize_pattern`, `split_patterns`, `PatternError` and `Patterns`. `config` checks the patterns of the check with `walk.normalize_pattern`, so the matching is `walk`'s too, not Sphinx's `Matcher`.
- It imports neither `sidecars` nor `embedded`: what a `mat:autosidecar` rendered and which targets are missing reach it through the page records.
- Called by Sphinx: the builder (`sphinx-build -b matlab-api-check`); `builder-inited`, in every build; `build-finished`.
- Called by: `extension.setup_with`, which adds `ApiCheckBuilder`, connects `check_config` to `builder-inited` after the callbacks of `config`, `domain` and `html_output`, and connects `set_status` to `build-finished`.
- Calls at run time what it does not import, all through `domain.of(env)`: the `FileTypes` (`object_types()`, `object_type(name)`); the `PageRecords` (`rendered`, `missing_targets()`); `parse` of a file type, through `ObjectStore.get`.
- For `ignored` it uses `walk.Patterns.matches(text)`: `rules` gives `ignored` the text of a reference, a member's included.
- It relies on `sidecars` for this: for every sidecar doc that a `mat:autosidecar` renders on a page it calls `records.note_rendered(page, reference, stamp)`, and `records.note_missing` for each `embedded.Missing` of that rendering.

## Public interface

A run of `sphinx-build -b matlab-api-check` has four steps:

1. **`check_config`, at `builder-inited`.** It runs in every build. A wrong value of the check stops an API check build with `ConfigError`, and is one `mat.config` warning in any other build. Only an API check build reads the selection of files.
2. **The pages are read**, as in any build: those that are new or changed, and those `domain` names at `env-get-outdated`. No page is written.
3. **`finish`, the check.** It gives `rules` every file and sidecar doc of the index, and one outcome for each folder that could not be read. It writes `api-check.txt` and `api-check.json`, then logs the parse-stage warnings of the files no page renders, the files and folders that fail the check without a finding, the unmatched entries and the findings, in that order.
4. **`set_status`, at `build-finished`.** It sets the exit status to 1 when the report failed and the build raised nothing. Sphinx then prints its last lines, and the epilog when the status is 0.

```python
class ApiCheckBuilder(Builder):
    name = config.API_CHECK_BUILDER  # "matlab-api-check"
    format = ""
    allow_parallel = False
    entries: tuple[str, ...] | None
    report: Report | None

    def init(self) -> None: ...
    def get_outdated_docs(self) -> str: ...
    def get_target_uri(self, docname: str, typ: str | None = None) -> str: ...
    def prepare_writing(self, docnames: Set[str]) -> None: ...
    def write_documents(self, docnames: Set[str]) -> None: ...
    def write_doc(self, docname: str, doctree: nodes.document) -> None: ...
    def finish(self) -> None: ...


def check_config(app: Sphinx) -> None: ...
def set_status(app: Sphinx, exception: Exception | None) -> None: ...
```

`entries` is the selection of files, read at `builder-inited`; `None` means every file. `report` is the `rules.Report` of this build, set by `finish`. Both are on the builder instance, so nothing is in a module-level variable.

### The builder's methods

| Method              | What it does                                                                                                                                 |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `init`              | Sets `entries` and `report` to `None`, and `epilog` (below).                                                                                 |
| `get_outdated_docs` | Returns the text `the MATLAB sources`. Sphinx prints `building [matlab-api-check]: the MATLAB sources` and takes every page as one to write. |
| `prepare_writing`   | Nothing.                                                                                                                                     |
| `write_documents`   | Nothing: no page is written and no doctree is loaded or resolved.                                                                            |
| `write_doc`         | Nothing. Sphinx 8.0 has no `write_documents`: it resolves each doctree and calls this.                                                       |
| `get_target_uri`    | Returns `""`: the builder has no pages.                                                                                                      |
| `finish`            | The check, below.                                                                                                                            |

**The pages are read as in any build.** Sphinx reads the pages that are new or changed, and those `domain` names at `env-get-outdated`, before it calls `prepare_writing`. The check needs that: which pages render a sidecar doc, the place of those pages in the toctree and the missing targets are known only from pages that were read. A page that is not read again keeps its page records from the build that read it, so a build that reads no page gives the same findings as a clean one. The six `matlab_api_check_*` values have the rebuild `""`, so a change of one reads no page again.

**No file is parsed twice in one process.** The check asks `domain.of(env).objects`, the `ObjectStore` of this build. In a serial build a file that a page rendered in this build is already in the store when `finish` runs, so it is not parsed again. A file of a page that was not read again is not in the store, and the check parses it. `finish` runs in the main process. In a `-j` build the workers parse what their pages render, each with its own store, and no parsed object comes back (module-map notes, flag F12); the main process then parses every file the check takes. The reports of a serial and a `-j` build are equal.

### `check_config`, at `builder-inited`

It runs in every build, whatever the builder, after the index stage, so `domain.of(app.env)` is valid. `runs` is `config.runs_of(app.builder)` and `table` is `config.table(file_types)`.

1. Each `rules.config_messages(app.config)` is given to `config.bad_value(table, m.setting, m.message, runs)`. In an API check build that raises `ConfigError`. In any other build it returns one `mat.config` warning, which goes to `reporting.warn`, and the build goes on as with any warning.
2. Only in an API check build (`config.Run.API_CHECK` in `runs`), the selection is read and kept in `builder.entries`. No other build reads the file of `matlab_api_check_files_from`.

**The selection.** It is `None` when `matlab_api_check_files` and `matlab_api_check_files_from` are both `None`: every file is selected. Otherwise it is the entries below, each as `walk.normalize_pattern` returns it, without duplicates, the first of two equal ones kept.

- **`matlab_api_check_files`** gives the items of a list or tuple, with no splitting. A `str`, which is what `-D matlab_api_check_files=a.m,utils/` gives, is split by `walk.split_patterns`: at commas and line breaks, each part without the white space around it, and empty parts dropped.
- **Then the file that `matlab_api_check_files_from` names** gives one entry per line, each without the white space around it, blank lines dropped. A comma does not separate entries in the file. The file is read as UTF-8, a BOM dropped. A relative path is relative to the working folder, not to the Sphinx source directory, because the value is given on the command line (`-D matlab_api_check_files_from=changed.txt`).

`[]`, an empty `str` and an empty file give a selection without entries: no file is selected. `-D matlab_api_check_ignore_unmatched=1` arrives as `True`; the config table sees to that.

**A name with a comma** is written with `?` in place of the comma in a `str` value: `-D matlab_api_check_files=x?y.m,utils/`. The `?` matches any one character other than `/`. A list in `conf.py` and a line of the file hold the comma as it is. A shell needs quotes around a value with `?`, `*` or a space.

The `make.bat` that `sphinx-quickstart` writes passes only its first argument and the variables `SPHINXOPTS` and `O` to Sphinx (8.0 and 9.1 alike), so a `-D` after the target is dropped; there the option goes in `SPHINXOPTS`, as it does with the `make.bat` that `scmd quickstart` writes (quickstart/write.md). Another wrapper passes arguments in its own way.

### `finish`: the check

`project` is `domain.of(self.env)` and `settings` is `rules.settings(self.config)`, which cannot raise here: `check_config` stopped a build with a config message. The steps, in order:

1. **`ignored`.** The patterns of `matlab_api_check_ignore_patterns`, each through `walk.normalize_pattern`, make one `walk.Patterns`. `ignored(text)` is its `matches(text)`.
2. **The selection.** With `entries` not `None`, each entry makes one `walk.Patterns([pattern])`, where the pattern is the entry, with `**` added to an entry that ends in `/`. A file or a sidecar doc is selected when one of them matches its reference. An entry is unmatched when it matches no file and no sidecar doc of the index; whether the file is then hidden, ignored or cannot be read does not matter.
3. **Files.** For each `FileRecord` of `project.index.files`, in that order, a `rules.Target`: `reference`, `path`, `matlab_name`, `member_separator`, `listed`, `callable` and `unreadable` are the record's; `object_type` is `project.file_types.object_type(record.object_type)`, or `None` for a record without one; `selected` is step 2's answer, or true without a selection. `rules.before_parse(target, ignored)` gives the outcome, or `None`. For `None`, `loaded = project.objects.get(record.reference)`, and the outcome is `rules.check_file(target, loaded.object, loaded.warnings, settings, ignored, owner, unreadable=loaded.unreadable)`.
4. **A method file** is a target of its own, as every file of the index is. `get` of its reference gives its own `FunctionObject`. `owner` is `project.objects.get(record.method_of).object` when the record has `method_of`, else `None`: the `ClassObject` of its **class folder**, into which `objects` has put the file as a `Method` with the attributes of its declaration. `rules` reads the access and the class's `Hidden` from it; the builder reads no attribute. `get` of the class parses the class file and every method file of the folder, selected or not.
5. **Sidecar docs.** For each `SidecarRecord` of `project.index.sidecars`, a `rules.Sidecar` with the record's `reference` and `path`, `selected` as in step 3, and:
   - `pages`: one `rules.SidecarPage` for each page `p` with the reference in `project.records.rendered[p]`, in the order of the page names. `root` is `p == env.config.root_doc`. `in_toctree` is true when `p` is in one of the lists of `env.toctree_includes`. `orphan` is `"orphan" in env.metadata.get(p, {})`.
   - `missing`: one `rules.MissingTarget(image, target, path, line)` for each of `project.records.missing_targets()` whose `sidecar` is the reference, unchanged.

   The outcome is `rules.check_sidecar(sidecar, settings, ignored)`.

6. **What cannot be read.** A file's `FileRecord.unreadable` reaches `rules` in its `Target`. Each `FolderRecord` of `project.index.folders` with `unreadable` adds one `rules.unreadable_folder(folder.reference, folder.path)`, whatever the selection and the ignore patterns (CHF-44, ready). `rules` counts both and decides what fails.
7. **The reason of an unmatched entry** is the first that holds. Only this step and the reading of the selection file look at the disk.
   - `Why.NO_ROOT`: `project.settings.root` is `None`.
   - `Why.NO_MATCH`: the entry holds `*`, `?` or `[`, or ends in `/`.
   - `Why.FOLDER`: the root joined with the entry's segments is a folder on disk.
   - `Why.NOT_INDEXED`: that path exists.
   - `Why.MISSING`: none of the above.
8. **The report.** `self.report = rules.report(settings, project.file_types.object_types(), outcomes, selection, project.index.missing)`, with `selection` a `rules.Selection(entries, unmatched, config.matlab_api_check_ignore_unmatched)`, the unmatched entries in the order of `entries`, or `None` without a selection.
9. **The two files.** `report.text()` is written to `<outdir>/<rules.REPORT_TXT>` and `report.json()` to `<outdir>/<rules.REPORT_JSON>`, as UTF-8 with `\n` line ends on every system; the output folder is made when it does not exist. They are written before anything of step 10, so no warning can keep them from being written.
10. **The log**, in this order:
    - The parse-stage warnings of each file given to `check_file`: those of `loaded.warnings` whose `path` is the file's own, unless a page holds the file as rendered. `domain` reports those of rendered files at `env-updated`; so each is reported once, and none of a file that is not selected.
    - Each of `report.unchecked`, the files and folders that fail the check without a finding: `reporting.warn(u.warning(), error=True)`. So the log names each reason the check failed, as the text report does.
    - Each of `report.unmatched`. With `matlab_api_check_ignore_unmatched` false: `reporting.warn(ProjectWarning(rules.SUBTYPE, u.message()), error=True)`. With it true: one line at info level, `<reporting.PREFIX> <u.message()> (ignored)`, which is no warning.
    - Each of `report.findings`, in that order: `reporting.warn(f.warning(), error=f.severity == "error")`.

    No summary is logged: the counts are in the reports. Sphinx's own last lines follow.

### `set_status`, at `build-finished`

When `exception` is `None`, `app.builder` is an `ApiCheckBuilder` and its `report.failed` is true, it sets `app.statuscode = 1`. It does nothing else, and nothing in a build of another builder.

The builder's `epilog` is `The MATLAB API check passed; see <output folder>/<rules.REPORT_TXT>.`, with the output folder relative to the working folder and `/` on every system. `init` sets it, because Sphinx's own `%(outdir)s` has the system's separator. Sphinx prints an epilog only when the status is 0.

| The build                            | Exit status      | Sphinx's last lines                                                                                  |
| ------------------------------------ | ---------------- | ---------------------------------------------------------------------------------------------------- |
| `failed` is false, no warning        | 0                | `build succeeded.`, then the epilog                                                                  |
| `failed` is false, warnings          | 0                | `build succeeded, <n> warnings.`, then the epilog                                                    |
| the same with `-W`                   | 1, set by Sphinx | `build finished with problems, <n> warnings (with warnings treated as errors).`                      |
| `failed` is true                     | 1                | `build finished with problems.`, with `, <n> warnings` when there are any; with `-W`, the line above |
| a `ConfigError` or another exception | 2, Sphinx's      | Sphinx's report of the error; no report file                                                         |

Sphinx counts a record of error level among its warnings. `-W` never changes `failed`, nor the reports of a run that reaches `finish`: it adds Sphinx's own rule, that any warning of the build, a finding of a warning rule included, gives the status 1. Sphinx 8.0 stops at the first warning under `-W` without `--keep-going`, with its status 2; step 9 comes before step 10 for that, so a finding that stops the build finds the reports written. A warning logged before `finish` stops it there, and no report is written: one of the index stage at `builder-inited`, such as a file that cannot be parsed, or one of a page while the pages are read.

## Invariants

- The module names no rule, severity, section, reason or count. Of `rules` it uses `config_messages`, `settings`, `Target`, `Sidecar`, `SidecarPage`, `MissingTarget`, `Selection`, `Settings`, `Outcome`, `Unmatched`, `Why`, `before_parse`, `check_file`, `check_sidecar`, `unreadable_folder`, `report`, `Report`, `REPORT_TXT`, `REPORT_JSON` and `SUBTYPE`.
- An API check build writes exactly two files into the output folder, and nothing outside it but what Sphinx writes into the doctree folder. It writes no page.
- `rules.report` gets exactly one outcome for each file of the index, one for each sidecar doc and one for each folder that could not be read.
- `ObjectStore.get` is called only for a file for which `before_parse` returned `None`, and for the class file of such a method file. A file that is not selected is parsed only as part of a selected file's class folder, or by the index for a class's properties, and none of its warnings is reported by this module.
- The exit status is set to 1 by this module exactly when `Report.failed` is true and the build ended without an exception. It is never set to 0.
- `suppress_warnings = ["mat.api_check"]` hides the records of the findings, of the files and folders not checked, and of the unmatched entries. The reports and the status that `set_status` sets are the same with it. Sphinx's `-W` counts only the records that are logged, so with it a check with only warning findings exits with status 0 under `-W`.
- The log holds one record at error level for each file or folder of `report.unchecked`, so a check that fails with no finding still names its reason in the log.
- The log holds one record for each finding of the report, in the report's order, and a finding's record is at error level exactly when its severity is `error`.
- A serial and a `-j` build, and a clean build and one that reads no page, write equal reports.
- In a build of another builder the module reads no file, raises nothing and logs nothing but the `mat.config` warnings of the config messages.
- The pattern of an entry and of `matlab_api_check_ignore_patterns` matches the text of a **path reference**, with case, by `walk`'s rules, on every system.
- Nothing is kept in a module-level variable, and nothing in the module is recursive.

## Errors and warnings

Exceptions. Each is raised in an API check build only, at `builder-inited`: the first by `config.bad_value`, the other two by the reading of the selection file.

| Condition                                                                 | Type          | Message                                                                     |
| ------------------------------------------------------------------------- | ------------- | --------------------------------------------------------------------------- |
| `rules.config_messages` gives a message                                   | `ConfigError` | the message                                                                 |
| the file of `matlab_api_check_files_from` cannot be read, or is not UTF-8 | `ConfigError` | `matlab_api_check_files_from: cannot read <repr of the value>: <the error>` |
| `walk.normalize_pattern` refuses a line of that file                      | `ConfigError` | `matlab_api_check_files_from: <the PatternError's message>`                 |

What is logged. The texts are `rules`' and `config`'s; this module words only ` (ignored)`.

| Condition                                                            | Subtype                                                   | Message                                                                                                                        | Location                                                   |
| -------------------------------------------------------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| a config message, in a build of another builder (CH-CONFIG-10)       | `mat.config`                                              | as `config.bad_value` returns it: `<message> It is used only by the matlab-api-check builder; this build ignores it.`          | none                                                       |
| a file or folder that fails the check without a finding              | `mat.api_check`, as an error                              | `Unchecked.message()`: `<reference>: is not parsed, so it is not checked [not_parsed]`, or `cannot be read` and `[unreadable]` | `<path>:1`                                                 |
| an unmatched entry, not ignored                                      | `mat.api_check`, as an error                              | `Unmatched.message()`                                                                                                          | none                                                       |
| an unmatched entry, ignored                                          | none: an info line                                        | `[sphinxcontrib-matlabdomain] <Unmatched.message()> (ignored)`                                                                 | none                                                       |
| a finding                                                            | `mat.api_check`, as an error or a warning by its severity | `Finding.text()`                                                                                                               | `<path>:<line>`; `<path>:1` without a line (CHF-22, ready) |
| a parse-stage warning of a file the check parsed and no page renders | its own                                                   | unchanged                                                                                                                      | its own                                                    |

The warnings of the index stage are `domain`'s, at `builder-inited`; those of the pages are Sphinx's, as in any build.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                                                                   | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CH-APICHECK-01 | The run on the worked example: the pages are read, both reports are in the output folder, each finding is one `ERROR` or `WARNING` at its line, a method file is a target of its own, exit status 1.                                                                           | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APICHECK-02 | `ignored` on files and on members; no error finding left gives exit status 0.                                                                                                                                                                                                  | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APICHECK-03 | The selection from `conf.py`, from `-D matlab_api_check_files_from` with a file in the working folder, and empty; the reason of each unmatched entry; an `ERROR` without a location for each, or an info line and exit status 0 with `-D matlab_api_check_ignore_unmatched=1`. | As pinned. CHF-42 (ready) changes texts of `rules`.                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| CH-APICHECK-04 | The parse-stage warnings of checked files that no page renders are logged once, before the findings.                                                                                                                                                                           | Changes with CHF-22 (ready): each has its file as its location, which its producer gives. Changes with CHF-45 (ready): the file that is no zip is reported by the index stage, not here. Changes with CHF-24 (ready): the classdef whose `methods` block does not close reads as a class with its help, so it has no `description` finding and the exit status is 0. Changes with K4: the two apps fail the check, so the exit status is 1; with an ignore pattern for them it is 0. |
| CH-APICHECK-05 | The exit status and Sphinx's last lines for error findings and for warning findings, each with and without `-W`, for warning findings with `-W` and `suppress_warnings`, and for no finding; the reports are written in every case.                                            | Stays (CHF-43, wontfix): the last lines are Sphinx's wording, and the user guide is corrected.                                                                                                                                                                                                                                                                                                                                                                                       |
| CH-APICHECK-06 | A file and a folder that cannot be read.                                                                                                                                                                                                                                       | Changes with CHF-44 (ready): the folder's record adds `rules.unreadable_folder`, and the exit status is 1. With an ignore pattern for the file, and no folder that cannot be read, the exit status is 0.                                                                                                                                                                                                                                                                             |
| CH-CONFIG-10   | In an HTML build the unknown rule is one `mat.config` warning at `builder-inited`, and the build succeeds.                                                                                                                                                                     | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-SIDECAR-08  | The pages that render the sidecar doc and its missing targets come from the page records.                                                                                                                                                                                      | Changes with E2E-F5 (ready): a finding is logged at the path and line of the file the target is written in.                                                                                                                                                                                                                                                                                                                                                                          |
| CH-HELP-10     | An API check build reads the page, so the page's own warnings are logged as in any build; exit status 0.                                                                                                                                                                       | As pinned here. E2E-F4 and CHF-30 (ready) change the page's warnings, which are `embedded`'s.                                                                                                                                                                                                                                                                                                                                                                                        |
| CH-INCR-07     | After an edit the API check reads only the page that rendered the file, and its findings cover every file.                                                                                                                                                                     | As pinned. That the HTML output then writes every page is `page_records.pages_to_write`, which `html_output` calls.                                                                                                                                                                                                                                                                                                                                                                  |

No scenario runs the API check with `-j`, on Sphinx 8.0, with `suppress_warnings` on a failing check, with a selection file that cannot be read, without a **project root**, or with a method file selected and its class file not. Tests that build small projects cover them: a counting file type shows what is parsed in a serial and a `-j` build and with a selection; a table of entries shows each `Why`; a table of pages shows `root`, `in_toctree` and `orphan`; and the two reports are compared between a clean build and one that reads no page.
