# `quickstart.write`

## Purpose

`quickstart.write` does everything that `scmd quickstart` changes on disk or runs, in four groups:

- **The docs folder.** `render` fills five templates from a `Context` and gives the text of each file: `conf.py`, `index.rst`, `_static/.gitkeep`, `Makefile`, `make.bat` and, when asked for, a guide for contributors. `write_files` writes them below the docs folder, only those whose text differs, and nothing in a dry run.
- **Lines for git.** `missing_lines` tells which lines `.gitignore` and `.gitattributes` lack, and `append_lines` adds them in the file's own line-end style.
- **The docs dependencies.** `requirements` lists them; `uv_commands` gives the `uv add` commands that put them into `pyproject.toml`, and `install_lines` what to type without uv.
- **Programs.** `git_state` runs up to four `git` commands that only read; `run_uv` runs `uv add`.

It is the only module of the package that runs another program; the contract "Only quickstart.write runs other programs" checks that no other module imports `subprocess`. It decides nothing: `quickstart.command` says what to write, whether this is a dry run and which commands to run, and words every printed line. It hides the templates, the text of each file, how a line is added in a file's own line-end style, and how a program is run.

## Layer and imports

Layer 16, in the package `quickstart`, above `quickstart.detect` and beside `quickstart.report`; neither of the two imports the other. The five templates lie beside it as package data, in `quickstart/templates/`.

- Imports: `quickstart.detect`, `owned_files`; also `sphinx.util.template` (`ReSTRenderer`, which is jinja2 with the filters `e` and `heading`) and the standard library (`subprocess`, `shutil`, `json`, `dataclasses`, `pathlib`, `types`, `collections.abc`).
- It imports no page code; the contract "The commands import no page code" checks it. It imports neither `config`, `walk` nor `api_check`: the defaults and the rule names that a template needs arrive in `Context`.
- Called by: `quickstart.command`.
- Calls at run time: the programs `git` and `uv`, found on `PATH`. Nothing else is passed in.

## Public interface

`quickstart.command` calls this module in the order of its steps 4 and 8:

1. `git_state`. A file of `OUTSIDE_FILES` with uncommitted changes stops the run; a dry run says so and goes on.
2. `render`, of a `Context` made from the answers, the facts and the defaults.
3. The docs dependencies: in a uv project, in a git work tree, with `uv` found and not in a dry run, each command of `uv_commands` with `run_uv`; a status other than 0 ends the run. Otherwise the commands, or the lines of `install_lines`, are only printed.
4. The lines for git: `<docs>/_build/` for `.gitignore`, also `<docs>/API/` when the API pages are generated, and `GITATTRIBUTES_LINE` for `.gitattributes`, each as far as `missing_lines` gives it. In a git work tree `append_lines` adds them; outside one, and in a dry run, they are only printed.
5. `write_files`, with `dry_run` in a dry run.

### The files of the docs folder

```python
API_DIR = "API"
DOCS_FILES = (
    "conf.py",
    "index.rst",
    "_static/.gitkeep",
    "Makefile",
    "make.bat",
    "BUILDING_DOCS.md",
)


@dataclass(frozen=True)
class Context:
    project: str
    author: str
    copyright: str
    theme: str
    root: str
    docs: str
    matlab_version: str
    group: str
    page_size: int
    default_exclude: tuple[str, ...]
    exclude: tuple[str, ...]
    suggestions: tuple[str, ...]
    path_source: str
    submodules: bool
    markdown: bool
    sidecars: bool
    uv: bool
    generate: bool
    guide: bool
    sections: tuple[Section, ...]
    api_check_rules: tuple[str, ...]
    external_names: tuple[str, ...]
    install: tuple[str, ...]


def render(context: Context) -> Mapping[str, str | bytes]: ...
```

`Context` is everything the templates read. `root` is the **project root** relative to the docs folder and `docs` the docs folder relative to the project root, both with `/`. `uv` says that the make files run through uv, `generate` that the **API pages** are written before each build and not committed. `default_exclude`, `page_size` and `external_names` are defaults of the config table; `api_check_rules` are the rule names of the **API check**; `install` are the lines that install the docs dependencies without uv, for the guide.

`render` gives the text of each file, by its name in `DOCS_FILES`, in that order. `BUILDING_DOCS.md` is left out when `guide` is false. A text ends in exactly one line break and has LF line ends; `make.bat` is `bytes` with CRLF, because `cmd.exe` misreads labels in a file with LF; `_static/.gitkeep` is empty `bytes`. The templates are rendered with `trim_blocks` and `lstrip_blocks`. A Python value in `conf.py` is a text in double quotes (`json.dumps` without ASCII escapes) or `detect.section_literal`. A text of the context in a comment or in the title of `index.rst` has each line break as a space.

