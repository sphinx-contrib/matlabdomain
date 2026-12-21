# Reader questions for sphinxcontrib/matlab/cli.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code (`sphinxcontrib/matlab/cli.py`), its tests (`tests/test_cli.py`), ticket 15, `pyproject.toml` and the decisions, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `cli.main` do with the command line, and what exactly does it hand to a command?

Key points:

- (a) It parses only the part up to and including the first argument that is no option (the command name); everything after the name goes to the command unchanged, as `rest`, so `cli` reads no option of the command (`scmd apidoc -h` and `scmd apidoc -V` are answered by the command).
- (b) The command also gets `prog`, the program's name, a space and the command name (`scmd apidoc`), for its usage and error lines.
- (c) The reason for cutting `argv` instead of using argparse's `REMAINDER`: `REMAINDER` cannot hold an option as its first argument.

Source: (a) `cli.py` `main` (the `end` computation, `arguments[end:]`) and `tests/test_cli.py::test_the_rest_of_the_command_line_goes_to_the_command_unchanged`; (b) `cli.py` last line of `main`; (c) the comment in `cli.py` `main` and ticket 15, comment of 2026-12-20 on spec corrections.

## Q2. Which commands does `scmd` have in this PR, and what does a user see for another one such as `quickstart`? How would a maintainer add a command?

Key points:

- (a) Only `apidoc` ships in this PR; `quickstart` and `skills` come with later PRs, so the usage line is `usage: scmd [-h] [-V] {apidoc} ...` and `scmd quickstart` is an unknown command (argparse "invalid choice" error naming `apidoc` only, exit 2).
- (b) A command is one row of the `COMMANDS` table (its line in `scmd -h` and its `main`) plus its import.
- (c) The line of `apidoc` in `scmd -h` is `Generate API pages.`

Source: (a) `cli.py` `COMMANDS` and `main`, `tests/test_cli.py::test_a_missing_or_unknown_command_is_a_usage_error`, ticket 15 "Wiring" and comments; (b) `cli.py` `COMMANDS`, its comment; (c) `cli.py` `COMMANDS`, `tests/test_cli.py::test_the_help_lists_the_commands`.

## Q3. How do the file types reach a command, and what happens if they cannot be made?

Key points:

- (a) `cli` calls `file_type_list.file_types()` once per run, only for a command that takes the file types, and passes the result to the command's `main`.
- (b) If `file_types()` raises `filetype.FileTypeError`, `cli` prints `<prog>: error: <its text>` on stderr through `command.fail`, returns exit code 2 and does not call the command. Only that one call is guarded.
- (c) `cli` has no way to change the list: a test that wants other file types calls the command's `main` with its own `FileTypes` (or replaces `file_types`).

Source: (a) `cli.py` `_with_file_types`, `tests/test_cli.py::test_the_file_types_are_made_once_for_a_command_that_takes_them`; (b) `cli.py` `_with_file_types`, `command.py` `fail`, `tests/test_cli.py::test_file_types_that_cannot_be_made_are_an_error_line`; (c) `cli.py` (no parameter or option for it), `tests/test_cli.py`.

## Q4. What does `scmd` print and what exit code does it give with no command, with an unknown command, and with `-V`?

Key points:

- (a) No command: argparse's usage line, then `scmd: error: the following arguments are required: command` on stderr, exit code 2 (argparse raises `SystemExit`).
- (b) An unknown command, or an abbreviation of one (`ap`): usage line, then `scmd: error: argument command: invalid choice: '<name>'` with the choices (in this PR only `apidoc`), exit code 2; abbreviations are not accepted.
- (c) `-V` or `--version` prints `scmd <version>` on stdout and exits with 0; the line comes from `command.add_version_flag`.

Source: (a), (b) `cli.py` `main` (`allow_abbrev=False`, `required=True`), `tests/test_cli.py::test_a_missing_or_unknown_command_is_a_usage_error`; (c) `cli.py` `main`, `command.py` `add_version_flag`, `tests/test_cli.py::test_the_version_is_the_programs`.

## Q5. Under what name does the program call itself in its usage, version and error lines?

Key points:

- (a) The name is `scmd` by default.
- (b) It is `sphinxcontrib-matlabdomain` only when `argv` is `None` (the process's own arguments are used) and the file name of `sys.argv[0]` without its suffix is that name, for example `/home/x/bin/sphinxcontrib-matlabdomain` or a Windows `.exe` path; a folder of the path with that name does not count.
- (c) When `argv` is given to `main`, the name is always `scmd`; the command gets `prog` as `<name> <command>`.

Source: `cli.py` `main`, `_PROGRAM`, `_ALIAS`; `pyproject.toml` `[project.scripts]`; `tests/test_cli.py::test_the_name_is_scmd_unless_it_was_started_as_the_long_name` and `test_the_name_is_scmd_when_the_arguments_are_given`.

## Q6. What does `cli` promise about exit codes and output, which modules may it import, and what does it keep?

Key points:

- (a) It returns the command's exit code unchanged, and prints nothing of its own apart from argparse's usage, help and error lines, the version line and the error line of a `FileTypeError`. `-h`, `-V` and a usage error raise `SystemExit`; run as a program (`python -m sphinxcontrib.matlab.cli`) the module exits with what `main` returns.
- (b) It imports no page code (no domain, no documenter): the import-linter contract "The commands import no page code" lists `cli` as a source module. It sits in the top layer beside `extension`, and neither imports the other.
- (c) It keeps no state and holds no command's options or file type's name.

Source: (a) `cli.py` `main` and `__main__` block, `tests/test_cli.py::test_the_module_run_as_a_program_exits_with_the_code`; (b) `pyproject.toml` `[tool.importlinter]` layers and the contract "The commands import no page code"; (c) `cli.py` (module has only the constant names, `COMMANDS` and two functions).
