# 07: PR 6: Auto directives for functions, scripts and plain files

**What to build:** `mat:autofunction` and `mat:autoscript` document a file from its help text, with the signature, the options and the three autodoc events. A directive given a file of another object type says so and writes nothing. This is the first PR after which a page of documentation is built from MATLAB code.

Blocked by: 06 (PR 5).

Status: done

**Modules and their specs:** [`documenters`](../../../sphinxcontrib/matlab/documenters.md).

**Estimated package lines:** 550.

**Characterization scenarios it brings over and makes pass:** CH-HELP-01, 02, 03, 06, 08, 09; CH-FTYPE-07.

**Wiring:** `extension.pages()` gets the first page part; `setup_with` derives the auto directives and refuses parts that do not fit.

**Upstream issues it closes:**

- #243: Can't link function short name if it matches module name. The short name links to the function although its folder has the same name. The lookup is `resolution`'s and the role `domain`'s; the regression test documents with `mat:autofunction`.
- #269: Header in functions. A comment block above the `function` line is the help text.
- #271: Take `exclude_patterns` into account. `matlab_src_exclude_patterns` keeps files out of the index, so they are not documented.
- #336: Block comment on the same line is a parsing error. `%{...}` after an entry of an `arguments` block parses, and the function is documented.
- #337: Folders that begin with `_` cause failures. Files below such folders are indexed and documented.

**Upstream PRs it supersedes:**

- #347: namespaced validators in `arguments` blocks
- #298: two parser crashes; the half about `show-inheritance` reaching a function is PR 8's

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-04](../../characterization/issues/04-config-no-root-advice.md): Without a project root, mat.not_found does not mention matlab_src_code_project_root
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files
- [FT1-R9](../../characterization/issues/FT1-R9-autoclass-of-function-crashes.md): mat:autoclass of a function with "See also" and auto-linking stops the build

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-23](../../characterization/issues/23-help-script-block-comment.md): A block comment at the top of a script gives the whole block as help
- [CHF-29](../../characterization/issues/29-help-napoleon-no-line.md): With napoleon, a problem in a Returns: section has no line at all
- [CHF-30](../../characterization/issues/30-help-include-image-path.md): An image in an included help file is written into the page with a source-relative path
- [CHF-67](../../characterization/issues/67-help-script-comment-after-code.md): A comment block after code is a script's help
- [E2E-F4](../../characterization/issues/E2E-F4-help-include-resolves-from-page.md): An included file in help text resolves images and nested includes from the page
- [LOC-4](../../characterization/issues/LOC-4-napoleon-section-line.md): A warning inside a napoleon Args:/Returns: section names the section's first line

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-10](../../characterization/issues/10-names-signatures-drop-outputs.md): Function signatures drop outputs, and arguments blocks are not documented

**Acceptance criteria:**

- [x] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [x] The page part of the file-type contract is here: `Pages`, `Callback` and the base documenter that a file type's documenter derives from.
- [x] A documenter of the made-up file type of the test suite is run alone, and each refusal of `setup_with` has a test.
- [x] A file type's page module can import its own file type (finding 1 of the agent review of #380). A test builds an empty copy of the package from the layers contract in a temporary folder, with the package `filetype_pages` turned on as the architecture page's "Adding a file type" says and one page module `filetype_pages/<x>.py`, and runs import-linter on it: the page module's import of `filetypes.<x>` passes; `class_documenters` or `documenters` importing a file type, the page module importing a module of layer 13, and a command importing the page module each break one contract. Check 4 of the diagram test refuses the page module's import of another file type.
- [x] No documenter of the package is in Sphinx's documenter registry.
- [x] `split_argument` reads a quoted reference, a `(` inside the quotes included, and a documenter writes `naming.quote` of a reference in the directive's name and in `:reference:`, so `mat:autofunction:: " lead/f.m"` documents that file and its description links to it (finding 5 of the agent review of #380).
- [x] Each help line in a page has the source and the line of its file.
- [x] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [x] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [x] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [x] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [x] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [x] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [x] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- These seven scenarios snapshot a page and its warnings. A scenario that snapshots the inventory waits for PR 7.