The files carry no marker of `owned_files`. Each text file says in a comment that `scmd quickstart` wrote it; `conf.py` and `BUILDING_DOCS.md` add `edit freely`. From then on a file is the project's own.

What `conf.py` holds, in this order:

| Lines                                                                                                                                                   | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| three comment lines                                                                                                                                     | the project's name; `Written by scmd quickstart (sphinxcontrib-matlabdomain); edit freely.`; the address of Sphinx's configuration page                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `import configparser`, `import os`                                                                                                                      | only with `submodules`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `project`, `copyright`, `author`                                                                                                                        | from the context                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `extensions`                                                                                                                                            | `sphinxcontrib.matlab`, `sphinx.ext.napoleon`, and `myst_parser` with `markdown`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `source_suffix`                                                                                                                                         | only with `markdown`: `.rst` and `.md`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]`, `primary_domain = "mat"`, `highlight_language = "matlab"`, a commented `smartquotes = False` | always                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `_submodule_paths(gitmodules)` and `_GITMODULES`                                                                                                        | only with `submodules`: a function that reads the `path` values of a `.gitmodules` file with `configparser`, and the path `<root>/.gitmodules` beside `conf.py`. It reads the file as `quickstart.detect` reads `submodules`, with its own copy of the rules (`_git_value`), since `conf.py` imports nothing of the package: UTF-8 with other bytes replaced, without interpolation, so a `%` stays, no section of defaults, and each value with git's quotes, escapes and comments. A file that is missing or that git refuses gives no path. A test runs both on the same table of `.gitmodules` files |
| `matlab_src_code_project_root`                                                                                                                          | `root`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `matlab_src_exclude_patterns`                                                                                                                           | a list: `default_exclude`, under a comment that a project list replaces the default; then `exclude` under `# Not documented.`; then each of `suggestions` commented out, under a comment that names `path_source`; then `*_submodule_paths(_GITMODULES)` with `submodules`. So the submodules are read again at each build                                                                                                                                                                                                                                                                               |
| `matlab_version`                                                                                                                                        | from the context                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `matlab_src_sidecar_suffixes = [".md"]`                                                                                                                 | only with `sidecars`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `matlab_apidoc_output_dir = "API"`, `matlab_apidoc_group`, `matlab_apidoc_page_size`                                                                    | `API_DIR`, `group`, `page_size`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `matlab_class_signature = True`, `matlab_add_namespace_names = False`, `matlab_auto_link = "basic"`, `autoclass_content = "class"`                      | always                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| a commented `matlab_external_names`                                                                                                                     | the list of `external_names`, each as a raw text (`r"..."`; in double quotes when it holds `"` or a line break, or ends in `\`), and one example line for a namespace of another project, under a comment that a project list replaces the default list                                                                                                                                                                                                                                                                                                                                                  |
| `matlab_api_check_rules`                                                                                                                                | a `dict` with every name of `api_check_rules` set to `"warning"`, under a comment that names `make matlab-api-check`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| six `napoleon_*` values                                                                                                                                 | Google style on, numpy style off, no admonitions for examples, notes and references, `napoleon_use_rtype = True`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `napoleon_custom_sections`                                                                                                                              | only when `sections` is not empty: one line for each, under a comment that names `detect.SECTION_FILES` and explains `params_style` and an alias                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `myst_enable_extensions = ["colon_fence", "deflist", "dollarmath"]`, `myst_heading_anchors = 6`                                                         | only with `markdown`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `html_theme`, `html_static_path = ["_static"]`                                                                                                          | `theme`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `html_theme_options`                                                                                                                                    | only when `theme` is a key of `THEME_OPTIONS`: the options of that theme, under a comment that says why. For `shibuya`: `toctree_collapse` true and `toctree_maxdepth` 8, so that a page renders only the part of the site tree it is in. `detect.LARGE_PROJECT_THEME` is a key; a test keeps it one.                                                                                                                                                                                                                                                                                                    |

The other files:

| File               | Content                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `index.rst`        | The project's name as the title (escaped, underlined with `=`); a comment that asks for an introduction; a toctree with `:maxdepth: 2` and the caption `API reference` that holds `API/index`; and, with `guide` and `markdown`, a toctree with `:maxdepth: 1` and the caption `Contributing` that holds `BUILDING_DOCS`.                                                                                                                                                                                                                                                                                                             |
| `Makefile`         | `SPHINXBUILD`, `APIDOC` (`scmd apidoc`) and `SPHINXAUTOBUILD`, each behind `uv run --frozen --group docs` with `uv`. The targets `help`, `apidoc` (`scmd apidoc --conf-dir .`), `apidoc-check` (the same with `--check`) and `livehtml` (`sphinx-autobuild` that writes the HTML to `$(BUILDDIR)/html` and, with `-d`, the doctrees to `$(BUILDDIR)/doctrees`, watches `root` (with each `$` as `$$`), ignores `.venv` and `.git` and runs `scmd apidoc --quiet` before each build). Every other target goes to `sphinx-build -M`; with `generate`, after `scmd apidoc --quiet`. So no target puts the doctrees into the HTML folder. |
| `make.bat`         | The same commands for `cmd.exe`, each target after a label and outside a `( )` block, so that a `)` in `SPHINXOPTS` ends no block; `root` has each `%` as `%%`. `cmd.exe` reads the file in the console's code page, so a `root` outside ASCII is misread there. It first checks that `uv`, or without `uv` `sphinx-build`, is found; when it is not, it says so and exits with 1.                                                                                                                                                                                                                                                    |
| `BUILDING_DOCS.md` | A guide for contributors: the set-up (`uv sync --group docs`, or the lines of `install`); with `submodules`, that they need no checkout; a table of the `make` commands; what to do when the MATLAB code changes (`make apidoc` and a commit, or nothing with `generate`; the help headings of `sections`; the copyright block after a blank line; `matlab_external_names`; with `sidecars`, the Markdown notes); the layout of the docs folder; links.                                                                                                                                                                               |
| `_static/.gitkeep` | Empty. Git keeps no empty folder, and Sphinx warns about a missing `_static`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

```python
@dataclass(frozen=True)
class Written:
    created: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()


