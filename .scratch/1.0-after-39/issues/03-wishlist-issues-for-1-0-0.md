# 03: Which wishlist issues join 1.0.0

Type: grilling
Status: open

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

For each of the twelve open issues of the GitHub milestone "Parked, Wishlist" that are not already in the draft order, does it join 1.0.0 or come after? "After" is the default. Those that join get a stack ticket, and a grilling of their own where they need one.

#140 (one classdef help for MATLAB's doc and Sphinx), #363 (`Contents.m` as its folder's description), #364 (docs for MATLAB's help browser), #365 (releases before R2024a), #366 (a parser aware of the MATLAB release), #367 (P-code files), #368 (one search over several sites), #369 (Pagefind sub-results that link to objects), #370 (a faster folder walk of the index), #371 (Simscape components), #372 (live scripts), #374 (the `matlab-help` builder).

Already decided: #265 (`arguments` blocks) and #409 (Simulink) are in the draft order, and #375 moves to the milestone 1.0.0 ([the release steps](../../release-1.0.0/issues/01-release-steps.md)); their milestones move as a release step.

## Sources

- `gh issue list --repo sphinx-contrib/matlabdomain --milestone "Parked, Wishlist"`.
