# 19: PR 18: The quickstart's report and the files it writes

**What to build:** The report of the quickstart can be printed from what was found, and the files of a docs folder can be written from templates: `conf.py`, the start page, the make files and the lines for git. The module that writes is the only one of the package that runs another program. No command can be run yet.

Blocked by: 18 (PR 17).

Status: done

**Modules and their specs:** [`quickstart.report`](../../../sphinxcontrib/matlab/quickstart/report.md), [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md).

**Estimated package lines:** 470.

**Characterization scenarios it brings over and makes pass:** none.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning
- [CHF-46](../../characterization/issues/46-qstart-unreadable-still-duplicate.md): quickstart lists an unreadable file that apidoc left out as a duplicate name

**Acceptance criteria:**

- [ ] No target of the `Makefile` or of `make.bat` puts the doctrees into the HTML folder: `sphinx-build -M`, and `sphinx-autobuild` with `-d`.
- [ ] For a project over `detect.LARGE_PROJECT_FILES` the report has the row about the theme, and a `conf.py` for `shibuya` has its `html_theme_options`.
- [ ] `quickstart.report` imports no Sphinx.
- [ ] `subprocess` is imported by `quickstart.write` alone; a contract checks it.
- [ ] A file outside the docs folder with uncommitted changes is reported and not changed.
- [ ] The `make.bat` that `scmd quickstart` writes passes `SPHINXOPTS` to Sphinx, and the `SPHINXOPTS` form of `-D matlab_api_check_files` with a quoted name that ticket 17 pins works through it on the Windows job (finding 5 of the agent review of #380, fourth round).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-18-quickstart-report-and-write`, stacked on `1.0-pr-17-quickstart-detect` (PR 17, #400, in the first round of its agent review; its user pass had no finding). [lessons.md](../loop/lessons.md) gets the lessons of the contract pass of the first round of PR 16 (#399).
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/401, from `1.0-pr-18-quickstart-report-and-write` into `1.0-pr-17-quickstart-detect`.
- 2026-12-21: built on the branch. `quickstart.report` and `quickstart.write` are in, with the five templates as package data (the wheel test checks them), `quickstart.report` in the contract "The project model does not import Sphinx or docutils", and the `ignored_imports` of "Only quickstart.write runs other programs". The files that `render` gives for a uv project are stored in `tests/quickstart_write/uv/`, which no pre-commit hook, ruff or pyright touches. No CH-QSTART scenario is brought over: they call `quickstart.command`, which PR 19 builds; a unit test compares the report of CH-QSTART-01 line by line, and one renders its docs folder and builds it with `-n` (CH-QSTART-05 as a unit).
- 2026-12-21: the acceptance criterion "a file outside the docs folder with uncommitted changes is reported and not changed" is met in part: `write.git_state` gives the files of `OUTSIDE_FILES` with uncommitted changes (`dirty`); stopping the run and printing them is step 4 of `quickstart.command` (PR 19).
- 2026-12-21: spec corrections made by the code. `write.md`: `git status` runs with `-z`, so git quotes no path; `dirty` holds paths from the top of the work tree, both paths of a rename, and nothing when the command fails; `work_tree` needs `rev-parse` to print `true` (inside the `.git` folder it prints `false`); every program runs by the path `shutil.which` gives; a commented external name is in double quotes when it cannot be a raw text; the comment above `matlab_api_check_rules` names `make matlab-api-check` and the API check, since `tests/test_build_commands.py` refuses the `sphinx-build -b` that `big-update` wrote there (CH-QSTART-01 changes with it); the imports line names the standard library modules the code uses. `report.md`: the imports line names `dataclasses` and `collections.abc`.
- Moved out of `quickstart/report.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of the counting) "On `big-update` the plural of `class` was a case in this module, and the other nouns took `s`."
  - (of the unit tests) ", as `tests/test_quickstart.py` does on `big-update`" in "Unit tests give `lines` a `Report` made by hand for each row of the tables above, as `tests/test_quickstart.py` does on `big-update`, and the made-up file type of the test suite shows its own noun and plural in the first inventory row."
- Moved out of `quickstart/write.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of `conf.py`) "On `big-update` the commented lines imported a name, `DEFAULT_EXTERNAL_NAMES`, from the package and added to it. The package offers no name to import, so the lines list the defaults."
  - (of `git_state`) "`big-update` ran it without, which a dry run must not do." after "`--no-optional-locks` keeps `git status` from writing the index file of the repository;"
  - (of the unit tests) "as `tests/test_quickstart.py` does on `big-update`" in "Unit tests cover them, as `tests/test_quickstart.py` does on `big-update`: ..."
- 2026-12-21: the review in a fresh session found these, each fixed with a test that fails without it: git's own warnings on stderr were read as changed files and into the author (`git_state` now reads stdout only; `Ran.output` of `run_uv` keeps both); `status.showUntrackedFiles=no` hid an untracked file (`--untracked-files=normal`); a line break in the project's name, `path_source` or `docs` made `conf.py` invalid Python (a comment or a title has it as a space); a byte-order mark hid a line of `.gitattributes` from `missing_lines`; `shell` left `&|()^%$'` unquoted; a `)` in `SPHINXOPTS` ended a `( )` block of `make.bat` (each target now runs after a label), and a `%` or `$` of `root` was read as a variable (escaped). The uv folder is now built too, with a theme of Sphinx in place of `shibuya`, which the tests do not install; the build runs in a process of its own. `report.md` now says `WIDTH` counts characters, not columns. Left as they are: the two tests that the same input gives the same output (they pin the invariant); `requirements` as the name of a parameter (the spec's signature); `addopts` ends in a bare `--cov`, which takes a first test path as its value (older than this PR).
- 2026-12-21: the rewrites: `quickstart/report.md`, no clear change (open 3.50 → 3.67 of 6; sealed 1.50 → 1.50 of 3); `quickstart/write.md`, no clear change on the open questions (2.00 → 1.83 of 6) and better on the sealed ones (0.83 → 2.00 of 3). The questions of both were approved in the third round (`rewrites/pr-18/`).
- 2026-12-21: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/401.
