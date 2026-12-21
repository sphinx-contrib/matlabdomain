# Reader questions for sphinxcontrib/matlab/apidoc/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What are the steps of a `scmd apidoc` run, and what ends it before anything is written?

Key points:

- (a) It reads `conf.py` with `command.read_conf` inside `command.count_warnings()` without `suppress`, because `suppress_warnings` is not known before `conf.py` has run; so a warning that Sphinx logs while `conf.py` is read is printed and counted (in `early`) and cannot be hidden.
- (b) It checks the config with `config.check_start` and `config.check_builder` for `Run.APIDOC`, requires `matlab_src_code_project_root` and `matlab_apidoc_output_dir`, and builds the project settings; a `ConfigError` or `FileTypeError` in these steps ends the run through `command.fail` with exit code 2, and nothing is written.
- (c) Only then, inside `command.count_warnings(conf.suppress_warnings)`, it prints the warnings of the config check, builds the index with `index.build`, prints `index.warnings()` and calls `generate`.

Source: `sphinxcontrib/matlab/apidoc/command.py`, `main` and `_settings`; `sphinxcontrib/matlab/config.py`, `check_start` and `check_builder` (they return the warnings); `tests/test_apidoc_command.py`, `test_a_warning_logged_while_conf_py_is_read_is_printed_and_counted`, `test_an_error_is_one_line_and_exit_code_2_and_nothing_is_written`; `.scratch/big-update-try-2/issues/15-pr-14-apidoc-command-and-cli.md`, Comments of 2026-12-20 (steps 1 and 6).

## Q2. Which options does `scmd apidoc` take, and where do the project's settings come from?

Key points:

- (a) The options are `-h`, `-V`, `-c/--conf-dir` (the folder of `conf.py`, default the working folder), `-f/--force`, `-n/--dry-run`, `-k/--check` and `-q/--quiet`; no abbreviation of an option is taken.
- (b) No option sets a `matlab_*` value: every setting, including the required `matlab_src_code_project_root` and `matlab_apidoc_output_dir`, comes from `CONF_DIR/conf.py`.
- (c) The output folder and the template folder are relative to `CONF_DIR`; both are made absolute and normalized, and links are not resolved.

Source: `sphinxcontrib/matlab/apidoc/command.py`, `_parser`, `_folder` and `_settings`; `tests/test_apidoc_command.py`, `test_no_abbreviation_of_an_option_is_taken`, `test_the_default_conf_dir_is_the_working_folder`, `test_an_output_folder_is_made_below_conf_dir_even_with_dots`, `test_the_version_flag_is_the_commands`; `sphinxcontrib/matlab/command.py`, `add_version_flag` (adds `-V` and `--version`); `.scratch/big-update-try-2/decisions.md`, 30.

## Q3. Which existing files does `generate` write over, rename or remove?

Key points:

- (a) A file that does not carry `API_PAGE_MARKER` is never removed, and is written over only with `force`; without it a page whose file has other text is kept, a warning says `<path> has no marker line; it is kept (-f overwrites it).` and the file is in `kept`.
- (b) A page whose text did not change is not written, so its time stamp stays, and the page is in `unchanged`; each page's file is in exactly one of `created`, `updated`, `unchanged` and `kept`.
- (c) With `remove_old`, marked `.rst` files below the output folder that are no page of this run are removed; the walk does not enter a folder whose name starts with `.` or `_`, or a link, so nothing outside the output folder is removed (the output folder itself may be a link).

Source: `sphinxcontrib/matlab/apidoc/command.py`, `generate` and `_stale_pages`; `tests/test_apidoc_command.py`, `test_a_page_without_the_marker_is_kept_with_a_warning_until_force`, `test_old_marked_pages_are_removed_but_not_the_other_files`, `test_a_link_in_the_output_folder_leads_nothing_outside_it_to_be_removed`, `test_the_output_folder_may_be_a_link`; `.scratch/big-update-try-2/issues/15-pr-14-apidoc-command-and-cli.md`, acceptance criteria 2 to 4.

## Q4. What does a run print, and which exit code does it return?

Key points:

