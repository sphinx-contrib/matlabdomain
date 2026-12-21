# `skills.command`

## Purpose

`scmd skills list` and `scmd skills install`: the agent skills that ship with the package, listed and copied into a project. A skill is a folder with a `SKILL.md` (the Agent Skills format) and the scripts it uses.

The module hides where the skill folders lie in the installed package and how a skill's name and description are found. It copies a skill folder as it is. Nothing in the package imports or runs a skill's scripts.

## Layer and imports

Layer 15, in the package `skills`, whose `__init__.py` is empty. The skill folders lie beside this module as package data: each folder's `SKILL.md` and `scripts/*.py`. A skill folder is no Python package (its name has hyphens and it has no `__init__.py`), so its scripts are in no layer and under no import contract.

- Imports: `command`, `owned_files`; from `owned_files` it takes `is_link`, the package's one test for a link, which counts a Windows junction as one.
- Also the standard library only: `argparse`, `importlib.resources`, `os`, `shutil`, `sys`, `textwrap`, `collections.abc`, `pathlib`. No Sphinx of its own, no file type and no page code.
- Called by: `cli`, which passes the arguments after `skills`.
- Calls at run time: nothing that is passed in. It gets no file types.

## Public interface

```python
def main(argv: Sequence[str], prog: str = "scmd skills") -> int: ...
```

Runs `scmd skills` with the arguments `argv` and returns the exit code. `prog` is the name in usage and error lines. For `-h`, `-V` and a usage error, argparse raises `SystemExit`, as in every command.

```text
scmd skills [-h] [-V] COMMAND ...
scmd skills list [-h]
scmd skills install [-h] [-d DIR] [-f] [NAME ...]
```

`-V` and `--version` come from `command.add_version_flag`. Every option has a short and a long spelling, and no abbreviation of one is taken.

### Which skills there are

A skill is each folder directly in this package that holds a `SKILL.md`. Its name is the folder's name. Its description is the value of `description:` in the front matter of `SKILL.md`, the lines between its first two `---` lines, the first of which is the file's first line (a byte-order mark before it is skipped); without such front matter, or without that line, the description is empty. The module holds no list of names: a skill is added by adding its folder. The skills are in the order of their names.

### `list`

Prints, for each skill, its name on one line and then its description, wrapped to 79 columns and indented by four spaces. A line breaks only at a space, never at a hyphen or inside a word, so a name with hyphens stays whole. Exit code 0.

### `install`

Copies skill folders into `DIR`, each to `DIR/NAME`.

- `NAME ...`: the skills to copy. Without one, every skill. A name given twice is copied once.
- `-d DIR`, `--dest DIR`: the project's skill folder, relative to the working folder. The default is `.github/skills`, where GitHub Copilot reads skills. The help text also names `.claude/skills` (Claude) and `.agents/skills` (Codex).
- `-f`, `--force`: replace what exists at `DIR/NAME`.

The steps, in this order:

1. A name that is no skill is a usage error. Nothing is copied.
2. A `DIR` that exists and is no folder is an error. Nothing is copied.
3. `DIR/NAME` exists when anything has that name: a folder, a file or a link, also a link that points nowhere. Without `--force`, each one that exists is reported and nothing is copied, not even a skill whose folder is missing.
4. With `--force`, a folder at `DIR/NAME` is removed with all it holds, and a file or a link, a Windows junction too, is removed alone; the target of a link is not touched.
5. The skill folder is copied to `DIR/NAME`, with the folders above it made as needed: the same relative paths and the same bytes, without `__pycache__` folders. One `Installed` line is printed per skill.
6. When removing or copying fails, the run stops there with one error line. Skills copied before it stay, and the folder that failed may be incomplete; a run with `--force` replaces it.

### The skill folders

Two skills ship. A script is run by the agent or the user from the installed copy, with `python <script>`; each prints a report on stdout.

