# `command`

## Purpose

What the `scmd` commands share, written once: the three exit codes, the error line, the `-V` flag, the two folders that `sphinx-build` takes, reading `conf.py` without a build, and printing and counting warnings when no Sphinx application runs.

The commands (`apidoc`, `quickstart`, `skills`, `unlisted-folders`) and `cli` call it. It promises three things a reviewer can check. A command that reads `conf.py` takes the two folders of `sphinx-build`, the Sphinx source directory and the configuration directory, in `sphinx-build`'s form, so the relative paths of the `matlab_*` settings of `conf.py` start where a build with the same two folders starts them. It runs `conf.py` as `sphinx-build` does, without `-D` values, tags or extensions, so every `matlab_*` value, default, rebuild word and type is a build's, and an unknown or removed `matlab_*` name is refused with a build's error. And a warning printed by a command looks and is suppressed as it would be in a build, but for the two differences that `count_warnings` lists.

It hides how `conf.py` is run and how Sphinx's logger is taken over for the time of a run. It knows no command: each command words its own messages and decides which exit code a result gets.

## Layer and imports

Layer 14.

- Imports: `config`, `filetype`, `package_version`; also Sphinx (`sphinx.config`, `sphinx.errors`, `sphinx.util.tags`, `sphinx.util.logging`) and the standard library (`argparse`, `logging`, `sys`, `collections.abc`, `contextlib`, `dataclasses`, `pathlib`).
- It imports no page code; the contract "The commands import no page code" checks it.
- Called by: `apidoc.command`, `quickstart.command`, `skills.command`, `unlisted_folders` and `cli`.
- It calls `config.table`, `config.register` and `config.check_names`, and `package_version.version`. From `filetype` it takes the type `FileTypes`. It does not import `reporting`: `count_warnings` prints the records that `reporting.warn` gives to Sphinx's logger, whoever calls it.
- Calls at run time: nothing that is passed in. The file types come from `cli` as an argument, and `command` only hands them to `config.table`.

## Public interface

Twelve names: the three exit codes, `fail` for the error line, `counted` for summary lines, `add_version_flag`, `add_directory_arguments` and `directories` with their `Directories`, `read_conf`, and `count_warnings` with its `WarningCount`. A command uses them as in this sketch, which is no command of the package; `apidoc.command` has the real steps:

```python
def main(argv: list[str], file_types: FileTypes) -> int:
    parser = argparse.ArgumentParser(prog="scmd apidoc")
    add_version_flag(parser)  # -V prints "scmd apidoc <version>" and exits with 0
    add_directory_arguments(parser)  # SPHINX_SOURCE_DIRECTORY and --conf-dir
    args = parser.parse_args(argv)  # a bad command line exits with EXIT_USAGE
    try:
        folders = directories(args)  # raises ConfigError for a source that is no folder
        with count_warnings() as early:  # Sphinx's own warnings while conf.py runs
            conf = read_conf(folders.conf, file_types)
        # config.project_settings(conf, folders.source, file_types): the
        # relative paths start at the Sphinx source directory.
        # config.check_start and config.check_builder raise ConfigError for a
        # bad value the command uses and return mat.config warnings for the
        # others; config.project_settings raises ConfigError too.
        ...
    except ConfigError as error:
        return fail("scmd apidoc", str(error))  # the error line, EXIT_USAGE
    with count_warnings(conf.suppress_warnings) as counter:
        ...  # the mat.config warnings and the work's go to reporting.warn
    print(f"... {counted(early.count + counter.count, 'warning')}.")
    return EXIT_OK  # or EXIT_PROBLEMS when the answer is no
```

### Exit codes

```python
EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_USAGE = 2
```

