# 03: Which wishlist issues join 1.0.0

Type: grilling
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

For each of the twelve open issues of the GitHub milestone "Parked, Wishlist" that are not already in the draft order, does it join 1.0.0 or come after? "After" is the default. Those that join get a stack ticket, and a grilling of their own where they need one.

#140 (one classdef help for MATLAB's doc and Sphinx), #363 (`Contents.m` as its folder's description), #364 (docs for MATLAB's help browser), #365 (releases before R2024a), #366 (a parser aware of the MATLAB release), #367 (P-code files), #368 (one search over several sites), #369 (Pagefind sub-results that link to objects), #370 (a faster folder walk of the index), #371 (Simscape components), #372 (live scripts), #374 (the `matlab-help` builder).

Already decided: #265 (`arguments` blocks) and #409 (Simulink) are in the draft order, and #375 moves to the milestone 1.0.0 ([the release steps](../../release-1.0.0/issues/01-release-steps.md)); their milestones move as a release step.

## Sources

- `gh issue list --repo sphinx-contrib/matlabdomain --milestone "Parked, Wishlist"`.

## Answer

Decided by the maintainer on 2026-12-31. None of the twelve joins 1.0.0, so none gets a stack ticket.

- **After 1.0.0, staying in the milestone "Parked, Wishlist":** #140 (the comment in the release steps already says what 1.0 does), #365, #366, #368, #369, #371 and #372 (the two file types build on what the Simulink grilling decides), and #374.
- **Fixed by 1.0:** #367. A `.p` file runs in place of the `.m` file of its name (`_RUN_INSTEAD` in `filetypes/m/file_type.py`), and "Differences from MATLAB" says to document it with a help-only file beside it. It joins the `Closes` lines of [the release steps](../../release-1.0.0/issues/01-release-steps.md), now 30 issues.
- **Dropped, closed on GitHub on 2026-12-31 as not planned:**
  - #363: MATLAB's `help folder` already shows `Contents.m`, and a page can list it with `:members: Contents.m`.
  - #370: the index's walk (`os.walk`, then `os.lstat` for each entry, `walk.py`) was timed against an `os.scandir` version with a warm disk cache. fieldtrip, 8,196 entries: about 11 ms against 8 ms. Psychtoolbox-3, 6,046 entries: about 10 ms against 6 ms. That is a few milliseconds of a build that takes minutes.
- **Closed on GitHub on 2026-12-31 as a duplicate of #374:** #364, which #374 continues.

The release steps get no new box: the three issues are already closed.
