# `quickstart.detect`

## Purpose

`quickstart.detect` finds what `scmd quickstart` needs to know about a **project** before it asks anything or writes a file. It looks in four places:

- **From the folder,** `facts(root)` gives the MATLAB releases that the project's files name and the default MATLAB version that follows, whether it is a uv project, its git submodules and its MATLAB project path.
- **From the running Python,** not from the folder, `facts` adds how this package is installed and whether MyST can be imported.
- **From a built index,** `survey` finds the headings of the **help text** and the copyright blocks that run into help; `napoleon_headings` turns the headings into entries of `napoleon_custom_sections`; `inventory` counts the files for the report; `suggested_theme` picks the HTML theme by the number of **API pages**.
- **From the folder and the settings,** `search_path` gives the folders for `matlab_src_search_path`.

It only reads. It writes no file, runs no program, opens no network connection and gives nothing to a logger; what it finds stays in the values it returns. A file that is missing, cannot be read or is malformed counts as not there: nothing on disk makes it raise. It hides which files tell each fact and how each is read.

## Layer and imports

Layer 16, in the package `quickstart`, whose `__init__.py` holds only its docstring. It is the lowest module of the package (the contract "quickstart: the command over its parts").

- Imports: `filetype`, `index`, `model`, `naming`, `resolution`, `walk`; also only the standard library (`collections`, `configparser`, `dataclasses`, `importlib.metadata`, `importlib.util`, `json`, `os`, `pathlib`, `re`, `stat`, `tomllib`, `types`, `typing`, `unicodedata`, `urllib`).
- Imports no Sphinx and no docutils; the contract "The project model does not import Sphinx or docutils" lists it. It does not import `subprocess`; the contract "Only quickstart.write runs other programs" checks it.
- Called by: `quickstart.command` (all of it), `quickstart.report` (`inventory`, the data classes, `SECTION_FILES`, `section_literal`, the theme names and `LARGE_PROJECT_PAGES`), `quickstart.write` (`Install`, `Section`, `SECTION_FILES`, `section_literal`).
- Calls at run time: nothing that is passed in. It calls no file type: it reads the records of a `ProjectIndex` and, for the survey, the files those records name.