def write_files(
    docs: Path, files: Mapping[str, str | bytes], *, dry_run: bool = False
) -> Written: ...
```

`write_files` writes each file below `docs`, in the order given, with `owned_files.write_if_changed(docs / name, text, None, dry_run=dry_run)`, and returns the names by outcome. Without a marker no file is kept: one that exists with other content is written over, and one with the same content is not touched, nor a text file that differs only by CRLF in place of LF, as a Windows checkout may give it. `quickstart.command` reaches a docs folder with files only with `--force`. Files of the folder that are not in `files` are not looked at.

### Lines outside the docs folder

```python
OUTSIDE_FILES = ("pyproject.toml", ".gitignore", ".gitattributes")
GITATTRIBUTES_LINE = "*.bat text eol=crlf"


def missing_lines(path: Path, lines: Sequence[str]) -> tuple[str, ...]: ...
def append_lines(path: Path, lines: Sequence[str]) -> None: ...
```

- `OUTSIDE_FILES`: the three files of the project root that a run may change: `pyproject.toml` through `uv add`, the other two through `append_lines`.
- `missing_lines`: those of `lines` that `path` does not hold yet as a whole line, spaces at its end and a byte-order mark at the start of the file not counted; all of them for a file that does not exist. Spaces before the text count: git reads ` docs/_build/` in `.gitignore` as another pattern, which ignores nothing of `docs/_build/`.
- `append_lines`: adds the lines to the end of `path`, each with the file's line end: CRLF when the file has one, else LF. A last line without a line end gets one first. A file that does not exist is made. Nothing else in the file changes.

### The docs dependencies

```python
BUILTIN_THEMES: frozenset[str]
SHELL_CHANGES = frozenset('$%`"!')
THEME_OPTIONS: Mapping[str, Mapping[str, object]]


