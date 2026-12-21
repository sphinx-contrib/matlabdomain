# Reader questions for sphinxcontrib/matlab/api_check/builder.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and ticket in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does a run of `sphinx-build -b matlab-api-check` do, from start to end?

Key points:

- (a) it reads the pages that are new or changed, as any build does, and writes no page
- (b) at the end (`finish`) it checks every file and sidecar doc of the project index, whether a page renders it or not, through `api_check.rules`
- (c) it writes `api-check.txt` and `api-check.json` into the output folder before it logs anything, then logs each finding, and `set_status` sets exit status 1 when the report failed

Source: sphinxcontrib/matlab/api_check/builder.py, `ApiCheckBuilder.finish`, `_write`, `_log`, `set_status`; tests/characterization/test_ch_apicheck.py.

## Q2. Which values of the config does the builder read when, and what happens to a wrong one in an API check build and in an HTML build?

Key points:

- (a) `check_config` runs at `builder-inited` in every build, after the callbacks of `config`, `domain` and `html_output`
- (b) a config message of `rules` (such as an unknown rule) raises `ConfigError` in an API check build, and is one `mat.config` warning in any other build, which goes on
- (c) only an API check build reads the selection, the file of `matlab_api_check_files_from` included

Source: builder.py, `check_config`; extension.py, `setup_with`; tests/test_api_check_builder.py, `test_a_config_message_stops_the_check_and_warns_in_another_build`, `test_a_file_of_entries_that_cannot_be_read_stops_the_check`; tests/test_extension.py.

## Q3. How do `matlab_api_check_files` and `matlab_api_check_files_from` become the selection, and how is `-D 'matlab_api_check_files="x,y.m",utils/'` read?

Key points:

- (a) a `str` value is split at commas and line breaks outside double quotes, so `"x,y.m",utils/` gives the two entries `x,y.m` and `utils/`; a list gives its items as they are
- (b) each line of the file of `matlab_api_check_files_from` is one entry, without the white space around it, blank lines dropped, and a comma separates nothing there; the file is read as UTF-8 (a BOM dropped), relative to the working folder
- (c) every entry is normalized as a pattern and duplicates are dropped, the first kept; `None` for both values means every file, and `[]` or an empty file selects no file

Source: builder.py, `_entries`, `_lines`; tests/test_api_check_builder.py, `test_the_selection_as_read`.

## Q4. A file is parsed when a page renders it and the check needs it too. How many times is it parsed, and what changes in a build with `-j`?

Key points:

- (a) the check asks the build's `ObjectStore` (`domain.of(env).objects`), so in a serial build a file that a page rendered is not parsed again
- (b) a file is parsed only when `rules.before_parse` returned `None` for it, and the class file of such a method file; a file that is not selected is parsed only for a selected method file's class folder
- (c) in a `-j` build the workers' parsed objects do not come back, so the main process parses every file the check takes; the reports equal those of a serial build

Source: builder.py, `_check_file`; tests/test_api_check_builder.py, `test_each_file_is_parsed_once_in_a_serial_build`, `test_a_parallel_build_parses_in_the_main_process_and_reports_the_same`.

## Q5. An entry of the selection matches no file. What reason does it get, and what happens to the build?

Key points:

- (a) the reason is the first that holds: no project root; `no indexed file matches it` for an entry with `*`, `?` or `[`, or one that ends in `/`; a folder on disk; a path on disk that the index does not hold; else no such file
- (b) without `matlab_api_check_ignore_unmatched` it is one `mat.api_check` error without a location and the check fails with exit status 1
- (c) with `matlab_api_check_ignore_unmatched` it is one info line that ends in `(ignored)`, which is no warning

Source: builder.py, `_why`, `_log`; tests/test_api_check_builder.py, `test_the_reason_of_an_unmatched_entry`; tests/characterization snapshot CH-APICHECK-03 (files-from).

## Q6. Which parse-stage warnings does the API check log, and which does it leave to others?

Key points:

- (a) it logs the warnings of a file it gave to `check_file` whose path is the file's own, before the unmatched entries and the findings
- (b) it leaves out those of a file that a page holds as rendered: `domain` reports those at `env-updated`, so each is reported once
- (c) it logs none of a file that is not selected, also when that file was parsed for a selected method file's class

Source: builder.py, `_log`; tests/test_api_check_builder.py, `test_parse_warnings_are_logged_once_and_only_for_files_no_page_renders`, `test_a_parse_warning_of_a_file_that_is_not_selected_is_not_logged`.
