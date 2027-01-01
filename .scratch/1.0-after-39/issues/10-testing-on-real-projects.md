# 10: Testing on real projects, second round

Type: grilling
Status: resolved
Blocked by: 07, 09, 13

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the second round of testing on real projects](../../1.0-stack/issues/31-pr-53-look-site-second-round.md) do? Which projects (bids-matlab, spm_2_bids, bidspm, regularizeNd, the gauntlet's, others); which skill runs on which project; what counts as a pass and where the findings go; whether it is a stack PR, work outside the package, or both; on Linux, on the Windows machine with MATLAB, or both.

## Sources

- [The first round](13-testing-on-real-projects-first-round.md): its answers are this round's starting point. Since 2027-01-01 it is a site to look at, with no real projects, so every question about projects is this ticket's. Its answer keeps the facts found about the projects.
- [The release steps](../../release-1.0.0/issues/01-release-steps.md) (#357); `test_slow/repos/`.

## Answer

Resolved with the maintainer on 2027-01-01. The ticket is now [a site to look at, second round](../../1.0-stack/issues/31-pr-53-look-site-second-round.md), still 12th and last in the draft order. The maintainer: "This should cover the same project as the previous ticket. It's just run later."

- **What it is:** the first round's look site, the same project and pages in `test_slow/look-site/`, built again after the docs ticket and looked at again. No real project is in it.
- **New pages:** this ticket writes a page for each feature added to the 1.0.0 section of `docs/CHANGES.rst` since the first round, and examples for the fixes added since then. The PRs in between add no look-site page. The page of `scmd argument-sections` shows help text before and after the command. First-round pages that a later PR changed are brought up to date.
- **Left out:** the three skills keep the trials of their own PRs (the migration trial on `bids-matlab`'s `main`, from [ticket 09](09-the-three-skills-together.md)). The docs are read in release step #360.
- **As in the first round:** `sphinx-autobuild -M html --nitpicky --keep-going` from the working tree, no `--fail-on-warning`; the notes in a second-round section of `.scratch/look-site/`; each problem a `needs-triage` ticket; one stack PR; Linux only.
- **The real projects and #357:** nothing in the stack runs on them. #357 stays a release step as written; any change to it is [ticket 11](11-pr-22-and-the-release-steps.md)'s. The facts about the projects are in [ticket 13's answer](13-testing-on-real-projects-first-round.md); since then: the three projects' `main` branches are on 0.x and set `matlab_src_dir` (bidspm also `matlab_short_links` and `matlab_auto_link`, and links bids-matlab's 0.x site by intersphinx); regularizeNd's only copy is the gauntlet fixture; matnwb and WEC-Sim also use 0.x and stay the gauntlet's.

No new term and no ADR: the look site is the maintainer's tool, and this can be undone.