def requirements(theme: str, markdown: bool, install: Install) -> tuple[str, ...]: ...
def printable(install: Install) -> bool: ...
def shell(command: Sequence[str]) -> str: ...
def pip_lines(requirements: Sequence[str], install: Install) -> tuple[str, ...]: ...
def install_lines(
    requirements: Sequence[str], install: Install, pyproject: bool
) -> tuple[str, ...]: ...
def uv_commands(
    requirements: Sequence[str], install: Install
) -> tuple[tuple[str, ...], ...]: ...
```

- `requirements`: the docs dependencies as PEP 508 texts, in this order: `sphinx>=8.0`; `install.requirement`, unless the install is editable; `myst-parser>=4,<6` with `markdown`; the theme with `-` for `_`, unless it is one of `BUILTIN_THEMES`, the themes that come with Sphinx; `sphinx-autobuild`.
- `shell`: a command as a line to type: its parts joined with spaces, a part in double quotes when it holds a space or one of `<>;@&|()^%$'`, which a shell of POSIX or `cmd.exe` reads otherwise.
- `SHELL_CHANGES`: what a POSIX shell or `cmd.exe` may change inside double quotes: `$` and `%` (a variable such as `$NAME` or `%NAME%`), `` ` `` (a command, in a POSIX shell), `"` (the end of the quotes) and `!` (bash's history, `cmd.exe`'s delayed variables). No quoting keeps all of them from both shells.
- `printable`: whether the commands that install the package may be printed for a person to type. False for an editable install from a folder that holds one of `SHELL_CHANGES`, so that no printed line installs another folder; true for every other install. A `file:` address keeps its `%20`, which names no variable.
- `pip_lines`: `pip install <requirements>`, and for an editable install that is `printable` a second line, `pip install -e <folder>`, the folder with `/`.
- `install_lines`: how to install without uv. Without a `pyproject.toml`, the lines of `pip_lines`. With one: `Add to pyproject.toml (pip install --group docs needs pip 25.1 or later):`, a `[dependency-groups]` table with the group `docs`, `or install them directly:` and the lines of `pip_lines`, the table and those lines indented by two spaces.
- `uv_commands`: `uv add --frozen --group docs <requirements>`, and for an editable install a second command, `uv add --frozen --group docs --editable <folder>`, the folder with `/`; also when it is not `printable`, since `run_uv` runs it without a shell. `quickstart.command` does not print it then.

### Running programs

```python
@dataclass(frozen=True)
class GitState:
    work_tree: bool = False
    author: str = ""
    dirty: tuple[str, ...] = ()


@dataclass(frozen=True)
class Ran:
    status: int
    output: str


def git_state(root: Path) -> GitState: ...
def uv_found() -> bool: ...
def run_uv(command: Sequence[str], root: Path) -> Ran: ...
```

Every program is run with `subprocess.run`, by the path that `shutil.which` gives for its name, without a shell, with the working folder `root` (the project root), its output captured as UTF-8 with other bytes replaced, and the environment of the process. `Ran.output` of `run_uv` is what `uv` wrote to stdout and then to stderr, without white space at the end. `git_state` reads only stdout: git writes its own warnings, such as a config file it cannot read, to stderr, and they are no path and no name.

| Program and arguments                                                                                                                    | Run by                           | What it gives                                                                                                                                                                                                                                                                                                                                                                                                                   | Changes                                                 |
| ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `git config user.name`                                                                                                                   | `git_state`                      | `author`: its output when it exits with 0, else `""`                                                                                                                                                                                                                                                                                                                                                                            | nothing                                                 |
| `git rev-parse --is-inside-work-tree`                                                                                                    | `git_state`                      | `work_tree`: it exits with 0 and prints `true`; inside the `.git` folder it prints `false`                                                                                                                                                                                                                                                                                                                                      | nothing                                                 |
| `git config --type=bool core.ignorecase`                                                                                                 | `git_state`, only in a work tree | whether git matches the paths of the next command in any letter case: it exits with 0 and prints `true`. Git sets it where the file system folds case, and matches a path in its own case even then, so `PYPROJECT.toml` would not be found for `pyproject.toml`                                                                                                                                                                | nothing                                                 |
| `git [--icase-pathspecs] --no-optional-locks status --porcelain -z --untracked-files=normal -- pyproject.toml .gitignore .gitattributes` | `git_state`, only in a work tree | `--icase-pathspecs` when the command above printed `true`. `dirty`: the paths git prints, without the two status letters, each once, sorted; with `-z` git quotes none. They are paths from the top of the work tree, so `sub/pyproject.toml` for a project root in `sub`. A renamed or copied file adds both paths; an untracked file is one of them, whatever `status.showUntrackedFiles` says. When the command fails, none. | nothing                                                 |
| `uv add --frozen --group docs ...`, a command of `uv_commands`                                                                           | `run_uv`                         | `Ran`                                                                                                                                                                                                                                                                                                                                                                                                                           | `pyproject.toml` in `root`: the dependency group `docs` |

- `git_state` changes nothing. `--no-optional-locks` keeps `git status` from writing the index file of the repository, which a dry run must not change. `author` is read also outside a work tree.
- When `git` is not found (`shutil.which`), or cannot be started, `git_state` returns `GitState()`: not in a work tree, no author, nothing dirty.
- For example, in a project root `sub` of a repository whose `pyproject.toml` is changed and whose `.gitignore` is new, git prints ` M sub/pyproject.toml` and `?? sub/.gitignore`, each ended by a NUL, and `dirty` is `("sub/.gitignore", "sub/pyproject.toml")`.
- `uv_found`: `uv` is on `PATH`. `quickstart.command` calls it before it calls `run_uv`, and never calls `run_uv` in a dry run.
- `run_uv` returns the exit status and the output; it does not raise for a status that is not 0. A program that cannot be started gives `Ran(127, <the system's message>)`.
- `--frozen` makes `uv add` leave `uv.lock` alone and install nothing. `uv add` is the only step of a run that may use the network; nothing that `quickstart.detect` found is sent anywhere.

