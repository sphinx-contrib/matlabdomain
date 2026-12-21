# Reader questions for sphinxcontrib/matlab/quickstart/write.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, templates, tests, specs and `pyproject.toml` in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. I want `scmd quickstart` to write one more file into the docs folder. What do I have to change?

Key points:

- (a) add the name to `DOCS_FILES` (its place there is the order files are written in) and a template `<name>.jinja` in `quickstart/templates/`; `render` renders `f"{name}.jinja"` for each name in `DOCS_FILES`
- (b) the template ships in the wheel only because the package-data table of `pyproject.toml` lists `templates/*.jinja` for `sphinxcontrib.matlab.quickstart` (`include-package-data = false`), and `tests/test_wheel.py` lists each quickstart template by name in `TEMPLATES`, so the new name goes there too
- (c) a template reads only the fields of `Context` (plus `api_dir`, `section_files`, `theme_options`, `headings`, `matlabdomain_url`); a new value it needs becomes a `Context` field that `quickstart.command` fills, since `write` imports neither `config`, `walk` nor `api_check`

Source: sphinxcontrib/matlab/quickstart/write.py, `DOCS_FILES`, `render`, `_renderer`, `Context`; pyproject.toml, `[tool.setuptools]` and `[tool.setuptools.package-data]`; tests/test_wheel.py, `TEMPLATES`.

## Q2. How do `quickstart.command` and this module work together around git before `uv add` and the lines for git change anything?

Key points:

- (a) `quickstart.command` calls `write.git_state(ROOT)` before it writes; a file of `write.OUTSIDE_FILES` (`pyproject.toml`, `.gitignore`, `.gitattributes`) in `dirty` stops the run with exit code 2, and a dry run prints `Would stop: ...` and goes on
- (b) the commands of `uv_commands` are run with `run_uv` only in a uv project, in a git work tree, with `uv_found()` true and without a dry run, because the clean check means `git restore` undoes exactly what the run changes; otherwise the commands are only printed
- (c) the lines of `missing_lines` for `.gitignore` and `.gitattributes` are added with `append_lines` only in a git work tree; outside one, and in a dry run, they are only printed

Source: sphinxcontrib/matlab/quickstart/command.md, the steps of a run (4 and 5), "The docs dependencies" table and the sentence after it, the error table row "uncommitted changes"; write.py, `OUTSIDE_FILES`, `git_state`, `uv_found`, `run_uv`.

## Q3. Which docs dependencies does it list for a project, and when is the theme or the package itself left out?

Key points:

- (a) `requirements` gives, in order: `sphinx>=8.0`, the package's own install requirement, `myst-parser>=4,<6` when Markdown is on, the theme, and `sphinx-autobuild`
- (b) the package's requirement is left out for an editable install (the install commands then add it in a separate editable line or command)
- (c) the theme is left out when it is one of `BUILTIN_THEMES`, the themes that come with Sphinx (for example `alabaster`); otherwise its name is listed with `-` in place of `_`

Source: write.py, `requirements`, `BUILTIN_THEMES`, `pip_lines`, `uv_commands`; tests/test_quickstart_write.py, `test_requirements`, `test_the_builtin_themes_are_sphinx_s`, `test_the_install_lines`.
