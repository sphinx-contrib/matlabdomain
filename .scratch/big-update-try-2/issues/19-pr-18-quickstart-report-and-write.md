# 19: PR 18: The quickstart's report and the files it writes

**What to build:** The report of the quickstart can be printed from what was found, and the files of a docs folder can be written from templates: `conf.py`, the start page, the make files and the lines for git. The module that writes is the only one of the package that runs another program. No command can be run yet.

Blocked by: 18 (PR 17).

Status: ready-for-agent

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
