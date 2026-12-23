# 21: PR 20: `scmd skills` and the skill for setting up a project

**What to build:** `scmd skills list` shows the agent skills that ship with the package, and `scmd skills install` copies them into a project. The first skill, `setting-up-a-project`, tells an agent how to set up the docs of a MATLAB project with the quickstart.

Blocked by: 14 (PR 13), 15 (PR 14). In the series it follows PR 19, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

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
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/403, from `1.0-pr-20-skills-command` into `1.0-pr-19-quickstart-command`.
- 2026-12-21: a fresh agent reviewed the diff. Fixed in f84d0de: `--force` on a Windows junction ended in `rmtree`'s refusal (the module now takes `owned_files.is_link`); a line break in `DIR` or a name split an error line; `group_warnings.py` printed colour codes on Python 3.14; the skill said that a help-text warning counts lines after napoleon's rewrite (it gives the line of the file), that the docutils warnings are one group (one per level), and that uv is the command's default (only in a uv project). Left as it is: the skill's description names `migrating-from-0x`, which PR 21 brings, in the same release.
- Moved out of `skills/command.md` by its rewrite for readers, verbatim (history of `big-update`):
  - (of the invariants) "On `big-update` the paths had the system's separator, and the snapshots hid it."
  - (of Errors and warnings) "Three things differ from `big-update`, each by a ready issue:" "CHF-47: a `DIR` that is a file ended in a Python traceback with exit code 1. It is now one error line with exit code 2, and a copy that fails for another reason is one error line with exit code 1." "CHF-49: the unknown name had no usage line, though it exits with argparse's code. The last line for existing folders was `Nothing copied; --force replaces these folders.`, also when one of them was a file." "CHF-48: descriptions were broken at hyphens, as in `sphinxcontrib-` / `matlabdomain`." The Scenarios table keeps what each changes.
  - (of Errors and warnings) "On `big-update` a link that points nowhere at `DIR/NAME` was replaced without `--force`. Here it counts as existing, so that nothing is removed without `--force`."
  - (of Scenarios) "as `tests/test_skills.py` does on `big-update`" after "Unit tests cover them".
- 2026-12-21: the rewrite: `skills/command.md`, no clear change (open 2.33 → 2.83 of 6, key points 43% → 52%; sealed 0.50 → 0.50 of 3, key points 11% → 11%). No key point was contradicted on either page (`rewrites/pr-20/command/`).
- 2026-12-21: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/403.
