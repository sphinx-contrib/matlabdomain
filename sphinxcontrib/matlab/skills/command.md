# `skills.command`

## Purpose

`scmd skills` hands the agent skills that ship with the package to a project. `scmd skills list` prints each skill's name and description, and `scmd skills install` copies skill folders into the project's skill folder, where a coding agent finds them. A skill is a folder with a `SKILL.md` (the Agent Skills format) and the scripts it uses. `cli` calls `main`, the command.

It promises five things a reviewer can check:

- The module holds no list of skills: a skill is added by adding its folder, and no line of the module changes.
- Nothing in the package imports or runs a skill's scripts, and no script imports the package.
- `install` writes only below `DIR`, and without `--force` it removes or changes nothing that exists: when anything has the name `DIR/NAME` of one skill, no skill at all is copied.
- With `--force`, only `DIR/NAME` of the skills named is replaced, and a link, a Windows junction too, is removed, never followed.
- Every error message is one line, and every path printed has `/`, on every system.

It hides where the skill folders lie in the installed package and how a skill's name and description are found. It copies a skill folder as it is.

## Layer and imports

Layer 15, in the package `skills`, whose `__init__.py` holds only its docstring. The skill folders lie beside this module as package data: each folder's `SKILL.md` and `scripts/*.py`. A skill folder is no Python package (its name has hyphens and it has no `__init__.py`), so its scripts are in no layer and under no import contract.

- Imports: `command`, `owned_files`; from `owned_files` it takes `is_link`, the package's one test for a link, which counts a Windows junction as one.
- Also the standard library only: `argparse`, `importlib.resources`, `os`, `shutil`, `sys`, `textwrap`, `collections.abc`, `pathlib`, `typing`. No Sphinx of its own, no file type and no page code.
- Called by: `cli`, which passes the arguments after `skills`.
- Calls at run time: nothing that is passed in. It gets no file types.

## Public interface

```python
def main(argv: Sequence[str], prog: str = "scmd skills") -> int: ...
```

Runs `scmd skills` with the arguments `argv` and returns the exit code: `command.EXIT_OK` (0) when the skills were listed or copied, `EXIT_PROBLEMS` (1) when something exists at `DIR/NAME` without `--force` or a copy failed, and `EXIT_USAGE` (2) when `DIR` is no folder. `prog` is the name in usage and error lines. For `-h`, `-V` and a usage error, an unknown skill among them, argparse raises `SystemExit`, as in every command; its code is 0 for `-h` and `-V` and 2 for an error.

```text
scmd skills [-h] [-V] COMMAND ...
scmd skills list [-h]
scmd skills install [-h] [-d DIR] [-f] [NAME ...]
```

`-V` and `--version` come from `command.add_version_flag`. Every option has a short and a long spelling, and no abbreviation of one is taken.

### Which skills there are

A skill is each folder directly in this package that holds a `SKILL.md`; the module finds the folders through `importlib.resources`. Its name is the folder's name. The skills are in the order of their names.

Its description is the value of `description:` in the front matter of `SKILL.md`: the lines between its first two `---` lines, the first of which is the file's first line (a byte-order mark before it is skipped). Without such front matter, or without that line, the description is empty.

The module holds no list of names: a skill is added by adding its folder.

### `list`

For each skill, its name on one line, then its description, wrapped to 79 columns and indented by four spaces. Exit code 0. For example:

```text
setting-up-a-project
    Set up Sphinx documentation for a MATLAB project with
    sphinxcontrib-matlabdomain 1.0 from scratch - the decisions to ask for, the
```

A line breaks only at a space, never at a hyphen or inside a word, so a name with hyphens stays whole. A word longer than the line stands alone on its line.

### `install`

Copies skill folders into `DIR`, each to `DIR/NAME`.

| Argument               | Meaning                                                                                                                                                                                                   |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `NAME ...`             | the skills to copy; without one, every skill. A name given twice is copied once                                                                                                                           |
| `-d DIR`, `--dest DIR` | the project's skill folder, relative to the working folder; default: `.github/skills`, where GitHub Copilot reads skills. The help text also names `.claude/skills` (Claude) and `.agents/skills` (Codex) |
| `-f`, `--force`        | replace what exists at `DIR/NAME`                                                                                                                                                                         |

