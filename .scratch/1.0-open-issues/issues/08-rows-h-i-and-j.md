# 08: Rows H, I and J: release notes, PR 21, architecture and process

Type: grilling
Status: resolved

## Question

Decide the rows of sections H, I and J. With PR 22 parked, decide for each "PR 22" row whether it stays on #405's branch or moves into the new stack. Includes J6 (where the review loop lives after `.scratch/big-update-try-2/` goes) and J7 (the gauntlet box of ticket 25).

## Sources

- [triage H](../triage.md#h-release-notes-and-text)
- [triage I](../triage.md#i-pr-21s-own-threads)
- [triage J](../triage.md#j-architecture-tests-and-process)
- [the review feedback](../sources/pr-feedback-audit.md), #404 and #405

## Answer

Grilled on 2026-12-23. All rows of sections H, I and J of [the triage](../triage.md) have their decisions, and two rows are new: J9 and J10. The runs are in [checks 8](../../../tests/matlab_runs/matlab-checks-8.md). No row is "after". These decisions differ from the triage's recommendation: J2 is dropped, and J4 is before.

| Row | Decision                                                                                                                                                                                 |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| H1  | **PR 22**, a new box of ticket 25.                                                                                                                                                       |
| H2  | **PR 22**, a new box of ticket 25. The notes name both modules: 0.22.1 shipped `mat_parser`, and `master` has `mat_tree_sitter_parser`.                                                  |
| H3  | **done**: the review of #405 closed with all ten threads resolved, after the audit.                                                                                                      |
| H4  | **PR 22**, a new box of ticket 25.                                                                                                                                                       |
| H5  | **drop**.                                                                                                                                                                                |
| I1  | **done**: the review of #404 closed with all seven findings fixed, after the audit.                                                                                                      |
| J1  | **done** on PR 22's branch (`0916c458`).                                                                                                                                                 |
| J2  | **drop** (recommended after): nobody asked, the user guide states the limit, and adding it later breaks nothing.                                                                         |
| J3  | **drop**.                                                                                                                                                                                |
| J4  | **before** (recommended after): `--cov` goes to the front of `addopts`. Today `pytest tests/test_naming.py` runs the whole suite.                                                        |
| J5  | **drop**: both commits were read. `3a25fd2` changes a spec only; `7970235` has tests.                                                                                                    |
| J6  | **PR 22** removes the loop, as below.                                                                                                                                                    |
| J7  | **before**, as below.                                                                                                                                                                    |
| J8  | **done**, but for the app in a class folder, which is [ticket 14](14-naming-rules-of-mlapp.md)'s.                                                                                        |
| J9  | **before**: `Access = {}` is private in MATLAB. `model.access` gives the level `private` for an empty list; the row `empty-cell` of `tests/test_model.py` and `model.md` change with it. |
| J10 | **before**, as a known issue without a workaround: [tree-sitter-matlab 02](../../tree-sitter-matlab/issues/02-tab-after-a-command-name.md).                                              |

**PR 22's rows stay with PR 22.** Its branch has rewritten `docs/CHANGES.rst` and touches 360 files, so the same text is not corrected in the stack too. Each PR of the stack writes the release notes of what it changes itself, and nothing else in them.

**The review loop (J6)** stays where it is for the stack and for PR 22's own review. PR 22 removes it. Before that merge, `loop/`, `review.md` and `review-prompt.md` are copied to `matlabdomain-ai-files/review-loop/`, where the maintainer adapts them for the work after 1.0. It is a tool of two machines and of this series, not of the package. That folder has no git remote.

**The gauntlet (J7).** The audit found no runner because it looked at `1.0-rc`; `big-update` has one, and with one module name changed it reports 0 problems on 15 projects.

- Ported to `test_slow/gauntlet/`: `gauntlet.py`, `compare.py`, `fetch.py`, `projects.py`, the two project lists and the README, about 1,100 lines of Python, with a new Linux baseline. Not ported: `scenarios.py`, whose ground the characterization scenarios cover, and `combine_coverage.py`.
- Run by hand, never in CI: after each PR of the stack that changes the lookup, the parser or the output, and for PR 22. A run takes about 11 minutes.
- It passes when it reports 0 problems and each difference from the baseline is explained.

**For [ticket 12](12-draw-the-stack.md).** The runner is part of the first PR of the stack, so that the baseline is from before the lookup changes. The `conf.py` that it writes needs `matlab_src_search_path` once [the search path](../search-path.md) is in, in the same PR. J4 fits any PR, the first best. J9 depends on nothing. J10 is text, and goes with or after the pin of 1.3.5 (A6).
