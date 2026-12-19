# `reporting`

## Purpose

`reporting` is the one module that gives a `mat.*` warning to Sphinx's logger. A caller hands it a `model.ProjectWarning`. It makes one log record with Sphinx's type `mat`, the warning's subtype, a location, and a message that starts with a prefix naming the package.

Its callers need not know how Sphinx reads a location, how `suppress_warnings` matches a record, or what makes a record one that `suppress_warnings` cannot hide. It words no warning: the text is its producer's.

## Layer and imports

Layer 5.

- Imports: `model`; also `sphinx.util.logging` and the standard library (`logging`, `collections.abc`).
- It is the one module of layers 1 to 7 that imports Sphinx. It needs no Sphinx application and no config: it only calls a logger that `sphinx.util.logging.getLogger` gives.
- Called by: `config`, `domain`, `embedded`, `documenters`, `sidecars`, `external`, `html_output`, `api_check.builder`, `apidoc.command` and `quickstart.command`. `command` does not import it; `command.count_warnings` prints the records made here.
- Calls at run time: nothing it does not import.

Which callback reports which warning, so that each is reported once, is the architecture page's table "Where a warning goes" and the callers' rule. This module reports what it is given.

## Public interface

Every module that reports a `mat.*` warning calls `warn` or `warn_all`: the build's callbacks, the API check and the `scmd` commands. One call of `warn` gives one record. Its level, type, subtype and location follow from the warning and the arguments alone: `reporting` reads no config and keeps no state.

```python
PREFIX = "[sphinxcontrib-matlabdomain]"
ERROR_SUBTYPES: frozenset[str]  # {"folder_name"}
```

`PREFIX` is what a message starts with unless the caller names another prefix. `ERROR_SUBTYPES` holds the subtypes that are errors, not warnings. A `ProjectWarning` has no level, so the subtype is how one is known.

```python
def warn(
    warning: ProjectWarning, *, prefix: str = PREFIX, error: bool = False
) -> None: ...
def warn_all(warnings: Iterable[ProjectWarning], *, prefix: str = PREFIX) -> None: ...
```

`warn` gives one record to Sphinx's logger. `warn_all` calls `warn` for each warning, in the order given.

For example, on a POSIX system, with the default prefix and Sphinx's default `show_warning_types`. A message about a project file starts with the file's path reference, as its producer words it:

```python
warn(ProjectWarning("parse_error", "f.m has bad syntax", Path("/proj/f.m"), 2))
# /proj/f.m:2: WARNING: [sphinxcontrib-matlabdomain] f.m has bad syntax [mat.parse_error]
warn(ProjectWarning("parse_error", "f.m cannot be read", Path("/proj/f.m")))
# /proj/f.m:1: WARNING: [sphinxcontrib-matlabdomain] f.m cannot be read [mat.parse_error]
warn(ProjectWarning("config", "matlab_x is ignored by this build"))
# WARNING: [sphinxcontrib-matlabdomain] matlab_x is ignored by this build [mat.config]
warn(
    ProjectWarning("folder_name", "+my-pkg is not a valid name", Path("/proj/+my-pkg"))
)
# /proj/+my-pkg:1: ERROR: [sphinxcontrib-matlabdomain] +my-pkg is not a valid name [mat.folder_name]
```

The last line looks like the others, but no `mat` entry of `suppress_warnings` hides it. On Windows a path such as `C:/proj/f.m` is absolute, and `/proj/f.m` is not.

**Message.** `<prefix> <message>`, with one space. `reporting` adds the prefix; no producer writes one. The message is given to the logger as an argument, so a `%` in it is printed as written.

- A build uses `PREFIX` for every warning.
- A command uses `PREFIX` for the warnings of the index stage.
- A command passes its own prefix for the warnings it words itself and for the `mat.config` warnings it reports: `scmd apidoc` passes `[scmd apidoc]`.

**Type and subtype.** The record has `type="mat"` and `subtype=warning.subtype`. So Sphinx prints ` [mat.<subtype>]` after the message, and `suppress_warnings = ["mat.<subtype>"]` or `["mat"]` hides it. A subtype in `ERROR_SUBTYPES` is the exception; see "A warning that cannot be hidden".

**Level.** The record is at warning level, or at error level when either holds:

- `error` is true. `api_check.builder` passes `error=True` for a finding of an error rule.
- The subtype is in `ERROR_SUBTYPES`.

At error level Sphinx prints `ERROR:` in place of `WARNING:`. The level changes that word and nothing else: the exit status is the builder's or the command's.

**Location.** A text, never a node or a docname.

| The warning has   | Location        |
| ----------------- | --------------- |
| `path` and `line` | `<path>:<line>` |
| `path`, no `line` | `<path>:1`      |
| no `path`         | none            |

`<path>` is `warning.path` as given, with `/` between its parts on every system (`Path.as_posix()`). It is absolute and is not made relative to anything. It is not resolved, so a link stays the name the walk gave it. A whole file and a folder have line 1. Sphinx prints a text with a colon as written; it reads a text without a colon as a docname, so every location `reporting` gives has a colon.

**A warning that cannot be hidden.** A subtype in `ERROR_SUBTYPES` gives an error-level record without `type` and `subtype`. `reporting` writes ` [mat.<subtype>]` at the end of the message itself, so with the default `show_warning_types` the printed line is the same as for any other record. With `show_warning_types = False` it keeps the tag, and other records lose theirs. Sphinx's rule matches a typed record by its type and subtype, so no `mat` entry of `suppress_warnings` hides this one, in a build and inside `command.count_warnings` alike (CHF-07, ready).

**In a command.** A command has no Sphinx application. It calls `warn` and `warn_all` inside `command.count_warnings`, which prints, hides and counts the records. `reporting` does nothing else for a command.

