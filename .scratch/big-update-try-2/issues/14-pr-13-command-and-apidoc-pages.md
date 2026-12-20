# 14: PR 13: What the commands share, and the model of the API pages

**What to build:** The parts that `scmd apidoc` is made of exist and are tested: reading `conf.py` as a command does, counting warnings, the exit codes, and the model of the API pages of a project: which pages, with which files and sidecar docs on each. No command can be run yet.

Blocked by: 02 (PR 1). In the series it follows PR 12, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: ready-for-agent

**Modules and their specs:** [`command`](../../../sphinxcontrib/matlab/command.md), [`apidoc.pages`](../../../sphinxcontrib/matlab/apidoc/pages.md).

**Estimated package lines:** 550.

**Characterization scenarios it brings over and makes pass:** none.

**Wiring:** The config table gets the rows of `scmd apidoc`.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-41](../../characterization/issues/41-apidoc-dupnames-path-titles.md): apidoc sections titled by path get dupnames

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files
- [FT1-R10](../../characterization/issues/FT1-R10-folder-page-drops-same-name-files.md): A folder page lists one of several files with the same name, without a warning

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-66](../../characterization/issues/66-apidoc-flat-root-toctree.md): The root page of scmd apidoc is one flat toctree of every page. The direction is decided (nested toctrees); the pattern is settled before this PR.

**Kept as pinned (`wontfix`):**

- [CHF-01](../../characterization/issues/01-config-errors-crash-report.md): Every matlab_* config error is shown through Sphinx's crash report

**Acceptance criteria:**

- [ ] Neither module imports page code; `apidoc.pages` imports no Sphinx at all.
- [ ] The page model is built from the index alone and parses no file.
- [ ] With `page_size = 1` and two pages in the global namespace and in the root folder, `tocfile` `global-2`, `root-2` and `index` each give pages whose names differ in lower case, and the root page has the name the user chose (finding 3 of the agent review of #380). `config` refuses no such value.
- [ ] A file in ` leading space/` and one in `two  spaces/` get a `ref` in double quotes, and the pages built from them document those files and not `leading space/` or `two spaces/` (finding 5 of the agent review of #380).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

**Notes:**

- The tools start here. They can slip past 1.0.0 without blocking it (decision 7).

## Comments

- 2026-12-20: work is on the branch `1.0-pr-13-command-and-apidoc-pages`, stacked on `1.0-pr-12-external` (PR 12, #395, in its second round of the agent review). [lessons.md](../loop/lessons.md) gets the lessons of PR 12 and of the contract pass of PR 11.
