# Reader questions for sphinxcontrib/matlab/skills/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How is `main` called, and what does its exit code say?

Key points:

- (a) `main(argv, prog="scmd skills")` returns the exit code; `cli` passes the arguments after `skills` and the name `<program> skills` (`scmd skills`, or `sphinxcontrib-matlabdomain skills` when started under that name), and makes no file types for it; `-h`, `-V` and a usage error raise `SystemExit`, as argparse does
- (b) 0 when the skills were listed or copied; 1 when something exists at `DIR/NAME` without `--force`, or removing or copying failed
- (c) 2 for an unknown skill name, which goes through the `install` parser's own error (its usage line first, then `SystemExit`), and for a `DIR` that exists and is no folder; nothing is copied in either case

Source: sphinxcontrib/matlab/skills/command.py, `main`, `_install`; sphinxcontrib/matlab/cli.py, `COMMANDS`; tests/test_skills.py, `test_an_unknown_name_is_a_usage_error_and_nothing_is_copied`, `test_a_dir_that_is_no_folder_is_an_error_and_nothing_is_copied`, `test_anything_at_dir_name_stops_the_run_without_force`; tests/test_cli.py, `test_skills_runs_without_the_file_types`.

## Q2. How does the module find the skills, their names and their descriptions, and what does it take to add a skill?

Key points:

- (a) a skill is each folder of the package `skills` that holds a `SKILL.md`, found through `importlib.resources`; its name is the folder's name; the skills come in the order of their names
- (b) the description is the value of `description:` in the front matter of `SKILL.md`, the lines between its first two `---` lines, the first being the file's first line; without such front matter or such a line it is empty
- (c) the module holds no list of skills: adding a folder with a `SKILL.md` adds a skill and changes no line of the module; the wheel carries the skill folders as package data

Source: command.py, `_package_root`, `_skills`, `_description`; pyproject.toml, `[tool.setuptools.package-data]`; tests/test_skills.py, `test_the_description_is_the_line_of_the_front_matter`, `test_a_skill_is_a_folder_with_a_skill_md_in_the_order_of_the_names`; tests/test_wheel.py.

## Q3. What does `scmd skills list` print, and how are the descriptions wrapped?

Key points:

- (a) for each skill, its name on one line, then its description in lines indented by four spaces; exit code 0
- (b) the description is wrapped to 79 columns, and a line breaks only at a space, never at a hyphen or inside a word, so a name with hyphens stays whole and a word longer than the line stands alone on its line
- (c) a character that the encoding of stdout cannot hold is printed as an escape, not as a traceback

Source: command.py, `_list`, `_say`, `_WIDTH`; tests/test_skills.py, `test_list_prints_each_name_and_its_description_wrapped`, `test_a_line_of_list_breaks_only_at_a_space`, `test_list_of_the_shipped_skills_keeps_every_line_to_79_columns`.

## Q4. What does `scmd skills install` do when something is already at `DIR/NAME` and `--force` is not given, and what does it copy when it goes ahead?

Key points:

- (a) without `--force`, anything at `DIR/NAME` (a folder, a file, a link, also a link that points nowhere) stops the run: one error line `<DIR>/<NAME> exists` for each, then `Nothing copied; --force replaces them.`, exit code 1, and no skill is copied, not even one whose folder is missing
- (b) without a name every skill is installed, and a name given twice is copied once; `DIR` defaults to `.github/skills` and is relative to the working folder
- (c) each skill folder is copied to `DIR/NAME`, the folders above it made as needed, with the same files and bytes and without `__pycache__` folders, and one line `Installed <NAME> in <DIR>/<NAME>.` is printed for each, with `/` in the path on every system

Source: command.py, `_install`, `_parsers`; tests/test_skills.py, `test_anything_at_dir_name_stops_the_run_without_force`, `test_each_name_that_exists_is_reported`, `test_install_copies_the_skill_folder_and_prints_one_line`, `test_install_without_a_name_copies_every_skill_to_the_default_folder`, `test_install_leaves_out_pycache_folders`, `test_install_prints_paths_with_a_slash_on_every_system`.

## Q5. What does `--force` remove, and what happens when removing or copying fails?

Key points:

- (a) only `DIR/NAME` of the skills being installed is replaced; everything else in `DIR` stays
- (b) a folder at `DIR/NAME` is removed with all it holds; a file or a link is removed alone, and what a link points to is not touched
- (c) an `OSError` while removing or copying ends the run with one line `cannot copy <NAME> to <DIR>/<NAME> (<the system's message>).` and exit code 1; skills copied before it stay, and the folder that failed may be incomplete

Source: command.py, `_remove`, `_install`, `_reason`; tests/test_skills.py, `test_force_replaces_only_dir_name_and_never_follows_a_link`, `test_a_copy_that_fails_is_one_error_line_and_what_was_copied_stays`.

## Q6. What does the package promise about the skill folders and their scripts?

Key points:

- (a) nothing in the package imports or runs a skill's scripts, and no script imports the package; a skill folder is no Python package and is in no layer of the import contract
- (b) a skill's `SKILL.md` names only scripts of its own folder, so a script two skills share is in both folders, and a test keeps the copies identical
- (c) in every `SKILL.md` the front matter's `name` is the folder's name and `description` is one line of 1 to 1024 characters; a test checks it

Source: command.py (module docstring, no import of a script); tests/test_skills.py, `test_the_front_matter_names_the_folder_and_has_one_line_of_description`, `test_a_skill_names_only_scripts_of_its_own_folder`, `test_scripts_of_one_name_are_the_same_file_in_every_skill`, `test_no_script_imports_the_package`; pyproject.toml, `[tool.importlinter]`.
