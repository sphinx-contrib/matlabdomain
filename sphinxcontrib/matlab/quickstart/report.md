# `quickstart.report`

## Purpose

`quickstart.report` turns what a run of `scmd quickstart` found and did into the lines of its report. `quickstart.command` prints them on stdout near the end of a run, before its summary line. The report has four parts, each under its title:

- `Project:` the facts of the **project**: the MATLAB releases its files name, the MATLAB version, uv, how this package is installed, the git submodules, the search path and the sidecar docs;
- `Inventory:` the files of the index, counted by **object type**, and the lists to look at: the names whose file depends on the order of the search path, files that are not callable or not UTF-8, and the HTML theme for many API pages;
- `Help headings:` the headings of the **help text** and what napoleon can do with them, then the copyright blocks that run into help;
- `Next steps:` what to do now, numbered, with the commands to type, and their form for Windows.

It is pure: it returns lines, prints nothing, reads no file and keeps nothing between calls. It hides the wording, the order, the wrapping and the limits of the lists. It names no object type, no file type and no extension: every word for an object type is a field of its `ObjectType`, so a new file type is counted without a change here.

## Layer and imports

Layer 16, in the package `quickstart`, above `quickstart.detect` and beside `quickstart.write`; neither of the two imports the other (the contract "quickstart: the command over its parts", which arrives with `quickstart.command` in PR 19).

- Imports: `quickstart.detect`, `index`, `filetype`, `model`; also only the standard library (`textwrap`, `dataclasses`, `collections.abc`).
- Imports no Sphinx and no docutils; the contract "The project model does not import Sphinx or docutils" lists it. So it does not import `command`, which imports Sphinx, and counts its three plain words itself (below).
- From `index` it takes the type `ProjectIndex`, from `filetype` the type `FileTypes`, and from `model` the object types `NAMESPACE` and `SIDECAR`.
- Called by: `quickstart.command`, which prints the lines on stdout.
- Calls at run time: nothing that is passed in. Of the `FileTypes` it reads `object_types()`; it calls no file type.

## Public interface

`quickstart.command` builds a `Report` from what `quickstart.detect` found, what the user answered and what the run did, and calls `lines` once near the end of a run. Before it asks about `napoleon_custom_sections`, it prints `section_lines`.

```python
LIMIT = 10
WIDTH = 79


@dataclass(frozen=True)
class Report:
    facts: Facts
    index: ProjectIndex
    survey: Survey
    headings: Headings
    search_path: SearchPath
    candidates: int
    matlab_version: str
    theme: str
    markdown: bool
    sidecars: bool
    make: str  # "uv" or "plain"
    api_pages: str  # "commit" or "generate"
    pages: int
    docs: str
    dry_run: bool
    installed: bool


def lines(report: Report, file_types: FileTypes) -> tuple[str, ...]: ...
def section_lines(headings: Headings) -> tuple[str, ...]: ...
```

`Report` is everything the report shows:

- `facts`, `survey`, `headings` and `search_path` are what `quickstart.detect` found; `index` is the built index.
- `candidates` is the number of Markdown files next to the code.
- `matlab_version`, `theme`, `markdown`, `sidecars`, `make` and `api_pages` are the answers of those names.
- `pages` is the number of **API pages** that the run wrote, or in a dry run would write: `len(Result.pages)` of `apidoc.command.generate`.
- `docs` is the docs folder relative to the **project root**, with `/`.
- `dry_run` says that nothing was written; `installed` that the run added the docs dependencies with `uv add`.

`lines` gives the report, one printed line per item, in the order of the four parts. It calls `detect.inventory(report.index)` once. `section_lines` gives what is shown before the question about `napoleon_custom_sections`.

### Form

- A part starts with its title at the left edge.
- Each row below it is one paragraph, wrapped at spaces to `WIDTH` characters (a wide character, such as one of Japanese, counts as one). Its first line is indented by two spaces and its other lines by four.
- A word is never broken, also not at a hyphen. A word longer than the line stands alone on its line.
- A list shows at most `LIMIT` items, joined with `, `, and then `, and <n> more`.

For example, a row too long for one line:

```text
Help headings:
  In napoleon_custom_sections: Description (12), Outputs (12), Inputs (10),
    Input (2)
```

### Counting

A count is `<n> <word>`.