The steps, in this order:

1. A name that is no skill is a usage error. Nothing is copied.
2. A `DIR` that exists and is no folder is an error. Nothing is copied.
3. `DIR/NAME` exists when anything has that name: a folder, a file or a link, also a link that points nowhere. Without `--force`, each one that exists is reported and nothing is copied, not even a skill whose folder is missing.
4. With `--force`, a folder at `DIR/NAME` is removed with all it holds, and a file or a link, a Windows junction too, is removed alone; the target of a link is not touched.
5. The skill folder is copied to `DIR/NAME`, with the folders above it made as needed: the same relative paths and the same bytes, without `__pycache__` folders. One `Installed` line is printed per skill.
6. When removing or copying fails, the run stops there with one error line: at the first file that cannot be copied, whose own error gives the system's message, where `shutil.copytree` would go on and collect the errors as text with their paths. Skills copied before it stay, and the folder that failed may be incomplete; a run with `--force` replaces it.

For example, in a project where Claude reads the skills:

```text
$ scmd skills install setting-up-a-project -d .claude/skills
Installed setting-up-a-project in .claude/skills/setting-up-a-project.
$ scmd skills install setting-up-a-project -d .claude/skills
scmd skills install: error: .claude/skills/setting-up-a-project exists
Nothing copied; --force replaces them.
```

### The skill folders

Two skills ship with 1.0: `setting-up-a-project` comes with this module, and `migrating-from-0x` with PR 21. A script is run by the agent or the user from the installed copy, with `python <script>`; each prints a report on stdout.

| Skill                  | File                                      | Lines | What it is for                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | PR  |
| ---------------------- | ----------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --- |
| `setting-up-a-project` | `SKILL.md`                                | 274   | The steps to set up Sphinx documentation for a MATLAB project that has none: the decisions to ask the maintainer for, the environment, `scmd quickstart` (dry run, report, writing the files), help text, the home page and the API pages, the build and its warnings, the API check, preview, guide and CI, and a checklist.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 20  |
|                        | `scripts/group_warnings.py`               | 99    | Groups the warnings of a `sphinx-build -w` file: by type (`[mat.not_callable]`) when a warning has one, else by its first line with quoted names replaced. A warning goes on until the next line with a level, since a docutils message can hold the lines it is about and has its type at the end of the last one. Prints each group with its count and up to `--show N` example lines, the most frequent first. Reads one file; standard library only.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 20  |
| `migrating-from-0x`    | `SKILL.md`                                | 397   | The steps to move a project's docs from 0.x to 1.0: learn the project, a baseline build with 0.x, the environment, `conf.py` (each removed setting with its replacement), the layout, the pages, help text, `scmd apidoc`, the first build and its warnings, the comparison with the baseline, the API check, CI and preview, and a checklist. Its build commands use `-M`, or `-d` with `sphinx-autobuild`, so the doctrees stay out of the HTML folder.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 21  |
|                        | `scripts/compare_inventories.py`          | 211   | Counts the objects of an `objects.inv` by role, or compares two inventories and lists what only one side has and the objects whose role changed. With `--root` it maps the names of a 0.x inventory, which are written with dots, to path references through the project root, with the rules of `rewrite_pages.py`, which it loads from its own folder. Reads only; standard library only: it reads the inventory itself, so it needs no Sphinx.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 21  |
|                        | `scripts/find_help_before_declaration.py` | 115   | Lists the `.m` files below a folder that have comments above their `function` or `classdef` line, also a `%{ ... %}` block comment, each with its first comment line, and counts them. 1.0 takes that block as the help text, as MATLAB's `help` does, so a licence header there must move. `--exclude PATTERN` leaves out the files whose path from the folder matches. A file it cannot read is listed as such and counted apart. Reads only; standard library only.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 21  |
|                        | `scripts/group_warnings.py`               | 99    | The same file as in `setting-up-a-project`, byte for byte.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 21  |
|                        | `scripts/rewrite_pages.py`                | 596   | Rewrites 0.x pages (`.rst`, `.md`) to 1.0 syntax: module directives and roles to their namespace or folder forms, 0.x names in auto directives and roles to path references, `exception` and `:exc:` to `class` and `:class:`, `modindex`, `mat-modindex` and `mat-modindex.html` to the folder index, `:friend-members:` to `:access-list-members:`, and it removes `:special-members:` from a MATLAB directive. A class folder is its class (`@C.C` too), also in a module role, and a method file of it a member of the class; a module role of a class folder without its class file is listed. A path reference (`f.m`, also at the root) stays as it is, so a second run changes nothing. A name on the line after a directive's `::` is its argument, with a tab to the next 8 columns, as docutils reads it; a module directive that names no folder is listed. A code block (`code-block`, a literal block after `::`, a Markdown code fence) stays as it is, and a 0.x form in it is listed. Roles of another domain (`:py:class:`), and the options of another domain's directive, are left alone; after a `default-domain` of another domain, only what says `mat:` is rewritten. A page keeps its byte-order mark and its line ends; a page that is not UTF-8, cannot be read or cannot be written is left as it is and listed, and the last two make the exit status 1. It lists what it cannot rewrite under "Check by hand". Without `--write` it prints a diff and changes nothing; with `--write` it changes only the pages it was given, or found in a folder it was given. Standard library only. | 21  |

