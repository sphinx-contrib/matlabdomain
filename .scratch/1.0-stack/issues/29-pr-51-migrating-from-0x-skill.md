# 29: PR 51: The skill `migrating-from-0x`, rebuilt on `1.0-rc`

**What to build:** the skill `migrating-from-0x` of PR 21 ([ticket 22 of big-update-try-2](../../big-update-try-2/issues/22-pr-21-migrating-from-0x-skill.md), #404), rebuilt on `1.0-rc`: it tells an agent how to move a project's docs from 0.x to 1.0, and brings the scripts that find what must change: the removed settings, the directives and roles that were renamed, and the dotted names that become **MATLAB names** or path references. It is the second of the two PRs of the skills, after [`writing-help-text`](28-pr-50-writing-help-text.md), and hands over to it: a project on 0.x is migrated, then its help text is written.

Blocked by: [`writing-help-text`](28-pr-50-writing-help-text.md), which it hands over to, and whose PR gives `setting-up-a-project` the form that this PR's snapshot CH-SKILLS-02 holds.

In the stack it follows PR 50, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-51-migrating-from-0x-skill`, cut from `1.0-rc`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Entries of the inventory:** none. Decided by the maintainer on 2026-12-30 (the skills go together), 2027-01-01 ([map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md)); every decision below is the maintainer's.

**Modules and their specs:** none of the package's modules; the skill is a folder of `skills`, whose command has the spec [`skills.command`](../../../sphinxcontrib/matlab/skills/command.md), which names the new skill.

**Characterization scenarios it brings over and makes pass:** CH-SKILLS-01 to 06, which are not on `1.0-rc`, with their snapshots taken again.

**Upstream issues it closes:** #73 and #349, as ticket 22 has them (#349 closes when `1.0-rc` merges into `master`).

## Rebuilt, not reopened

The branch of #404 is 484 commits behind `1.0-rc`. A new branch is cut from `1.0-rc`, and these are carried over from `1.0-pr-21-migrating-from-0x-skill`: `skills/migrating-from-0x/` (`SKILL.md`, `compare_inventories.py`, `find_help_before_declaration.py`, `rewrite_pages.py`), their tests in `tests/test_skills.py`, the scenarios CH-SKILLS-01 to 06 with `tests/characterization/test_ch_skills.py` and the changes to `charsnap.py`, and the skill's parts of `docs/user-guide/skills.rst`, `command.md`, `README.rst` and `test_wheel.py`. Its `group_warnings.py` is not carried over (below). #404 stays closed, with a comment that links the new PR.

## What changes from PR 21

- **One copy of the shared tools.** `group_warnings.py` and the general table of warnings are in `setting-up-a-project` only. This skill's table keeps the rows that come from 0.x (the removed settings, the renamed directives and roles) and refers to setup's step 6 table for the rest. When `setting-up-a-project` is not installed, it says to run `scmd skills install setting-up-a-project`.
- **Napoleon.** When its survey finds help text written for napoleon, the skill sets `matlab_help_argument_sections = False` in `conf.py`, so that a migration changes settings, directives and pages only and the site reads as on 0.x. It says so in its report.
- **The handover.** The last step hands over to `writing-help-text` (`scmd skills install writing-help-text`), which rewrites the argument entries and turns the setting on. It copies none of that skill's steps, and changes no help text but what the migration itself needs (help before a declaration, which `find_help_before_declaration.py` finds).
- **No `--force`.** No step runs `--force` of any command; it is the user's, at their own risk.
- **Command lines** in their long forms, as `AGENTS.md` asks.
- **What the stack changed** (the checklist of 2026-12-23, from ticket 22):
  - [ ] The skill, its scripts and its table of warnings know what the stack changed: `matlab_src_search_path` and how to export it, the off-path folders in place of the include patterns, `matlab_src_fallback_encoding`, paths with a leading `/`, `object_type` in `api-check.json`, and no advice to exclude one of two files with a shared name.
  - [ ] `rewrite_pages.py` writes the MATLAB name where the search path finds that file by it, else the path reference, and keeps the text that readers saw.
  - [ ] It does not turn `:mod:` into a link to a folder that no page describes.
  - [ ] The skill says what to do when a project keeps its own page generator, and with roles to Python objects in MATLAB help.
  - [ ] `find_help_before_declaration.py` takes more than one root.
  - [ ] The duplicate warning after `:no-index:` that a trial migration reported (#357) is tried, and fixed or answered there.
- The build commands keep the doctrees out of the HTML folder, as ticket 22 asks.
- **Its `sphinx-autobuild` command** (step 12 on PR 21: `sphinx-autobuild docs docs/_build/html …`) takes the form of `building.rst`, from [the sphinx-autobuild ticket](24-pr-46-sphinx-autobuild-docs.md): `-M html docs docs/_build`, with `--watch` of the project root and the two `--ignore`s, no `-d` and no `--pre-build`; `scmd apidoc` runs before it when the API pages must change ([map ticket 14](../../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md)).

## The trial run

Before the PR merges: `bids-matlab`'s `main` (0.x, it sets `matlab_src_dir`) is migrated with the skill, then `writing-help-text` is run on the result, so the whole chain is tried on one project. Its report is kept in this ticket's folder of measurements. No other PR of the stack runs a skill on a real project: [the second round](31-pr-53-look-site-second-round.md) is the look site again, and the real projects are release step #357.

**Characterization snapshots that change:** the ones of CH-SKILLS-01 to 06, new on `1.0-rc`; CH-SKILLS-02 holds a copy of `setting-up-a-project/SKILL.md` as the `writing-help-text` PR left it.

**Acceptance criteria:**

- [ ] `scmd skills list` lists `migrating-from-0x`, and `scmd skills install migrating-from-0x` copies its folder, with no `group_warnings.py` of its own.
- [ ] CH-SKILLS-01 to 06 pass against their snapshots, as CHF-47, CHF-48 and CHF-49 (done on `1.0-rc`) amended them.
- [ ] The skill names every removed option with its replacement, as ADR 0004 and the config table have them.
- [ ] The boxes of "What the stack changed" above are done.
- [ ] A migration of napoleon help text sets `matlab_help_argument_sections = False`, and the last step hands over to `writing-help-text`.
- [ ] The skill's scripts are package data, not modules: the import contract does not see them and nothing imports them. They have tests of their own and count toward coverage.
- [ ] `docs/user-guide/skills.rst` describes the skill, and `docs/CHANGES.rst` has its release note.
- [ ] The trial run on `bids-matlab` is done, and its report is kept.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: decided by the maintainer: setup, writing and migration go together, after Simulink. (This ticket was then "The three skills go together".)
- 2026-12-31: Simulink is out of 1.0.0 again ([map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md)); the skills no longer wait for it or teach it.
- 2027-01-01: grilled in [map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md): two PRs, `writing-help-text` then this one; the ticket of the three skills became this ticket; #404 rebuilt on `1.0-rc`, not reopened.