| Skill                  | File                                      | Lines | What it is for                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | PR  |
| ---------------------- | ----------------------------------------- | ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --- |
| `setting-up-a-project` | `SKILL.md`                                | 261   | The steps to set up Sphinx documentation for a MATLAB project that has none: the decisions to ask the maintainer for, the environment, `scmd quickstart` (dry run, report, writing the files), help text, the home page and the API pages, the build and its warnings, the API check, preview, guide and CI, and a checklist.                                                                                                                                                                                                    | 20  |
|                        | `scripts/group_warnings.py`               | 87    | Groups the warnings of a `sphinx-build -w` file: by type (`[mat.not_callable]`) when a warning has one, else by its message with quoted names replaced. Prints each group with its count and up to `--show N` example lines, the most frequent first. Reads one file; standard library only.                                                                                                                                                                                                                                     | 20  |
| `migrating-from-0x`    | `SKILL.md`                                | 364   | The steps to migrate a project from 0.x to 1.0: learn the project, a baseline build with 0.x, the environment, `conf.py`, the layout, the pages, help text, `scmd apidoc`, the first build and its warnings, the comparison with the baseline, the API check, CI and preview, and a checklist.                                                                                                                                                                                                                                   | 21  |
|                        | `scripts/compare_inventories.py`          | 145   | Counts the objects of an `objects.inv` by role, or compares two inventories and lists what only one side has. With `--root` it maps the names of a 0.x inventory, which are written with dots, to path references through the project root. Reads only; needs Sphinx.                                                                                                                                                                                                                                                            | 21  |
|                        | `scripts/find_help_before_declaration.py` | 66    | Lists the `.m` files below a folder that have comments above their `function` or `classdef` line, each with its first comment line. 1.0 takes that block as the help text, as MATLAB's `help` does, so a licence header there must move. `--exclude GLOB` leaves files out. Reads only; standard library only.                                                                                                                                                                                                                   | 21  |
|                        | `scripts/group_warnings.py`               | 87    | The same file as in `setting-up-a-project`, byte for byte.                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 21  |
|                        | `scripts/rewrite_pages.py`                | 306   | Rewrites 0.x pages (`.rst`, `.md`) to 1.0 syntax: module directives and roles to their namespace or folder forms, 0.x names in auto directives and roles to path references, `modindex` to `mat-folderindex`, `:friend-members:` to `:access-list-members:`, and it removes `:special-members:`. It lists what it cannot rewrite under "Check by hand". Without `--write` it prints a diff and changes nothing; with `--write` it changes only the pages it was given, or found in a folder it was given. Standard library only. | 21  |

The five scripts are 637 lines. A skill's scripts import nothing of this package, so they run beside 0.x as well as beside 1.0. Their tests load each script from its file.

## Invariants

- `install` writes only below `DIR`: `DIR/NAME` for each skill it installs, and the missing folders down to it. It reads nothing of the project but whether `DIR` and `DIR/NAME` exist.
- Without `--force`, nothing that exists is removed or changed. When one `DIR/NAME` exists, nothing at all is copied.
- With `--force`, only `DIR/NAME` of the skills named is replaced. Everything else in `DIR` stays, and a link is removed, never followed.
- After `install`, `DIR/NAME` holds the files of the package's skill folder, with the same bytes, and no others.
- `list` and `install` find the skills through `importlib.resources`, so they work from an installed wheel. The wheel test checks that every `SKILL.md` and every script is in the wheel, and that this spec is not.
- Nothing in the package imports or runs a script of a skill, and no script imports the package.
- Each skill works alone: its `SKILL.md` names only scripts of its own folder. So `group_warnings.py` is in both skills, and a test keeps the two files identical (module-map notes, flag F13).
- In every `SKILL.md`, the front matter's `name` is the folder's name, and `description` is one line of 1 to 1024 characters. A test checks it; agent tools load a skill only when the two names agree.
- Adding a skill changes no line of this module.
- Every path printed has `/` on every system. On `big-update` the paths had the system's separator, and the snapshots hid it.
- A line of `list` is at most 79 columns, unless one word alone is longer.
- Nothing the module prints holds a colour code. Usage and help texts are argparse's; tests compare them with `NO_COLOR` set and `COLUMNS=80`.
- The module walks no folder tree itself: `shutil.copytree` and `shutil.rmtree` do, and nothing here is recursive. It keeps no state.

## Errors and warnings

The module raises nothing of its own and gives no `mat.*` warning. What it prints:

