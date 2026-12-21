# 21: PR 20: `scmd skills` and the skill for setting up a project

**What to build:** `scmd skills list` shows the agent skills that ship with the package, and `scmd skills install` copies them into a project. The first skill, `setting-up-a-project`, tells an agent how to set up the docs of a MATLAB project with the quickstart.

Blocked by: 14 (PR 13), 15 (PR 14). In the series it follows PR 19, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: ready-for-agent

**Modules and their specs:** [`skills.command`](../../../sphinxcontrib/matlab/skills/command.md).

**Estimated package lines:** 220.

**Characterization scenarios it brings over and makes pass:** none.

**Wiring:** `cli` knows `skills`. The wheel holds the skill folders with their `.md` files.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-47](../../characterization/issues/47-skills-dest-is-a-file.md): scmd skills install with -d pointing at a file gives a raw traceback
- [CHF-48](../../characterization/issues/48-skills-list-wraps-at-hyphens.md): scmd skills list breaks words at hyphens
- [CHF-49](../../characterization/issues/49-skills-error-wording.md): scmd skills install error wording for unknown names and existing files

**Acceptance criteria:**

- [ ] A skill is a folder with a `SKILL.md`; the module holds no list of skills.
- [ ] Nothing in the package imports or runs a skill's scripts.
- [ ] The skill's text agrees with what `scmd quickstart` does after PR 19; if this PR is merged first, it says so.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- The scenarios of the skills pass with PR 21, when both skills are there.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-20-skills-command`, stacked on `1.0-pr-19-quickstart-command` (PR 19, #402, in the first round of its agent review). [lessons.md](../loop/lessons.md) gets the lessons of the second round of PR 18 (#401), since PR 19 had no finding yet.