## Invariants

- One call of `warn` gives exactly one record. Nothing is dropped, joined, sorted or reported once only: two equal warnings give two records.
- The module keeps no state and reads and writes no file.
- A location is either absent or ends in `:<line>` with a line of 1 or more, and has no backslash: `C:\code\f.m` with line 3 gives `C:/code/f.m:3`.
- A warning with a `line` and no `path` has no location.
- `warn` works before the config is read, inside a parallel build's worker and without a Sphinx application.
- With `show_warning_types` at its default, the printed text of a record is `<location>: WARNING: <prefix> <message> [mat.<subtype>]`, or `ERROR:`, with the location and its colon left out when there is none. This holds for a record of `ERROR_SUBTYPES` too.
- `show_warning_types = False` leaves ` [mat.<subtype>]` out of every record but those of `ERROR_SUBTYPES`: `reporting` has no config to read.
- A record is hidden by a `mat` entry of `suppress_warnings` exactly when its subtype is not in `ERROR_SUBTYPES` and Sphinx's rule matches `mat.<subtype>`. A record of `ERROR_SUBTYPES` cannot be hidden by any `mat` entry. Sphinx's rule still hides it, as any record without a type, for an entry of `""`, `"."` or `".*"`.
- `error=True` does not make a warning one that cannot be hidden by a `mat` entry.

## Errors and warnings

`warn` raises for a fault of the caller, not of a project, and gives no record:

| Condition                      | Type         | Message                                            |
| ------------------------------ | ------------ | -------------------------------------------------- |
| `warning.path` is not absolute | `ValueError` | `The path of a warning must be absolute: <path>.`  |
| `warning.line` is below 1      | `ValueError` | `The line of a warning must be 1 or more: <line>.` |

`<path>` is written with `/`, as in a location. A line below 1 is refused with a path or without one, and is checked first. `reporting` words no warning of its own.

What each group of warnings becomes:

| Warning                                                 | Level   | Type and subtype                             | Location              |
| ------------------------------------------------------- | ------- | -------------------------------------------- | --------------------- |
| about a line of a project file, a sidecar doc or a page | warning | `mat`, the subtype                           | `<path>:<line>`       |
| about a whole file or a folder                          | warning | `mat`, the subtype                           | `<path>:1`            |
| `mat.config`                                            | warning | `mat`, `config`                              | none                  |
| `mat.folder_name`                                       | error   | none; ` [mat.folder_name]` is in the message | `<folder>:1`          |
| an API check finding of an error rule                   | error   | `mat`, the subtype                           | as the first two rows |

## Scenarios

| Scenario                                                                               | What it shows of this module                                                                                                                                    | Status                                                                                                       |
| -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| CH-CLASSIFY-06, CH-FAULT-04, CH-FAULT-05                                               | A warning with a line is printed as `<absolute path>:<line>: WARNING: [sphinxcontrib-matlabdomain] ... [mat.<subtype>]`.                                        | As pinned.                                                                                                   |
| CH-SIDECAR-06                                                                          | A warning about a whole sidecar doc has the location `<path>:1`.                                                                                                | As pinned.                                                                                                   |
| CH-CLASSIFY-01, CH-CLASSIFY-04, CH-FAULT-02, CH-FAULT-03, CH-FTYPE-05, CH-APICHECK-04  | A warning about a whole project file.                                                                                                                           | Changes with CHF-22 (ready): the line starts with `<path>:1`.                                                |
| CH-NAMES-08, CH-NAMES-10, CH-FAULT-01, CH-FAULT-06 to CH-FAULT-09, CH-ANCHORS-08       | `mat.not_callable` and the warnings of the walk, which are about a whole file or a folder.                                                                      | Changes with CHF-22 (ready): the line starts with `<path>:1`.                                                |
| CH-NAMES-09                                                                            | `mat.folder_name` is printed with `ERROR:` and ` [mat.folder_name]`.                                                                                            | Changes with CHF-22 (ready): the line starts with `<folder>:1`.                                              |
| CH-NAMES-12                                                                            | `suppress_warnings = ["mat.folder_name"]`.                                                                                                                      | Changes with CHF-07 (ready): the error is still printed.                                                     |
| CH-CONFIG-10                                                                           | A `mat.config` warning is printed without a location.                                                                                                           | As pinned.                                                                                                   |
| CH-APICHECK-01, CH-APICHECK-05                                                         | A finding of an error rule is printed with `ERROR:`, its location and `[mat.api_check]`; a finding of a warning rule with `WARNING:`.                           | As pinned.                                                                                                   |
| CH-APIDOC-01, CH-APIDOC-02                                                             | In a command the warnings of the index stage start with `[sphinxcontrib-matlabdomain]` and the command's own with `[scmd apidoc]`, each with `[mat.<subtype>]`. | Changes with CHF-22 (ready): a warning of the index stage about a file or a folder starts with its location. |
| CH-APIDOC-03 to CH-APIDOC-05, CH-APIDOC-07 to CH-APIDOC-10, CH-QSTART-04, CH-QSTART-06 | The warnings a command words itself, and its `mat.config` warnings, start with `[scmd apidoc]`.                                                                 | As pinned. Whether such a warning has a path is the command's to say.                                        |

No scenario shows a `mat.*` warning in a `-j` build, a path with backslashes, a `%` in a message, `show_warning_types = False`, a path that is not absolute, or `suppress_warnings = ["mat"]` next to a `mat.folder_name` error. Unit tests read the records a test logger receives: the location for each row of the location table, a Windows path made with `PureWindowsPath`, the message with a `%`, the two levels, and the record of `ERROR_SUBTYPES` against `sphinx.util.logging.is_suppressed_warning`.
