# Reader questions for sphinxcontrib/matlab/quickstart/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How is `main` called, and what does its exit code say?

Key points:

- (a) `main(argv, file_types, prog="scmd quickstart")` returns the exit code; `-h`, `-V` and a usage error raise `SystemExit` as argparse does; `cli` builds `prog` and hands over the file types
- (b) 0 when the run completed, with or without warnings, also a dry run; 1 when `uv add` fails, a file cannot be written or the run is interrupted
- (c) 2 for a bad command line or answer and for a stop before anything is written; a run that ends with 2 has written nothing and run no `uv`

Source: sphinxcontrib/matlab/quickstart/command.py, `main`, `_start`, `_Stop`; sphinxcontrib/matlab/cli.py; tests/test_quickstart_command.py, `test_a_stop`, `test_uv_add`, `test_an_interrupted_question`.

## Q2. Where does each of the twelve answers come from, and which questions are asked only in some runs, or only after the index is built?

Key points:

- (a) each comes from the answers file when it has the key, else from its question, else with `--quiet` from the default; an empty reply is the default; one rule checks a value from the file and a reply, and a refused reply asks again while a refused value of the file stops the run
- (b) `theme` is asked after the index is built, its default being `detect.suggested_theme` of the number of files of the inventory
- (c) `napoleon_custom_sections` is asked after the index is built and only when headings were found, else it is the empty list; a value of the answers file is taken as it is; `sidecars` is asked only when `markdown` is true

Source: command.py, `_Answers.ask`, `_check`, `_ask_first`, `_ask_sections`, `_finish`; tests `test_the_questions_and_their_defaults`, `test_the_napoleon_question`, `test_sections_of_the_answers_file_are_taken_as_they_are`.

## Q3. What stops a run before it writes, and what does `--dry-run` or `--force` change about that?

Key points:

- (a) stops, at least these: `ROOT` is no folder; a bad answers file; the docs folder is not below `ROOT`; a docs folder that is in use (files but no `conf.py`) with `--quiet`, while without it another folder is asked for; `<docs>/conf.py` exists
- (b) uncommitted changes of `pyproject.toml`, `.gitignore` or `.gitattributes` stop the run; a dry run prints `Would stop: ...` and goes on
- (c) `--force` lifts the stop for an existing `conf.py` and no other stop; the command's own docs files are written again, and the API pages too, also over a page without the marker line; marked API pages that are no longer pages are removed; the user's other files stay

Source: command.py, `_start`, `_docs_folder`, `_stop_for_changes`, `_write`; sphinxcontrib/matlab/apidoc/command.py, `generate`; tests `test_a_stop`, `test_uncommitted_changes`; tests/characterization/test_ch_qstart.py, `test_ch_qstart_03_existing_docs`.

## Q4. When does a run start `uv`, and what happens otherwise or when it fails?

Key points:

- (a) `uv add` runs only in a uv project, in a git work tree, with `uv` found and without `--dry-run`
- (b) otherwise the commands are printed with a header that says why (`Would run:`, `Not in a git repository; run:`, `uv was not found; run:`), and a project that uses no uv gets `Install the docs dependencies:` with uv or pip lines according to `make`
- (c) a status other than 0 ends the run with exit code 1 and the program's output, before the lines for git, the docs files and the API pages are written

Source: command.py, `_dependencies`, `_write`; tests `test_uv_add`, `test_a_uv_project_that_runs_no_uv`, `test_the_dependencies_of_a_project_without_uv`.

## Q5. How often is the index built and the tree walked, and how do the API pages relate to what `scmd apidoc` writes?

Key points:

- (a) the index is built once per run, and `apidoc.command.generate` gets that index
- (b) `walk.walk` runs at most once besides, to count the Markdown files next to the code, when `markdown` is true
- (c) `group` is the answer and every other apidoc option is its default, which is what the new `conf.py` says, so `scmd apidoc --conf-dir DOCS --check` exits with 0 after a run

Source: command.py, `_candidates`, `_finish`, `_write`; test `test_the_questions_and_their_defaults`.

## Q6. What does a run change on disk, and what does a dry run change?

Key points:

- (a) a run writes below the docs folder, adds the missing lines to `ROOT/.gitignore` and `ROOT/.gitattributes` (only in a git work tree; outside one they are printed), changes `ROOT/pyproject.toml` only through `uv add`, and writes the answers file the user names
- (b) it never touches `uv.lock`, the project's MATLAB code or CI files, and never commits
- (c) a dry run writes none of these but the answers file after the user's yes (the save question offers yes), and runs no program but the `git` commands that read the state

Source: command.py, `_git_lines`, `_write`, `_save`; sphinxcontrib/matlab/quickstart/write.py, `git_state`, `uv_commands`; tests `test_the_lines_for_git`, `test_a_uv_project_that_runs_no_uv`.
