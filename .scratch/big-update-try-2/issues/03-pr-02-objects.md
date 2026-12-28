# 03: PR 2: The parse stage: a file's parsed object on first request

**What to build:** The package can give the parsed object of any indexed file, with the method files of a class folder put into their class, a member found by its path reference, and the members a class inherits from the project's classes. A file is parsed at most once in a build. Nothing a user sees changes yet.

Blocked by: 02 (PR 1).

Status: done

**Modules and their specs:** [`objects`](../../../sphinxcontrib/matlab/objects.md).

**Estimated package lines:** 300.

**Characterization scenarios it brings over and makes pass:** none.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-11](../../characterization/issues/11-names-old-style-at-folders.md): Files in an @ folder without a classdef get dotted function names
- [CHF-19](../../characterization/issues/19-anchors-method-and-file-share-reference.md): A method and a file can share one path reference

**Kept as pinned (`wontfix`):**

- [CHF-31](../../characterization/issues/31-help-method-file-lead-block.md): A method file takes the help block before its function line

**Acceptance criteria:**

- [ ] A counting file type in the tests shows one parse per file, however the file is reached.
- [ ] Inherited members are walked depth-first with an explicit stack, and the first owner wins. (The owner is the class MATLAB takes the member from since PR 30: [spec](../../inherited-members/spec.md).)
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.

## Comments

- 2026-12-19: work is on the branch `1.0-pr-02-objects`, from `1.0-pr-01-foundation`. The agent review of PR 1 (#381) had no thread yet when this PR started, so [lessons.md](../loop/lessons.md) gets no line from it.
- 2026-12-19: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/384, from `1.0-pr-02-objects` into `1.0-pr-01-foundation`.
- 2026-12-19: found on the way, for PR 1's `filetype`: `classify_file` accepts an object type that has no object class (`ObjectType.object_class` is `None`) as a classification. No parse of such a file can pass the guard, and `ObjectStore.get` then raises `ValueError` from `ObjectType.empty()`, against its invariant that a file raises nothing. `filetype` should return `Failed` for such a classification; `objects` is not changed for it.
- 2026-12-19: found on the way, for the maintainer: what a class folder or a namespace folder sees as the current folder of a lookup. It is in [open-points.md](../open-points.md), "Still open".
- 2026-12-19: the rewrite of `objects.md` moved its remarks on `big-update` here (spec-rewrite.md, "Move the history out"); the Scenarios table keeps its own.
  - On `get` of a method file: on `big-update` the file's reference gave the method object, with a link back to its class; here an object is always of the object class of its file's classification and knows no owner (`model.md`).
  - On a method file with the key of a member of the `classdef` file: on `big-update` a method file replaced a method of its name without a word, and a property or event of that name stayed beside it.
  - On the warnings: on `big-update` parsed objects and their warnings were stored in the domain data, by path and stamp, and collected from `-j` workers. Here the warnings go to the page records and no object is stored (module-map notes, flag F12).
- 2026-12-19: merged into `1.0-rc` as c1953c3: https://github.com/sphinx-contrib/matlabdomain/pull/384. Its agent review had one finding, closed in round 2: a method file beside a `classdef` member of its name (229a56e).
