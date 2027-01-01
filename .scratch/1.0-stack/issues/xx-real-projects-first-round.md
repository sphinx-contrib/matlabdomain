# xx: Testing on real projects, first round

**What to build:** docs sites of real MATLAB projects, built with `1.0-rc` as it stands after PR 39, before any other ticket after PR 39. The maintainer sees each site and gets a sense of it: what a reader of the project meets, where it reads well, where it does not. What the sites show is filed as tickets, and it feeds the tickets after it, above all the docs for four readers and [the second round](xx-real-projects.md). Not settled yet: the ticket needs a grilling session before it is ready.

Blocked by: nothing. It is the first ticket after PR 39.

Status: needs-triage

**Branch:** open, if it has one: it may be work outside the package, with its findings filed as tickets.

## What is known

- The skills are not on `1.0-rc` yet (they come with [`writing-help-text`](xx-writing-help-text.md) and [`migrating-from-0x`](xx-migrating-from-0x-skill.md)), so each project is set up by hand: its search path, its `conf.py` and its pages, with `scmd apidoc` and the docs of `1.0-rc`. How long that takes is itself a finding.
- The candidates: the public projects of #357 (bids-matlab, spm_2_bids, bidspm, regularizeNd), the first three of them in the workspace beside `matlabdomain/`, and the gauntlet projects in `test_slow/repos/` (chebfun, eeglab, fieldtrip, WEC-Sim and others).
- `update-gh-pages.sh` in the workspace builds matlabdomain's own docs, checks them and serves them at `127.0.0.1`; a site of a real project can be served the same way.

## Open

- [ ] Which projects, and how many.
- [ ] How the maintainer sees the sites: served on this machine, or published somewhere (publishing a site is outward and needs his word for each).
- [ ] What is written down from a look, and where the findings go.
- [x] Whether the sites are seen before the docs grilling ([ticket 08 of the map](../../1.0-after-39/issues/08-docs-for-four-readers.md)), so that grilling can use them: no, the docs grilling came first, on 2027-01-01, and needed no sites to decide. What the first round finds can still change [the docs ticket](xx-docs-for-four-readers.md), which comes 10th.
- [ ] Where it runs: on Linux, on the Windows machine with MATLAB, or both.

## Comments

- 2026-12-31: from the maintainer: testing on real projects happens twice, first as the first ticket after PR 39 and again at the end, so he can see the sites that are created and get a sense of them.
