# 22: PR 21: The skill for moving from 0.x

**What to build:** The second skill, `migrating-from-0x`, tells an agent how to move a project's docs from 0.x to 1.0, and brings the scripts that find what must change: the removed settings, the directives and roles that were renamed, and the dotted names that become MATLAB names or path references.

Blocked by: 21 (PR 20).

Status: ready-for-agent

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

- The 577 lines are the skill's scripts and text on `big-update`. This PR has no module of the package.

## Comments

- 2026-12-21: work is on the branch `1.0-pr-21-migrating-from-0x-skill`, stacked on `1.0-pr-20-skills-command` (PR 20, #403, whose agent review has no open thread). [lessons.md](../loop/lessons.md) gets the lessons of PR 19 (#402), whose threads came after PR 20 started, and of PR 20 (#403).
- 2026-12-21: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/404, from `1.0-pr-21-migrating-from-0x-skill` into `1.0-pr-20-skills-command`.
- 2026-12-21: how it differs from `big-update`: the skill names the release notes of 1.0.0 as its reference (there is no migration guide page), keeps every command in the project root, gives `-M` and `-d` so the doctrees stay out of the HTML folder, and covers a plain and a uv project. `compare_inventories.py` reads `objects.inv` with the standard library, so it needs no Sphinx. `rewrite_pages.py` knows the roles of 0.x (`scpt`, `exc`, `data`, `const`, `enum`; not `script` or `prop`), turns `exception` into `class`, keeps a page's byte-order mark and line ends, and lists a page that is not UTF-8. `DEFAULT_EXTERNAL_NAMES` is not offered by 1.0, so the skill tells to copy the defaults.
- 2026-12-21: a fresh agent reviewed the diff, with real 0.x pages of `master`'s `tests/roots` built by 1.0. Fixed in 3843168: `@Cls.Cls` (0.x's own form) and a method after `.. currentmodule:: x.@Cls` gave the constructor or a function; a role of an object whose name is a folder became `target/`; `:py:mod:` and the like were rewritten; links to `mat-modindex` were missed; `compare_inventories.py` compared a `+` module with a folder, not the namespace; a page it could not write ended in a traceback; the skill said a blank line ends the help above the declaration (it does not: the first block before it is the help, across blank lines), that one error lists every removed setting (the unknown names come first), and the search for leftovers missed `{mod}` and matched `:py:exc:`. No spec of a module is rewritten: the PR builds no module of the package, and the ticket asks for none. The table of `skills/command.md` gets the line counts and the rules of the scripts.