- A file's object type: `ObjectType.noun` for 1 and `ObjectType.plural` for any other number: `1 class`, `2 classes`, `3 apps`. Namespaces are counted the same way, with `model.NAMESPACE`.
- Sidecar docs: `model.SIDECAR.noun`, with `s` unless the number is 1: `2 sidecar docs`. `SIDECAR.plural` is the word of the **API check**'s summary, `sidecars`.
- `file`, `folder` and `Markdown file`: with `s` unless the number is 1, as `command.counted` gives it. A test compares the two.

### `Project:`

| Row                                                                                                                                                                                     | When                                                                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `<release> is named in <file> (<n>), <file> (<n>)`                                                                                                                                      | one for each of `facts.releases`, in their order                                                          |
| `No MATLAB release is named in the CI files, matlab.toml or a README.`                                                                                                                  | no release is named                                                                                       |
| `matlab_version: <matlab_version><note>`                                                                                                                                                | always. `<note>` is ` (<facts.version_note>)` when there is a note and the answer is the detected version |
| `uv project: yes, <facts.uv>` or `uv project: no`                                                                                                                                       | always                                                                                                    |
| `matlabdomain is installed as: <requirement> (<form>)`                                                                                                                                  | always, from `facts.install`                                                                              |
| `Git submodules, left out: <list>`                                                                                                                                                      | there are submodules                                                                                      |
| `Search path: <n> folder(s), from <source>`                                                                                                                                             | there is a project path, or the answers file has `search_path`                                            |
| `In <source>, and excluded or not a folder MATLAB finds: <list>`                                                                                                                        | `search_path.left_out` is not empty                                                                       |
| `Search path: <n> folder(s) in the order of genpath, which is a guess: no project path was read (matlab.toml, resources/project). conf.py says how to export the real one from MATLAB.` | otherwise                                                                                                 |
| `Sidecar docs on: <n> Markdown file(s) next to the code`, or `off` for `on`                                                                                                             | `markdown` is true; `on` when `sidecars` is true                                                          |

### `Inventory:`

The first row counts every file of the index once, and its numbers add up to the number of files:

```text
Inventory:
  10 files indexed: 4 functions, 2 classes, 1 script, 2 apps, 1 left out; 2
    namespaces
```

| Row                                                                                                                                                                                                         | When                                                                                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `<n> file(s) indexed<counts><unreadable><left out>; <n> namespace(s)`                                                                                                                                       | always                                                                                                      |
| `<n> sidecar doc(s)`                                                                                                                                                                                        | the index has sidecar docs                                                                                  |
| `Names whose file depends on the order of the search path (<n>; the name finds the first, which shadows the others, and they are linked by path):`                                                          | `Inventory.shadowing` is not empty                                                                          |
| `<name>: <chosen>, shadows <reference>, <reference>`                                                                                                                                                        | one for each of the first `LIMIT` names, indented by four spaces and then six; every shadowed file is shown |
| `and <n> more`                                                                                                                                                                                              | more than `LIMIT` names; indented by four spaces                                                            |
| `Not callable (<n>; on no API page, document by path): <list>`                                                                                                                                              | there are such files                                                                                        |
| `Not UTF-8 (<n>; they decode with a warning): <list>`                                                                                                                                                       | there are such files                                                                                        |
| `HTML theme <theme>: suggested for <n> API pages. furo renders the whole site tree on every page, and its build time grows with the square of the number of pages.`                                         | more than `detect.LARGE_PROJECT_PAGES` API pages (`pages`), and `theme` is `detect.LARGE_PROJECT_THEME`     |
| `HTML theme furo renders the whole site tree on every page, and its build time grows with the square of the number of pages: <n> API page(s) here. <LARGE_PROJECT_THEME> is suggested for this many pages.` | more than `detect.LARGE_PROJECT_PAGES` API pages (`pages`), and `theme` is `detect.DEFAULT_THEME`           |

- `<counts>` is `: ` and the counts of `Inventory.counts`, joined with `, `, in the order of `file_types.object_types()`; an object type without a file is left out. With the shipped file types that is functions, classes, scripts, apps. It is empty when no file has a classification.
- `<unreadable>` is `, <n> unreadable` and `<left out>` is `, <n> left out`; each is left out when its number is 0. A file without a classification is in one of the two and in no count of an object type (CHF-45). `left out` is the word of the warning that the index stage gives for such a file.
- With a theme other than those two, no row is about the theme.

### `Help headings:`

