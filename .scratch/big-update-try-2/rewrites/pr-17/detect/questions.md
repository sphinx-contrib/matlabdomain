# Reader questions for sphinxcontrib/matlab/quickstart/detect.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and ticket in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `facts(root)` find in a folder, and what does it do with a file that is missing, cannot be read or is malformed?

Key points:

- (a) it returns the releases that files name, the default MATLAB version and its note, the uv state, whether `pyproject.toml` is valid TOML, the git submodules, the MATLAB project path, how the package is installed and whether `myst_parser` can be imported; the files that name a release and the folders and hooks of the project path are relative to `root`, with `/`, while the submodule paths stay as `.gitmodules` writes them
- (b) a release file, `pyproject.toml`, `.gitmodules` or `matlab.toml` that is missing, cannot be read or is malformed gives the value for "not found" (`()`, `""`, `False` or `None`), and `facts` raises nothing for what is on disk, also for a root that cannot be searched; `uv.lock` counts by being there, whatever it holds
- (c) it only reads: it writes no file, runs no program (the module does not import `subprocess`) and logs nothing; facts that need the `git` program belong to `quickstart.write`

Source: sphinxcontrib/matlab/quickstart/detect.py, `facts`, `Facts`, `_read_text`, `_read_toml`, `_uv`; tests/test_quickstart_detect.py, `test_uv_and_pyproject`, `test_the_submodules`, `test_no_project_path`, `test_a_root_that_cannot_be_searched_raises_nothing`, `test_the_module_names_no_file_type_and_runs_nothing`; pyproject.toml, the contract "Only quickstart.write runs other programs".

## Q2. How is the default of the `matlab_version` answer chosen, and how is the answer the user types checked?

Key points:

- (a) a release is `R`, `20`, two digits and `a` or `b` as a whole word in any letter case (`r2025A` counts as `R2025a`), found in the CI files (`.github/workflows/*.yml` and `*.yaml`, `.gitlab-ci.yml`, `.circleci/config.yml`, `.travis.yml`, `azure-pipelines.yml`, `Jenkinsfile`), `matlab.toml` and each file directly in the root whose name starts with `readme`
- (b) the default is the release named most often in all, the newest of a tie, with the note `""`
- (c) a release older than R2024a gives R2024a with the note `the oldest supported release; <release> is named`; no release gives R2026a with the note `the default; none is named`
- (d) `matlab_version(text)` checks an answer as `naming.MatlabVersion.parse` does and raises its `ValueError` for a text that is no version or an older one than R2024a

Source: detect.py, `_RELEASE_FILES`, `_RELEASE`, `_releases`, `_default_version`, `matlab_version`; tests/test_quickstart_detect.py, `test_the_releases_and_the_default_version`, `test_matlab_version_is_namings`.

## Q3. Which lines of a file does `survey` read as headings and as copyright lines?

Key points:

- (a) it reads each file of the index that has a classification once, and surveys only those whose bytes hold no NUL byte, decoded as UTF-8 with a BOM dropped and other bytes replaced; a file without a classification is not read, and one that cannot be read is skipped
- (b) a block of comment lines (a `%` not followed by `{` or `}`) can be help when no line of code stands above it, when the nearest line of code above it starts with `function` or `classdef`, or when the line right below it does
- (c) a heading is a comment line of such a block that holds only a label (a letter, then at most 40 letters, digits, spaces and `/&()_-`) and one or two colons; headings are compared with `casefold`, counted by the files that use them, and shown in their most common spelling
- (d) a copyright line is, for each file, the first line of a help block other than the block's first line that holds `copyright`, `licence`, `license` or `restrictions` as a word in any case; it is given as `<path reference>:<line>`

Source: detect.py, `survey`, `_lines`, `_help_blocks`, `_COMMENT`, `_DECLARATION`, `_HEADING`, `_LEGAL`; tests/test_quickstart_detect.py, `test_the_headings_of_help_blocks`, `test_the_copyright_lines_that_run_into_help`, `test_the_survey_reads_only_classified_text_files_once`.

## Q4. Which surveyed headings become entries of `napoleon_custom_sections`, and in what order?

Key points:

- (a) a heading whose folded label is one of napoleon's own sections is `builtin`, and one whose folded label has a character other than a letter, a digit, `_` or a space is `unmatchable`; neither becomes an entry
- (b) a heading that is the plural or the singular (with or without a final `s`) of an earlier section becomes an alias `(<spelling>, <section's spelling>)`; a heading in `threshold` files or more (10 by default) becomes a section, as `(<spelling>, "params_style")` for the input, output, option and name-value labels
- (c) the entries are the sections, then the aliases, so an alias follows its section
- (d) a rarer heading is `unused`, unless it reads as a sentence (more than three words, or one of the listed small words such as `of`, `the`, `is`, written in lower case), when it is in no list

Source: detect.py, `napoleon_headings`, `NAPOLEON_SECTIONS`, `_MATCHABLE`, `_PARAMS`, `_partner`, `_reads_as_sentence`; tests/test_quickstart_detect.py, `test_napoleon_headings`, `test_parameter_sections_take_params_style`, `test_napoleon_s_own_sections_are_sphinx_s`.

## Q5. What does `path_suggestions` suggest for a project whose MATLAB project path is known?

Key points:

- (a) nothing when the path is `None`; for each file of the index, the plain folders above its first namespace, class or private folder are the folder MATLAB puts on the path, and when that folder is a path folder nothing is suggested
- (b) otherwise the suggestion is the highest folder on the way to it that neither is a path folder nor holds one, and nothing when every folder on the way is or holds a path folder; when that folder is the project root (no plain folder above the first namespace, class or private folder), the suggestion is the first folder of the file's reference, or the file itself at the root
- (c) the start-up and shut-down files of the path that are files of the index are suggested too; the result is sorted, each text once

Source: detect.py, `path_suggestions`, `_holds`; tests/test_quickstart_detect.py, `test_path_suggestions`, `test_no_project_path_suggests_nothing`.

## Q6. How does `inventory` count the files of an index, which files are duplicates, and which theme is suggested?

Key points:

- (a) `files` counts all files; `counts` counts the classified files by object type name; `unreadable` counts the files that could not be read and `left_out` the other files without a classification, so the counts, `unreadable` and `left_out` add up to `files`
- (b) a duplicate is a MATLAB name of two or more files that each have a classification, are listed, have a MATLAB name and are no method file; so a file that cannot be read is no duplicate of a file of the same name (CHF-46)
- (c) `not_callable` lists the files with a `not_callable` warning among the name warnings, and `encoding` those with an `encoding` warning among the warnings, sorted
- (d) `suggested_theme(files)` gives `furo` up to 1,000 files and `shibuya` above

Source: detect.py, `inventory`, `suggested_theme`, `LARGE_PROJECT_FILES`; tests/test_quickstart_detect.py, `test_the_inventory_of_a_project`, `test_what_counts_as_a_duplicate`, `test_a_file_that_cannot_be_read_is_no_duplicate`, `test_the_warning_lists_read_their_subtypes`, `test_suggested_theme`; the ticket .scratch/big-update-try-2/issues/18-pr-17-quickstart-detect.md.