The five scripts are 1120 lines (99 + 211 + 115 + 99 + 596). A skill's scripts import nothing of this package, so they run beside 0.x as well as beside 1.0. Their tests load each script from its file, and coverage measures them as files of their folder.

## Invariants

**What `install` touches**

- `install` writes only below `DIR`: `DIR/NAME` for each skill it installs, and the missing folders down to it. It reads nothing of the project but whether `DIR` and `DIR/NAME` exist.
- Without `--force`, nothing that exists is removed or changed. When one `DIR/NAME` exists, nothing at all is copied.
- With `--force`, only `DIR/NAME` of the skills named is replaced. Everything else in `DIR` stays, and a link, a Windows junction too, is removed, never followed.
- After `install`, `DIR/NAME` holds the files of the package's skill folder, with the same bytes, and no others.

**The skill folders**

- `list` and `install` find the skills through `importlib.resources`, so they work from an installed wheel. The wheel test checks that every `SKILL.md` and every script is in the wheel, and that this spec is not. The package data takes a skill folder by the glob `*/**/*`, which matches no name that starts with `.`: a hidden file or folder of a skill is not in the wheel, so a skill has none.
- Nothing in the package imports or runs a script of a skill, and no script imports the package.
- Each skill works alone: its `SKILL.md` names only scripts of its own folder. So `group_warnings.py` is in both skills, and a test keeps the two files identical (module-map notes, flag F13).
- In every `SKILL.md`, the front matter's `name` is the folder's name, and `description` is one line of 1 to 1024 characters, without `: `, which YAML would read as a mapping. A test checks it; agent tools load a skill only when the two names agree.
- Adding a skill changes no line of this module.

**What it prints**

- Every path printed has `/` on every system.
- A line of `list` is at most 79 columns, unless one word alone is longer.
- Nothing the module prints holds a colour code. Usage and help texts are argparse's; tests compare them with `NO_COLOR` set and `COLUMNS=80`, and look for no colour code with `PYTHON_COLORS` or `FORCE_COLOR` set.
- A character that the encoding of stdout cannot hold is printed as an escape, such as `\u8cc7`.

**What the module holds**

- The module walks no folder tree itself: `shutil.copytree` and `shutil.rmtree` do, and nothing here is recursive. It keeps no state.

## Errors and warnings

The module raises nothing of its own and gives no `mat.*` warning. What it prints:

| Condition                                       | Stream | Text                                                                                                                                                                                                                                                                                       | Exit code |
| ----------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `list`                                          | stdout | `<NAME>`, then the description in lines of `    <text>`                                                                                                                                                                                                                                    | 0         |
| a skill is installed                            | stdout | `Installed <NAME> in <DIR>/<NAME>.`                                                                                                                                                                                                                                                        | 0         |
| a name is no skill                              | stderr | the usage line of `scmd skills install`, then `scmd skills install: error: unknown skill <NAME>, <NAME> (the skills: <NAME>, <NAME>)`                                                                                                                                                      | 2         |
| `DIR` exists and is no folder                   | stderr | `scmd skills install: error: DIR '<DIR>' is not a folder.`                                                                                                                                                                                                                                 | 2         |
| `DIR/NAME` exists, without `--force`            | stderr | `scmd skills install: error: <DIR>/<NAME> exists`, one line for each, then `Nothing copied; --force replaces them.`                                                                                                                                                                        | 1         |
| removing or copying fails (`OSError`)           | stderr | `scmd skills install: error: cannot copy <NAME> to <DIR>/<NAME> (<the system's message>).` The message holds no path. When `shutil.copytree` collects failures of its folders, it is `<n> of its files or folders could not be copied`; an error without a system's message gives its text | 1         |
| no `COMMAND`, an unknown one, an unknown option | stderr | argparse's usage line and error line                                                                                                                                                                                                                                                       | 2         |
| `-V`, `--version`                               | stdout | `scmd skills <version>`                                                                                                                                                                                                                                                                    | 0         |