| Row                                                                | When                                |
| ------------------------------------------------------------------ | ----------------------------------- |
| `In napoleon_custom_sections: <headings>`                          | `headings.used` is not empty        |
| `Napoleon's own sections, no entry needed: <headings>`             | `headings.builtin` is not empty     |
| `Napoleon cannot match them (rename them in the code): <headings>` | `headings.unmatchable` is not empty |
| `In fewer than <SECTION_FILES> files, not used: <headings>`        | `headings.unused` is not empty      |
| `none`                                                             | all four are empty                  |

`<headings>` is a list of `<spelling> (<files>)`.

### The copyright blocks

When `survey.legal` is not empty, two paragraphs follow the help headings, the first with no indent and then two spaces, the second as a row:

```text
Copyright blocks that run into help (<n>; a blank line, not %, before such a
  block ends the help there):
  <reference>:<line>, <reference>:<line>
```

### `Next steps:`

Numbered from 1. A step is a paragraph that starts with two spaces, the number, a dot and a space, and goes on indented by five spaces. Its commands follow, one per line, indented by seven spaces and not wrapped. A step that runs `make` then gives the Windows form: a label indented by five spaces, and its commands under it as above. On Windows `make` is `.\make.bat`: PowerShell runs no file of the current folder by its bare name, and `cmd.exe` takes the form too. `make.bat` runs only its first target and reads `SPHINXOPTS` from the environment, so a build sets it first, in the syntax of each shell, and runs `clean` and `html` as two commands. In `cmd.exe` they are run with `call`, which a command typed at the prompt takes too: a batch file, such as a step of CI, that starts `make.bat` without it does not come back.

| Step                                                                                                                                                  | Commands                                                              | When                                                                                                     |
| ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `Run again without -n to write the files.`                                                                                                            |                                                                       | `dry_run`                                                                                                |
| `Lock and install the docs dependencies<after>:`                                                                                                      | `uv lock`, `uv sync --group docs`                                     | `facts.uv` is not empty, or `make` is `uv`. `<after>` is `, after the commands above` unless `installed` |
| `Install the docs dependencies (above).`                                                                                                              |                                                                       | otherwise                                                                                                |
| `Write an introduction in <docs>/index.rst.`                                                                                                          |                                                                       | always                                                                                                   |
| `Build in <docs>, with a warning for each link that does not resolve:`                                                                                | `make clean html SPHINXOPTS="-n"`; the build lines for `-n`           | always                                                                                                   |
| `Fix or explain each warning: the Warnings page of the sphinxcontrib-matlabdomain docs lists the usual fixes. Then the strict build is the CI build:` | `make clean html SPHINXOPTS="-n -W"`; the build lines for `-n -W`     | always                                                                                                   |
| `Commit the API pages. In CI, this fails when they are out of date:`                                                                                  | `make apidoc-check`; `On Windows:`, `.\make.bat apidoc-check`         | `api_pages` is `commit`                                                                                  |
| `The help-text audit; every rule is a warning at first:`                                                                                              | `make matlab-api-check`; `On Windows:`, `.\make.bat matlab-api-check` | always                                                                                                   |

The build lines for `<options>`, after the command of the step:

```text
     On Windows, where make.bat runs only its first target, in cmd.exe:
       set SPHINXOPTS=<options>
       call .\make.bat clean
       call .\make.bat html
       set SPHINXOPTS=
     In PowerShell:
       $env:SPHINXOPTS = "<options>"
       .\make.bat clean
       .\make.bat html
       Remove-Item Env:SPHINXOPTS
```

The last line of each clears `SPHINXOPTS` again: left set in the shell, `-W` would make `.\make.bat matlab-api-check` of a later step fail on the warnings of the audit. A batch file can then end with exit code 0 after a failed build, so there the build guide says to leave it out.

For example, the first steps of a dry run with the docs folder `docs`, in a project that is not a uv project and with make files that do not use uv:

```text
Next steps:
  1. Run again without -n to write the files.
  2. Install the docs dependencies (above).
  3. Write an introduction in docs/index.rst.
```

### Before the question

`section_lines`: `Help headings in <SECTION_FILES> or more files, and their variants:`, then for each of `headings.sections` two spaces and `detect.section_literal` of it. These lines are not wrapped.

## Invariants

