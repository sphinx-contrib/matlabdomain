# `cli`

## Purpose

`scmd` is the one program of the package. It reads the command name, makes the **file types** if the command needs them, and hands the rest of the command line to that command's `main`. It is the one place where the tools get their file types: it calls `file_type_list.file_types()` and passes the result to the commands that read a **project**.

It promises four things a reviewer can check. The command gets everything after its name unchanged, and the name `scmd <command>` for its usage and error lines (`sphinxcontrib-matlabdomain <command>` when the program was started under that name). A command that takes the file types gets the shipped ones, made once; if they cannot be made, `cli` prints the error line and returns 2 without calling the command. Otherwise the exit code of the command is the exit code of `scmd`. And `scmd` loads no page code: no domain and no documenter.

It hides nothing else. Each command owns its options, its messages and its exit code.

It has four commands: `apidoc`, `quickstart`, `skills` and `unlisted-folders`.

## Layer and imports

Layer 17, beside `extension`. Neither imports the other.

- Imports: `file_type_list`, `apidoc.command`, `quickstart.command`, `skills.command`, `unlisted_folders`, `command`, `filetype`; also the standard library (`argparse`, `sys`, `collections.abc`, `pathlib`).
- It imports no page code; the contract "The commands import no page code" checks it. So `scmd` loads no domain and no documenter.
- Called by: the console scripts `scmd` and `sphinxcontrib-matlabdomain`, both `sphinxcontrib.matlab.cli:main`, and `python -m sphinxcontrib.matlab.cli`.
- It calls `command.add_version_flag` and `command.fail`. The version line comes from `command.add_version_flag`, so `cli` does not import `package_version`. From `filetype` it takes `FileTypeError`.
- Calls at run time: nothing that is passed in.

## Public interface

`main` is what the console scripts call. It parses the part of the command line up to and including the command name, looks the name up in the table of commands, and calls that command's `main`. It returns the command's exit code unchanged, except when the file types cannot be made (see Errors and warnings).

```python
def main(argv: Sequence[str] | None = None) -> int: ...
```

Runs `scmd` with the arguments `argv`, by default those of the process, and returns the exit code of the command. For `-h`, `-V` and a usage error, argparse raises `SystemExit`. Run as a program, the module exits with what `main` returns.

```text
scmd [-h] [-V] {apidoc,quickstart,skills,unlisted-folders} ...
```

| Command            | Calls                                             | Line in `scmd -h`                               |
| ------------------ | ------------------------------------------------- | ----------------------------------------------- |
| `apidoc`           | `apidoc.command.main(rest, file_types, prog)`     | `Generate API pages.`                           |
| `quickstart`       | `quickstart.command.main(rest, file_types, prog)` | `Set up documentation.`                         |
| `skills`           | `skills.command.main(rest, prog)`                 | `List or install the agent skills.`             |
| `unlisted-folders` | `unlisted_folders.main(rest, file_types, prog)`   | `List the folders with MATLAB code in no list.` |

- The command name is required and is one of the commands in the table; no abbreviation of it or of an option is taken.
- `rest` is everything after the command name, unchanged. `cli` reads no option of a command: `scmd apidoc -h` and `scmd apidoc -V` are answered by the command.
- `prog` is the program's name, a space and the command name: `scmd apidoc`. The command uses it in its usage and error lines.
- The program's name is `scmd`. It is `sphinxcontrib-matlabdomain` when `argv` is `None` and the process was started under that name: the file name of `sys.argv[0]` without its suffix, not a folder of its path.
- `file_types` is `file_type_list.file_types()`, called once, and only for a command that takes it.
- `-V` and `--version` come from `command.add_version_flag`: `scmd <version>`.

How `cli` cuts the command line: argparse's `REMAINDER` cannot hold an option as its first argument, so `cli` does not use it. It cuts `argv` after the first argument that is no option. It parses the part up to and including that argument, which is the command name, and the command's arguments never reach its parser. Example: `scmd apidoc -c docs -n -- -h` parses `apidoc` and calls `apidoc.command.main(["-c", "docs", "-n", "--", "-h"], file_types, "scmd apidoc")`; the command's own parser then ends the run with `scmd apidoc: error: unrecognized arguments: -- -h` and exit code 2, since `scmd apidoc` takes no argument but its options, and `--` does not pass `-h` on to anything. An option that `scmd` does not know before the name, as in `scmd --nope apidoc`, is argparse's usage error `unrecognized arguments: --nope`, with exit code 2. Without a command name, argparse reports the missing command first: `scmd --nope` and `scmd --vers` (an abbreviation is not taken) give `the following arguments are required: command`, not `unrecognized arguments`.

