# 18: PR 17: What `scmd quickstart` finds in a project

**What to build:** The facts that the quickstart needs are found and tested: the project's name and version, its git state, its Python tooling, the kinds of files it has, the headings its help texts use, and the include and exclude patterns to suggest. No command can be run yet.

Blocked by: 02 (PR 1). In the series it follows PR 16, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`quickstart.detect`](../../../sphinxcontrib/matlab/quickstart/detect.md).

**Estimated package lines:** 480.

**Characterization scenarios it brings over and makes pass:** none.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-46](../../characterization/issues/46-qstart-unreadable-still-duplicate.md): quickstart lists an unreadable file that apidoc left out as a duplicate name

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files

**Acceptance criteria:**

- [ ] The module imports no Sphinx, reads the project only through the index, and runs no other program.
- [ ] `suggested_theme` gives `furo` up to 1,000 files and `shibuya` above (asked for by the maintainer on 2026-12-13: furo's build time grows with the square of the pages).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-17-quickstart-detect`, stacked on `1.0-pr-16-api-check-builder` (PR 16, #399, in the first round of its agent review). [lessons.md](../loop/lessons.md) gets the lessons of PR 15 (#398) and of the user pass of the first round of PR 16.
- Moved out of `quickstart/detect.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of `inventory`) "On `big-update` the unreadable count was the files of an "unknown" type, and a file of another file type was never one; the namespaces were worked out from the paths of the named files, where `index.namespaces` now says what a namespace is."
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/400, from `1.0-pr-17-quickstart-detect` into `1.0-pr-16-api-check-builder`. Its description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-21: what the build showed. The spec was corrected where the code settled what it left open (line ends, how a spelling is counted, absolute paths and XML entities, a malformed `direct_url.json`) and where it was wrong: not every path of `Facts` is relative to the root (`submodules` stay as written, an editable install gives its folder). The approver of the rewrite's questions found that `facts` raised `PermissionError` for a root that cannot be searched on Python 3.11 to 3.13 (`Path.is_file`); fixed in 0a37337.
- 2026-12-21: a fresh agent reviewed the diff. Fixed in 42ed4a0: a `pyproject.toml` or `matlab.toml` nested too deep raised `RecursionError`; a FIFO among the files read made `facts` wait for ever; a `direct_url.json` that is not UTF-8 raised; `.gitmodules` is read with git's comments and without a section of defaults; an editable install on a share keeps its host; tests now pin the sort orders, a readme in mixed case, `restrictions` and the read-only counts. Left as they are: the string fields of a fixed set (`Install.form`, `ProjectPath.source`, `Facts.uv`), which the spec names.
- 2026-12-21: the rewrite: `quickstart/detect.md`, no clear change (open 3.67 → 3.67 of 6, key points 72% → 76%; sealed 1.50 → 1.50 of 3, key points 50% → 39%). Two readers of the new page put a label that reads as a sentence among the `unused`; the rules table got a row for it after the grading, not measured again (`rewrites/pr-17/detect/`).
- 2026-12-21: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/400.
