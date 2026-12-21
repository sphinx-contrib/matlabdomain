# Reader questions for sphinxcontrib/matlab/quickstart/write.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, templates, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `render` return for a `Context`?

Key points:

- (a) the text of each file by its name, in the order of `DOCS_FILES`: `conf.py`, `index.rst`, `_static/.gitkeep`, `Makefile`, `make.bat`, `BUILDING_DOCS.md`; `BUILDING_DOCS.md` is left out when `guide` is false
- (b) a text has LF line ends and ends in exactly one line break; `make.bat` is `bytes` with CRLF, because `cmd.exe` misreads labels in a file with LF; `_static/.gitkeep` is empty `bytes`
- (c) it reads only the package's templates (`quickstart/templates/`, package data in the wheel); the same context gives the same texts; the files carry no marker of `owned_files`, and each text file says that `scmd quickstart` wrote it

Source: sphinxcontrib/matlab/quickstart/write.py, `render`, `DOCS_FILES`; tests/test_quickstart_write.py, `test_the_files_their_order_and_line_ends`, `test_the_guide_is_left_out_on_request`, `test_the_same_context_gives_the_same_texts`, `test_each_file_says_who_wrote_it_and_may_be_edited`; tests/test_wheel.py, `TEMPLATES`.

## Q2. Which parts of the `conf.py` it writes depend on the context?

Key points:

- (a) with `submodules`, `conf.py` imports `configparser` and `os` and reads the `path` values of `<root>/.gitmodules` at each build, and adds them to `matlab_src_exclude_patterns`
- (b) `matlab_src_exclude_patterns` holds `default_exclude`, then `exclude`, then each of `suggestions` commented out; with `markdown`, `myst_parser`, `source_suffix` and the MyST settings; with `sidecars`, `matlab_src_sidecar_suffixes = [".md"]`; with `sections`, `napoleon_custom_sections`
- (c) for a theme of `THEME_OPTIONS` (`shibuya`, the large-project theme) it writes `html_theme_options` with `toctree_collapse` true and `toctree_maxdepth` 8
- (d) a text value that `conf.py` sets is in double quotes as `json.dumps` writes it without ASCII escapes, and the file is valid Python that `command.read_conf` and `config.project_settings` read without an error

Source: sphinxcontrib/matlab/quickstart/templates/conf.py.jinja; write.py, `THEME_OPTIONS`, `_py`; tests/test_quickstart_write.py, `test_what_conf_py_holds`, `test_the_submodules_are_read_at_each_build`, `test_conf_py_is_read_as_the_commands_read_it`.

## Q3. What do the `Makefile` and `make.bat` it writes run?

Key points:

- (a) every target other than `help`, `apidoc`, `apidoc-check` and `livehtml` goes to `sphinx-build -M`, and `livehtml` runs `sphinx-autobuild` with `-d` for the doctrees, so no target puts the doctrees into the HTML folder
- (b) with `uv` the commands run behind `uv run --frozen --group docs`; with `generate` the targets run `scmd apidoc --quiet` before Sphinx; `apidoc` and `apidoc-check` run `scmd apidoc --conf-dir .`, the second with `--check`
- (c) `make.bat` first checks that `uv`, or without uv `sphinx-build`, is found, and otherwise says so and exits with 1; both files pass `SPHINXOPTS` and `O` to Sphinx

Source: sphinxcontrib/matlab/quickstart/templates/Makefile.jinja and make.bat.jinja; tests/test_quickstart_write.py, `test_no_target_puts_the_doctrees_in_the_html_folder`, `test_the_make_files_of_uv_and_of_generated_pages`, `test_make_bat_checks_its_program`, `test_make_bat_passes_sphinxopts_with_a_quoted_name`.

## Q4. What does `write_files` do with a file that exists, and what does `dry_run` change?

Key points:

- (a) each file is written with `owned_files.write_if_changed` and no marker: a missing file is `created`; one with the same content, or for a text one that differs only by CRLF in place of LF, is `unchanged` and not touched (its time stamp stays); and one with other content is written over (`updated`)
- (b) with `dry_run` nothing is written, and the result is the same as without it
- (c) it writes only the names it is given, below `docs`; other files of the folder are not looked at; an `OSError` passes through to the caller

Source: write.py, `write_files`; sphinxcontrib/matlab/owned_files.py, `write_if_changed`; tests/test_quickstart_write.py, `test_write_files`, `test_write_files_passes_an_oserror_through`.

## Q5. How does `git_state` find the state of the repository?

Key points:

- (a) it runs `git config user.name` (the author when it exits with 0), `git rev-parse --is-inside-work-tree` (a work tree when it exits with 0 and prints `true`), and only in a work tree `git --no-optional-locks status --porcelain -z -- pyproject.toml .gitignore .gitattributes`
- (b) `dirty` holds the paths git prints, without the status letters, each once and sorted, from the top of the work tree; an untracked file counts, and a renamed file adds both of its paths
- (c) when git is not found or cannot be started it returns `GitState()`; it changes nothing on disk, and `--no-optional-locks` keeps the index file of the repository as it was

Source: write.py, `git_state`, `_changed`, `_run`; tests/test_quickstart_write.py, `test_git_state_reads_git_s_answers`, `test_no_git_is_no_repository`, `test_a_git_that_cannot_be_started_is_no_repository`, `test_a_work_tree_and_its_uncommitted_files`.

## Q6. How are the lines for git and the docs dependencies added, and what happens when that fails?

Key points:

- (a) `missing_lines` gives the lines a file does not hold yet as a whole line, white space at the ends of a line of the file not counted; `append_lines` adds lines with CRLF when the file has a CRLF and LF otherwise, first ends a last line that has no line end, and makes a missing file
- (b) `uv_commands` gives `uv add --frozen --group docs <requirements>`, and for an editable install a second command with `--editable <folder>`; `run_uv` returns the exit status and the output and does not raise for a status other than 0; a program that cannot be started gives status 127 and the system's message
- (c) `missing_lines` and `append_lines` let an `OSError` pass through for a file that exists and cannot be read or written; `subprocess` is imported by this module alone, which an import contract checks

Source: write.py, `missing_lines`, `append_lines`, `uv_commands`, `run_uv`, `_run`; tests/test_quickstart_write.py, `test_missing_and_appended_lines`, `test_a_file_that_cannot_be_read_or_written_raises_oserror`, `test_the_uv_commands`, `test_run_uv_runs_the_command_in_the_root`, `test_uv_that_is_not_found`; pyproject.toml, the contract "Only quickstart.write runs other programs".
