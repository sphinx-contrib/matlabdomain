# 10: PR 9: Folder and namespace listings

**What to build:** `mat:autofolder` and `mat:autonamespace` describe a folder or a namespace and, with `:members:`, list its files, each rendered by the documenter of its object type. A namespace is listed across all of its folders. With this PR most fixtures build, because most document a folder.

Blocked by: 08 (PR 7), 09 (PR 8). In the series it follows PR 8, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`folder_documenters`](../../../sphinxcontrib/matlab/folder_documenters.md).

**Estimated package lines:** 250.

**Characterization scenarios it brings over and makes pass:** CH-CLASS-01 to 11; CH-CLASSIFY-01 to 06; CH-NSPACE-01 to 08; CH-NAMES-01, 04, 05, 06, 07, 09, 11, 12; CH-CONFIG-07, 08, 09, 11; CH-FAULT-02, 05 to 09; CH-REFS-04.

CH-CONFIG-08's pinned `objects.inv` has `mat:class Manual 1 mat/ref/~4Danual.html -`. Since PR 7 keeps the exact names of case twins in stable addresses ([ADR 0005](../../../.agents/adr/0005-exact-names-in-stable-addresses.md)), the address is `mat/ref/Manual.html`, beside `mat/ref/manual.html`, and the snapshot changes with it (`output_names.md`, Scenarios). Where the output folder ignores case (Windows, macOS), the two are case twins that share `mat/ref/Manual.html`, a chooser page, and the item of `manual` leads there too: the scenario either replaces `owned_files.folds_case` to keep case apart, or pins the two systems apart.

**Wiring:** `extension.setup_with` gives the documenters of every page part to `directives` and adds the two directives.

**Upstream issues it closes:**

- #272: Error when specifying non-existing module. A folder that does not exist gives a `mat.not_found` warning and no exception.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [E2E-F3](../../characterization/issues/E2E-F3-members-warning-mentions-all.md): The :members: warning of a folder mentions `__all__`
- [FT1-R10](../../characterization/issues/FT1-R10-folder-page-drops-same-name-files.md): A folder page lists one of several files with the same name, without a warning

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-04](../../characterization/issues/04-config-no-root-advice.md): Without a project root, mat.not_found does not mention matlab_src_code_project_root
- [CHF-05](../../characterization/issues/05-config-excluded-file-warning.md): A role to an excluded file warns like a role to a typo
- [CHF-08](../../characterization/issues/08-names-uncallable-root-signature.md): The signature of an uncallable file at the root splits at the dot of .m
- [CHF-09](../../characterization/issues/09-names-relative-path-references.md): Relative path references lose a leading dot
- [CHF-12](../../characterization/issues/12-refs-role-any-kind-fallback.md): A role that finds nothing of its own kind links an object of any kind
- [CHF-23](../../characterization/issues/23-help-script-block-comment.md): A block comment at the top of a script gives the whole block as help
- [CHF-24](../../characterization/issues/24-fault-classdef-syntax-errors.md): Syntax errors in a classdef are documented silently or lose the help
- [CHF-36](../../characterization/issues/36-nspace-ambiguous-folder-still-documented.md): mat:folder of an ambiguous namespace name documents a folder that does not exist
- [CHF-37](../../characterization/issues/37-nspace-duplicate-index-entries.md): A namespace and its only folder get the same index entry
- [CHF-39](../../characterization/issues/39-class-empty-summary-headings.md): Excluding every member of a section leaves an empty summary heading
- [CHF-40](../../characterization/issues/40-class-default-with-continuations.md): A property default with ... continuations is not shortened
- [CHF-68](../../characterization/issues/68-help-comment-on-multiline-member.md): A comment on the last line of a member over several lines is its help

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-10](../../characterization/issues/10-names-signatures-drop-outputs.md): Function signatures drop outputs, and arguments blocks are not documented
- [CHF-11](../../characterization/issues/11-names-old-style-at-folders.md): Files in an @ folder without a classdef get dotted function names
- [CHF-38](../../characterization/issues/38-nspace-member-order.md): Members are sorted case-sensitively

**Kept as pinned (`wontfix`):**

- [CHF-06](../../characterization/issues/06-config-explicit-encoding-mojibake.md): An explicit matlab_src_encoding decodes a UTF-8 file silently as mojibake

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The module knows no documenter: a documenter of the made-up file type is used in a listing without a change here.
- [ ] The cost of not keeping parsed objects between builds (module-map notes, flag F12) is measured on a gauntlet project: the time of a clean build, of a build after one edit and of a `-j` build, against `big-update`. The numbers are in the PR, with a recommendation.
- [ ] 44 scenarios pass with this PR; 72 pass in all.
- [ ] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- Several ready issues of lower modules become visible here for the first time, because their scenarios document a folder. They are listed as parts.
- `mat:autonamespace` joins `mat:namespace` in the two hints of `resolution.advice` when this PR registers it, as `resolution.md` says under the advice, with the rows of `tests/test_resolution.py` and `tests/test_domain.py` that pin the hints (finding 6 of the first review of #386).

## Comments

- 2026-12-20: work is on the branch `1.0-pr-09-folder-documenters`, stacked on `1.0-pr-08-class-documenters` (PR 8, #390, whose agent review is closed). [lessons.md](../loop/lessons.md) gets the lessons of PR 8.
- Moved out of `folder_documenters.md` by its rewrite for readers, verbatim (history of `big-update`):
  - "On `big-update` the argument was looked up from the current folder; one reading for `mat:folder` and `mat:autofolder` is simpler."
  - "On `big-update` a listing showed a file that could not be read as a placeholder."
  - "On `big-update` such a path was one." (of a path below the folder, written in `:members:`)
  - "`big-update` listed the first." (of several files of one name without extension)
  - "The folder's warning for `:members:` said `in :members: or __all__: folder tools` on `big-update`, with the folder's name on disk."
- 2026-12-20: the rewrite of `folder_documenters.md`: the six open questions went through three rounds of approval; the question on the names in `:members:` was not approved (its key point on what a name matches left out the class files of a namespace listing) and is left out, so five open questions and three sealed ones were measured (`rewrites/pr-09/folder_documenters/`). Q5 (b) was corrected to the new `mat.not_found` advice of `mat:autofolder` before the grading. The rewrite follows the three review fixes: a folder name with parentheses, the advice, and the handed-on options with a refused default.
- 2026-12-20: F12, the cost of not keeping parsed objects between builds, is measured against `big-update` on matpower and fieldtrip (module-map notes, F12): a page read again after an edit to one file costs at most about 0.6 s more; kept as it is. The larger cost of every build, about 2.3 s, is `owned_files.remove_owned`, a matter of its own.
- 2026-12-20: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/391, from `1.0-pr-09-folder-documenters` into `1.0-pr-08-class-documenters`. Its description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-20: merged into `1.0-rc` as 786fa4e: https://github.com/sphinx-contrib/matlabdomain/pull/391. Its agent review had two findings in two passes of the first round, both closed in the second.