**Git.** The module reads one file of git, `ROOT/.gitmodules`, as text. Every fact that needs the `git` program (whether `ROOT` is in a work tree, the author's name, uncommitted changes) is `quickstart.write.git_state`'s, and `quickstart.command` hands it on. So "reads only" holds without `subprocess`.

## Public interface

### The facts of a folder

```python
DISTRIBUTION = "sphinxcontrib-matlabdomain"


@dataclass(frozen=True)
class Install:
    form: str  # "vcs", "editable", "url" or "version"
    requirement: str


@dataclass(frozen=True)
class NamedRelease:
    release: str  # "R2024b"
    files: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ProjectPath:
    source: str  # "matlab.toml" or "resources/project"
    folders: tuple[str, ...]


@dataclass(frozen=True)
class Facts:
    releases: tuple[NamedRelease, ...]
    version: MatlabVersion
    version_note: str
    uv: str  # "uv.lock", "[tool.uv]" or ""
    pyproject: bool
    submodules: tuple[str, ...]
    project_path: ProjectPath | None
    install: Install
    myst: bool


def facts(root: Path) -> Facts: ...
def matlab_version(text: object) -> MatlabVersion: ...
```

`facts(root)` reads the folder `root`, the absolute **project root**. A file that is missing, cannot be read or is malformed is taken as not there: a fact read from one file gets its value for "not found" (`()`, `""`, `False` or `None`), and a fact read from several files skips it. A path that is no regular file, such as a FIFO or a device, is not opened, since reading one could wait for ever; TOML nested too deep for the parser is malformed. A root that cannot be listed or searched gives that value for each fact read from it. `facts` raises nothing for what is on disk. The paths of `releases` and of `project_path` are relative to `root`, with `/`. The fields:

**`releases`** are the MATLAB releases that the files of the project name.

- A release is `R`, `20`, two digits and `a` or `b`, as a whole word, in any letter case: `r2024B` counts as `R2024b`.
- The files read are those that say which MATLAB a project targets: `.github/workflows/*.yml` and `*.yaml`, `.gitlab-ci.yml`, `.circleci/config.yml`, `.travis.yml`, `azure-pipelines.yml`, `Jenkinsfile`, `matlab.toml`, and each file directly in `root` whose name starts with `readme` in any letter case. Each is read as UTF-8, with other bytes replaced.
- `NamedRelease.files` holds each file that names the release, with the number of times, sorted by file. The releases are sorted by their total number, the largest first, then by name.

**`version` and `version_note`** are the default of the `matlab_version` answer. The first row that applies decides:

| The releases named                                                                   | `version`                         | `version_note`                                     |
| ------------------------------------------------------------------------------------ | --------------------------------- | -------------------------------------------------- |
| None                                                                                 | `naming.DEFAULT_VERSION` (R2026b) | `the default; none is named`                       |
| The one named most often (the newest of a tie) is older than `naming.OLDEST_VERSION` | `OLDEST_VERSION` (R2024a)         | `the oldest supported release; <release> is named` |
| The one named most often is newer than `naming.NEWEST_VERSION`                       | `NEWEST_VERSION` (R2026b)         | `the newest supported release; <release> is named` |
| Otherwise                                                                            | the one named most often          | `""`                                               |

So `version` is always a `MatlabVersion` that `MatlabVersion.parse` accepts.

**`uv` and `pyproject`.** `uv` says why the project is a uv project: `uv.lock` when that file is there, whatever it holds; else `[tool.uv]` when `pyproject.toml` has that table (a `tool.uv` that is no table, such as `uv = false`, does not count); else `""`. `pyproject` is true when `root/pyproject.toml` exists and is valid TOML.

**`submodules`** are the `path` value of each section of `root/.gitmodules`, in file order, as git gives it (`git config --file .gitmodules`) as far as a reader without git can. `quickstart.command` takes in their place those that git gives, `write.GitState.submodules`, when git is found, and the `conf.py` that `quickstart.write` writes asks git again at each build. The file is read as git reads it, as far as `configparser` can: as UTF-8 with other bytes replaced, without interpolation, so a `%` stays; a key is found in any letter case; and no section holds defaults for the others, so `[DEFAULT]` is a section like any other. A value is read as git reads it: double quotes are dropped, and inside them `;`, `#` and white space are text; outside them `;` and `#` start a comment, and white space around the value is dropped; `\"`, `\\`, `\n`, `\t` and `\b` are escapes. A file that `configparser` refuses, such as one with a section twice, gives `()`, and so does a `path` that git refuses: another escape, or a quote that does not close. A `\` at the end of a line, which git reads as going on to the next line, gives `()` too, since `configparser` has split the lines. A `path` without a value is left out: it names no folder.

**`project_path`** is the MATLAB project path, from the first source that is there:

1. **`matlab.toml`** (a file, not a folder): the texts of `[folders] path` are the folders, in their order, with the root first. MATLAB puts the root of a project first on the path, whether the file names it or not (`tests/matlab_runs/matlab-checks-22.md`).
2. **The folder `resources/project`**, of a `.prj` project in any of its three layouts: every `.xml` file below it, found with `os.walk` in sorted order. Each `<Info ...>` tag with `Type="Relative"` gives its `Ref` as a folder. The folders are sorted folder by folder, by code point (`Alpha`, `Alpha/sub`, `Alpha b`, `beta`), the order MATLAB gives them from R2025b on; the root is there only when a tag names it. The five named XML entities (`&amp;` and the others) in them are replaced.

Each path is made relative with `/`: a `\` reads as `/`, `.` parts are dropped, and `""` is the root. A path with `..`, a drive or a leading separator leaves the root and is dropped. Then each path is spelt as the index spells its references, so that it compares with them: each part as its folder lists it, where the system finds the part under another spelling (on a system that folds case, `SRC` names the folder `src`), and the whole in NFC. A part that is not there stays as written, and so does a part that no system takes, such as one with a null character: TOML can spell it. `project_path` is `None` when there is neither source, the source cannot be read, or it names no folder.

**`install`** is how the running package is installed, from the metadata of the distribution `DISTRIBUTION` and its `direct_url.json` (PEP 610). Of two distributions of the name, the one with an `INSTALLER` file is taken.

| What the metadata says                                                                                                                            | `form`     | `requirement`                                                                                          |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------------ |
| A `vcs_info` with `vcs` and `commit_id`                                                                                                           | `vcs`      | `<DISTRIBUTION> @ <vcs>+<url>@<commit>`, as `git+https://…`                                            |
| An editable folder (`dir_info.editable` is `true`)                                                                                                | `editable` | the folder's path, as this system writes it; a host other than `localhost` gives a share, `//host/...` |
| Another URL, a `vcs_info` without both `vcs` and `commit_id`, or an editable folder whose URL `urllib` cannot parse or make a path of this system | `url`      | `<DISTRIBUTION> @ <url>`                                                                               |
| No `direct_url.json`, or one that is not UTF-8, is nested too deep for the parser or is no JSON object with a text `url`                          | `version`  | `<DISTRIBUTION>>=<version>`, without a local part (`+g<sha>`)                                          |
| No distribution found, or one without a version                                                                                                   | `version`  | `<DISTRIBUTION>`                                                                                       |

**`myst`** is true when `myst_parser` can be imported (`importlib.util.find_spec`; it is not imported).

`matlab_version(text)` is `naming.MatlabVersion.parse(text)`, with its `ValueError`. `quickstart.command` checks the `matlab_version` answer with it, since it may not import `naming`.

### From the index

```python
SECTION_FILES = 10
Section = str | tuple[str, str]


@dataclass(frozen=True)
class Survey:
    headings: tuple[tuple[str, int], ...]
    legal: tuple[str, ...]


@dataclass(frozen=True)
class Headings:
    sections: tuple[Section, ...]
    used: tuple[tuple[str, int], ...]
    builtin: tuple[tuple[str, int], ...]
    unmatchable: tuple[tuple[str, int], ...]
    unused: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Inventory:
    files: int
    counts: Mapping[str, int]
    unreadable: int
    left_out: int
    namespaces: int
    sidecars: int
    shadowing: tuple[tuple[str, str, tuple[str, ...]], ...]
    not_callable: tuple[str, ...]
    encoding: tuple[str, ...]


def survey(index: ProjectIndex) -> Survey: ...
def napoleon_headings(survey: Survey, threshold: int = SECTION_FILES) -> Headings: ...
def section_literal(section: Section) -> str: ...


@dataclass(frozen=True)
class SearchPath:
    folders: tuple[PathReference, ...]
    source: str  # "matlab.toml", "resources/project", "the answers file" or ""
    left_out: tuple[str, ...] = ()


def search_path(
    settings: ProjectSettings, file_types: FileTypes, path: ProjectPath | None
) -> SearchPath: ...
def inventory(index: ProjectIndex, file_types: FileTypes) -> Inventory: ...


DEFAULT_THEME = "furo"
LARGE_PROJECT_THEME = "shibuya"
LARGE_PROJECT_PAGES = 50


def suggested_theme(pages: int) -> str: ...
```

#### `survey`: the headings and the copyright lines

`survey(index)` reads each file of the index that has a **classification**, once; a file without one is not read, and one that cannot be read is skipped. It surveys a file only when it is text: its bytes hold no NUL byte. A path that is no regular file is not opened. A text file is decoded as UTF-8, a BOM dropped and other bytes replaced, and split into lines at `\r\n`, `\r` and `\n`, so a line number is the one an editor shows. The patterns below are ASCII, so the project's encoding does not change what is found. No file type and no extension is named: a file that is a zip container is skipped because it is not text.

It looks only at the comment blocks that can be help:

- A **comment line** starts, after white space, with `%` that is not followed by `{` or `}`. A **block** is a run of comment lines.
- A block **can be help** when no line of code stands above it, when the nearest line of code above it starts with `function` or `classdef`, or when the line right below it does.

What it finds in them:

- **`headings`.** A heading is a comment line of such a block that holds only a label and one or two colons, as `% Inputs:`. The label starts with a letter and goes on with at most 40 letters, digits, spaces and `/&()_-`. Labels are compared without case (`str.casefold`). Each label gives one pair: its most common spelling, counted by the lines that write it (the first by text of a tie), and the number of files that use it. The pairs are sorted by that number, the largest first, then by the folded label.
- **`legal`.** For each file, the first line of a help block, other than the block's first line, that holds the word `copyright`, `licence`, `license` or `restrictions` in any letter case, as `<path reference>:<line>`, the line from 1. Sorted by text. Such a block runs into the help because no line that is not a comment ends the help before it.

#### `napoleon_headings`: what napoleon can do with them

`napoleon_headings(survey, threshold)` sorts the surveyed headings by what `napoleon_custom_sections` can do with them. It takes them in the survey's order, and the first rule that applies decides:

| Rule | When                                                                                                                                              | Where the heading goes                                        |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1    | The folded label is one of napoleon's own sections (the keys of `GoogleDocstring._sections`, held as a list here; a test compares it with Sphinx) | `builtin`                                                     |
| 2    | The folded label has a character that is no letter, digit, `_` or space: napoleon never matches it                                                | `unmatchable`                                                 |
| 3    | The label is the plural or the singular (with and without a final `s`) of a label that already is a section                                       | an alias `(<spelling>, <the section's spelling>)`, and `used` |
| 4    | It is in `threshold` or more files                                                                                                                | a section, and `used`                                         |
| 5    | It does not read as a sentence                                                                                                                    | `unused`                                                      |
| 6    | It reads as a sentence (below)                                                                                                                    | in no list                                                    |

- A section of rule 4 is `(<spelling>, "params_style")` when the folded label is `input`, `output`, `option`, `input argument`, `output argument`, one of their plurals, `name value`, `name value pairs` or `name value arguments`; else the spelling alone.
- A label **reads as a sentence** when it has more than three words, or one of the words `a an the of to for in on at by with is are be this that these those which it`, written in lower case as here: `The End` does not read as one. Rule 6 leaves such a label out of every list, `unused` included.
- `sections` holds the sections in the survey's order, then the aliases, because napoleon looks a section up when it reads its alias.

`section_literal(section)` writes a section as Python source for `conf.py`: a text in double quotes (`json.dumps` without ASCII escapes), a pair as `("Input", "Inputs")`.

#### `search_path`: the folders of the search path

`search_path(settings, file_types, path)` gives the folders for `matlab_src_search_path`, and where they come from.

- With a project path, its folders in their order. `left_out` has those that the setting refuses or that bring nothing: a folder an exclude pattern matches, one that is not on disk or has another letter case there, one that a link puts outside the root, a `+`, `@`, `private` or `resources` folder, which MATLAB refuses too, and one with a name that starts with `.` in its path. The report names them.
- Without one, `walk.code_folders`: the folders that `genpath` gives for the project root. `source` is then `""`, and `conf.py` says that the order is a guess.

#### `inventory`: the counts of the report

`inventory(index, file_types)` counts the index for the report. `file_types` are those the index was built with. Each file is counted once: by its classification, as one that cannot be read, or as left out.

- `files`: all files of the index. `counts`: for each **object type** name, the files classified so, sorted by name, as a read-only mapping.
- `unreadable`: the files whose record says `unreadable`. `left_out`: the other files without a classification, such as a file that is not what its extension says. Neither is in `counts` (CHF-45).
- `namespaces`: the number of `index.namespaces`. `sidecars`: the number of `index.sidecars`.
- `shadowing`: each **MATLAB name** whose chosen file depends on the order of the search path, as `(name, chosen, shadowed)`: the text of the path reference of the file the name finds where no current folder is set, as in `conf.py`, then those of the files it **shadows**, in the order of the search path and within one folder in the order of `resolution.folder_order`; the names are sorted. A name counts when its files lie in two or more folders of the search path, as `NameTable.place` of `index.names(file_types)` places them with an empty `resolution.Context`: a file of an off-path folder or of a private folder has no place, since the name never finds it, and files of one folder alone do not depend on the order, since the kind of file decides there (`thing.mlapp` before `thing.m`). So changing the order of the folders in `matlab_src_search_path` changes the file that each listed name finds, written in its own letter case. Only a file that has a classification, is `listed`, has a MATLAB name and has no `method_of` (is no method file) counts, the files that the API pages have. Two limits follow, and the list is not every name whose lookup the order can change: a file that cannot be read is not listed and counts for no name (CHF-46), though the lookup can find it by its name; and names are compared in their letter case, so `a/Foo.m` and `b/foo.m` are two names here, while help text, which matches a name in any letter case, finds the one of the first folder.
- `not_callable`: the references, sorted, of the files with a **classification** that are `listed` and not **callable**. A file MATLAB reads by name is not `listed`.
- `encoding`: the references of the files with a `mat.encoding` warning in `warnings`, sorted.

#### `suggested_theme`: the theme by the number of API pages

`suggested_theme(pages)` is the HTML theme that the quickstart suggests for a site of `pages` **API pages**, those that `quickstart.command` will write: `LARGE_PROJECT_THEME` (`shibuya`) above `LARGE_PROJECT_PAGES` (50), else `DEFAULT_THEME` (`furo`). The number of files does not count: a build's cost grows with its pages, and fieldtrip's 5,332 files are 43 API pages by namespace.

- `furo` renders the whole site tree on every page, whatever its sidebar shows, and has no option against it. So the time of its HTML build grows with the square of the number of pages: 369 s for mtex's 1,504 pages, where a theme that collapses the tree took 32 s (`docs/user-guide/large-projects.rst`).
- 50 is a cautious choice, well below the point where the time of furo's build explodes; it is no measured limit. Measured in one process on a fast Linux machine (`docs/user-guide/large-projects.rst`), furo took 1.14 times as long as `shibuya` for 43 pages (22 s against 19 s), 1.6 times for 175 (32 s against 20 s), and about twice for some 300, a page for each of 300 namespaces (35 to 37 s against 16 to 20 s). For mtex's 1,504 pages it took 11.4 times as long, and for about 3,300 and 3,900 pages it did not end in 15 and 30 minutes, where `shibuya` took 35 to 92 s. Nothing was measured between 311 and 1,504 pages. A slower machine, and Windows above all, where a build runs in one process, scales the times up.
- `shibuya` looks much like it and stays near linear when it collapses the tree (`quickstart.write.THEME_OPTIONS`) and no toctree is wide.
- The three names are data. A project may answer with any theme.

## Invariants

- No function writes, renames or removes a file, runs a program, opens a connection or gives anything to a logger. `subprocess` is not imported.
- `facts` and `survey` raise nothing for what is on disk, and never wait on it: a file that is missing, unreadable or malformed is skipped, a path that is no regular file is not opened, and a root that cannot be searched gives the value for "not found" of each fact read from it.
- The same folder and the same index give equal results. Every data class is frozen, and none holds a list.
- `facts(root).version` is a `MatlabVersion` that `MatlabVersion.parse` accepts, whatever the files name.
- `inventory`: `sum(counts.values()) + unreadable + left_out == files`. No file without a classification is in `counts` or in `shadowing`.
- `survey` reads each file at most once and reads no file whose record has no classification.
- Every heading of `Survey.headings` is in at most one of `used`, `builtin`, `unmatchable` and `unused`. Every alias in `sections` stands after the section it names.
- `napoleon_headings(survey, threshold)` with a threshold above every count gives no section.
- The module names no file type, no extension of one and no object type. The suffix it holds is `.xml`, of the MATLAB project files, and the file names are those of CI systems.
- Nothing here is recursive: `os.walk`, and loops over lines.

## Errors and warnings

| Condition                                                                       | Type         | Message                                                                                                                                                                                        |
| ------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `matlab_version`: a text that is no version, or a release that is not supported | `ValueError` | `naming`'s: `must look like 'R2026a' or 'R2025b'; got <repr>.`, `<version> is older than the oldest supported release R2024a.`, `<version> is newer than the newest supported release R2026b.` |

The module gives no warning and prints nothing. The words the report shows for what is found here are in `quickstart/report.md`.

## Scenarios

The scenarios pass with `quickstart.command` (PR 19).

| Scenario                                 | What it shows of this module                                                                                                                                                                                                                                                                                                                                                                                               | Status                                                                                                                                                                                                                                                                                                                                                         |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-QSTART-01, CH-QSTART-02, CH-QSTART-03 | `R2024b` named three times in two files and `R2023a` once; the default version `R2024b` without a note; no uv project; the submodule `ext/lib`; the project path of `matlab.toml` with one folder, before which the root is put; 15 files in three object types, one namespace, one sidecar doc; the headings in their four lists, with `Outputs` and `Inputs` as `params_style` and `Input` as an alias; `src/legal.m:4`. | As pinned.                                                                                                                                                                                                                                                                                                                                                     |
| CH-QSTART-04                             | No release named: `R2026b` with the note `the default; none is named`. No project path. Two names of two files each, `helper` and `thing`. A file that is no zip container.                                                                                                                                                                                                                                                | Changes with CHF-45 (ready): that file has no classification, so it is in `left_out` and not in `counts`. `thing` stays a duplicate: both files are named `thing` by their own file types (FT1-R8). Changes (PR 34): only `helper` is in `shadowing`, whose files lie in `a/` and `b/`; both files of `thing` lie in the root, where the kind of file decides. |
| CH-QSTART-06                             | Two files without read permission.                                                                                                                                                                                                                                                                                                                                                                                         | Changes with CHF-45 (ready): both are `unreadable`, whatever their file type. Changes with CHF-46 (ready): `thing` is no duplicate, because one of the two files has no classification. Changes (PR 34): `shadowing` has `helper`, as in CH-QSTART-04.                                                                                                         |

No scenario covers a `.prj` project, `uv.lock` and `[tool.uv]`, the forms of an install, a release older than `R2024a` or newer than `R2026b`, a tie between releases, a malformed `.gitmodules` or `matlab.toml`, the not-callable and encoding lists, a heading that reads as a sentence, a file that is not text, or the theme of a large project. Unit tests cover them on temporary folders and on indexes built from small trees, in `tests/test_quickstart_detect.py`; the made-up file type of the test suite shows that the survey and the inventory need no change for another file type.
