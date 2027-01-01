# 11: PR 22 and the release steps after the new stack

Type: grilling
Status: resolved
Blocked by: 08, 10

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What changes in PR 22 ([ticket 25 of big-update-try-2](../../big-update-try-2/issues/25-pr-22-polish-for-1.0.0.md), #405) and in [the release steps](../../release-1.0.0/issues/01-release-steps.md) now that the stack is longer? What of PR 22's polish the docs ticket already does; what #357 (the four real projects migrated again with the skill) asks now that no stack PR runs on real projects; the milestones of #265, #409 and any wishlist issue that joined; the `Closes #N` list of the PR to `master`; and a release step that closes the six old PRs into `master` (#211, #248, #298, #340, #346, #347), each with a line on what 1.0 does about it.

## Sources

- The decisions of [ticket 08](08-docs-for-four-readers.md), [ticket 10](10-testing-on-real-projects.md) and [ticket 03](03-wishlist-issues-for-1-0-0.md).
- The facts about the real projects: [ticket 13's answer](13-testing-on-real-projects-first-round.md) and [ticket 10's](10-testing-on-real-projects.md).

## Answer

Resolved with the maintainer on 2027-01-01, who accepted all ten proposals. The decisions are written into [ticket 25](../../big-update-try-2/issues/25-pr-22-polish-for-1.0.0.md) (PR 22), [the release steps](../../release-1.0.0/issues/01-release-steps.md), [the docs ticket](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md), [the `arguments` blocks ticket](../../1.0-stack/issues/27-pr-49-arguments-blocks.md) and "After the stack" in [spec.md](../../1.0-stack/spec.md).

- **PR 22 is rebuilt, not reopened:** #405 is closed and its base was #404's branch. As with #404 ([ticket 09](09-the-three-skills-together.md)), PR 22 is a new PR on a branch cut from `1.0-rc` after the last stack PR. #405 gets a comment that links it. Its "Blocked by" names the stack as `spec.md` lists it, with no range of numbers.
- **What the docs ticket already does:** it rewrites and measures the README and the front page. PR 22's boxes for the badge (`tests.yml`), for "Python 3.11 to 3.15 and Sphinx 8.0 or later" and for which systems a PR tests move into it. PR 22 keeps the architecture page, rewritten and measured, and only checks the README and the front page against 1.0.0 after the look site's second round.
- **#360:** the docs PR reads the docs (three subagent reads and the maintainer's), so the release step that read them again is gone. #360 joins the `Closes` lines of the PR to `master`, since a PR into `1.0-rc` closes no issue.
- **#265 is fixed by 1.0:** `scmd argument-sections` does what it asks, through the help text. It joins the milestone 1.0.0 and the `Closes` list (31 issues). The comment after the release becomes its closing note, and it answers @elskewe. #279 still points to it.
- **The `Closes` list:** the 31 issues, plus #349, #375 and #360. A check of the 48 open issues on 2027-01-01 found no other that a new stack ticket fixes: #73, #147, #149, #247, #269 and #273 were already on the list.
- **Milestones:** #375, #367 and #265 move to "1.0.0 release" (#367 and #375 are in "Parked, Wishlist" today). #409 (Simulink) stays in "Parked, Wishlist"; its body already says what [ticket 07](07-simulink-in-1-0-0.md) decided.
- **#357:** still a release step after PR 22. The four public projects are migrated again from their 0.x `main`, by `migrating-from-0x` and then `writing-help-text`. bids-matlab is done again too, since its skill-PR trial came before the docs and the polish. regularizeNd starts from its own repository, not the gauntlet's copy. Each result is pushed to a branch of its project. A problem that breaks a migration blocks the PR to `master`; any other becomes a ticket for after 1.0.0. The two internal projects of #357 are already ticked.
- **The six old PRs into `master`:** still closed with thanks after the release. Each now has its line in the release steps. #248, #298, #347, #340 and #211 are closed as not planned; #346 as completed, with #180 closed by the merge and its older design corrected in the note.
- **Planning folders:** PR 22 also reads `.scratch/1.0-after-39/` and `.scratch/look-site/` for what must last, then removes them with the others. Its `git grep` checks cover `1.0-after-39` and the PR numbers from 40 on.

No new term and no ADR: every decision here is a release chore that can be undone.
