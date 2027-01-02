# `unlisted_folders`

## Purpose

`scmd unlisted-folders docs` finds the folders of MATLAB code that the docs leave out. It prints each folder below the **project root** that holds MATLAB code, or sidecar docs of the suffixes that `matlab_src_sidecar_suffixes` sets, and is in neither `matlab_src_search_path` nor `matlab_src_off_path_folders`, as a line to paste into one of the two lists. A project runs it to write its first lists, and in CI to see that a new folder of code was not forgotten: it exits with 1 while there is one, and while a folder cannot be read, since what is below it is not known.

It promises three things a reviewer can check:

- **Pasting is enough.** Paste every line it prints into one of the two lists, either one, and the next run prints nothing and exits with 0, when every folder can be read.
- **It names only what a list is missing.** No folder that a listed folder already brings, none that the exclude patterns match, none that no list could hold.
- **It changes nothing.** It writes no file, runs no other program and needs no MATLAB. No build runs it.

It hides how the project is walked, which `walk.unlisted_folders` does, and how `conf.py` is read and checked, which `command` and `config` do.

## Layer and imports

Layer 15, beside `api_check`, `apidoc` and `skills`.

- Imports: `command`, `config`, `reporting`, `walk`, `filetype`, `model`, `naming`; also `sphinx.config` and `sphinx.errors` (for `Config` and `ConfigError`) and the standard library (`argparse`, `json`, `os`, `sys`, `collections.abc`, `pathlib`).
- It imports no page code; the contract "The commands import no page code" checks it.
- Called by: `cli`, as the command `unlisted-folders`.
- It calls `command.add_directory_arguments`, `directories`, `read_conf`, `count_warnings`, `fail`, `counted` and `add_version_flag`; `config.table`, `check_start`, `check_builder`, `project_settings` and `folder_list`; `walk.unlisted_folders`; and `reporting.warn_all`.
- Calls at run time: nothing that is passed in. The file types come from `cli`; the module hands them to `config` and `walk`.

## Public interface

`cli` calls `main` with the arguments after the command name, the shipped file types, and `prog` set to `<program> unlisted-folders`, where `<program>` is `scmd` or, when it was started under that name, `sphinxcontrib-matlabdomain`. `main` returns the exit code: 0 when it prints no folder, 1 when it prints some, 2 for an error. A warning never changes it. `-h` and `-V` print their text and raise `SystemExit` with 0, as argparse does.

```python
PREFIX: str  # "[scmd unlisted-folders]"


def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd unlisted-folders"
) -> int: ...
```

```text
scmd unlisted-folders [-h] [-V] [-c CONFIGURATION_DIRECTORY] SPHINX_SOURCE_DIRECTORY
```

The two folders are `sphinx-build`'s, through `command.add_directory_arguments`, as paths from the working folder. `SPHINX_SOURCE_DIRECTORY` is the Sphinx source directory, where the relative paths of the `matlab_*` settings of `conf.py` start, as in a build; it is required, with no default. `-c`, `--conf-dir CONFIGURATION_DIRECTORY` is the configuration directory, where `conf.py` is; its default is `SPHINX_SOURCE_DIRECTORY`. The command takes no other argument and no option but `-h` and `-V`. A bad command line is argparse's usage line and error line, and `SystemExit` with 2, as for every command; without `SPHINX_SOURCE_DIRECTORY` the error is `the following arguments are required: SPHINX_SOURCE_DIRECTORY`. Below, `docs` is the Sphinx source directory and `conf` the configuration directory.

An example. A project has code at the root, in `/tools/` with its `+geom/`, `+geom/@Shape/` and `private/` folders, in `/examples/basic/` and in `/legacy/`, and only text files in `/notes/`. `conf.py` has `matlab_src_search_path = []`:

```console
$ scmd unlisted-folders docs
    "/",
    "/examples/basic/",
    "/legacy/",
    "/tools/",
scmd unlisted-folders: 4 folders with MATLAB code in no list; paste the lines into matlab_src_search_path or matlab_src_off_path_folders in docs/conf.py.
```

The exit code is 1. With `"/"` and `"/tools/"` in the search path and the other two lines in `matlab_src_off_path_folders`, the next run prints nothing and exits with 0.

### A run

