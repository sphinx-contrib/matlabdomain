# 09: PR 8: Auto directives for classes and their members

**What to build:** `mat:autoclass` documents a class with its base classes, its attribute flags and its members in sections: the constructor, properties, enumeration values, methods and events. `mat:automethod`, `mat:autoattribute`, `mat:autoenum` and `mat:autoevent` document one member. Access options decide which members are shown, and inherited members are listed when the setting is on.

Blocked by: 07 (PR 6), 08 (PR 7). In the series it follows PR 7, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`class_documenters`](../../../sphinxcontrib/matlab/class_documenters.md).

**Estimated package lines:** 800.

**Characterization scenarios it brings over and makes pass:** CH-HELP-04, 05, 07, 11; CH-NAMES-02, 03; CH-ANCHORS-08; CH-REFS-10.

**Wiring:** `extension.pages()` gets the second page part.

**Upstream issues it closes:**

- #44: Attributes for methods defined in separate files. A method file takes the attributes of its signature in the `classdef` file.
- #53: Auto-document events. The section "Event Summary", `mat:autoevent`, `mat:event` and `:mat:event:`.
- #54: Auto-document enumerations. The section "Enumeration Values", with help.
- #180: Implement `:inherited-members:` for autoclass.
- #184: `:attr:` and `:meth:` links require class name. A member's name alone links from the help text of its class.
- #222: Document abstract methods. A method without a body is documented and flagged `abstract`.
- #246: `:func:` and `:class:` references fail beside a section of the same name. The link goes to the object, not to the section. The role is `domain`'s; the regression test documents with `mat:autoclass`.
- #247: Class folder with `matlab_short_links` causes fatal error. `mat:currentfolder` and then `mat:autoclass` of a class folder builds; the setting is gone.
- #273: Long docstrings with RST markup. Every help line is rendered, fields included.
- #274: Static method in a package class raises AttributeError. `:members:` documents the static method.
- #275: Parsing fails on methods with nested functions. The parser is PR 1's; a class page shows it.
- #276: Hang with block comment and local function. The build ends and the method is documented.
- #280: Unexpected class attribute `TestParameterDefinition`. An unknown attribute gives no warning.
- #281: `ParameterCombination="sequential"` hangs the build. Attributes with text and cell values parse.
- #299: Private methods in separate files are still shown. They are left out unless `:private-members:` is given.
- #335: Namespaced validators for properties do not work. `{a.b.v}` on a property parses.

**Upstream PRs it supersedes:**

- #346: `:inherited-members:`, with #180; the change log credits it
- #248: static and dotted conversion methods, with #274

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-39](../../characterization/issues/39-class-empty-summary-headings.md): Excluding every member of a section leaves an empty summary heading
- [CHF-40](../../characterization/issues/40-class-default-with-continuations.md): A property default with ... continuations is not shortened

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-18](../../characterization/issues/18-anchors-duplicate-on-one-page.md): An object described twice on one page gives no mat.duplicate
- [CHF-24](../../characterization/issues/24-fault-classdef-syntax-errors.md): Syntax errors in a classdef are documented silently or lose the help
- [CHF-28](../../characterization/issues/28-help-block-between-properties.md): One comment block between two properties documents both
- [FT1-R9](../../characterization/issues/FT1-R9-autoclass-of-function-crashes.md): mat:autoclass of a function with "See also" and auto-linking stops the build

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-19](../../characterization/issues/19-anchors-method-and-file-share-reference.md): A method and a file can share one path reference

**Kept as pinned (`wontfix`):**

- [CHF-31](../../characterization/issues/31-help-method-file-lead-block.md): A method file takes the help block before its function line

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The module is written against `documenters` as a file type's page module is: it overrides only what that spec lets a documenter override.
- [ ] Who may use a member is `model.access`' rule and the filter is `documenters.select_members`'; the table of access rows is tested row by row.
- [ ] A section title is never written over nothing.
- [ ] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-20: work is on the branch `1.0-pr-08-class-documenters`, stacked on `1.0-pr-07-html-output` (PR 7, #389, whose first round of the agent review was running with no thread yet). [lessons.md](../loop/lessons.md) gets no line from it.
- Moved out of `class_documenters.md` by its rewrite for readers, verbatim (history of `big-update` and of the signed-off outline):
  - "On `big-update` a signature in the constructor's help text was shown also with `matlab_class_signature` off; here the setting decides alone, as its description says."
  - "`big-update` has the same two names with the same reach." (of `mat:autoattribute` and `mat:autoenum`)
  - "The signed-off outline's `AutoClass` and member directives are the classes `documenters.auto_directives` makes; the three directive classes here are the hand-written directives with their flags."
  - "on `big-update` `:exclude-members:` could leave a title over nothing."
  - "`big-update` shortened only a default written without `...`."
- 2026-12-20: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/390, based on `1.0-pr-07-html-output` until #389 merges.
- 2026-12-20: what the code changed against the specs, each in the spec in the same commit:
  - `extension.setup_with` now refuses an object type whose object class no documenter renders (a row of `test_page_parts_that_do_not_fit_are_refused`), after the auto directives are made, so a documenter's own error comes first. `pages()` is `(documenters.PAGES, class_documenters.PAGES)`.
  - `documenters.read_help_signature` is public: the class reads its constructor's help line with it.
  - `documenters.find_object` finds a member key alone in the content of a class, as `class_documenters.md` promised and the project's name table could not (it has no rows of members): first among the class's members, when the directive accepts the member's type; otherwise the name goes on, so a member never hides a file of its name (dba2601, 6a33e73).
  - `class_documenters`: the definition of each section starts with an empty comment; `SetAccess = {?A}` is compared as a tuple; `:annotation:` replaces only what the code gives, and a member that `:members:` writes takes it from `autodoc_default_options`.
- 2026-12-20: the review in a fresh session before the review was asked for found a fault and gaps, each fixed: a member key in a class's content hid a file of the same name from `mat:autofunction` (6a33e73, a row of `test_the_auto_directive_of_a_method`); the user docs did not name the flag options of `mat:class`, `mat:method` and `mat:attribute`, gave the read-only rule without its `Constant` and `Access` parts, said a method without a body is abstract (only a `methods (Abstract)` block makes it so), and did not say that an inherited member is documented alone by its own class's name or that under `-n` a link to a base class no page describes warns (6818ba0); the test of a missing setting for `:inherited-members:` checks the whole warning. The frozen question Q2 of PR 6's rewrite of `documenters` was read against the change of `find_object`: its key points stay true.
- 2026-12-20: the rewrite of `class_documenters.md`: the six open questions went through three rounds of approval; the question on `:inherited-members:` was not approved (its key point on the order of the inherited members holds only for `bysource`) and is left out, so five open questions and three sealed ones were measured (`rewrites/pr-08/class_documenters/`).
- 2026-12-20: the PR description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-20: merged into `1.0-rc` as 47e988c: https://github.com/sphinx-contrib/matlabdomain/pull/390. Its agent review had three findings in two passes of the first round, all closed in the second.