- `lines` and `section_lines` read no file, print nothing and keep nothing between calls. The same arguments give the same lines.
- No line is longer than `WIDTH` characters unless it holds one word that is longer, and no line ends in a space. The commands, the labels of their Windows form and the lines of `section_lines` are not wrapped.
- The module names no object type, no file type and no extension. Every noun of an object type comes from `ObjectType.noun` or `ObjectType.plural`, so a file type's own object type is counted without a change here.
- A file without a classification is counted as `unreadable` or `left out` and never under an object type's noun; the numbers of the first inventory row add up to the number of files.
- The lines hold no colour code and no absolute path but the `requirement` of an editable install, which is the folder the package is installed from.
- Every path in the report has `/`: the lists are `quickstart.detect`'s, `docs` is given so, and the folder of an editable install, which `quickstart.detect` gives in the form of the system, is written with `/`. The commands of `quickstart.write` that install it give it with `/` too. The one `\` is that of `.\make.bat`, a command for Windows and no path of the project.
- Nothing here is recursive.

## Errors and warnings

The module raises nothing of its own and gives no warning. The warnings of a run (those of the index stage and of the **API pages**) are printed on stderr by `quickstart.command`; the report repeats none of them.

## Scenarios

The scenarios pass with `quickstart.command` (PR 19).

| Scenario     | What it shows of this module                                                                                                                                                                                                                                        | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-QSTART-01 | The whole report for a project with two named releases, a submodule, a search path from `matlab.toml`, sidecar docs on, `13 functions, 1 class, 1 script; 1 namespace`, `1 sidecar doc`, all four heading rows, one copyright block, and six next steps without uv. | Changes: step 4 says how to make the strict build on Windows, as step 3 does, since `make.bat` runs only its first target. The rest as pinned. Changes (PR 34): each step that runs `make` gives its Windows form, `.\make.bat`; the two builds for `cmd.exe` and for PowerShell, each with `clean` and `html` as two commands.                                                                                                                                                             |
| CH-QSTART-02 | The same report in a dry run: the step `Run again without -n to write the files.` comes first, seven steps.                                                                                                                                                         | Changes: step 4 says how to make the strict build on Windows, as step 3 does, since `make.bat` runs only its first target. The rest as pinned. Changes (PR 34): each step that runs `make` gives its Windows form, `.\make.bat`; the two builds for `cmd.exe` and for PowerShell, each with `clean` and `html` as two commands.                                                                                                                                                             |
| CH-QSTART-03 | The same report after `--force`.                                                                                                                                                                                                                                    | Changes: step 4 says how to make the strict build on Windows, as step 3 does, since `make.bat` runs only its first target. The rest as pinned. Changes (PR 34): each step that runs `make` gives its Windows form, `.\make.bat`; the two builds for `cmd.exe` and for PowerShell, each with `clean` and `html` as two commands.                                                                                                                                                             |
| CH-QSTART-04 | No release named, the note after `matlab_version`, no project path, `Sidecar docs off`, the nouns `functions`, `classes`, `script`, `apps`, `namespaces`, two duplicate names, `Help headings:` with `none`.                                                        | Changes with CHF-45 (ready): the file that is no zip container is not an app; the row reads `10 files indexed: 4 functions, 2 classes, 1 script, 2 apps, 1 left out; 2 namespaces`. The duplicates are as pinned. Changes (PR 34): the row of duplicate names becomes the names whose file depends on the order of the search path: `helper: /src/a/helper.m, shadows /src/b/helper.m`; `thing`, whose two files lie in one folder, is not listed. The Windows commands as in CH-QSTART-01. |
| CH-QSTART-06 | Two files without read permission.                                                                                                                                                                                                                                  | Changes with CHF-45 (ready): `9 files indexed: 3 functions, 2 classes, 1 script, 1 app, 2 unreadable; 2 namespaces`. Changes with CHF-46 (ready): `Duplicate MATLAB names (1; ...)` lists `helper` only. Changes (PR 34): as CH-QSTART-04.                                                                                                                                                                                                                                                  |

No scenario covers a uv project, `installed`, `api_pages` of `generate`, a list longer than `LIMIT`, more than `LIMIT` names that shadow, the not-callable and encoding rows, an index without files, an editable install, the two rows about the theme, or `section_lines`. The unit tests in `tests/test_quickstart_report.py` give `lines` a `Report` made by hand for each row of the tables above, compare the report of CH-QSTART-01 line by line, and show the plural of the test suite's made-up file type in the first inventory row of a real index (`2 gadgets`).