## Invariants

- `cli` returns the command's exit code unchanged and prints nothing of its own but argparse's usage, help and error lines, the version line, and the error line of a `FileTypeError`.
- The usage, help and error texts of `scmd` hold no colour code: the colour that argparse has from Python 3.14 on is switched off.
- `scmd skills` runs without the file types being made.
- A test that wants other file types calls a command's `main` with its own `FileTypes`; `cli` has no way to change the list.
- The module holds no command's option and no file type's name, keeps no state, and nothing here is recursive.
- Adding a command is one row of the table above and its import.

## Errors and warnings

| Condition                                                     | Stream | Text                                                                                                                                      | Exit code |
| ------------------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| no command                                                    | stderr | the usage line, then `scmd: error: the following arguments are required: command`                                                         | 2         |
| an unknown command                                            | stderr | the usage line, then `scmd: error: argument command: invalid choice: '<name>' (choose from apidoc, quickstart, skills, unlisted-folders)` | 2         |
| `-V`, `--version`                                             | stdout | `scmd <version>`                                                                                                                          | 0         |
| `file_type_list.file_types()` raises `filetype.FileTypeError` | stderr | `<prog>: error: <its text>`, through `command.fail`                                                                                       | 2         |

The first two texts are argparse's; Python releases differ in the quotes around the choices. When the program was started as `sphinxcontrib-matlabdomain`, that name stands in place of `scmd` in the usage, error and version lines. An option before the command name that `scmd` does not know ends in argparse's `unrecognized arguments` error, with exit code 2, when a command name follows it; when none does, the error is the first row's, `the following arguments are required: command`. The last row is caught only around that one call, and the command is not called. The shipped list never raises it.

`cli` gives no `mat.*` warning.

## Scenarios

| Scenario           | What it shows of this module                                                                                                                                                                                                             | Status                                                                                                                                                                                                                                |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-SKILLS-05       | `scmd` without a command and with an unknown one: argparse's usage and error lines and exit code 2. `scmd --version`: the version line and exit code 0. `scmd skills --version` is answered by the command, with the name `scmd skills`. | As pinned.                                                                                                                                                                                                                            |
| CH-SKILLS-01 to 04 | `scmd skills list` and `scmd skills install ...` reach `skills.command.main` with the rest of the command line, and its exit code is `scmd`'s.                                                                                           | As pinned here. CHF-47, CHF-48 and CHF-49 (ready) change what `skills.command` prints.                                                                                                                                                |
| CH-SKILLS-06       | The module run as a program.                                                                                                                                                                                                             | Changes with the layout (decision 15): the scenario runs `python -m sphinxcontrib.matlab.cli`, where `big-update` had `sphinxcontrib.matlab_cli`. Changes with CHF-47 (ready): exit code 2 and one error line, from `skills.command`. |
| CH-APIDOC-01 to 10 | `scmd apidoc` gets the shipped file types and the name `scmd apidoc`, which starts its error lines.                                                                                                                                      | As pinned here.                                                                                                                                                                                                                       |
| CH-QSTART-01 to 06 | `scmd quickstart` gets the shipped file types.                                                                                                                                                                                           | As pinned here.                                                                                                                                                                                                                       |
| CH-UNLISTED-01     | `scmd unlisted-folders` gets the shipped file types and the name `scmd unlisted-folders`.                                                                                                                                                | New with the command.                                                                                                                                                                                                                 |

No scenario covers the name `sphinxcontrib-matlabdomain`, `scmd -h` or a `FileTypeError`. Unit tests cover them: `main` with `sys.argv` set, the help text with `NO_COLOR` set and `COLUMNS=80`, and `file_types`, as `cli` imports it, replaced by one that raises.
