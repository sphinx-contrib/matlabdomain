# 20: PR 42: Loose ends of `scmd apidoc`

**What to build:** four gaps of `scmd apidoc` that the agent review of PR 31 (#423) found and that are older than it: the guide gives one order of sections where there are two, the guide does not say what a template's fields hold or where the default templates are, no test catches a ranged page that describes its group again, and a locked page is reported as the output folder.

Blocked by: nothing. It is pulled in from the characterization tickets, which no PR had taken.

In the stack it follows PR 41, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: done

**Branch:** `1.0-pr-42-apidoc-loose-ends`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Ready issues it resolves:**

- [CHF-73](../../characterization/issues/73-apidoc-guide-order-of-sections.md): the guide gives one order of the sections of an API page; folder grouping has another.
- [CHF-74](../../characterization/issues/74-apidoc-guide-fields-of-a-template.md): the guide does not say what `directive`, `options` and `display` hold, nor where the default templates are. Best before 1.0.0: the guide promises no field is renamed or removed.
- [CHF-75](../../characterization/issues/75-apidoc-test-ranged-page-describes-again.md): no test fails when a ranged page describes its namespace or folder again.
- [CHF-77](../../characterization/issues/77-apidoc-locked-page-names-the-folder.md): `scmd apidoc` names the output folder, not the page, when a page is locked.

Each ticket says what to do; this one does not repeat it.

**Modules and their specs:** [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md) (the errors table), [`owned_files`](../../../sphinxcontrib/matlab/owned_files.md) (CHF-77, if the path is added there). `docs/user-guide/apidoc.rst` for CHF-73 and CHF-74; `tests/test_apidoc_command.py` for CHF-75 and CHF-77.

## Acceptance criteria

- [ ] `apidoc.rst` gives the order of sections of each grouping, and the code, its spec and the snapshots stay.
- [ ] `apidoc.rst` says what each field of a listed file holds, shows the lines of `object.rst.jinja` that write one, and says where the default templates are. No variable changes.
- [ ] A test fails with each of the two template changes CHF-75 names, and passes without them.
- [ ] A test raises an `OSError` without a file name while a page is read or written, on every system, and the error names the page. The errors table no longer needs "or the output folder" for that case; the other callers of `owned_files` are checked for the same gap.
- [ ] CHF-73, 74, 75 and 77 are `done`, each with a line under its comments naming this PR.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: pulled into the stack by the maintainer, with the other open characterization tickets.
- 2027-01-01: built on the branch `1.0-pr-42-apidoc-loose-ends`, draft PR [#446](https://github.com/sphinx-contrib/matlabdomain/pull/446). CHF-77 is fixed in `owned_files`, for every caller: `quickstart.command` printed its docs folder in the same case and now names the file too; `html_output` puts its own path in its warning and prints `strerror`, which is now always set; `skills.command` and `walk` use only `is_link`. `docs/CHANGES.rst` is unchanged: `scmd apidoc` is new in 1.0, and no note of it changes.
- 2027-01-02: done. PR 42 merged as [#446](https://github.com/sphinx-contrib/matlabdomain/pull/446).
