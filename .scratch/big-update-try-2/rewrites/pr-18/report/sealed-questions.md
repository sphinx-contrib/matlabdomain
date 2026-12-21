# Reader questions for sphinxcontrib/matlab/quickstart/report.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How do `section_lines` and the `Help headings:` part of the report share the work of showing the headings that `quickstart.detect` found, and where does `quickstart.command` print each?

Key points:

- (a) both take a `detect.Headings`; `section_lines` shows only `headings.sections`: the title `Help headings in 10 or more files, and their variants:` (10 is `detect.SECTION_FILES`), then each entry indented by two spaces as `detect.section_literal` writes it for `conf.py` (`"Description"`, `("Input", "Inputs")`), with no wrapping
- (b) `quickstart.command` prints the lines of `section_lines` just before the question `Use these napoleon_custom_sections`, which it asks only when `Headings.sections` is not empty; the default is shown as `Y/n`, and `n` gives the empty list
- (c) the `Help headings:` part of `lines`, printed later with the rest of the report, shows the other four fields (`used`, `builtin`, `unmatchable`, `unused`), each as a list of `<spelling> (<files>)`, and `none` when all four are empty

Source: sphinxcontrib/matlab/quickstart/report.py, `section_lines`, `_headings`; sphinxcontrib/matlab/quickstart/detect.py, `Headings`, `SECTION_FILES`, `section_literal`; sphinxcontrib/matlab/quickstart/command.md, the questions table and the note on `napoleon_custom_sections`, and step 9 of "A run"; tests/test_quickstart_report.py, `test_section_lines`, `test_section_lines_are_not_wrapped`, `test_the_rows_of_the_help_headings`.

## Q2. A project has neither `matlab.toml` nor `resources/project`, and `detect` still gave a list of suggested exclusions. What does the `Project:` part say about the project path?

Key points:

- (a) the row is `MATLAB project path: none read (matlab.toml, resources/project); no exclusions suggested`
- (b) the row `Not on it, commented out in conf.py: <list>` is not shown, even with suggestions: it needs a project path (`facts.project_path` not `None`) as well as suggestions
- (c) when there is a project path, the row is instead `MATLAB project path (<source>): <n> folder(s)`, for example `MATLAB project path (resources/project): 2 folders`

Source: sphinxcontrib/matlab/quickstart/report.py, `_project`; sphinxcontrib/matlab/quickstart/detect.py, `Facts.project_path`; tests/test_quickstart_report.py, `test_the_rows_of_the_project` (ids `no-project-path`, `a-project-path`), `test_the_suggestions_need_a_project_path`.

## Q3. When does the `matlab_version` row of the report carry a note in parentheses?

Key points:

- (a) only when `facts.version_note` is not empty and the `matlab_version` answer is the detected default (`str(facts.version)`); then the row is `matlab_version: <answer> (<note>)`, as `matlab_version: R2024b (R2025a is ahead)`
- (b) any other answer gives the row without a note (`matlab_version: R2023a`), even when there is a note; the note says why the default is not the release named most often

Source: sphinxcontrib/matlab/quickstart/report.py, `_project`; sphinxcontrib/matlab/quickstart/detect.py, `Facts.version_note`; tests/test_quickstart_report.py, `test_the_rows_of_the_project` (ids `the-note-of-the-detected-version`, `no-note-for-another-answer`).
