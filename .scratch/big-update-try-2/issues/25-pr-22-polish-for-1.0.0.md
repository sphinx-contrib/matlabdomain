# 25: PR 22: Polish for the release of 1.0.0

**What to build:** `1.0-rc` holds only what lasts. Someone who never saw how 1.0 was built reads the code, the specs and the docs and meets nothing that refers to it: no `big-update`, no PR numbers of the series, no link to a planning file. Nothing changes in what the package does.

Blocked by: 22 (PR 21), and every PR of the stack in `.scratch/1.0-stack/` (PRs 23 to 38), which merges into `1.0-rc` before PR 21 and PR 22 are reopened (decided on 2026-12-23). It is the last PR before `1.0-rc` is proposed as 1.0.0. Tickets 23 and 24 are done in that stack.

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
- [ ] `.scratch/1.0-open-issues/` is read the same way: what must last (the lookup rules, the ADR "Follow MATLAB", the page of deviations from MATLAB, the MATLAB runs that no PR of the stack moved to `tests/matlab_runs/`) has a place that lasts, and its tickets for after 1.0.0 are in topic folders.

Then clean up:

- [ ] Before the next box is merged, the maintainer has a copy of `loop/`, `review.md` and `review-prompt.md` in `matlabdomain-ai-files/review-loop/`, outside this repository. The loop reviews this PR from its own checkout of `1.0-rc`.
- [ ] `.scratch/big-update-try-2/`, `.scratch/characterization/`, `.scratch/1.0-open-issues/` and `.scratch/1.0-stack/` are removed. They stay in the git history.
- [ ] `.github/workflows/pr-1.0.0-rc.yml` is removed, and the comments of `pr-master.yml` and `tests.yml` no longer name it. For the maintainer, after the merge: delete the `review:` labels.
- [ ] `git grep -n "big-update"` finds nothing. This covers the specs, their Scenarios tables, the architecture page, the ADRs, comments, `CLAUDE.md` and `.pre-commit-config.yaml`.
- [ ] ADRs 0002 to 0004 give their reasons without the branch. ADR 0001 is about how the series landed and not about the package: it is removed, and its number is not used again.
- [ ] No text outside `CHANGES.rst` names a PR of the series, "the foundation PR", "the signed-off outline", the prototype, a decision number, a flag (`F4`) or an issue ID (`CHF-...`, `E2E-...`). Where the reason matters, the sentence gives the reason.
- [ ] No link leads to a file that is gone, and no `TEMPORARY` mark, optional layer in the import contract, unused ignore or waiting note is left. Two stay, because no page module ships in 1.0: the layer `(filetype_pages)` and the exception `filetype_pages.* -> filetypes.**` of "Only the list of file types names a file type".
- [ ] The "Current work" section of `CLAUDE.md` is gone. The rest of `.agents/` describes how the repository works after the release.

Then make it ready:

- [ ] `README.rst`, the first page of the user guide and the architecture page are rewritten and measured with [doc-rewrite-eval](../../../.agents/skills/doc-rewrite-eval/SKILL.md), each for its own reader.
- [ ] The badge of `README.rst` asks for the status of `tests.yml`, not of `python-package.yml`, which no longer exists and gives 404 (found by the contract pass of PR 36's first round).
- [ ] `README.rst` says what decision 29 says: Python 3.11 to 3.15 and Sphinx 8.0 or later, not "Python >= 3.10 and Sphinx >= 7.2.0".
- [ ] `CHANGES.rst` is read once from top to bottom as a user of 0.x: every breaking change is there once, with what to do.
- [ ] `CHANGES.rst` says that "See also" is found only at the start of a line, and that a help text included in itself is refused (`mat.directive`). It names both removed parser modules: `sphinxcontrib.mat_parser` (0.22.1) and `sphinxcontrib.mat_tree_sitter_parser` (`master`).
- [ ] The `intent=` text and the docstring of each characterization scenario say what its snapshot shows. CH-HELP-10 still describes the behaviour before its fix; the others are read too.
- [ ] What this branch wrote before the stack is read again against it: settings, defaults, the parser's version, the known issue CHF-70 and tickets 23 and 24, which it moved. `DEVELOPMENT.rst` says which systems a PR tests.
- [ ] No spec calls a question "Open" that `.scratch/1.0-open-issues/triage.md` decides (A1 to A5).
- [ ] `AUTHORS`, the version, `CITATION.bib`, the classifiers and the links of `pyproject.toml` fit 1.0.0.
- [ ] The wheel and the sdist are built and installed in an empty environment on Linux and Windows, and the quickstart runs from them.
- [ ] The gauntlet (`test_slow/gauntlet/`, which the first PR of the stack brings) reports 0 problems on its 15 projects, and every difference from its baseline is explained in the PR.
- [ ] No file of the package changes but in comments and docstrings; the PR shows how this was checked.
- [ ] The import contract, the architecture test, the fast suite with its 100% gate, Ruff, pyright and pre-commit pass, and the docs build strictly.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) said before this PR removed it.

**Notes:**

- Fix nothing here that changes behaviour. What the polish shows to be wrong gets a ticket and a PR of its own before this one merges.
- For the maintainer, after the merge: propose `1.0-rc` to `master`, and delete the branches of the series.
- Asked for by the maintainer on 2026-12-17.

## Comments

- 2026-12-26: the comments on PR 346 and issue 180 describe an older design of inherited members ([the new one](../../inherited-members/spec.md)). The maintainer corrects them or not.
