# 14: PR 13: What the commands share, and the model of the API pages

**What to build:** The parts that `scmd apidoc` is made of exist and are tested: reading `conf.py` as a command does, counting warnings, the exit codes, and the model of the API pages of a project: which pages, with which files and sidecar docs on each. No command can be run yet.

Blocked by: 02 (PR 1). In the series it follows PR 12, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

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
- 2026-12-20: CHF-66 was to be settled before this PR and is still `needs-triage`, so `apidoc.pages` keeps the flat root page that the scenarios pin, and its spec ("The root page") gives the recommendation: the issue's proposed pattern, with one more template variable, `children`, in PR 14 or after 1.0.0. The PR asks the maintainer.
- 2026-12-20: CHF-41 no longer happens: with the `domain` of 1.0, a section titled by path keeps its implicit target, since an object's signature has no name that the title shares. `test_a_section_titled_by_path_keeps_its_target` builds the Global page of `thing.m` and `thing.mlapp` from the page model and finds no `dupnames`; no code changed for it.
- 2026-12-20: the tests that need two names that differ only by case (case twins) skip where the file system folds case: the first CI run failed on macOS and Windows (8b6a50f).
- 2026-12-20: the review in a fresh session before the review was asked for found these, each fixed with a test or a corrected sentence: namespaces whose names differ only by case were escaped without a warning (4ec3701); the README rule and the order of the collision warnings said less than the code (718c989); a name equal to the folder's own page is reachable at the top, with `tocfile = "x.m"` (4ec3701); no test gave `build_pages` an app that cannot be read beside a valid file of the same name (CH-FTYPE-05, CHF-45; 4ec3701); a warning that Sphinx logs while `conf.py` is read escapes a `count_warnings` block that starts after `read_conf` (8d11762, and `command.md`); the configuration page said a bad value always gives `mat.config` and that paths are relative to the folder of `conf.py` for builds too (0dc3f9c); the warning about files of one title wrote `namespace` itself, not `NAMESPACE.label` (4ec3701). Left as they are, and said in `command.md`: a record above error level prints `ERROR`, a record logged with `once=True` is printed each time, and blocks do not nest. `matlab_apidoc_tocfile` accepts `..` and `index.rst`, which the check of `config.md` does not refuse.
- 2026-12-20: fixture projects are no longer measured by coverage: the test that compares `read_conf` with a build runs every `conf.py` of the fixtures, and `roots/test_skip_member/conf.py` has a callback that only a full build calls.
- 2026-12-20: the rewrites: `command.md`, better on the open questions (4.17 → 4.83 of 6, Q1 changed for every reader) and no change on the sealed ones (1.50 → 1.50 of 3), so fitted to its questions; `apidoc/pages.md`, no clear change (2.83 → 3.00 of 5; sealed 1.67 → 2.00 of 3). The question of `apidoc.pages` on its errors and warnings was not approved in three rounds and is left out (`rewrites/pr-13/`).
- 2026-12-20: moved out of `command.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of the unit tests, in Scenarios) "`big-update` has them in `tests/test_apidoc.py` and `tests/test_config_parity.py`."
- 2026-12-20: moved out of `apidoc/pages.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of `ListedFile` and `ListedSidecar`) "The field names are those `big-update`'s templates read, but for `object_type`, which was `kind` there: it holds the name of an **object type**, and the glossary keeps "kind" for folders."
  - (of the root page) "this flat list is what `big-update` writes, and the scenarios pin it."
  - (of the template variables) "`sidecar_section` is new against `big-update`, whose templates typed the title in."
  - (of a file without a classification, whose warning is the index stage's `mat.parse_error`) "On `big-update` the command dropped that warning and gave a `mat.apidoc` one with the text `<reference> cannot be read (<strerror>); it is left out.`"
  - "Three things differ from `big-update`:" and, of its first two items: "There, namespace grouping with `matlab_apidoc_separate` escaped the names and said nothing;" and "A file whose object type has no directive got `<reference>: no directive documents a <type>; it is left out.`"
- 2026-12-20: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/396, from `1.0-pr-13-command-and-apidoc-pages` into `1.0-pr-12-external`. Its description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-21: merged into `1.0-rc` as f2bbe8e: https://github.com/sphinx-contrib/matlabdomain/pull/396. Its agent review had five findings in two passes of the first round, closed in the second and third.