## Invariants

- `subprocess` is imported here and in no other module of the package. The programs are the five command lines of the table. Their arguments are fixed but for the requirements of `uv add`: the theme the user answered and the requirement of the package's own install.
- `git_state`, `uv_found`, `render`, `missing_lines`, the functions of the docs dependencies and `write_files` with `dry_run` change nothing on disk.
- No function writes a CI workflow file, a file of the project's code or `uv.lock`, and none runs `git` with a command that changes the repository.
- `write_files` writes only below `docs`, and only the names it is given. `append_lines` changes only `path`. `run_uv` changes only what `uv add --frozen` changes.
- `render` reads only the templates of the package. The same context gives the same texts, and no text depends on the system: every path in a text has `/`.
- A second `write_files` with the same files returns every name in `unchanged` and leaves every time stamp.
- With `dry_run`, `write_files` returns what it would return without it.
- The `conf.py` of any context is valid Python, `command.read_conf` reads it without an error, and `config.project_settings` gives from it the project root, the exclude patterns, the **MATLAB version** and the sidecar suffixes that `quickstart.command` built its index with. So `scmd apidoc --check` on a docs folder that was just written exits with 0.
- A build of the docs folder with `-n` gives no warning of its own files (CH-QSTART-05).
- The texts of `BUILDING_DOCS.md` hold `install` as given; `render` adds no path of this machine.
- No function prints, gives a warning or keeps state, and nothing here is recursive.

## Errors and warnings

| Condition                                                   | Type                   | Message                                                                                             |
| ----------------------------------------------------------- | ---------------------- | --------------------------------------------------------------------------------------------------- |
| `write_files` or `append_lines` cannot read or write a file | `OSError`              | the system's; it passes through, and `quickstart.command` prints one error line                     |
| a template fails to render                                  | `jinja2.TemplateError` | jinja2's; the templates are the package's own, so this is a defect of the package and is not caught |

A program that is missing or fails is not an error here: it is a `GitState()` or a `Ran`. `quickstart.command` turns a `Ran` with a status other than 0 into its error line and the exit code 1.

The module gives no `mat.*` warning and prints nothing.

## Scenarios

The scenarios pass with `quickstart.command` (PR 19).

| Scenario     | What it shows of this module                                                                                                                                                                                                                          | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-QSTART-01 | The six files of the docs folder for a project with submodules, Markdown, sidecar docs, suggestions and four sections, without uv; `make.bat` with CRLF. Outside a git work tree `git_state` says so, and nothing outside the docs folder is changed. | Changes: the commented `matlab_external_names` lines of `conf.py` list the default expressions and import nothing from the package; the comment above `matlab_api_check_rules` names `make matlab-api-check` and no longer `sphinx-build -b`, which `tests/test_build_commands.py` refuses; `_submodule_paths` reads `.gitmodules` as `quickstart.detect` does, with `_git_value`, where the pinned one used `configparser` with its defaults, so `%` failed and quotes stayed. The other files are as pinned. |
| CH-QSTART-02 | `dry_run`: the same six names as created, and no file.                                                                                                                                                                                                | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-QSTART-03 | With `--force`: `index.rst` is written over a person's edits, the five other files are unchanged, and `usage.rst` is not looked at.                                                                                                                   | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-QSTART-05 | A nitpicky build of the folder that was written: no warning; the index page has the placeholder comment and the two toctrees.                                                                                                                         | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |

No scenario runs `git` in a work tree or `uv`, adds a line to `.gitignore` or `.gitattributes`, or renders the uv make files, `generate`, a context without Markdown or the lines of `install_lines`. The unit tests in `tests/test_quickstart_write.py` cover them: a temporary git repository for `git_state`, with a check that the index file keeps its time stamp, and a made-up `git` for each answer of git; a made-up `uv` on `PATH` that records its arguments, and one that fails; files with LF, with CRLF and without a last line end for `append_lines`; the rendered folder of a uv project compared with the files stored in `tests/quickstart_write/uv/`; and a rendered folder built with `-n` without a warning. The wheel test checks that the five templates are in the wheel and this spec is not.