| Code            | Meaning                                                        | Used for                                                                                                                                                                                                             |
| --------------- | -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `EXIT_OK`       | The command did what it was asked. Warnings do not change it.  | every run that completes; `-h` and `-V`                                                                                                                                                                              |
| `EXIT_PROBLEMS` | The command ran, and the answer is no or the work failed.      | `scmd apidoc --check` finds a page to change; `scmd skills install` finds something in the way without `--force`, or a copy fails; `scmd quickstart` when `uv add` fails or the run is interrupted                   |
| `EXIT_USAGE`    | The command cannot start as it was asked. Nothing was written. | a bad command line (argparse's own code); an error in `conf.py` or in a `matlab_*` value the command uses; an unknown skill name, or a skill folder that is a file; `scmd quickstart` when it stops before it writes |

### The error line

```python
def fail(prog: str, message: str, code: int = EXIT_USAGE) -> int: ...
```

Prints `<prog>: error: <message>` on stderr and returns `code`. `prog` is the command as the user typed it, such as `scmd apidoc` or `scmd skills install`. A command ends with `return fail(...)`. The form is argparse's own error line, without the usage line before it.

### Counting in a summary

```python
def counted(number: int, noun: str) -> str: ...
```

`<number> <noun>`, with `s` after the noun unless the number is 1: `1 page`, `0 pages`, `2 warnings`. The commands use it for their summary lines.

### The version flag

```python
def add_version_flag(parser: argparse.ArgumentParser) -> None: ...
```

Adds `-V` and `--version` to `parser`, with the help text `show the version and exit`. Either prints `<prog> <version>` on stdout, with the parser's `prog` and `package_version.version()`, and exits with 0. The line is printed as it is, not through argparse's formatter, so it holds no colour code. `cli` and every command's parser get the flag this way.

### The two folders

```python
@dataclass(frozen=True)
class Directories:
    source: Path  # the Sphinx source directory, as given
    conf: Path  # the configuration directory, as given


def add_directory_arguments(parser: argparse.ArgumentParser) -> None: ...
def directories(args: argparse.Namespace) -> Directories: ...
```

`add_directory_arguments` adds the two folders of `sphinx-build` to a command's parser, in `sphinx-build`'s form:

| Argument or option                         | Help line                                                                          |
| ------------------------------------------ | ---------------------------------------------------------------------------------- |
| `SPHINX_SOURCE_DIRECTORY`                  | `the Sphinx source directory, where the pages are`                                 |
| `-c`, `--conf-dir CONFIGURATION_DIRECTORY` | `the configuration directory, where conf.py is (default: SPHINX_SOURCE_DIRECTORY)` |

The positional is required, as `SOURCE_DIR` is in `sphinx-build`: there is no default to the working folder, and a command line without it is argparse's usage error `the following arguments are required: SPHINX_SOURCE_DIRECTORY` with `EXIT_USAGE`. The option keeps Sphinx's name, `--conf-dir`. The metavars and help lines use the words of `GLOSSARY.md`, not `sphinx-build`'s `SOURCE_DIR` and `PATH`.

`directories` reads them back from the parsed command line. `source` is the positional as given; `conf` is `--conf-dir` as given, or `source` when it is not given or is empty: `sphinx-build` takes its source directory for an empty `--conf-dir`, which a line such as `scmd apidoc "$(SOURCEDIR)" --conf-dir "$(CONFDIR)"` gives when the variable is not set. A `source` that is not a folder is a `ConfigError`, as `sphinx-build` stops when it cannot find its source directory. It does not look for `conf.py`: `read_conf` does. A command then reads `conf.py` from `conf`, and makes the relative paths of its settings absolute from `source`, so they start where a build with the same two folders starts them: `sphinx-build --conf-dir ci/strict docs out` and `scmd apidoc docs --conf-dir ci/strict` both read `ci/strict/conf.py` and start `matlab_src_code_project_root` at `docs`.

### Reading `conf.py`

```python
def read_conf(folder: Path, file_types: FileTypes) -> Config: ...
```

Runs `folder/conf.py` as `sphinx-build` does and returns Sphinx's `Config` with the `matlab_*` table added. No build starts.

- `folder` is the configuration directory, as given on the command line: `Directories.conf`.
- `conf.py` runs through `Config.read`, with the working folder changed to `folder` while it runs, without `-D` values and with no tag set.
- No Sphinx application is made and no extension is loaded, so no `setup()` runs. The values of other extensions are not known to the `Config`.
- Every row of `config.table(file_types)` is added with `config.register`, which gets the `add` method of the `Config` where a build gives it `app.add_config_value`. So the default, the rebuild word and the types are those a build registers.
- `config.check_names` then refuses an unknown or removed `matlab_*` name, whatever its value.
- `suppress_warnings` must be a list, a tuple or a set.
- A value is read as an attribute: `conf.matlab_version` is the value of `conf.py`, or the table's default.

Sphinx may log a warning while it reads `conf.py`, such as the one for `language = None`. Outside a `count_warnings` block Python prints it bare and nothing counts it, so a command that wants it printed and counted calls `read_conf` inside a block without `suppress`, since `suppress_warnings` is not known yet.

It does not check the `matlab_*` values. The command does that next, with `config.check_start` and `config.check_builder` for its own run, and reads the project settings with `config.project_settings(conf, source, file_types)`, with `source` the absolute `Directories.source`. Every check raises `sphinx.errors.ConfigError`; the command catches that type once and ends with `fail`.

### Warnings without an application

```python
class WarningCount:
    count: int


def count_warnings(
    suppress: Collection[str] = (),
) -> AbstractContextManager[WarningCount]: ...
```

For the time of the `with` block, every record at warning level or above that is given to a logger of Sphinx's namespace is printed on stderr and counted. `count` is the number printed so far; a command reads it after the block for its summary line.

- A record is printed as `<location>: <LEVEL>: <message> [<type>.<subtype>]`. `LEVEL` is `WARNING` for a record at warning level and `ERROR` for a higher one. The location with its colon is left out for a record without one, and the bracket for a record without a type; a record with a type and no subtype ends in `[<type>]`. This is what a build prints, without colour. A record with `exc_info` or `stack_info` prints its traceback or stack after the first line, as a build does; the bracket stays on the first line. A subtype without a type gives no bracket.
- `suppress` is the `suppress_warnings` of `conf.py`. A record that it names, by Sphinx's own rule (`sphinx.util.logging.is_suppressed_warning` on the record's type and subtype), is neither printed nor counted. A command without a `conf.py` passes nothing.
- The message and the location are printed as `reporting` made them. `reporting` gives a location as text.
- Records below warning level are dropped.
- Two differences from a build: a record above error level prints `ERROR`, and a record logged with `once=True` is printed and counted each time. No record of the package is either.
- Blocks do not nest: while an inner block runs, the outer block prints and counts nothing.

