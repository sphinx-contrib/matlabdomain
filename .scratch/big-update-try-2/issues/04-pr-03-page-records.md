# 04: PR 3: What the pages hold between builds

**What to build:** The package keeps, for every page, what it described, which files it rendered and whether it asked the index, and from that says which pages must be read again and which written again. One description of an object is the chosen description; a second gives `mat.duplicate`. Nothing a user sees changes yet.

Blocked by: 02 (PR 1). In the series it follows PR 2, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`page_records`](../../../sphinxcontrib/matlab/page_records.md).

**Estimated package lines:** 380.

**Characterization scenarios it brings over and makes pass:** none.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-18](../../characterization/issues/18-anchors-duplicate-on-one-page.md): An object described twice on one page gives no mat.duplicate

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-34](../../characterization/issues/34-incr-autosidecar-page-not-reread.md): Adding a .m file does not re-read a page with a hand-written mat:autosidecar
- [E2E-F6](../../characterization/issues/E2E-F6-conf-py-does-not-reread-autosidecar.md): Adding a conf.py to a folder does not re-read a page with a hand-written mat:autosidecar

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-19](../../characterization/issues/19-anchors-method-and-file-share-reference.md): A method and a file can share one path reference

**Acceptance criteria:**

- [ ] The stored classes are plain data that Sphinx can pickle and merge from `-j` workers.
- [ ] A test keeps the fields of every stored class beside the data version, and fails when the fields change without it.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

## Comments

- 2026-12-19: work is on the branch `1.0-pr-03-page-records`, from `1.0-pr-02-objects`. The agent review of PR 2 (#384) had no thread yet when this PR started (its user pass found nothing, its contract pass was running), so [lessons.md](../loop/lessons.md) gets no line from it. It gets the three of PR 1 (#381), whose threads came after PR 2 started.
- 2026-12-19: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/385, from `1.0-pr-03-page-records` into `1.0-pr-02-objects`.
- 2026-12-19: the rewrite of `page_records.md` moved its remark on `big-update` here (spec-rewrite.md, "Move the history out"); the Scenarios table keeps its notes of the pinned behaviour.
  - On the warnings of `reconcile` and `parse_warnings`: on `big-update` a duplicate was reported only in a build that read one of its two pages, and a parse-stage warning only in a build that read a page rendering its file.
- 2026-12-19: found on the way, for PR 4's `domain`: `domain.md` resolves roles on "`records.names(...)` ... without the rows of sidecar docs", while `page_records.names` gives a row for every chosen description, sidecar docs included, as its spec says. `domain` has to leave those rows out when it makes the table (a `NameTable` cannot be filtered after it is made), or `names` takes the object types to leave out. `page_records` is not changed for it.
- 2026-12-19: merged into `1.0-rc` as eaf0c7b: https://github.com/sphinx-contrib/matlabdomain/pull/385. Its agent review had one finding, closed in round 2: the link titles of a folder's synopsis, platform and deprecation (9dba872).
