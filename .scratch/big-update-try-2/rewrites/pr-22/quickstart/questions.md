# Reader questions for docs/user-guide/quickstart.rst

Reader: a MATLAB developer with a project and no documentation yet. They know MATLAB, little Python and little Sphinx, and want working docs: what to run, what it asks and writes, how to build and look at the result, and what to do next.
Key points come from the module specs `sphinxcontrib/matlab/quickstart/command.md`, `detect.md`, `report.md` and `write.md`, the templates in `sphinxcontrib/matlab/quickstart/templates/`, and the scenarios CH-QSTART-*, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What do I run to set up the docs, and which options does it take?

Key points:

- (a) The command is `scmd quickstart [ROOT]`; `ROOT` is the project root and defaults to the working folder, and the docs folder is `ROOT/docs` unless `-o DOCS` names another one, which must be inside `ROOT`.
- (b) `-n` (`--dry-run`) writes nothing: it prints what would be written and the report.
- (c) `-q` (`--quiet`) asks nothing and takes the defaults, and `-a FILE` (`--answers FILE`) takes the answers of a TOML file and asks only for the others; at the end the answers can be saved to a file (default `ROOT/scmd-quickstart.toml`) that `-a` reads back.

Source: (a) `command.md`, "Public interface" (argument table) and "A run" step 3; (b) `command.md`, argument table and "Invariants"; (c) `command.md`, argument table and "The answers" (Saving).

## Q2. What does it ask me, and what does it work out by itself?

Key points:

- (a) It asks one question per choice (such as the project name, the author, the MATLAB release, the HTML theme, folders not to document, Markdown pages, and whether API pages are committed or generated before each build), each with a default shown in brackets; an empty reply takes the default.
- (b) The default MATLAB release is the one named most often in the project's CI files, `matlab.toml` or README; when none is named it is R2026a, and never older than R2024a.
- (c) It finds by itself whether the project is a uv project, its git submodules (left out of the docs) and the MATLAB project path from `matlab.toml` or `resources/project` (code not on it is suggested for exclusion, commented out in `conf.py`).
- (d) The default HTML theme is `furo`, or `shibuya` for a project with more than 1,000 files; help-text headings found in 10 or more files are offered for `napoleon_custom_sections`.

Source: (a) `command.md`, "The answers"; (b) `detect.md`, "`version` and `version_note`" and `releases`; (c) `detect.md`, "`uv` and `pyproject`", "`submodules`", "`project_path`", and `report.md`, "`Project:`"; (d) `command.md`, "The answers" (`theme`, `napoleon_custom_sections`), `detect.md` (`SECTION_FILES = 10`).

## Q3. Which files does it write, and where, also outside the docs folder?

Key points:

- (a) In the docs folder: `conf.py`, `index.rst`, `_static/.gitkeep`, `Makefile`, `make.bat`, `BUILDING_DOCS.md` (a build guide, when asked for) and the API pages in `<docs>/API`.
- (b) In the project root it adds the missing lines `<docs>/_build/` (and `<docs>/API/` when the API pages are generated) to `.gitignore` and `*.bat text eol=crlf` to `.gitattributes`; outside a git work tree, and in a dry run, these lines are only printed.
- (c) The docs dependencies (Sphinx, the package, the theme, `sphinx-autobuild`, MyST with Markdown): in a uv project in a git work tree it runs `uv add --frozen --group docs ...`, which changes `pyproject.toml`; otherwise it prints the commands (or `pip install` lines) for the user to run.

Source: (a) `write.md`, "The files of the docs folder" (`DOCS_FILES`, `API_DIR`), snapshot `CH-QSTART-01/output.txt`; (b) `command.md`, "A run" step 8.5, `write.md`, "Lines outside the docs folder"; (c) `command.md`, "The docs dependencies" table, `write.md`, `requirements` and `uv_commands`.

## Q4. After it has run, how do I build the docs and look at them?

Key points:

- (a) First install the docs dependencies: in a uv project `uv lock` and `uv sync --group docs`, otherwise the install lines the command printed.
- (b) Build from the docs folder with `make html` (on Windows `make.bat`); the report suggests `make clean html SPHINXOPTS="-n"`, which warns for each link that does not resolve.
- (c) The site is written to `<docs>/_build/html`; open `index.html` there.
- (d) `make livehtml` serves the site at `http://127.0.0.1:8000` and rebuilds it when a page or a MATLAB file changes.

Source: (a) `report.md`, "`Next steps:`"; (b) `report.md`, "`Next steps:`", `templates/BUILDING_DOCS.md.jinja` ("Commands"); (c) `templates/BUILDING_DOCS.md.jinja` ("Commands"), `templates/Makefile.jinja` (`BUILDDIR`); (d) `templates/BUILDING_DOCS.md.jinja`, `templates/Makefile.jinja` (`livehtml`).

## Q5. What should I do next, and what do I do when my MATLAB code changes?

Key points:

- (a) Write an introduction in `<docs>/index.rst`.
- (b) Fix or explain each warning; then the strict build `make clean html SPHINXOPTS="-n -W"` is the CI build.
- (c) With committed API pages, run `make apidoc` after files are added, moved, renamed or deleted, and commit `<docs>/API`; `make apidoc-check` fails (in CI) when they are out of date. With generated API pages, `make` writes them before each build.
- (d) `make matlab-api-check` audits the help text; every rule is a warning at first.

Source: (a), (b), (d) `report.md`, "`Next steps:`"; (c) `report.md`, "`Next steps:`", `templates/BUILDING_DOCS.md.jinja` ("When you change the MATLAB code"), `templates/Makefile.jinja`.

## Q6. Can it overwrite or damage anything of mine, and when does it refuse to run?

Key points:

- (a) It never touches the project's MATLAB code, its CI files or `uv.lock`, and never commits.
- (b) Without `-f`/`--force` it writes over no file of the docs folder: when `<docs>/conf.py` exists it stops with an error and writes nothing; with `--force` it rewrites only its own files and the API pages, and any other file there stays.
- (c) A docs folder that has files but no `conf.py` is "in use": it asks for another folder, and with `--quiet` it stops and says to choose another folder with `-o`.
- (d) Uncommitted changes to `pyproject.toml`, `.gitignore` or `.gitattributes` stop the run (commit or stash them first); a run that stops this way, with exit code 2, has written nothing.

Source: (a) `command.md`, "Invariants" (What a run writes and runs); (b) `command.md`, "Invariants" and "Errors and warnings" (`<docs>/conf.py exists`), scenario CH-QSTART-03; (c) `command.md`, "A run" step 3 and "Errors and warnings"; (d) `command.md`, "A run" step 4, "Errors and warnings" (uncommitted changes) and "Invariants".