- (a) On stdout, unless `--quiet`: one line for each created, updated, renamed and removed page (`Creating file`, `Updating file`, `Renaming`, `Removing file`, and `Would ...` with `--dry-run` or `--check`), then one summary line that starts with `Check: ` or `Dry run: ` in those modes.
- (b) With `--check` and a page that would change, `<prog>: the pages in <output> are out of date.` goes to stderr, also with `--quiet`.
- (c) Exit code 0 when the run completes, with or without warnings (the warnings of the summary are `early.count + counter.count`), and with `--check` when nothing changes; 1 when `--check` finds a page to change or a page cannot be written; 2 for a bad command line or an error of `conf.py`, of a value or of a template.

Source: `sphinxcontrib/matlab/apidoc/command.py`, `main`, `_print_changes`, `_summary`; `sphinxcontrib/matlab/command.py`, `EXIT_OK = 0`, `EXIT_PROBLEMS = 1`, `EXIT_USAGE = 2`; `tests/test_apidoc_command.py`, `test_a_page_that_cannot_be_written_is_exit_code_1_with_the_path`, `test_the_prog_is_the_name_in_usage_and_error_lines`, `test_no_abbreviation_of_an_option_is_taken` (a bad command line exits 2), `test_a_run_writes_the_pages_and_a_second_run_changes_nothing`, `test_a_check_says_so_on_stderr_also_with_quiet_and_exits_with_0_when_current`, `test_a_dry_run_and_a_check_write_nothing_and_say_what_would_change`; `.scratch/big-update-try-2/characterization.md`, CH-APIDOC-03.

## Q5. What happens when a template fails or a page cannot be written?

Key points:

- (a) A template that cannot be compiled or rendered raises `jinja2.TemplateError`, which `generate` lets pass; `main` prints one error line and returns 2: `matlab_apidoc_templatedir '<path>': <file>:<line>: <message>` for a template of the project's folder, `the package's template <name>:<line>: <message>` for a default template (`:<line>` is left out when no line is known), and the message alone when the error names no template file.
- (b) Every page is rendered before the first is written, so a failing template leaves the output folder untouched.
- (c) A page that cannot be read, written, renamed or removed is an `OSError`, which `generate` lets pass (a failed rename is raised as `OSError` too); `main` prints `cannot write <path> (<the system's message>).` and returns 1, and pages written before the error stay.

Source: `sphinxcontrib/matlab/apidoc/command.py`, `generate`, `main` and `_template_error`; `tests/test_apidoc_command.py`, `test_a_template_that_fails_ends_the_run_before_a_page_is_written`, `test_a_page_that_cannot_be_written_is_exit_code_1_with_the_path`, `test_a_failed_rename_is_an_oserror_with_the_path_and_the_reason`; `.scratch/big-update-try-2/open-points.md`, line 73.

## Q6. How is the text of a page made from a template, and how does a project change a template?

Key points:

- (a) The templates are jinja2 templates loaded from `matlab_apidoc_templatedir` first and from the package's `apidoc/templates/` second, so a template the project does not bring is the default; the five names are `namespace.rst.jinja`, `folder.rst.jinja`, `object.rst.jinja`, `sidecar.rst.jinja` and `root.rst.jinja`.
- (b) A page's text is the marker's text, an empty line, what the template renders with `Page.context` without the line breaks at its start and end, and one line break; the marker is added outside the templates.
- (c) The environment has the filters `e`/`escape` (a backslash before ASCII punctuation, but a `.` only at the start of the text) and `heading(level=1)` (the text and an underline of `=`, `-` or `~`, as wide as the text, a wide East Asian character counting two); they give what Sphinx's `ReSTRenderer` gives.

Source: `sphinxcontrib/matlab/apidoc/command.py`, `_environment`, `_render`, `_escape`, `_heading`, `TEMPLATES`; the folder `sphinxcontrib/matlab/apidoc/templates/` (the five files); `tests/test_apidoc_command.py`, `test_a_template_of_the_project_replaces_the_default_and_the_rest_stay`, `test_the_filters_give_what_sphinx_gives`; `.scratch/big-update-try-2/characterization.md`, CH-APIDOC-06.
