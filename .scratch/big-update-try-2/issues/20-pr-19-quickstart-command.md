# 20: PR 19: `scmd quickstart`

**What to build:** `scmd quickstart` sets up the docs of a MATLAB project that has none: it asks one question for each choice, with what it found as the default, writes the docs folder and the first API pages, adds the docs dependencies and the lines for git, and prints a report. `--quiet` and an answers file run it without questions; `--dry-run` writes nothing.

Blocked by: 12 (PR 11), 15 (PR 14), 16 (PR 15), 19 (PR 18). In the series it follows PR 18, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`quickstart.command`](../../../sphinxcontrib/matlab/quickstart/command.md).

**Estimated package lines:** 600.

**Characterization scenarios it brings over and makes pass:** CH-QSTART-01 to 06.

**Wiring:** `cli` knows `quickstart`.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-22](../../characterization/issues/22-warnings-without-location.md): Several warnings name no file or line
- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning
- [CHF-46](../../characterization/issues/46-qstart-unreadable-still-duplicate.md): quickstart lists an unreadable file that apidoc left out as a duplicate name
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] A first build of the written docs folder succeeds without a warning of the package on each fixture.
- [ ] The index is built once in a run and the API pages are written from that index.
- [ ] The `theme` question comes after the index is built, with `detect.suggested_theme` as its default.
- [ ] An `exclude` reply `"x,y"/, build/` excludes the folders `x,y/` and `build/` (finding 5 of the agent review of #380, second round).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- It is blocked by the `.mlapp` file type because CH-QSTART-04 has an app that is no zip container.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-19-quickstart-command`, stacked on `1.0-pr-18-quickstart-report-and-write` (PR 18, #401, in the first round of its agent review). [lessons.md](../loop/lessons.md) gets the lessons of the contract pass of PR 17 (#400) and of the first round of PR 18.
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/402, from `1.0-pr-19-quickstart-command` into `1.0-pr-18-quickstart-report-and-write`.
- 2026-12-21: built on the branch. `quickstart.command` is in, `cli` knows `quickstart`, the CH-QSTART scenarios and their two fixtures are brought over, and the user guide has `user-guide/quickstart.rst`. The snapshots change where the specs said (CHF-45, CHF-46, CHF-22, and the changes of `write.md` and `report.md`). The characterization snapshots are now left alone by pre-commit, ruff, pyright and coverage, since they hold a `conf.py` and Markdown that the command wrote.
- 2026-12-21: the acceptance criterion "an `exclude` reply `"x,y"/, build/` excludes the folders" is out of date: since `walk.md` refuses text after a closing quote, that reply is refused with a message, and the folder is typed `"x,y/", build/`. A test gives both replies.
- Moved out of `quickstart/command.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of the error table, where the rule of the codes stays in other words) "Three rows differ from `big-update`, where a bad submodule path, a `FileTypeError` and a file that cannot be written ended in a Python traceback; no scenario pins them. The codes follow `command.md`: 2 when nothing was written, 1 when the work failed. After a failed `uv add` or a failed write, what was written before stays."
  - (of the unit tests) "as `tests/test_quickstart.py` does on `big-update`" after "Unit tests cover them with replies queued for `input`, a temporary git repository and a made-up `uv`".
- 2026-12-21: the review in a fresh session found these, each fixed with a test: a reply that is no valid text, at the docs folder or the save prompt, ended in a traceback; so did a docs folder whose name is not UTF-8 (after writes), and an integer of 5,000 digits in the answers file; an answers file with a byte-order mark was refused; `-o` below a file wrote the lines for git and then failed; `--force` removed stale API pages without a line. The user guide now says that a dry run can save the answers, that the docs folder is no answer, and where `theme` is asked.
- 2026-12-21: Windows CI failed `test_uv_add`: the made-up `uv` is a `.bat` there, and `cmd.exe` reads the `<` and `>` of `sphinx>=8.0` and `myst-parser>=4,<6` as redirections. The test now gives `uv add` a requirement without them. The real `uv` is an `.exe`, which no shell reads; a `uv.cmd` or `uv.bat` found first on `PATH` would get the same mangled arguments from `write.run_uv`. That is left to the review of PR 18's `write.run_uv`.
- 2026-12-21: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/402.
