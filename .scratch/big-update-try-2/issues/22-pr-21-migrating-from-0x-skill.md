# 22: PR 21: The skill for moving from 0.x

**What to build:** The second skill, `migrating-from-0x`, tells an agent how to move a project's docs from 0.x to 1.0, and brings the scripts that find what must change: the removed settings, the directives and roles that were renamed, and the dotted names that become MATLAB names or path references.

Blocked by: 21 (PR 20), and every PR of the stack in `.scratch/1.0-stack/` (PRs 23 on; decided on 2026-12-23).

Status: wontfix

**Modules and their specs:** none; the skill is a folder of `skills`, whose command has the spec [`skills.command`](../../../sphinxcontrib/matlab/skills/command.md).

**Estimated package lines:** 577.

**Characterization scenarios it brings over and makes pass:** CH-SKILLS-01 to 06.

**Upstream issues it closes:**

- #73: Update or overhaul documentation. The docs were written PR by PR; it closes with the same merge.
- #349: Modernize matlabdomain, the tracking issue of 1.0. It closes when `1.0-rc` merges into `master`, not with this PR alone.

**Leaves red:** Nothing.

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-47](../../characterization/issues/47-skills-dest-is-a-file.md): scmd skills install with -d pointing at a file gives a raw traceback
- [CHF-48](../../characterization/issues/48-skills-list-wraps-at-hyphens.md): scmd skills list breaks words at hyphens
- [CHF-49](../../characterization/issues/49-skills-error-wording.md): scmd skills install error wording for unknown names and existing files

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The skill's scripts are package data, not modules: the import contract does not see them and nothing imports them. They have tests of their own and count toward coverage as `big-update` counted them.
- [ ] The skill names every removed option with its replacement, as ADR 0004 and the config table have them.
- [ ] The skill's build commands keep the doctrees out of the HTML folder. On `big-update` step 9 used `sphinx-build -b html` and step 12 `sphinx-autobuild` without `-d` ([notes](../notes/build-commands-and-publishing.md)).
- [ ] All 136 scenarios pass. What is left before 1.0.0 is proposed is PR 22, the polish ([25](25-pr-22-polish-for-1.0.0.md)).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- Added on 2026-12-23 (ticket 21 of `.scratch/1.0-open-issues/`), for when the PR is reopened after the stack:
  - [ ] The skill, its scripts and its table of warnings know what the stack changed: `matlab_src_search_path` and how to export it, the off-path folders in place of the include patterns, `matlab_src_fallback_encoding`, paths with a leading `/`, `object_type` in `api-check.json`, and no advice to exclude one of two files with a shared name.
  - [ ] `rewrite_pages.py` writes the MATLAB name where the search path finds that file by it, else the path reference, and keeps the text that readers saw.
  - [ ] It does not turn `:mod:` into a link to a folder that no page describes.
  - [ ] The skill says what to do when a project keeps its own page generator, and with roles to Python objects in MATLAB help.
  - [ ] `find_help_before_declaration.py` takes more than one root.
  - [ ] The duplicate warning after `:no-index:` that a trial migration reported (#357) is tried, and fixed or answered there.
- The 577 lines are the skill's scripts and text on `big-update`. This PR has no module of the package.

## Comments

- 2026-12-26: `:inherited-members:`, which stopped every build in 0.x, works in 1.0 without a setting, and a class's page lists its inherited members by default. The skill's table of warnings has `mat.property_and_method`, for a property and a method file in one class folder only ([the design of inherited members](../../inherited-members/spec.md)).
- 2026-12-30: the maintainer moves this skill into the stack, with `setting-up-a-project` and `writing-help-text`, after Simulink: the skills together (now [the migration ticket](../../1.0-stack/issues/29-pr-51-migrating-from-0x-skill.md)). It no longer waits until the whole stack has merged.
- 2027-01-01: `wontfix`: rebuilt on `1.0-rc` as [the migration ticket of the stack](../../1.0-stack/issues/29-pr-51-migrating-from-0x-skill.md), which carries this ticket's body and its checklist of 2026-12-23 ([map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md)). The branch `1.0-pr-21-migrating-from-0x-skill` is not rebased; #404 stays closed, with a comment that links the new PR.
