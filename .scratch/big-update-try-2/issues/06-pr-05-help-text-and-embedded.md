# 06: PR 5: Help text as reST, and project text inside a page

**What to build:** Help text becomes reST with its names linked: names followed by parentheses, names in a "See also" line, and members written with a leading dot. Text that comes from a project file is parsed into a page so that every warning names that file and its line, and a relative path in it is taken from that file's folder.

Blocked by: 05 (PR 4).

Status: ready-for-agent

**Modules and their specs:** [`help_text`](../../../sphinxcontrib/matlab/help_text.md), [`embedded`](../../../sphinxcontrib/matlab/embedded.md).

**Estimated package lines:** 650.

**Characterization scenarios it brings over and makes pass:** none.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-15](../../characterization/issues/15-refs-auto-link-self.md): matlab_auto_link = "all" links a function's name to itself in its own summary
- [CHF-26](../../characterization/issues/26-fault-nul-byte-escape.md): A NUL byte in help text acts as a reST escape
- [CHF-29](../../characterization/issues/29-help-napoleon-no-line.md): With napoleon, a problem in a Returns: section has no line at all
- [CHF-30](../../characterization/issues/30-help-include-image-path.md): An image in an included help file is written into the page with a source-relative path
- [E2E-F4](../../characterization/issues/E2E-F4-help-include-resolves-from-page.md): An included file in help text resolves images and nested includes from the page
- [FT1-R11](../../characterization/issues/FT1-R11-help-links-skip-other-kinds.md): "See also" entries and auto-links link only classes and functions
- [LOC-4](../../characterization/issues/LOC-4-napoleon-section-line.md): A warning inside a napoleon Args:/Returns: section names the section's first line

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-20](../../characterization/issues/20-anchors-private-help-and-any-role.md): A private file's own name links to the public file, and :any: ignores the current folder
- [E2E-F1](../../characterization/issues/E2E-F1-shadowed-name-without-chooser-silent.md): With chooser pages on, a name of several objects without a chooser page stays text silently
- [E2E-F5](../../characterization/issues/E2E-F5-included-file-reported-at-sidecar.md): A broken link or missing image in an included file is reported with the sidecar's path
- [LOC-1](../../characterization/issues/LOC-1-rst-include-in-sidecar-wrong-line.md): Warnings in and after .. include:: in an .rst sidecar doc are reported at the wrong place

**Kept as pinned (`wontfix`):**

- [CHF-35](../../characterization/issues/35-sidecar-rst-missing-link-silent.md): A reST link to a missing file in a sidecar doc is silent, even under -n

**Acceptance criteria:**

- [ ] `help_text` imports no Sphinx and no docutils.
- [ ] A text that is already being rendered is refused with a warning, so nesting ends.
- [ ] The user guide says that "See also" is read at the start of a line only; it said anywhere in a line.
- [ ] `help_text.md` no longer says a reference with a backquote cannot stand in a role: escaped with a backslash, it can. The tests check names that hold a backslash or a backquote, written into roles (M3 of PR 1's merge of PR 0, accepted 2026-12-19).
- [ ] No scenario passes with this PR alone; unit tests cover both modules until PR 6.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-19: work is on the branch `1.0-pr-05-help-text-and-embedded`, from `1.0-pr-04-domain`. The agent review of PR 4 (#386) had no thread yet when this PR started (it waits for its first round), so [lessons.md](../loop/lessons.md) gets no line from it.
