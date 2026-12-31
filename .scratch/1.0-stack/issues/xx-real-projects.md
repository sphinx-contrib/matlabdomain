# xx: Testing on real projects

**What to build:** everything the stack adds after PR 39 is tried on real MATLAB projects before 1.0.0: the argument sections, the `arguments` blocks, Simulink, the three skills, and the docs that tell a reader how. Not settled yet: the ticket needs a grilling session before it is ready.

Blocked by: every ticket before it in the stack.

Status: needs-triage

**Branch:** open, if it has one: it may be work outside the package, with its findings filed as tickets.

## What is known

- The release steps ([release-1.0.0 01](../../release-1.0.0/issues/01-release-steps.md)) already have #357: bids-matlab, spm_2_bids, bidspm and regularizeNd migrated again with the skill.
- The gauntlet projects in `test_slow/repos/` (chebfun, eeglab, fieldtrip, WEC-Sim and others) are built by hand after a PR that changes the lookup, the parser or the output.

## Open

- [ ] Which projects, and which of them have Simulink models.
- [ ] Which skill is run on which project: setting up, writing help text, migrating from 0.x.
- [ ] What counts as a pass, and where the findings go.
- [ ] Whether this takes #357 out of the release steps.
- [ ] Where it runs: on Linux, on the Windows machine with MATLAB, or both.

## Comments

- 2026-12-30: from the maintainer: test all of this on real projects.
