# xx: Testing on real projects, second round

**What to build:** the second round, after [the first](xx-real-projects-first-round.md): everything the stack adds after PR 39 is tried on real MATLAB projects before 1.0.0: the argument sections, the `arguments` blocks, Simulink, the three skills, and the docs that tell a reader how. Not settled yet: the ticket needs a grilling session before it is ready.

Blocked by: every ticket before it in the stack.

Status: needs-triage

**Branch:** open, if it has one: it may be work outside the package, with its findings filed as tickets.

## What is known

- The release steps ([release-1.0.0 01](../../release-1.0.0/issues/01-release-steps.md)) already have #357: bids-matlab, spm_2_bids, bidspm and regularizeNd migrated again with the skill.
- The gauntlet projects in `test_slow/repos/` (chebfun, eeglab, fieldtrip, WEC-Sim and others) are built by hand after a PR that changes the lookup, the parser or the output.

- [The first round](xx-real-projects-first-round.md) has settled which projects, how the sites are seen and where the findings go; this round starts from it.

## Open

- [ ] Which projects, and which of them have Simulink models.
- [ ] Which skill is run on which project: setting up, writing help text, migrating from 0.x.
- [ ] What counts as a pass, and where the findings go.
- [ ] Whether this takes #357 out of the release steps.
- [ ] Where it runs: on Linux, on the Windows machine with MATLAB, or both.

## Comments

- 2026-12-30: from the maintainer: test all of this on real projects.
- 2026-12-31: from the maintainer: testing on real projects happens twice; this is the second round, at the end. The first is [its own ticket](xx-real-projects-first-round.md), first after PR 39.
