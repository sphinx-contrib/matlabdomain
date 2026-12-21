# 17: PR 16: The API check as a builder

**What to build:** `sphinx-build -b matlab-api-check` reports every public object without help text, without a page or with a missing section, and every missing target of a sidecar doc, as text and as JSON, and ends with an exit code for CI. A selection limits it to some files. A later HTML build on the same doctree folder writes every page.

Blocked by: 11 (PR 10), 16 (PR 15). In the series it follows PR 15, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`api_check.builder`](../../../sphinxcontrib/matlab/api_check/builder.md).

**Estimated package lines:** 450.

**Characterization scenarios it brings over and makes pass:** CH-APICHECK-01 to 06; CH-HELP-10; CH-SIDECAR-08; CH-INCR-07; CH-CONFIG-10.

**Wiring:** `extension.setup_with` adds the builder and connects its two callbacks, the config check last at `builder-inited`.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-30](../../characterization/issues/30-help-include-image-path.md): An image in an included help file is written into the page with a source-relative path
- [CHF-42](../../characterization/issues/42-apicheck-labels-in-findings.md): api-check findings suggest built-in headings after section labels replaced them
- [CHF-44](../../characterization/issues/44-apicheck-unreadable-folder-passes.md): An unreadable folder drops out of the api-check summary and the check passes
- [E2E-F4](../../characterization/issues/E2E-F4-help-include-resolves-from-page.md): An included file in help text resolves images and nested includes from the page
- [E2E-F5](../../characterization/issues/E2E-F5-included-file-reported-at-sidecar.md): A broken link or missing image in an included file is reported with the sidecar's path

**Kept as pinned (`wontfix`):**

- [CHF-43](../../characterization/issues/43-apicheck-docs-last-line.md): The api-check guide quotes Sphinx's last line wrongly for warnings only

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] Anything that could not be read fails the check with exit code 1, also a folder.
- [ ] The reports are written in every case, also when the check fails.
- [ ] If this PR slips past 1.0.0, CH-CONFIG-10 slips with it; the ticket of the release says so.
- [ ] `-D 'matlab_api_check_files="x,y.m",utils/'` selects the file `x,y.m` and the folder `utils/`, and a quoted line of the file of `matlab_api_check_files_from` selects the name between its quotes (finding 5 of the agent review of #380, second round).
- [ ] The user docs of `matlab_api_check_files` lead with the list in `conf.py` and the file of `matlab_api_check_files_from`, where a comma needs no quotes, and give the `-D` form of a name with a comma last: for a POSIX shell, each PowerShell argument mode, and `cmd.exe`, as api_check/builder.md has them, for `sphinx-build` called directly, and the `SPHINXOPTS` form for the `make.bat` of `sphinx-quickstart` and of `scmd quickstart` (ticket 19 checks the second), which the Windows job finds and pins; the Windows job runs the `cmd.exe` and PowerShell forms (finding 5 of the agent review of #380, third round).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-16-api-check-builder`, stacked on `1.0-pr-15-api-check-rules` (PR 15, #398, in the first round of its agent review). [lessons.md](../loop/lessons.md) gets the lessons of the first round of PR 14 (#397), since PR 15 had no finding yet.
- 2026-12-21: history moved out of [api_check/builder.md](../../../sphinxcontrib/matlab/api_check/builder.md) by its rewrite, verbatim:
  - Layer and imports: "`walk` is not in the signed-off outline's line. It is here for `normalize_pattern`, `split_patterns`, `PatternError` and `Selection`".
  - The selection, on the shell forms of `-D`: "The agent review of #380 ran each on Windows with Sphinx 8.0.2 and 9.2.0."
  - `set_status`, on the epilog: "`init` sets it, because Sphinx's own `%(outdir)s` has the system's separator, which `big-update` printed."
- 2026-12-21: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/399, against `1.0-pr-15-api-check-rules`. The build corrected two specs: CH-APICHECK-04 changes with CHF-24 too (the classdef whose `methods` block does not close reads as a class, exit status 0), and `extension.md` says that step 6 uses the auto directives of the page parts it is given.
- 2026-12-21: the spec of `api_check.builder` was rewritten and measured ([evaluation](../rewrites/pr-16/builder/evaluation.md)): better on the open questions (mean grade 3.33 → 4.00 of 6, key points 65% → 76%), no clear change on the sealed ones (2.50 → 2.50 of 3, key points 78% → 85%). The lost-facts audit lost nothing; it found that the old spec listed `objects` among the imports and said that the `ConfigError`s of the selection file come from `config.bad_value`, both fixed.
- 2026-12-21: the self-review found that the guide's `git diff` example wrote names outside ASCII in quotes and escapes that the check cannot read (now `git -c core.quotePath=false`), that the `-j` test held with a serial read too (now it logs the parses of each process), that the Windows PowerShell 5.1 test took the status of PowerShell, not of `sphinx-build`, and two lines without coverage. Left as it is: on a disk that ignores case, an entry that differs from a file only in case gets the reason `NOT_INDEXED`, since the match has case on every system.
- 2026-12-21: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/399.
