# Reader questions for sphinxcontrib/matlab/quickstart/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What is this module responsible for in `scmd quickstart`, and which other modules do the rest?

Key points:

- (a) it is the `scmd quickstart` command, reached through `cli` (`quickstart.main`, given the file types): it owns the command line, the questions and the answers file, the order of the run, what is printed, and the exit code
- (b) the facts and defaults come from `quickstart.detect`, the report text from `quickstart.report`, and the files, git state and `uv` runs from `quickstart.write`; the API pages are written by `apidoc.command.generate` with the index the command built
- (c) the only file it reads itself is the answers file (and the only one it writes itself is the saved answers file)

Source: sphinxcontrib/matlab/quickstart/command.py, imports, `_read_answers`, `_finish`, `_write`, `_save`; sphinxcontrib/matlab/cli.py, the `quickstart` entry; .scratch/big-update-try-2/issues/20-pr-19-quickstart-command.md, "What to build".

## Q2. How do the save question and `--answers` with `--quiet` work together to repeat a run without questions?

Key points:

- (a) after the summary line, and only without `--quiet`, the run asks `Save the answers to a file`, default no but yes in a dry run; the file's default is the `--answers` FILE, else `ROOT/scmd-quickstart.toml`, and a typed path is relative to `ROOT`
- (b) the saved file is TOML, UTF-8 with LF, a comment line `# Answers of scmd quickstart: --answers FILE reads them back.` then all twelve keys in their fixed order
- (c) `scmd quickstart -q -a FILE`, with the same `-o` (the docs folder is no answer, and without `-o` it is `ROOT/docs`), reads it back, asks nothing, and writes the same docs folder; the end of input at the save prompts saves nothing and keeps exit code 0

Source: command.py, `_ANSWERS_FILE`, `_HEADER`, `_dumps`, `_save`, `_start`; tests/test_quickstart_command.py, `test_a_saved_answers_file_gives_the_same_run`, `test_each_reply_is_checked_and_taken`, `test_the_end_of_input_at_the_save_question`.

## Q3. My project has git submodules and a folder named `x,y/` that I do not want documented; what will the run leave out, and how do I type that at the `exclude` question?

Key points:

- (a) the exclude patterns of the run are `walk.DEFAULT_EXCLUDE` (files such as `README.*`, `CHANGELOG.*`, `LICENSE.*`), then the submodule paths from `.gitmodules`, then the `exclude` answer, each passed through `walk.normalize_pattern`; a `.gitmodules` path that is no valid pattern stops the run with exit code 2 and a `.gitmodules: ...` error
- (b) the reply is comma-separated patterns relative to `ROOT`, split by `walk.split_patterns`, so a pattern holding a comma is quoted whole: `"x,y/", build/` is taken, while `"x,y"/` is refused with a message about the closing double quote and the question is asked again
- (c) the answered patterns end up at the end of `matlab_src_exclude_patterns` in the written `conf.py`

Source: command.py, `_excluded`, `_settings`, `_check`; sphinxcontrib/matlab/walk.py, `DEFAULT_EXCLUDE`; tests/test_quickstart_command.py, `test_each_reply_is_checked_and_taken`.
