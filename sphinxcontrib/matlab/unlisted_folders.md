# `unlisted_folders`

## Purpose

`scmd unlisted-folders docs` prints the folders below the **project root** that hold MATLAB code and are in neither `matlab_src_search_path` nor `matlab_src_off_path_folders`, one line each, in the form to paste into one of the two lists. A project uses it to write its first lists and, in CI, to see that a new folder of code was not left out of them.

It promises three things a reviewer can check. Pasting every line it prints into one of the two lists makes the next run print nothing and exit with 0. It names no folder that the exclude patterns match, and none that a listed folder already brings. And it needs no MATLAB and writes nothing.

It hides how the project is walked, which `walk.unlisted_folders` does, and how `conf.py` is read, which `command` does.

## Layer and imports

Layer 15, beside `api_check`, `apidoc` and `skills`.

- Imports: `command`, `config`, `reporting`, `walk`, `filetype`, `model`, `naming`; also `sphinx.config` and `sphinx.errors` (for `Config` and `ConfigError`) and the standard library (`argparse`, `json`, `os`, `sys`, `collections.abc`, `pathlib`).
- It imports no page code; the contract "The commands import no page code" checks it.
- Called by: `cli`, as the command `unlisted-folders`.
- It calls `command.read_conf`, `count_warnings`, `fail`, `counted` and `add_version_flag`; `config.table`, `check_start`, `check_builder`, `project_settings` and `folder_list`; `walk.unlisted_folders`; and `reporting.warn_all`.
- Calls at run time: nothing that is passed in. The file types come from `cli`; the module hands them to `config` and `walk`.

## Public interface

```python
PREFIX: str  # "[scmd unlisted-folders]"


def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd unlisted-folders"
) -> int: ...
```

```text
scmd unlisted-folders [-h] [-V] docs
```

`docs` is the Sphinx source folder, the folder of `conf.py`, as a path from the working folder. The command takes no other argument and no option but `-h` and `-V`.

A run:

1. It reads `docs/conf.py` with `command.read_conf`, inside a `count_warnings` block. A `docs` without `conf.py` is an error.
2. It checks the values with `config.check_start` and `config.check_builder` for the run `config.Run.UNLISTED_FOLDERS`. That run uses the rows of the source, the same as a build: the project root, the two lists, the changes of the search path, the exclude patterns, the sidecar suffixes, the fallback encoding, `matlab_version` and the settings of the file types. A bad value of one of them stops the run. A bad value of another row is one `mat.config` warning that ends in `scmd unlisted-folders ignores it.`
3. `matlab_src_code_project_root` is required. `config.project_settings` makes the settings and checks the lists against the disk, as a build does. So `matlab_src_search_path` is required too: `[]` is enough, and is how a project starts. Without it the error has the MATLAB code that exports the search path.
4. Inside a `count_warnings` block with `suppress_warnings`, it gives the `mat.config` warnings of step 2 to `reporting.warn_all` with `PREFIX`, calls `walk.unlisted_folders`, and gives its warnings to `reporting.warn_all`.
5. It prints one line on stdout for each folder that `walk.unlisted_folders` names and that a list can hold. A folder that `config.folder_list` refuses, such as one named `resources` or, on Linux and macOS, one with a backslash in its name, is left out: no list can hold it, so a build can never document its files.
6. With some lines printed, one line on stderr says how many and where to paste them. It returns `EXIT_PROBLEMS`. With none, it prints nothing more and returns `EXIT_OK`.

**A line** is four spaces, the folder's path reference as a JSON string, and a comma: `    "/tools/",`. It is the form that the MATLAB code of the export prints. A JSON string is a Python string too, with the same escapes, so a name with a quote or a backslash reads back as itself. The line is encoded with `backslashreplace` for stdout's encoding, so a name that stdout cannot hold is printed with a `\u` escape, which Python also reads back as that name.

**The order** is that of `walk.unlisted_folders`: by the names of the folders from the root, by code point. It is the order of `walk.code_folders`, and so of MATLAB's `genpath` for the folders it gives. Whether the search path needs another order is the user's to decide: the command says nothing about the order of MATLAB's path.

**Which folders.** `walk.unlisted_folders` names each folder that brings a project file, by `naming.bringing_folder`, and is in neither list. So:

- a folder of either list is never named, and neither are the `+`, `@` and `private/` folders it brings, at any depth;
- a plain folder below one of those, such as `/+geom/data/` or `/tools/private/old/`, is named when it holds project files;
- a folder that holds only files of no file type, such as `/notes/` with text files, is not named;
- what the exclude patterns match, by the default `**/node_modules` too, is not named, nor anything below it; neither are folders whose name starts with `.` and Sphinx's output, which no walk enters.

## Invariants

- The command writes nothing and runs no other program.
- With the lines of a run pasted into one of the two lists, a run on the same tree prints no line and returns `EXIT_OK`.
- stdout holds only the lines, so `scmd unlisted-folders docs > folders.txt` gives a file of lines to paste.
- The exit code is `EXIT_OK`, `EXIT_PROBLEMS` or `EXIT_USAGE`. A warning never changes it.
- For one tree and one `conf.py` the output is the same on every run.
- Nothing here is recursive.

## Errors and warnings

| Condition                                                                                    | Stream | Text                                                                                                                                               | Exit code |
| -------------------------------------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| some folders are printed                                                                     | stderr | `<prog>: <n> folder(s) with MATLAB code in no list; paste the lines into matlab_src_search_path or matlab_src_off_path_folders in <docs>/conf.py.` | 1         |
| `docs` has no `conf.py`                                                                      | stderr | `<prog>: error: '<docs>' has no conf.py.`, with `docs` as given, with `/`                                                                          | 2         |
| `conf.py` fails, or has an unknown or removed `matlab_*` name                                | stderr | `<prog>: error: ` and the text of `command.read_conf`                                                                                              | 2         |
| a bad value of a row of the source                                                           | stderr | `<prog>: error: ` and the text of `config`                                                                                                         | 2         |
| no `matlab_src_code_project_root`                                                            | stderr | `<prog>: error: matlab_src_code_project_root is required in conf.py.`                                                                              | 2         |
| no `matlab_src_search_path`, a folder in both lists, a folder in another letter case on disk | stderr | `<prog>: error: ` and the text of `config.project_settings`                                                                                        | 2         |
| a bad command line                                                                           | stderr | argparse's usage and error lines                                                                                                                   | 2         |

The warnings it prints, each in the form of `command.count_warnings`:

- `mat.config` for a bad value of a row the run does not use, with `PREFIX`;
- those of the walk, such as `mat.config` for a listed folder that does not exist and `mat.parse_error` for a folder that cannot be read, with `reporting`'s prefix.

`suppress_warnings` in `conf.py` hides them, as in a build.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                                                                          | Status                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| CH-UNLISTED-01 | With `matlab_src_search_path = []`, the four folders with code, without the `+`, `@` and `private/` folders of `/tools/`, `node_modules` and a folder without code; exit 1. Some listed: the rest. The lines pasted: nothing, exit 0. No `matlab_src_search_path`: the error, exit 2. | New with the command. |

`tests/test_unlisted_folders.py` covers the rest: the round trip into each list, with names outside ASCII and with quotes; stdout in `cp1252`, `ascii` and `utf-8`; a `resources` folder and a name with a backslash; the warnings and `suppress_warnings`; and each error of the table.
