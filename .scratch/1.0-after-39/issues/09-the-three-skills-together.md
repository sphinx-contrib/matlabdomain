# 09: The three skills together

Type: grilling
Status: resolved
Blocked by: 06, 07

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

How do `setting-up-a-project`, [`writing-help-text`](../../1.0-stack/issues/28-pr-50-writing-help-text.md) and `migrating-from-0x` ([ticket 22 of big-update-try-2](../../big-update-try-2/issues/22-pr-21-migrating-from-0x-skill.md), #404) go together, as the skills ticket (now [the migration ticket](../../1.0-stack/issues/29-pr-51-migrating-from-0x-skill.md)) asked? One PR or three in order, and which order; how each hands over to the next; what `setting-up-a-project` changes for the argument sections and the `arguments` blocks; whether #404 is reopened or rebuilt on `1.0-rc`. Resolving it makes `writing-help-text` `ready-for-agent` or says what it lacks.

## Sources

- The decisions of [ticket 06](06-what-the-arguments-blocks-ticket-builds.md). [Ticket 07](07-simulink-in-1-0-0.md) took Simulink out of 1.0.0, so the skills do not teach it.

## Answer

Decided by the maintainer on 2027-01-01, in a grilling. The decisions are written into [the `writing-help-text` ticket](../../1.0-stack/issues/28-pr-50-writing-help-text.md), now `ready-for-agent`, and into [the migration ticket](../../1.0-stack/issues/29-pr-51-migrating-from-0x-skill.md), which the skills ticket became; the draft order of [spec.md](../../1.0-stack/spec.md) has them 9th and 10th, and the docs ticket moves to 11th.

- **Two PRs, not one or three:** `writing-help-text` first, which also makes `setting-up-a-project` hand over to it; then `migrating-from-0x`, which hands over to `writing-help-text`. Each PR ships a whole skill, and each handover points to a skill already on `1.0-rc`. The migration PR comes last, so its snapshot CH-SKILLS-02, which holds a copy of `setting-up-a-project/SKILL.md`, is taken of that skill as it stays.
- **#404 is rebuilt, not reopened:** its branch is 484 commits behind `1.0-rc`. A new branch `1.0-pr-NN-migrating-from-0x-skill` is cut from `1.0-rc`, and the skill folder, its scripts and tests and the scenarios CH-SKILLS-01 to 06 (not on `1.0-rc`) are carried over, with their snapshots taken again. #404 stays closed, with a comment that links the new PR. The checklist of 2026-12-23 in [ticket 22 of big-update-try-2](../../big-update-try-2/issues/22-pr-21-migrating-from-0x-skill.md) goes into the new ticket; ticket 22 is `wontfix`.
- **Where setup stops:** `setting-up-a-project` ends at a site that builds, with the warnings its settings clear (`conf.py`, toctrees, the search path) cleared, and a baseline of the help-text warnings and the `matlab-api-check` counts. It changes no help text: its steps 4 (help text) and 7 (help-text audit) become one handover to `writing-help-text`. Its step 6 table and `group_warnings.py` stay there.
- **Setup's help-text fixes move:** the step 4 table of docutils fixes goes into `writing-help-text` (`worker.md`); the rows of setup's step 6 table that pointed to step 4 point to `writing-help-text`. For code the project may not edit, exclusion stays and the advice `suppress_warnings = ["docutils"]` goes. "Raise a rule to `error` once the help passes it" goes into the report of `writing-help-text`.
- **No agent runs `--force`:** the maintainer: "`--force` shall be 'use at your own risk' done by the user." `writing-help-text` asks for a commit once, at most twice, never once per batch. So the **writing-help-text headings pass** comes before any prose: the workers write only the headings of the argument sections over the whole scope (an **empty argument section** where an `arguments` block declares the arguments); at the first stop the maintainer approves the style guide, sees the headings and commits; the director then runs `scmd argument-sections` without `--force`. A second request to commit comes at the last stop only if workers added headings after that run; then the command runs once more, and `scmd argument-sections --check` exits 0.
- **Migration and napoleon:** when the survey finds help text written for napoleon, `migrating-from-0x` sets `matlab_help_argument_sections = False`, so a migration changes settings, directives and pages only and the site reads as on 0.x; it hands over to `writing-help-text`, which rewrites the argument entries and turns the setting on.
- **One copy of the shared tools:** `group_warnings.py` and the general table of warnings are in `setting-up-a-project` only. `migrating-from-0x` keeps the rows that come from 0.x (removed settings, renamed directives and roles) and refers to setup for the rest; when setup is not installed, it says to run `scmd skills install setting-up-a-project`, as `writing-help-text` does.
- **The migration PR's trial run:** on `bids-matlab`'s `main` (0.x, it sets `matlab_src_dir`): migrated, then `writing-help-text` run on the result, its report kept in the ticket's folder of measurements. The whole chain is tried on one project; the projects of the second round stay [ticket 10](10-testing-on-real-projects.md)'s question.
- **New word:** **writing-help-text headings pass**, in `GLOSSARY.md`.
