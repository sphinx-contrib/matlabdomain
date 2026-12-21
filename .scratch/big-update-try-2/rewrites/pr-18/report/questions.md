# Reader questions for sphinxcontrib/matlab/quickstart/report.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `lines` give its caller, and what does it do besides returning lines?

Key points:

- (a) it returns a tuple of lines, one printed line each, in four parts, each under its title: `Project:`, `Inventory:`, `Help headings:` (followed by the copyright blocks), and `Next steps:`
- (b) it calls `detect.inventory(report.index)` once, reads no file, prints nothing and keeps no state, so the same arguments give the same lines
- (c) `quickstart.command` prints the lines on stdout; the module imports no Sphinx and no docutils, which an import contract checks

Source: sphinxcontrib/matlab/quickstart/report.py, `lines`; tests/test_quickstart_report.py, `report_lines`, `test_the_report_of_ch_qstart_01`, `test_the_same_report_gives_the_same_lines`; pyproject.toml, the contract "The project model does not import Sphinx or docutils"; sphinxcontrib/matlab/quickstart/command.md, the steps of a run.

## Q2. How does the report word a count of objects, files and folders?

Key points:

- (a) a count of an object type uses `ObjectType.noun` for 1 and `ObjectType.plural` for any other number (`1 class`, `2 classes`, `3 apps`); namespaces use the words of `model.NAMESPACE`, and sidecar docs `model.SIDECAR.noun` with `s` unless the number is 1
- (b) `file`, `folder` and `Markdown file` take `s` unless the number is 1, the same as `command.counted`, which a test compares
- (c) the counts of object types follow the order of `file_types.object_types()` and leave out a type without files, so a file type's own object type (the test suite's `gadget`) is counted with its own words with no change to the module

Source: report.py, `_typed`, `_plain`, `_counts`; tests/test_quickstart_report.py, `test_the_plain_words_are_counted_as_the_commands_count`, `test_a_report_of_a_real_index_with_the_made_up_file_type`, `test_the_rows_of_the_inventory`.

## Q3. What does the first row of the inventory say, and how does it count a file that has no classification?

Key points:

- (a) the row is `<n> file(s) indexed`, then `: ` and the counts of the object types (nothing when no file has a classification), then `, <n> unreadable` and `, <n> left out`, then `; <n> namespace(s)`
- (b) `unreadable` and `left out` are each left out of the row when their number is 0
- (c) a file without a classification is counted as unreadable or as left out and never under an object type, so the numbers of the row add up to the number of files

Source: report.py, `_inventory`; sphinxcontrib/matlab/quickstart/detect.py, `inventory`; tests/test_quickstart_report.py, `test_the_rows_of_the_inventory` (ids `unreadable-and-left-out`, `no-classification`, `empty`).

## Q4. How are the lines of the report laid out and wrapped?

Key points:

- (a) a part's title is at the left edge; a row's first line is indented by two spaces and its other lines by four; a duplicate name's row by four and then six; a step starts with two spaces, its number and a dot, and goes on at five spaces, with its commands at seven
- (b) rows are wrapped at spaces to `WIDTH` (79) columns, never inside a word and not at a hyphen, so only a line with one longer word is wider; no line ends in a space
- (c) a list in a row shows at most `LIMIT` (10) items, joined with `, `, then `, and <n> more`; the duplicate names show at most `LIMIT` names, each with every one of its files, and then a row `and <n> more`; the commands and the lines of `section_lines` are not wrapped

Source: report.py, `WIDTH`, `LIMIT`, `_wrapped`, `_row`, `_items`, `_next_steps`; tests/test_quickstart_report.py, `test_no_line_is_wider_than_the_width_but_a_long_word`, `test_a_word_is_not_broken_at_a_hyphen`, `test_more_duplicates_than_the_limit`, `test_every_file_of_a_duplicate_name_is_shown_and_wrapped`, `test_section_lines_are_not_wrapped`.

## Q5. Which next steps does the report list, and when?

Key points:

- (a) a dry run adds `Run again without -n to write the files.` as the first step
- (b) for a uv project (`facts.uv` not empty) or uv make files, the step `Lock and install the docs dependencies` with the commands `uv lock` and `uv sync --group docs`, with `, after the commands above` unless the run installed them; otherwise `Install the docs dependencies (above).`
- (c) always the introduction in `<docs>/index.rst`, the build with `-n` and the strict build with `-n -W`, and `make matlab-api-check` last; `make apidoc-check` (commit the API pages) only when `api_pages` is `commit`

Source: report.py, `_next_steps`; tests/test_quickstart_report.py, `test_the_step_that_installs`, `test_generated_api_pages_are_not_committed`, `test_the_dry_run_of_ch_qstart_02_has_seven_steps`.

## Q6. When does the report say something about the HTML theme, and does the module raise or warn?

Key points:

- (a) only when the index has more than `detect.LARGE_PROJECT_FILES` (1000) files
- (b) with the theme `shibuya` (`detect.LARGE_PROJECT_THEME`) a row says it is suggested for a project of this size; with `furo` (`detect.DEFAULT_THEME`) a row says the HTML build will be slow and suggests `shibuya`; with any other theme there is no row
- (c) the module raises nothing of its own and gives no warning, and repeats no warning text; it lists the files that have a `not_callable` or an `encoding` warning in the rows `Not callable` and `Not UTF-8`

Source: report.py, `_theme`, `_inventory`; detect.py, `inventory`, `_warned`; tests/test_quickstart_report.py, `test_the_rows_about_the_theme`, `test_the_rows_of_the_inventory` (ids `not-callable`, `a-list-longer-than-the-limit`), `test_the_module_names_no_object_type_and_prints_nothing`.
