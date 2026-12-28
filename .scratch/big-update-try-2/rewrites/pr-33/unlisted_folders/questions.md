# Reader questions for sphinxcontrib/matlab/unlisted_folders.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How is the command called, and what does its exit code say?

Key points:

- (a) `cli` calls `main(argv, file_types, prog)` with the arguments after the command name, the shipped file types and `prog` set to `<program> unlisted-folders`, where `<program>` is `scmd` or the alias `sphinxcontrib-matlabdomain` (the default of `prog` is `scmd unlisted-folders`); the command takes one argument, the folder of `conf.py` (the Sphinx source folder), and no option but `-h` and `-V`
- (b) the exit code is 0 when no folder is printed and 1 when some are printed
- (c) 2 for an error: no `conf.py` in the folder, an error in `conf.py`, a bad value of a setting the command uses, a missing project root or search path, and a bad command line (argparse); a warning never changes the exit code

Source: sphinxcontrib/matlab/unlisted_folders.py, `main`, `_parser`; sphinxcontrib/matlab/cli.py, `COMMANDS`; tests/test_unlisted_folders.py, `test_the_folders_in_no_list_are_printed_to_paste`, `test_an_error_of_conf_py_is_one_line_and_exit_code_2`, `test_the_docs_folder_is_the_only_argument`.

## Q2. Which folders does it print, and which does it leave out?

Key points:

- (a) a folder is printed when it is the folder that would bring a project file (`naming.bringing_folder`, the folder without the `+`, `@` and `private` folders at its end) and it is in neither `matlab_src_search_path` nor `matlab_src_off_path_folders`; a folder that holds no project file, only text files, is not printed
- (b) the `+`, `@` and `private` folders that a listed folder brings are never printed, but a plain folder below one of them that holds project files is printed (such as `/a/x/private/y/` or `/+q/plain/`)
- (c) what the exclude patterns match is not printed, the default `**/node_modules` included, nor folders whose name starts with `.`, nor Sphinx's output; a folder that no list can hold, as `config.folder_list` refuses it (a `resources` folder, a name with a backslash), is not printed either

Source: sphinxcontrib/matlab/walk.py, `unlisted_folders`, `_Everywhere`; sphinxcontrib/matlab/unlisted_folders.py, `_accepted`, `main`; tests/test_walk.py, `test_unlisted_folders_are_those_with_code_in_no_list`; tests/test_unlisted_folders.py, `test_a_folder_that_no_list_can_hold_is_not_printed`.

## Q3. What does a printed line look like, in what order do the lines come, and what if stdout cannot hold a name?

Key points:

- (a) one line per folder on stdout: four spaces, the folder's path reference as a JSON string, and a comma, such as `    "/tools/",`, the form the MATLAB code of the export prints
- (b) the folders are sorted by their names from the root, by code point, the order of `walk.code_folders` (genpath's order)
- (c) the line is encoded with `backslashreplace` for stdout's encoding, so a character it cannot hold is printed as a Python backslash escape (`\x`, `\u` or `\U`), which reads back in Python as the same name

Source: sphinxcontrib/matlab/unlisted_folders.py, `main`, `_say`; sphinxcontrib/matlab/walk.py, `unlisted_folders`; tests/test_unlisted_folders.py, `test_a_name_that_stdout_cannot_encode_is_printed_as_a_python_escape`.

## Q4. What must `conf.py` have for the command to run, and how are its values checked?

Key points:

- (a) `conf.py` is read with `command.read_conf`, as a build reads it; a folder without `conf.py` is the error `'<docs>' has no conf.py.`
- (b) the values are checked with `config.check_start` and `config.check_builder` for the run `UNLISTED_FOLDERS`, which uses the rows of the source (root, lists, changes, exclude patterns, suffixes, encoding, version and the file types' settings): a bad value of one of them stops the command; a bad value of another row is a `mat.config` warning that ends in `scmd unlisted-folders ignores it.`
- (c) `matlab_src_code_project_root` is required (`matlab_src_code_project_root is required in conf.py.`), and so is `matlab_src_search_path`, through `config.project_settings`; `matlab_src_search_path = []` is enough

Source: sphinxcontrib/matlab/unlisted_folders.py, `main`, `_settings`; sphinxcontrib/matlab/config.py, `Run`, `_SOURCES`, `_ignored`, `_root`; tests/test_config.py, `test_a_bad_value_no_run_uses_is_a_warning` (id `unlisted-folders`); tests/test_unlisted_folders.py, `test_an_error_of_conf_py_is_one_line_and_exit_code_2`.

## Q5. What happens when I paste the printed lines into `conf.py`, and what does the command change on disk?

Key points:

- (a) pasting every printed line into one of the two lists, either one, makes the next run print no line and exit with 0, also for names outside ASCII and names with a quote
- (b) the command writes nothing and runs no other program; it needs no MATLAB, and no build runs it

Source: tests/test_unlisted_folders.py, `test_pasting_the_lines_makes_the_next_run_print_nothing`; sphinxcontrib/matlab/unlisted_folders.py, module docstring and `main`; pyproject.toml, the contract "Only quickstart.write runs other programs".

## Q6. What does the command print on stderr?

Key points:

- (a) when it prints folders, one line: `<prog>: <n> folder` (or `folders`, as `command.counted` gives it) `with MATLAB code in no list; paste the lines into matlab_src_search_path or matlab_src_off_path_folders in <docs>/conf.py.`; with none, nothing
- (b) the warnings, inside `command.count_warnings` with the `suppress_warnings` of `conf.py`, which hides them: the `mat.config` warnings of the config check with the prefix `[scmd unlisted-folders]`, and those of the walk, such as a listed folder that does not exist, with `reporting`'s prefix
- (c) an error of `conf.py` or of a value is one line `<prog>: error: <message>`, through `command.fail`; a bad command line is argparse's usage line and its error line

Source: sphinxcontrib/matlab/unlisted_folders.py, `main`, `PREFIX`; sphinxcontrib/matlab/walk.py, `_Walk.check_settings`; tests/test_unlisted_folders.py, `test_the_warnings_of_the_walk_and_the_config_are_printed`, `test_the_folders_in_no_list_are_printed_to_paste`.