The codes are `command.EXIT_OK`, `EXIT_PROBLEMS` and `EXIT_USAGE`. The error lines are printed with `command.fail`, with `<prog> install` as the program, and `Nothing copied; --force replaces them.` is a plain line after them. The unknown name goes through the `install` parser's own `error`, which prints the usage line first and raises `SystemExit(2)`. An unknown name given twice is named once.

`DIR` and `DIR/NAME` are printed as `pathlib` gives them, relative when `DIR` is relative, with `/` as the separator: `-d ./a//b` prints `a/b`. A line break in a name, in `DIR`, in a system's message or in an argument that argparse names (`unrecognized arguments: --bad flag`) is printed as a space, so that each error is one line: the parsers of `scmd skills` and its commands are argparse's with an `error` that joins the lines of its message.

## Scenarios

| Scenario     | What it shows of this module                                                                                                                                                                         | Status                                                                                                                                                                                                                                                                                       |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-SKILLS-01 | `list`: each skill's name, then its description wrapped to 79 columns and indented by four spaces; exit code 0.                                                                                      | Changes with CHF-48 (ready): a line breaks only at a space, so `sphinxcontrib-matlabdomain` and `matlab-api-check` stay whole. On `big-update` descriptions were broken at hyphens, as in `sphinxcontrib-` / `matlabdomain`.                                                                 |
| CH-SKILLS-02 | `install NAME -d DIR` copies the skill folder to `DIR/NAME` and prints one `Installed` line; a name given twice is copied once; without a name every skill is copied.                                | As pinned.                                                                                                                                                                                                                                                                                   |
| CH-SKILLS-03 | One skill's folder exists. Without `-f`: exit code 1, one error line for it, and nothing is copied, not even the missing skill. With `-f`: that folder is replaced, and other folders in `DIR` stay. | Changes with CHF-49 (ready): the last line is `Nothing copied; --force replaces them.`, where `big-update` had `Nothing copied; --force replaces these folders.`, also when one of them was a file.                                                                                          |
| CH-SKILLS-04 | An unknown name: exit code 2, the error line names the unknown names and the skills, and nothing is copied. Without `-d` the skill goes to `.github/skills/NAME`.                                    | Changes with CHF-49 (ready): the usage line of `scmd skills install` comes before the error line, which on `big-update` had no usage line though it exits with argparse's code.                                                                                                              |
| CH-SKILLS-05 | `scmd skills` without a `COMMAND` or with an unknown one: argparse's usage and error lines, exit code 2. `scmd skills --version`: the version line, exit code 0.                                     | As pinned. The cases of `scmd` itself are `cli`'s.                                                                                                                                                                                                                                           |
| CH-SKILLS-06 | `-d` names a file.                                                                                                                                                                                   | Changes with CHF-47 (ready): `scmd skills install: error: DIR 'skills' is not a folder.`, exit code 2, no traceback, and nothing is copied, where `big-update` ended in a Python traceback with exit code 1. The text is no longer the system's, so the scenario need not be for POSIX only. |

CH-SKILLS-01 to 04 list or install both skills, so they pass with PR 21, which brings `migrating-from-0x`; the map counts 05 and 06 with them. PR 20 brings this module with `setting-up-a-project` and tests it with unit tests on that one skill.

No scenario covers `--force` over a file or a link, a copy that fails, the front matter, or that the two copies of `group_warnings.py` are identical. Unit tests cover them, in `tests/test_skills.py`; that file also holds the tests of the scripts.
