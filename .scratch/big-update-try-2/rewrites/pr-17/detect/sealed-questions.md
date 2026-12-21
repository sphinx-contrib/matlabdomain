# Reader questions for quickstart/detect.md (the spec of `quickstart.detect`)

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from `sphinxcontrib/matlab/quickstart/detect.py`, `tests/test_quickstart_detect.py`, ticket 18 (`.scratch/big-update-try-2/issues/18-pr-17-quickstart-detect.md`) and `.scratch/big-update-try-2/decisions.md`, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What is this module for in `scmd quickstart`, and what may it never do while it finds things?

Key points:

- (a) It finds the facts the quickstart needs from three places: from the project folder (the releases named, uv, git submodules, the MATLAB project path), from the running Python (how the package is installed, whether MyST can be imported) and from a built project index (the inventory, the headings of help text, the copyright blocks that run into help).
- (b) It only reads: it writes no file, runs no other program (no `subprocess`), opens no connection and gives nothing to a logger.
- (c) It imports no Sphinx, and names no file type or extension of one.

Source: (a) `facts` in `detect.py`, which reads the install from `_install(_distribution())` and MyST from `importlib.util.find_spec`, not from `root`; (a) and (b) the module docstring of `detect.py` and ticket 18 "What to build" and acceptance criteria; (b) and (c) `test_the_module_names_no_file_type_and_runs_nothing` in `tests/test_quickstart_detect.py` and ticket 18 acceptance criteria ("imports no Sphinx ... runs no other program").

## Q2. How does a heading found in the project's help text end up as an entry written into `conf.py` for napoleon?

Key points:

- (a) `survey` gives each heading with the number of files that use it, and `napoleon_headings` takes that survey with a threshold that defaults to `SECTION_FILES`, 10 files, from which a heading becomes a section.
- (b) `section_literal` turns each section into Python source for `conf.py`: a plain section is a double-quoted string made with `json.dumps(..., ensure_ascii=False)` (no ASCII escapes), and an alias is a pair written as `("Input", "Inputs")`.

Source: (a) `napoleon_headings` signature and docstring and `SECTION_FILES = 10` in `detect.py`; (b) `section_literal` in `detect.py` and `test_section_literal` in `tests/test_quickstart_detect.py`.

## Q3. I run the quickstart from a checkout installed as editable (`uv sync` or `pip install -e .`), and the checkout also holds a stray egg-info. What does `facts(root).install` report, and why?

Key points:

- (a) The form is `editable`, and `requirement` is the checkout folder's path, taken from the `file:` URL in the distribution's `direct_url.json` (PEP 610), not a `sphinxcontrib-matlabdomain @ ...` requirement.
- (b) Of two distributions of the name, the one that has an `INSTALLER` file is taken; a checkout's egg-info found through the working folder has none, so it is passed over.
- (c) It counts as editable only when `dir_info.editable` is exactly `True`; any other value (such as `"yes"`) makes it the `url` form, `sphinxcontrib-matlabdomain @ <url>`.

Source: (a), (b) and (c) `_distribution` and `_install` in `detect.py`; `test_an_editable_install_gives_its_folder`, `test_the_distribution_an_installer_made_is_taken` and the `editable-not-true` case of `test_how_the_package_is_installed` in `tests/test_quickstart_detect.py`.