A command gives its warnings to `reporting.warn` inside the block: those of the index stage, which `index.build` returns as data, and its own.

## Invariants

- `EXIT_OK`, `EXIT_PROBLEMS` and `EXIT_USAGE` are 0, 1 and 2, and `EXIT_USAGE` is the code argparse exits with.
- `fail` prints one message on stderr and nothing on stdout, returns its `code` and never exits.
- `-V` prints the same version for `scmd` and for every command.
- `read_conf` makes no Sphinx application, loads no extension, reads no project file and writes nothing. `conf.py` is the project's own code and is trusted.
- For one `conf.py`, every `matlab_*` value that `read_conf` returns equals the value of a build without `-D`, and so do the default, the rebuild word and the types of every row. A test compares the two for every `conf.py` of the fixtures and of the docs.
- `read_conf` leaves the working folder as it was, also when `conf.py` fails.
- A command that reads `conf.py` takes both folders through `add_directory_arguments`, and starts the relative paths of its `matlab_*` settings at `Directories.source`, never at `Directories.conf` or the working folder. A test runs each such command with the configuration directory apart from the Sphinx source directory, and builds with the same two folders.
- An `Exception` or a `sys.exit()` in `conf.py`, and a bad `matlab_*` name, each reach the command as one `ConfigError`. So a command never ends in an uncaught exception or in Sphinx's crash report because of `conf.py`, on every supported Sphinx.
- Inside `count_warnings`, a warning is printed once and counted once, and `count` equals the number of records printed. A message of several lines is one record.
- `suppress_warnings` hides the same warnings in a command as in a build. What it cannot hide in a build (the `mat.folder_name` error, CHF-07) it cannot hide here: `reporting` makes that record so that Sphinx's rule does not match it.
- After the block, also when it raises, Sphinx's logger has the `handlers`, the level and the `propagate` flag it had before. This is the only state the module touches, and it keeps none between calls.
- A record never changes an exit code.
- Nothing this module prints holds a colour code, whatever the terminal, `NO_COLOR` and `FORCE_COLOR` say. Usage and help texts are argparse's, which colours them on a terminal from Python 3.14; tests that compare them set `NO_COLOR`.
- The module changes no text it prints. Paths in messages and locations have `/` on every system because their producers write them so.
- The module names no command and no file type, and nothing here is recursive.

## Errors and warnings

Exceptions of `directories` and `read_conf`. Each is a `sphinx.errors.ConfigError`.

