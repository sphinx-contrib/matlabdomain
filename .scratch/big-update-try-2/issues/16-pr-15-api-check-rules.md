# 16: PR 15: The rules of the API check

**What to build:** The rules of the API check exist and are tested on data: which objects count as public, what each rule finds, the severities, the words and the order of the text report and of the JSON report, and the exit rule. No build runs them yet.

Blocked by: 06 (PR 5). In the series it follows PR 14, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md).

**Estimated package lines:** 380.

**Characterization scenarios it brings over and makes pass:** none.

**Wiring:** The config table gets the six rows of the API check.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-42](../../characterization/issues/42-apicheck-labels-in-findings.md): api-check findings suggest built-in headings after section labels replaced them
- [CHF-44](../../characterization/issues/44-apicheck-unreadable-folder-passes.md): An unreadable folder drops out of the api-check summary and the check passes

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-24](../../characterization/issues/24-fault-classdef-syntax-errors.md): Syntax errors in a classdef are documented silently or lose the help
- [E2E-F5](../../characterization/issues/E2E-F5-included-file-reported-at-sidecar.md): A broken link or missing image in an included file is reported with the sidecar's path

**Kept as pinned (`wontfix`):**

- [CHF-43](../../characterization/issues/43-apicheck-docs-last-line.md): The api-check guide quotes Sphinx's last line wrongly for warnings only

**Acceptance criteria:**

- [ ] The module imports no Sphinx and no docutils.
- [ ] Whether the check failed depends on the report alone, not on `-W` and not on the order of the files.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

## Comments

Built on the branch `1.0-pr-15-api-check-rules`, from `1.0-pr-14-apidoc-command-and-cli`. Draft PR: [#398](https://github.com/sphinx-contrib/matlabdomain/pull/398).

History moved out of the spec `api_check/rules.md` in its rewrite:

- On `big-update` a finding always suggested the built-in heading (CHF-42); the two messages for a section without a label are new with it, and the other texts are `big-update`'s.
- On `big-update` a folder that could not be read was counted nowhere, and a file that could not be read did not fail the check (CHF-44).
- On `big-update` `<path>` in the text report had the system's separator.
- On `big-update` a finding without a line had no location (CHF-22).
- The JSON of a project is the one `big-update` writes. Two things add to it: an unreadable folder raises `unreadable`, and a file type whose object class has no rules adds a key to `not_checked`.
- 2026-12-21: merged into `1.0-rc` as 66324e9: https://github.com/sphinx-contrib/matlabdomain/pull/398. Its agent review had five findings in the two passes of the first round.
