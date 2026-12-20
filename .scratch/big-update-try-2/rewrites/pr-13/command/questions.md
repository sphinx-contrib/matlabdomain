# Reader questions for sphinxcontrib/matlab/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `read_conf` do when a command reads `conf.py`, and what does it leave out?

Key points:

- (a) It runs `folder/conf.py` through Sphinx's `Config.read`, which changes the working folder to the folder while `conf.py` runs, with no `-D` value and no tag.
- (b) It makes no Sphinx application and loads no extension, so no `setup()` runs: a missing extension named in `extensions` is no error, and the values of other extensions are not known.
- (c) It adds every row of `config.table(file_types)` to the `Config` with `config.register` and refuses unknown or removed `matlab_*` names with `config.check_names`; it does not check the values, which the command does next.

Source: `sphinxcontrib/matlab/command.py`, `read_conf`; `tests/test_command.py`, `test_read_conf_gives_the_values_of_conf_py_and_the_defaults` and `test_conf_py_runs_in_its_folder_and_the_working_folder_stays`.

## Q2. What can go wrong in `read_conf`, and how does a command show it to the user?

Key points:

- (a) Every failure is one `sphinx.errors.ConfigError`: no `conf.py` in the folder (`-c '<folder>' has no conf.py.`), a syntax error, `sys.exit()` or another exception in `conf.py` (Sphinx's messages), a `ConfigError` of `conf.py` itself, an unknown or removed `matlab_*` name, and a `suppress_warnings` that is no list, tuple or set (`suppress_warnings must be a list, not <repr>.`).
- (b) The command catches `ConfigError` and ends with `fail(prog, message)`, which prints `<prog>: error: <message>` on stderr, nothing on stdout, and returns `EXIT_USAGE` (2) without exiting.
- (c) So a command never shows Sphinx's crash report for an error in `conf.py`, which `sphinx-build` on Sphinx 8.2 and later does (CHF-01, kept for the build).

Source: `sphinxcontrib/matlab/command.py`, `read_conf` and `fail`; `tests/test_command.py`, `test_each_error_of_conf_py_is_one_config_error`, `test_a_folder_without_conf_py` and `test_fail_prints_one_line_on_stderr`; `.scratch/big-update-try-2/characterization.md`, row CH-APIDOC-07 (errors of `conf.py` stop `scmd apidoc` with `scmd apidoc: error:` and exit 2); `.scratch/characterization/issues/01-config-errors-crash-report.md`.

## Q3. Which exit code does a command return, and when?

Key points:

- (a) `EXIT_OK` (0): the command did what it was asked; warnings do not change it.
- (b) `EXIT_PROBLEMS` (1): the command ran and the answer is no or the work failed, such as `scmd apidoc --check` finding a page to change.
- (c) `EXIT_USAGE` (2): the command cannot start as asked and wrote nothing; it is the code argparse exits with for a bad command line.

Source: `sphinxcontrib/matlab/command.py`, `EXIT_OK`, `EXIT_PROBLEMS`, `EXIT_USAGE` and their docstrings; `tests/test_command.py`, `test_the_exit_codes`; `.scratch/big-update-try-2/characterization.md`, rows CH-APIDOC-01 (warnings, exit 0), CH-APIDOC-03 (`--check` exits 1 when a page would change), CH-APIDOC-07, CH-QSTART-03 and CH-SKILLS-04 (a stop before anything is written exits 2).

## Q4. How does `count_warnings` print a warning, and which ones does it count?

Key points:

- (a) Inside the `with` block, each record at warning level or above that a logger of Sphinx's namespace gets is printed on stderr as `<location>: <LEVEL>: <message> [<type>.<subtype>]`, with `WARNING` or, above warning level, `ERROR`; the location and the bracket are left out when the record has none. Records below warning level are dropped.
- (b) A record that `suppress_warnings` names by Sphinx's own rule (`is_suppressed_warning` on its type and subtype) is neither printed nor counted; the `mat.folder_name` error, which `reporting` gives without a type, cannot be hidden.
- (c) The yielded `WarningCount.count` is the number of records printed so far, which the command reads after the block for its summary line; a message of several lines is one record.

Source: `sphinxcontrib/matlab/command.py`, `count_warnings` and `_Printer`; `tests/test_command.py`, `test_each_record_is_printed_as_a_build_prints_it`, `test_suppress_warnings_hides_what_it_hides_in_a_build` and `test_the_warnings_of_reporting`.

## Q5. What global state does the module change, and does it put it back?

Key points:

- (a) For the time of the `count_warnings` block it gives Sphinx's logger (`logging.getLogger("sphinx")`) one handler of its own in place of its handlers, sets its level to warning and its `propagate` flag to `False`.
- (b) After the block, also when the block raises, the logger has the handlers, the level and the `propagate` flag it had before; the module keeps no state between calls.
- (c) `read_conf` leaves the working folder as it was, also when `conf.py` changes it or fails.

Source: `sphinxcontrib/matlab/command.py`, `_counting` and `read_conf`; `tests/test_command.py`, `test_the_logger_is_left_as_it_was`, `test_raising_in_conf_py_leaves_the_working_folder` and `test_conf_py_runs_in_its_folder_and_the_working_folder_stays`.

## Q6. What do `-V` and `--version` print, and can the output carry colour codes?

Key points:

- (a) `add_version_flag(parser)` adds both flags; either prints `<prog> <version>` on stdout, with the parser's `prog` and `package_version.version()`, and exits with 0.
- (b) `scmd` and every command get the flag this way, so they print the same version.
- (c) Nothing the module prints holds a colour code, whatever the terminal, `FORCE_COLOR` and `NO_COLOR` say.

Source: `sphinxcontrib/matlab/command.py`, `add_version_flag` and `_Version`; `tests/test_command.py`, `test_the_version_flag` and `test_no_colour_whatever_the_terminal`.