## Comments

- 2026-12-20: PR 4 took `mat:autonamespace` out of the two hints of `resolution.advice`, since no build registers it before this PR (finding 6 of the first review of #386). This PR does not register `mat:autonamespace`: `folder_documenters` does, in PR 9 (ticket 10), which puts it back, as `resolution.md` says under the advice, with the rows of `tests/test_resolution.py` and `tests/test_domain.py` that pin the hints.
- 2026-12-20: work is on the branch `1.0-pr-06-documenters`, stacked on `1.0-pr-05-help-text-and-embedded` (PR 5, #387, under review).
- 2026-12-20: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/388, based on `1.0-pr-05-help-text-and-embedded` until #387 merges.
- What the code changed against the specs, each in the spec in the same commit:
  - `extension.setup_with` refuses an object type whose object class no documenter renders only from PR 8 on: until `class_documenters` arrives nothing renders the classes, methods, properties and events of `.m`, and `setup()` itself would be refused. It refuses two documenters of one object class itself, with the message of `folder_documenters.directives`, until that function arrives with PR 9. A new row: an auto directive named like a directive of the domain (`<Documenter> brings the directive mat:<name>, which is taken.`).
  - `domain` makes `OWN_DIRECTIVES` and `OWN_ROLES` public, for the checks of `setup_with`.
  - CH-HELP-09 (CHF-29): Sphinx's field transform makes new nodes without a line, so an unknown target in a `Returns:` entry had no line. `domain`'s fields now give their remade nodes the source and line of the field written. The snapshot has lines 6, 11 and 9.
  - `MatDocumenter` does not override `get_doc`: nothing calls it. `inherited-members` has a converter of the package's own (Sphinx's gives `{'object'}`).
- The acceptance criterion of the page module (finding 1 of #380): the case "a command imports the page module" is `xfail(strict=True)` in `tests/test_architecture.py`. The contract it should break, "The commands import no page code", names modules of PR 13 and waits in "What waits" of the module-map notes; import-linter refuses a contract whose modules do not exist. The test checks that, with that contract added, the case breaks exactly it; the mark comes off with PR 13.
- The characterization harness strips trailing white space from page snapshots (pre-commit strips it from every file) and writes docutils' boolean attributes as `0` and `1` on every docutils release, so the scenarios pass on Sphinx 8.0 too.
- Moved out of `documenters.md` by its rewrite for readers, verbatim (history of `big-update` and of the signed-off outline):
  - "A core documenter so finds a name among the object types of the core's object classes, and a file type's documenter among its own. On `big-update` an auto directive took any file and documented it as its own type; `resolve` is strict now (FT1-R8, ready), and a file of another object class is a warning, not a crash (FT1-R9, ready)."
  - "It takes the place of the signed-off outline's `AutoFunction`, `AutoScript` and `AutoFile`: a directive belongs to one `Auto` of one documenter, and `mat:autoapplication` cannot be a class the core names."
  - "So its defaults come from `autodoc_default_options` for its own option names, and it sees no option of the outer one that the outer one does not hand on. On `big-update` the inner documenter shared the outer one's options."
  - "On `big-update` a static method had the name `method` in these events; here every object has the name of its written type, one rule for every file type."
  - "The error of an option had no subtype on `big-update`; it has one because `reporting` gives every record of the package to Sphinx."
  - "So the level wins over `hidden`, and `hidden` over a list, as on `big-update`."
- 2026-12-20: the PR description opens with the 20-minute path; the agent review is asked for once CI is green. Of the refusals of `setup_with`, the one of an object class that no documenter renders has no test yet: it arrives with PR 8.
- 2026-12-20: merged into `1.0-rc` as 0a12eeb: https://github.com/sphinx-contrib/matlabdomain/pull/388. Its agent review had eight findings in two passes of the first round, all closed.
