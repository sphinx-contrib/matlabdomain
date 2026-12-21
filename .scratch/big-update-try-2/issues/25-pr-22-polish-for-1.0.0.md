# 25: PR 22: Polish for the release of 1.0.0

**What to build:** `1.0-rc` holds only what lasts. Someone who never saw how 1.0 was built reads the code, the specs and the docs and meets nothing that refers to it: no `big-update`, no PR numbers of the series, no link to a planning file. Nothing changes in what the package does.

Blocked by: 22 (PR 21). It is the last PR before `1.0-rc` is proposed as 1.0.0. Tickets 23 and 24 can come before or after it.

Status: ready-for-agent

**Modules and their specs:** none new; it edits the text of all of them.

**Estimated package lines:** 0.

**Characterization scenarios it brings over and makes pass:** none. All 136 pass before and after it, with no snapshot changed.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Acceptance criteria:**

Move first what must last:

- [ ] Every file of `.scratch/big-update-try-2/` is read, and what a maintainer of 1.x needs from it has a place that lasts: an ADR, the developer guide, a spec or a test. The PR lists what moved and where.
- [ ] The scenario IDs (`CH-...`) that stay in specs and tests resolve: the index of the scenarios is beside the suite in `tests/`.
- [ ] Each issue of `.scratch/characterization/issues/` that is not resolved, and each open point, is listed for the maintainer, who says for each whether it becomes a ticket for after 1.0.0 or is dropped.
- [ ] Tickets that are not done (23 and 24, if so) move to a folder of `.scratch/` named after what they are about.

Then clean up:

- [ ] `.scratch/big-update-try-2/` and `.scratch/characterization/` are removed. They stay in the git history.
- [ ] `.github/workflows/pr-1.0.0-rc.yml` is removed, and the comments of `pr-master.yml` and `tests.yml` no longer name it. For the maintainer, after the merge: delete the `review:` labels.
- [ ] `git grep -n "big-update"` finds nothing. This covers the specs, their Scenarios tables, the architecture page, the ADRs, comments, `CLAUDE.md` and `.pre-commit-config.yaml`.
- [ ] ADRs 0002 to 0004 give their reasons without the branch. ADR 0001 is about how the series landed and not about the package: it is removed, and its number is not used again.
- [ ] No text outside `CHANGES.rst` names a PR of the series, "the foundation PR", "the signed-off outline", the prototype, a decision number, a flag (`F4`) or an issue ID (`CHF-...`, `E2E-...`). Where the reason matters, the sentence gives the reason.
- [ ] No link leads to a file that is gone, and no `TEMPORARY` mark, optional layer in the import contract, unused ignore or waiting note is left. Two stay, because no page module ships in 1.0: the layer `(filetype_pages)` and the exception `filetype_pages.* -> filetypes.**` of "Only the list of file types names a file type".
- [ ] The "Current work" section of `CLAUDE.md` is gone. The rest of `.agents/` describes how the repository works after the release.

Then make it ready:

- [ ] `README.rst`, the first page of the user guide and the architecture page are rewritten and measured with [doc-rewrite-eval](../../../.agents/skills/doc-rewrite-eval/SKILL.md), each for its own reader.
- [ ] `CHANGES.rst` is read once from top to bottom as a user of 0.x: every breaking change is there once, with what to do.
- [ ] The version, `CITATION.bib`, the classifiers and the links of `pyproject.toml` fit 1.0.0.
- [ ] The wheel and the sdist are built and installed in an empty environment on Linux and Windows, and the quickstart runs from them.
- [ ] The gauntlet passes on its real projects.
- [ ] No file of the package changes but in comments and docstrings; the PR shows how this was checked.
- [ ] The import contract, the architecture test, the fast suite with its 100% gate, Ruff, pyright and pre-commit pass, and the docs build strictly.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) said before this PR removed it.

**Notes:**

- Fix nothing here that changes behaviour. What the polish shows to be wrong gets a ticket and a PR of its own before this one merges.
- For the maintainer, after the merge: propose `1.0-rc` to `master`, close PR #373, and delete the branches of the series.
- Asked for by the maintainer on 2026-12-17.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-22-polish-for-1.0.0`, stacked on `1.0-pr-21-migrating-from-0x-skill` (PR 21, #404, in the first round of its agent review; both findings of its user pass are answered). [lessons.md](../loop/lessons.md) gets the lessons of that user pass.
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/405, from `1.0-pr-22-polish-for-1.0.0` into `1.0-pr-21-migrating-from-0x-skill`.