1. **`conf.py`.** `command.directories` gives the two folders; a `docs` that is not a folder is an error. It reads `conf/conf.py` with `command.read_conf`, as a build reads it, inside a `count_warnings` block. A `conf` without `conf.py` is an error.
2. **The values.** It checks them with `config.check_start` and `config.check_builder` for the run `config.Run.UNLISTED_FOLDERS`. That run uses the rows of the source, as a build does: the project root, the two lists, the changes of the search path, the exclude patterns, the sidecar suffixes, the fallback encoding, `matlab_version` and the settings of the file types. A bad value of one of them stops the run. A bad value of another row is one `mat.config` warning that ends in `scmd unlisted-folders ignores it.`
3. **The settings.** `matlab_src_code_project_root` is required, and so is `matlab_src_search_path`: `[]` is enough, and is how a new project starts. Without it, the command's own error says to set it to `[]` and run the command again; it does not pass on `config`'s, which holds the MATLAB code that exports the search path, since the command is the way to write the first lists without MATLAB. Then `config.project_settings` makes the settings and checks the lists against the disk, as a build does.
4. **The walk.** Inside a `count_warnings` block with the `suppress_warnings` of `conf.py`, it gives the `mat.config` warnings of step 2 to `reporting.warn_all` with `PREFIX`, calls `walk.unlisted_folders`, and gives the walk's warnings to `reporting.warn_all`.
5. **The lines.** It prints one line on stdout for each folder that `walk.unlisted_folders` names and that a list can hold, as `config.folder_list` decides. A folder it refuses, such as one named `resources` or, on Linux and macOS, one with a backslash in its name, is left out: no list can hold it, so no build can document its files.
6. **The end.** With some lines printed, one line on stderr says how many and where to paste them. Then one line on stderr names each folder that `walk.unlisted_folders` could not read, in the same order as the folders. `main` returns 1 when it printed a folder or named one that cannot be read, else 0. A folder that cannot be read fails the run as it fails the API check: the folders below it could be in no list. The way out is to make it readable or to exclude it.

### Which folders

`walk.unlisted_folders` walks every folder below the root that the exclude patterns do not match. It names each folder that brings a project file, or a sidecar doc of `matlab_src_sidecar_suffixes`, by `naming.bringing_folder`, and is in neither list. So:

- a folder of either list is never named, and neither are the `+`, `@` and `private/` folders it brings, at any depth;
- a plain folder below one of those, such as `/+geom/data/` or `/tools/private/old/`, is named when it holds project files, since no list brings it;
- a folder below a class folder, such as `/tools/@Shape/helpers/`, is named when `matlab_version` is R2026a or later only when it brings code of a namespace folder or a class folder that `naming` names, such as `/tools/@Shape/helpers/+ns/x10.m`: from that release MATLAB calls none of the files directly in it, or in its `private/`, so listing it for those would only give `mat.not_callable` warnings. The code of its namespace and class folders has its name at every release (CHF-72). A sidecar doc below it is no code and does not count, whatever its stem. A class file directly in such a namespace folder counts, though it has no name: the walk reads no file, and the build then gives `mat.not_callable` for it, with what to change;
- a folder that holds only files of no file type, such as `/notes/` with text files, is not named; a folder that holds only sidecar docs, such as `/guides/intro.md`, is named when `.md` is in `matlab_src_sidecar_suffixes`, since listing it brings them into the build. The walk takes no sidecar doc in the Sphinx source directory or in a folder with its own `conf.py`, and `README.*` and the other names of the default exclude patterns are none;
- what the exclude patterns match is not named, nor anything below it; that includes `node_modules`, by the default pattern `**/node_modules`. Folders whose name starts with `.` and Sphinx's output are not named either: no walk enters them.

### The lines

A line is four spaces, the folder's path reference as a JSON string, and a comma: `    "/tools/",`. It is the form that the MATLAB code of the export prints, so the two can be mixed. A JSON string is a Python string too, with the same escapes, so a name with a quote or a backslash reads back as itself in `conf.py`.

The line is encoded for stdout's encoding with `backslashreplace`. A character that stdout cannot hold, such as `資` on a Windows console in code page 1252, is printed as a Python escape: `\xNN`, `\uNNNN` or `\UNNNNNNNN`. Inside the quotes of the line, Python reads the escape back as the same character.

The lines come in the order of `walk.unlisted_folders`: by the names of the folders from the root, by code point. That is the order of `walk.code_folders`, and so of MATLAB's `genpath` for the folders it gives. Whether the search path needs another order is the user's to decide: the command says nothing about the order of MATLAB's path.