| Condition                                       | Stream | Text                                                                                                                                  | Exit code |
| ----------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| `list`                                          | stdout | `<NAME>`, then the description in lines of `    <text>`                                                                               | 0         |
| a skill is installed                            | stdout | `Installed <NAME> in <DIR>/<NAME>.`                                                                                                   | 0         |
| a name is no skill                              | stderr | the usage line of `scmd skills install`, then `scmd skills install: error: unknown skill <NAME>, <NAME> (the skills: <NAME>, <NAME>)` | 2         |
| `DIR` exists and is no folder                   | stderr | `scmd skills install: error: DIR '<DIR>' is not a folder.`                                                                            | 2         |
| `DIR/NAME` exists, without `--force`            | stderr | `scmd skills install: error: <DIR>/<NAME> exists`, one line for each, then `Nothing copied; --force replaces them.`                   | 1         |
| removing or copying fails (`OSError`)           | stderr | `scmd skills install: error: cannot copy <NAME> to <DIR>/<NAME> (<the system's message>).`                                            | 1         |
| no `COMMAND`, an unknown one, an unknown option | stderr | argparse's usage line and error line                                                                                                  | 2         |
| `-V`, `--version`                               | stdout | `scmd skills <version>`                                                                                                               | 0         |

The codes are `command.EXIT_OK`, `EXIT_PROBLEMS` and `EXIT_USAGE`. The error lines are printed with `command.fail`, with `<prog> install` as the program. The unknown name goes through the `install` parser's own `error`, which prints the usage line first and raises `SystemExit(2)`.

`DIR` and `DIR/NAME` are printed as `pathlib` gives them, relative when `DIR` is relative, with `/` as the separator: `-d ./a//b` prints `a/b`. An unknown name given twice is named once. A line break in a name, in `DIR` or in a system's message is printed as a space, so that each error is one line. A character that the encoding of stdout cannot hold is printed as an escape, such as `\u8cc7`.

Three things differ from `big-update`, each by a ready issue:

- CHF-47: a `DIR` that is a file ended in a Python traceback with exit code 1. It is now one error line with exit code 2, and a copy that fails for another reason is one error line with exit code 1.
- CHF-49: the unknown name had no usage line, though it exits with argparse's code. The last line for existing folders was `Nothing copied; --force replaces these folders.`, also when one of them was a file.
- CHF-48: descriptions were broken at hyphens, as in `sphinxcontrib-` / `matlabdomain`.

On `big-update` a link that points nowhere at `DIR/NAME` was replaced without `--force`. Here it counts as existing, so that nothing is removed without `--force`.

## Scenarios

| Scenario     | What it shows of this module                                                                                                                                                                         | Status                                                                                                                                                                                                                      |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-SKILLS-01 | `list`: each skill's name, then its description wrapped to 79 columns and indented by four spaces; exit code 0.                                                                                      | Changes with CHF-48 (ready): a line breaks only at a space, so `sphinxcontrib-matlabdomain` and `matlab-api-check` stay whole.                                                                                              |
| CH-SKILLS-02 | `install NAME -d DIR` copies the skill folder to `DIR/NAME` and prints one `Installed` line; a name given twice is copied once; without a name every skill is copied.                                | As pinned.                                                                                                                                                                                                                  |
| CH-SKILLS-03 | One skill's folder exists. Without `-f`: exit code 1, one error line for it, and nothing is copied, not even the missing skill. With `-f`: that folder is replaced, and other folders in `DIR` stay. | Changes with CHF-49 (ready): the last line is `Nothing copied; --force replaces them.`                                                                                                                                      |
| CH-SKILLS-04 | An unknown name: exit code 2, the error line names the unknown names and the skills, and nothing is copied. Without `-d` the skill goes to `.github/skills/NAME`.                                    | Changes with CHF-49 (ready): the usage line of `scmd skills install` comes before the error line.                                                                                                                           |
| CH-SKILLS-05 | `scmd skills` without a `COMMAND` or with an unknown one: argparse's usage and error lines, exit code 2. `scmd skills --version`: the version line, exit code 0.                                     | As pinned. The cases of `scmd` itself are `cli`'s.                                                                                                                                                                          |
| CH-SKILLS-06 | `-d` names a file.                                                                                                                                                                                   | Changes with CHF-47 (ready): `scmd skills install: error: DIR 'skills' is not a folder.`, exit code 2, no traceback, and nothing is copied. The text is no longer the system's, so the scenario need not be for POSIX only. |

CH-SKILLS-01 to 04 list or install both skills, so they pass with PR 21, which brings `migrating-from-0x`; the map counts 05 and 06 with them. PR 20 brings this module with `setting-up-a-project` and tests it with unit tests on that one skill.

No scenario covers `--force` over a file or a link, a copy that fails, the front matter, or that the two copies of `group_warnings.py` are identical. Unit tests cover them, as `tests/test_skills.py` does on `big-update`; that file also holds the tests of the scripts.
