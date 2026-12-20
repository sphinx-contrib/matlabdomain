# 06: PR 5: Help text as reST, and project text inside a page

**What to build:** Help text becomes reST with its names linked: names followed by parentheses, names in a "See also" line, and members written with a leading dot. Text that comes from a project file is parsed into a page so that every warning names that file and its line, and a relative path in it is taken from that file's folder.

Blocked by: 05 (PR 4).

Status: done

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
- 2026-12-19: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/387, from `1.0-pr-05-help-text-and-embedded` into `1.0-pr-04-domain`.
- 2026-12-19: the code corrected the specs in these places, each with a test. `help_text`: a name is not linked inside inline markup that the help text holds (text between backquotes), so a role's name or a word of a literal is never linked; a literal block is the lines indented more than the line with `::`, not by two spaces; a `()` after a linked run is part of the link when the link's text ends in `()`; `\ ` is put where docutils' own rule, with its Unicode categories, wants it; the text and the reference of a link are escaped with backslashes, so every reference stands in a role (M3 of PR 1's merge of PR 0); "See also" entries end at the last word character, `)`, `"` or backquote; an ambiguous name that is a member of the current class links to the member; `follow` weighs the words in a block of the same length too, since napoleon keeps the length of `Returns:` and its entry; the standard library list gains `collections.abc` and `enum`. `embedded`: `link_node` takes the link's own text as `text`; an include in embedded text makes the included file embedded text too, and one on another drive is given with its absolute path; a node that a call met is not met again by an outer call, kept by identity in `env.temp_data`; `link_node` outside `parse_into` notes the dependency and no `Missing`.
- 2026-12-19: the review in a fresh session before the review was asked for found faults, each fixed with a row of an existing table or a test that fails without the fix. `help_text`: `"all"` linked names in a directive's line, in the content of `code-block`, in a field name, an option, a URL and inline markup over two lines, and broke the reST; the content of `.. note::` counted as a literal block; a "See also" line split a role at its comma. Now explicit markup lines, field names, options and URLs are markup of the help text, the content of a comment and of `code`, `code-block`, `sourcecode`, `math`, `raw` and `csv-table` is left as written, and a test checks that docutils reads the same blocks with and without links. `embedded`: the nodes met were kept by id, and Python gave a freed id to a new node, so links of later calls on a page stayed unresolved (now the nodes are kept); the `:target:` of an image made the image a link and dropped it (now left as written, as on a page); the lines of a file the page includes counted as embedded text (now only help text and the origin's file, and what they include); a `Missing` in a paragraph had the paragraph's first line (now its own); a download on another drive was a `Missing` (now left as written). The escaping of a link's text had no test that would fail; it has one now.
- 2026-12-19: the rewrite of `help_text.md` moved its remarks on `big-update` here (spec-rewrite.md, "Move the history out"); the Scenarios table keeps its notes of the pinned behaviour.
  - From step 1 of `render`: on `big-update` a NUL reached docutils, which also dropped the character after it (CHF-26).
  - From the last paragraph of `render`: on `big-update` only classes and functions were linked (FT1-R11, ready: every object type is), a name was linked to itself (CHF-15, ready), and a word in a member list was linked whether or not the class had that member.
  - From `follow`: on `big-update` every line of a rewritten block got the block's first line, and a line could come out without a number (LOC-4, CHF-29).
  - From Errors and warnings: the text of `mat.ambiguous` in help text is `big-update`'s and is kept as it is.
- 2026-12-19: the rewrite of `embedded.md` moved its remarks on `big-update` and on the signed-off outline here.
  - From Layer and imports: the five things of Sphinx are ones that the signed-off outline's line does not name.
  - From Where text comes from: `help_of` and `source` are not in the signed-off outline; the pinned location of a warning in help text holds the object's reference (CH-HELP-11), so the origin must have them.
  - From Parsing: the signed-off outline has `list[Node]` as the result of `parse_into`; `Parsed` adds the targets that do not exist. On `big-update` the path of a missing target was always the sidecar doc's (E2E-F5), and the reporter answered every line with the sidecar doc's path (LOC-1).
  - From Relative paths: on `big-update` an included file in help text resolved from the page's folder, and one in a sidecar doc from the sidecar doc's (E2E-F4, CHF-30).
  - From The location of a warning: on `big-update` a help-text source had backslashes on Windows.
  - From Errors and warnings: the refusal is new; `big-update` did not end such nesting.
- 2026-12-19: raised for the maintainer, not changed: while `embedded.parse_into` parses, it puts a callable of its own in place of `env.relfn2path`, which Sphinx's `include` and `literalinclude` call. The design of `embedded` asked for it from PR 0 (its spec's table of relative paths and its invariant on what is put back), but the architecture page says "Sphinx comes in through `setup()` only". The spec of `embedded` now names it as the one exception; the architecture page is not changed. The PR description asks whether to keep it so, or to word the exception on the architecture page.
- 2026-12-20: merged into `1.0-rc` as 22d2d90: https://github.com/sphinx-contrib/matlabdomain/pull/387. Its agent review had six findings, all closed.