stdout holds only the lines, so `scmd unlisted-folders docs > folders.txt` gives a file of lines to paste.

## Invariants

- The command writes nothing and runs no other program.
- With the lines of a run pasted into one of the two lists, a run on the same tree prints no line and returns `EXIT_OK`, when no folder of the tree is unreadable.
- stdout holds only the lines.
- The exit code is `EXIT_OK`, `EXIT_PROBLEMS` or `EXIT_USAGE`. A warning never changes it: a folder that cannot be read gives `EXIT_PROBLEMS` by the command's own line, and its `mat.parse_error` warning is printed too, and hidden by `suppress_warnings` as any warning.
- For one tree and one `conf.py` the output is the same on every run.
- Nothing here is recursive.

## Errors and warnings

The lines of this section go to stderr; stdout holds only the lines of the folders. An error ends the run with the error line `<prog>: error: <message>`, through `command.fail`, and exit code 2; the message is printed as it is, so one of `conf.py` that fails, with Sphinx's traceback, runs over several lines. A bad command line is argparse's, as said above.

| Condition                                                       | Text                                                                                                                                                                                                                     | Exit code |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| some folders are printed                                        | `<prog>: <n> folders in no list; paste the lines into matlab_src_search_path or matlab_src_off_path_folders in <conf>/conf.py.`, with `conf` as given, with `/`                                                          | 1         |
| a folder cannot be read, one line for each                      | `<prog>: <folder> cannot be read, so the folders below it are not known; make it readable, or exclude it in matlab_src_exclude_patterns.`                                                                                | 1         |
| `docs` is not a folder                                          | `<prog>: error: the Sphinx source directory '<docs>' is not a folder.`, from `command.directories`, with `docs` as given, with `/`                                                                                       | 2         |
| `conf` has no `conf.py`                                         | `<prog>: error: the configuration directory '<conf>' has no conf.py.`, from `command.read_conf`, with `conf` as given, with `/`                                                                                          | 2         |
| `conf.py` fails, or has an unknown or removed `matlab_*` name   | `<prog>: error: ` and the text of `command.read_conf`                                                                                                                                                                    | 2         |
| a bad value of a row of the source                              | `<prog>: error: ` and the text of `config`                                                                                                                                                                               | 2         |
| no `matlab_src_code_project_root`                               | `<prog>: error: matlab_src_code_project_root is required in conf.py.`                                                                                                                                                    | 2         |
| no `matlab_src_search_path`                                     | `<prog>: error: matlab_src_search_path is required with matlab_src_code_project_root. For the first lists, set matlab_src_search_path = [] in <conf>/conf.py and run the command again.`, with `conf` as given, with `/` | 2         |
| the file types cannot be made (`filetype.FileTypeError`)        | `<prog>: error: ` and its text                                                                                                                                                                                           | 2         |
| a folder in both lists, a folder in another letter case on disk | `<prog>: error: ` and the text of `config.project_settings`                                                                                                                                                              | 2         |

The first row says `1 folder` for one folder, as `command.counted` writes it.

The warnings, each in the form of `command.count_warnings`:

- `mat.config` for a bad value of a row the run does not use, with `PREFIX`;
- those of the walk, with `reporting`'s prefix: `mat.config` for a listed folder that does not exist, `mat.parse_error` for a folder that cannot be read, and the others the walk gives. It enters every folder that the exclude patterns do not match, so it can warn about a folder that a build does not enter.

`suppress_warnings` in `conf.py` hides those it names, as in a build.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                                                                                          | Status                |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| CH-UNLISTED-01 | With `matlab_src_search_path = []`, the four folders with code, without the `+`, `@` and `private/` folders of `/tools/`, `node_modules` and a folder without code; exit 1. Some listed: the rest. The lines pasted: nothing, exit 0. No `matlab_src_search_path`: the error that names `[]`, exit 2. | New with the command. |

`tests/test_unlisted_folders.py` covers the rest: the round trip into each list, with names outside ASCII and with quotes, and an index of the pasted lists without warnings; stdout in `cp1252`, `ascii` and `utf-8`; a `resources` folder and a name with a backslash; the warnings and `suppress_warnings`; and the errors of a missing `conf.py`, a syntax error, a removed name, a bad value and a release that is too old, no root and no search path. The other errors of the table are those of `command` and `config`, and their tests. `tests/test_walk.py` has the table of `walk.unlisted_folders`.