| Condition                                                | Message                                                                                                                                                                                   |
| -------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Directories.source` is not a folder (`directories`)     | `the Sphinx source directory '<source>' is not a folder.`, with the folder as given, as `Path.as_posix()` writes it.                                                                      |
| `folder/conf.py` is not a file                           | `the configuration directory '<folder>' has no conf.py.` The folder is printed as given, as `Path.as_posix()` writes it. Without `--conf-dir` it is the Sphinx source directory as given. |
| `conf.py` has a syntax error                             | Sphinx's: `There is a syntax error in your configuration file: <error>`                                                                                                                   |
| `conf.py`, or a module it imports, calls `sys.exit()`    | Sphinx's: `The configuration file (or one of the modules it imports) called sys.exit()`                                                                                                   |
| `conf.py` raises another exception                       | Sphinx's: `There is a programmable error in your configuration file:`, a blank line and the traceback                                                                                     |
| `conf.py` raises a `ConfigError`                         | its own; it passes through                                                                                                                                                                |
| an unknown `matlab_*` name                               | `config`'s, from `check_names`: `<name> is not a configuration value<hint>; … Correct or delete these names in conf.py (a helper variable must not start with matlab_).`                  |
| a removed name                                           | `config`'s, from `check_names`: `<name> was removed: <advice>. Remove it from conf.py.`, or `Remove them` for several                                                                     |
| `suppress_warnings` is a `str`, or no list, tuple or set | `suppress_warnings must be a list, not <value>.` with the value's `repr`                                                                                                                  |

What a command prints with this module:

| Line                                                | Stream | When                                                                                                    |
| --------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------- |
| `<prog>: error: <message>`                          | stderr | `fail`. For a `ConfigError` the message is the error's text; a traceback inside it is printed as it is. |
| `<prog> <version>`                                  | stdout | `-V`, `--version`                                                                                       |
| `<location>: <LEVEL>: <message> [<type>.<subtype>]` | stderr | each record inside `count_warnings` that is not suppressed, as "Warnings without an application" says   |

A bad `matlab_*` value is not this module's to find, but its outcome has the shared form. A value the command uses stops it: one error line with `config`'s text and `EXIT_USAGE`. A value that only a build uses is one `mat.config` warning, which `config` returns as data and the command gives to `reporting.warn` inside `count_warnings`; the run goes on with `EXIT_OK`.

A `sphinx-build` on Sphinx 8.2 or later shows a `ConfigError` inside Sphinx's crash report (CHF-01, `wontfix`). A command does not: it catches the error and prints the one line.

This module words no `mat.*` warning.

## Scenarios

| Scenario                 | What it shows of this module                                                                                                                                                                                                                                                                  | Status                                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| CH-APIDOC-07             | Seven `conf.py` errors each give one `scmd apidoc: error:` line and exit 2, and nothing is written. The unknown names and the removed name are found by `read_conf`. A bad value that only a build uses is printed as `WARNING: … [mat.config]`, counted as `1 warning`, and the run exits 0. | As pinned.                                                                                          |
| CH-APIDOC-01, 02, 08, 09 | The warnings of the index stage and of the command are printed on stderr in Sphinx's form, counted in the summary line, and leave the exit code 0.                                                                                                                                            | As pinned. Whether a line starts with a location is `reporting`'s to say (CHF-22).                  |
| CH-APIDOC-03, 04, 05, 10 | `suppress_warnings = ["mat.not_callable"]` in `conf.py` keeps those warnings off stderr and out of the count. `--check` on pages that would change exits 1.                                                                                                                                   | As pinned.                                                                                          |
| CH-QSTART-03             | A stop before anything is written is one `scmd quickstart: error:` line and exit 2.                                                                                                                                                                                                           | As pinned.                                                                                          |
| CH-QSTART-04, 06         | A command without a `conf.py` prints and counts every warning; exit 0.                                                                                                                                                                                                                        | As pinned. CHF-45 and CHF-46 (ready) change what is warned about, in `quickstart`, not this module. |
| CH-SKILLS-05             | `scmd --version` and `scmd skills --version` print the name and the version and exit with 0. argparse's usage errors exit with 2, which is `EXIT_USAGE`.                                                                                                                                      | As pinned.                                                                                          |
| CH-SKILLS-03, 04, 06     | The error line and the codes 1 and 2 of `scmd skills install`.                                                                                                                                                                                                                                | Changes with CHF-47 and CHF-49 (ready): see `skills.command`.                                       |

No scenario covers a `conf.py` that fails (a syntax error, an exception, `sys.exit()`), a folder without `conf.py`, a `suppress_warnings` that is no list, a record above warning level, or the logger after the block. The unit tests in `tests/test_command.py` cover them, with the test that compares `read_conf` with a build for every `conf.py` of the fixtures and of the docs.
