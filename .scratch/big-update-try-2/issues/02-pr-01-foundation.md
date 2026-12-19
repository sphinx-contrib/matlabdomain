# 02: PR 1: The foundation: a build that knows the project

**What to build:** A Sphinx build with the extension loads, checks every `matlab_*` setting, walks the project, classifies and names every `.m` file, and reports what is wrong with the project, each warning once and with its file and line. A wrong setting stops the build with an error that says what to change. No page is documented yet. The PR is read commit by commit; each of its ten commits is whole modules with their specs and unit tests.

Blocked by: 01 (PR 0).

Status: ready-for-agent

**Modules and their specs:** [`package_version`](../../../sphinxcontrib/matlab/package_version.md), [`naming`](../../../sphinxcontrib/matlab/naming.md), [`output_names`](../../../sphinxcontrib/matlab/output_names.md), [`owned_files`](../../../sphinxcontrib/matlab/owned_files.md), [`file_text`](../../../sphinxcontrib/matlab/file_text.md), [`container`](../../../sphinxcontrib/matlab/container.md), [`model`](../../../sphinxcontrib/matlab/model.md), [`filetype`](../../../sphinxcontrib/matlab/filetype.md), [`filetypes.m.parser`](../../../sphinxcontrib/matlab/filetypes/m/parser.md), [`filetypes.m.file_type`](../../../sphinxcontrib/matlab/filetypes/m/file_type.md), [`walk`](../../../sphinxcontrib/matlab/walk.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md), [`index`](../../../sphinxcontrib/matlab/index.md), [`reporting`](../../../sphinxcontrib/matlab/reporting.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`file_type_list`](../../../sphinxcontrib/matlab/file_type_list.md), [`extension`](../../../sphinxcontrib/matlab/extension.md).

**Estimated package lines:** 4,660.

**Characterization scenarios it brings over and makes pass:** CH-CONFIG-01 to CH-CONFIG-06.

**Upstream issues it closes:**

- #264: Return version number from `setup`. `setup()` returns the package's version.
- #339: Deprecation warning for Sphinx 11. The 0.x modules that used `self.env.app` go in commit 1, and the new code does not use it.

**Leaves red:** Nothing. The 0.x modules, their tests and the 0.x docs go in commit 1, so nothing of 0.x is left to fail.

**Ready issues it resolves:**

- [CHF-02](../../characterization/issues/02-config-hint-names-removed-value.md): The close-match hint for an unknown name can name a removed value
- [CHF-03](../../characterization/issues/03-config-unknown-name-in-override.md): An unknown matlab_* name given with -D is only Sphinx's warning
- [CHF-07](../../characterization/issues/07-names-suppress-folder-name-error.md): suppress_warnings hides the mat.folder_name error, which exits 0 without a location
- [CHF-22](../../characterization/issues/22-warnings-without-location.md): Several warnings name no file or line
- [CHF-23](../../characterization/issues/23-help-script-block-comment.md): A block comment at the top of a script gives the whole block as help
- [CHF-24](../../characterization/issues/24-fault-classdef-syntax-errors.md): Syntax errors in a classdef are documented silently or lose the help
- [CHF-25](../../characterization/issues/25-fault-empty-file-kind.md): mat.empty_code_file says "documented as a script" while autofunction documents a function
- [CHF-27](../../characterization/issues/27-fault-encoding-wording.md): Encoding warnings spell UTF-8 two ways
- [CHF-28](../../characterization/issues/28-help-block-between-properties.md): One comment block between two properties documents both
- [CHF-67](../../characterization/issues/67-help-script-comment-after-code.md): A comment block after code is a script's help
- [CHF-68](../../characterization/issues/68-help-comment-on-multiline-member.md): A comment on the last line of a member over several lines is its help
- [CHF-69](../../characterization/issues/69-help-empty-comment-after-declaration.md): A `%` line after a comment on the declaration line ends the search for help (decided 2026-12-14: follow MATLAB; built in commit 5)

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-05](../../characterization/issues/05-config-excluded-file-warning.md): A role to an excluded file warns like a role to a typo
- [CHF-09](../../characterization/issues/09-names-relative-path-references.md): Relative path references lose a leading dot
- [CHF-12](../../characterization/issues/12-refs-role-any-kind-fallback.md): A role that finds nothing of its own kind links an object of any kind
- [CHF-13](../../characterization/issues/13-refs-folder-without-slash-intersphinx.md): :mat:folder: without a trailing slash resolves locally but not through intersphinx
- [CHF-16](../../characterization/issues/16-refs-ambiguous-advice-namespace-documented.md): mat.ambiguous advises mat:namespace when the namespace is already documented
- [CHF-26](../../characterization/issues/26-fault-nul-byte-escape.md): A NUL byte in help text acts as a reST escape
- [CHF-33](../../characterization/issues/33-incr-sidecar-conf-warning.md): "is not a sidecar doc (see matlab_src_sidecar_suffixes)" when a conf.py is the cause
- [CHF-40](../../characterization/issues/40-class-default-with-continuations.md): A property default with ... continuations is not shortened
- [CHF-44](../../characterization/issues/44-apicheck-unreadable-folder-passes.md): An unreadable folder drops out of the api-check summary and the check passes
- [CHF-46](../../characterization/issues/46-qstart-unreadable-still-duplicate.md): quickstart lists an unreadable file that apidoc left out as a duplicate name
- [E2E-F6](../../characterization/issues/E2E-F6-conf-py-does-not-reread-autosidecar.md): Adding a conf.py to a folder does not re-read a page with a hand-written mat:autosidecar
- [E2E-F7](../../characterization/issues/E2E-F7-ambiguous-advice-namespace-role.md): mat.ambiguous advises :mat:namespace: when that role was written
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files
- [G4-u](../../characterization/issues/G4-u-external-namespace-list-ignores-rules.md): Another project's mat.ambiguous for a namespace lists folders that are not that namespace

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-10](../../characterization/issues/10-names-signatures-drop-outputs.md): Function signatures drop outputs, and arguments blocks are not documented
- [CHF-11](../../characterization/issues/11-names-old-style-at-folders.md): Files in an @ folder without a classdef get dotted function names
- [CHF-19](../../characterization/issues/19-anchors-method-and-file-share-reference.md): A method and a file can share one path reference
- [CHF-70](../../characterization/issues/70-dotted-abstract-method-signature.md): A method signature without a body whose name has a dot is a syntax error (a known issue: tree-sitter-matlab 1.3.4)

**Kept as pinned (`wontfix`):**

- [CHF-01](../../characterization/issues/01-config-errors-crash-report.md): Every matlab_* config error is shown through Sphinx's crash report
- [CHF-06](../../characterization/issues/06-config-explicit-encoding-mojibake.md): An explicit matlab_src_encoding decodes a UTF-8 file silently as mojibake
- [CHF-31](../../characterization/issues/31-help-method-file-lead-block.md): A method file takes the help block before its function line

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
  - Not yet: CH-CONFIG-01 to CH-CONFIG-06 pass on Sphinx 8.2 and later and are skipped on 8.0 and 8.1, where Sphinx prints a `ConfigError` in two lines without the crash report the snapshots hold (`charsnap.CRASH_REPORT`). No snapshot pins the two-line form.
- [ ] Commit 1 is the tooling alone: Python 3.11 and Sphinx 8.0 as the floor; Ruff's numpy convention; pyright in standard mode; import-linter in pre-commit and CI with the twelve contracts; the 100% gate; the wheel test; the shared test setup. It removes the 0.x modules, their tests, every TEMPORARY ignore of #377, and replaces the 0.x docs with the 1.0 docs skeleton, which builds the architecture page.
  - Not yet: import-linter runs 8 of the twelve contracts at commit 10. The other four name modules of later PRs (`command`, PR 13; the order inside `apidoc`, `api_check` and `quickstart`, PRs 14, 16 and 19) and wait in "What waits" of the [module-map notes](../module-map-notes.md). The rest of commit 1 is done.
- [x] Commits 2 to 10 follow the table of foundation commits in the module-map notes: `naming`; the four modules of layer 2; `model` and `filetype`; the `.m` parser, with tree-sitter and tree-sitter-matlab pinned exactly; the `.m` file type; `walk`; `resolution`; `index`; then `reporting`, `config`, `file_type_list` and `extension` with a first `setup()`.
  - The numbers are the table's. The branch also has `a047b0a` (`docs(specs)`, before the table's commit 2) and `a649b88` (`test(container)`, the fix of commit 3's CI on Windows and Python 3.16).
- [x] The wheel holds no module spec, and still holds the `.md` files of the skill folders when they arrive.
- [x] The modules below `reporting` and `config` import no Sphinx and no docutils, and are tested without a Sphinx application.
- [ ] The characterization harness arrives in commit 10 with CH-CONFIG-01 to CH-CONFIG-06, which pass.
  - Not yet: the six scenarios are skipped on Sphinx 8.0 and 8.1 (see the first criterion).
- [x] The made-up file type of the test suite is set up beside `.m` through `setup_with`, and a build with it indexes its files.
- [x] The config table has the rows of the core; the rows of `scmd apidoc` and of the API check come with PR 13 and PR 15.
- [x] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [x] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
  - The merge of PR 0's review (`ae5c1bf`) added rules to the specs of `naming`, `output_names`, `owned_files`, `walk`, `resolution` and `config`; the commits after it build them, and their review's findings are fixed (2026-12-19).
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [x] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
  - The combined coverage report of CI's Linux, Windows and macOS jobs is 100% line and branch at commit 10 (run 49313249496); a run on Linux alone misses only `owned_files.py` 252-268 (a file system that ignores case) and the Windows-only junction lines of `tests/test_walk.py`.
- [x] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [x] One test reads the docs, the skills and the tools' templates and fails on a `sphinx-build -b` or `sphinx-autobuild` command that names no doctree folder with `-d` (the spec's "Build commands"). It comes with this PR and covers what every later PR adds.
- [x] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [x] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- This is the one large PR, by decisions 4 and 8. Nothing in it can be seen end to end before commit 10.
- The line counts in every ticket are `big-update`'s for the matching code; the new code will be longer.
- Three open issues touch the parser and the index (CHF-10, CHF-11, CHF-19). Each spec states the pinned behaviour and a recommendation. Issues 23, 28, 67 and 68 follow MATLAB R2026b, as the maintainer decided on 2026-12-13; they change the snapshots of CH-HELP-05, CH-HELP-06, CH-CLASSIFY-01 and CH-CLASS-02. Issue 31 is `wontfix`.

## Comments

- 2026-12-13: work is on the branch `1.0-pr-01-foundation`, stacked on `big-update-try-2` (PR 0, #380, under review). Commit 1, the tooling: import-linter runs six of the twelve contracts. The other six name modules that do not exist yet, which import-linter refuses; they wait in "What waits" of the [module-map notes](../module-map-notes.md), each with the commit or PR that turns it on. Two of the six that run (tree-sitter and `subprocess`) run without their `ignore_imports` line until the module it names arrives.
- 2026-12-13: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/381, based on `big-update-try-2` until #380 merges. Before commit 2 the maintainer settled the parser's open issues: 23 and 28 follow MATLAB (`ready-for-agent`), 31 is `wontfix`, and 67 and 68, two more differences from MATLAB R2026b found in the same checks, follow MATLAB too. The parser spec and the scenario rows say so; the snapshots of CH-HELP-05, CH-HELP-06, CH-CLASSIFY-01 and CH-CLASS-02 change.
- 2026-12-14: commits 2 to 10 are on the branch. Issue 69 (`needs-triage`) was found in commit 5: the parser builds it as MATLAB does, and it waits for the maintainer. The oldest-dependencies job of CI tested Sphinx 8.2.3 until commit 10 fixed tox.
- 2026-12-18: the agent review of PR 0 (#380) changed what PR 1 must do. Each line below names a finding; its commit on `big-update-try-2` says "Finding <n>" in its message.
- Finding 8: `check_rows` in `tests/test_architecture.py` reports two rows with one id; the mutation row `duplicate-row-id` of `BROKEN` holds it. PR 1's copy of the test has the same gap and takes the change.
- Finding 1: the layers contract has `(filetype_pages)` in layer 12, and "Only the list of file types names a file type" has the exception `filetype_pages.* -> filetypes.**` with `unmatched_ignore_imports_alerting = "none"`. PR 1's `pyproject.toml` takes both; both pass with no page module.
- Finding 3: `output_names` escapes a group's name, and the root folder's `root`, when `tocfile` is that name, `-` and a number, and rule 7 treats a split page of a folder's own page (`index-2`) like the own page. PR 1 built `output_names`: it takes the rule and the table rows that output_names.md lists under Scenarios. `config` keeps its check of `matlab_apidoc_tocfile` as it is.
- Finding 4: `output_names` has rule 8, after rules 4 to 7: a segment longer than 180 characters keeps its first 160 (158 or 159 where an escape would be split) and gets `~~` and 16 hex digits of SHA-256, or all 64 where siblings would still be equal in lower case. PR 1 built `output_names`: it takes the rule, the two changed invariants and the table rows that output_names.md lists under Scenarios. The format is permanent after 1.0.0.
- Finding 5: a page writes a name with white space it would lose as a quoted reference, `"two  spaces/f.m"`, `""` for one `"`; identity is unchanged. PR 1 built three of the modules: `naming` takes `QUOTE`, `quote` and `read_quoted` with the two tables; `resolution` strips only outside the quotes and takes the list of quoted texts; `walk` leaves out a name with a control character (`mat.parse_error`), warns `mat.name_spacing` for a name with white space at its start or end, reads a quoted pattern in `normalize_pattern`, and takes the tests walk.md lists. `docs/reference/warnings.rst` gets a row for `mat.name_spacing`. The glossary has the term **Quoted reference**.
- Finding 6: `naming` has `written_reference(text, folder)`, the reference of a hand-written object without a file, with its table; `domain` (PR 4) and `external` (PR 12) call it in place of `with_file` on a text with `/`. PR 1 built `naming`: it takes the function and the table.
- Finding 9: PR 0's docs build does not read this page, so the architecture page says only that GitHub renders the diagram. PR 1 already has the page in the toctree and `myst_parser`, `sphinxcontrib.mermaid` and `myst_fence_as_directive` in `docs/conf.py`; what it adds is the sentence "the docs build renders it with `sphinxcontrib-mermaid` and `myst-parser`" back on the architecture page, and the strict docs build shows the page.
- Finding 5, second round: white space is every character for which `str.isspace` is true, and `quote` also quotes a text with any white space other than U+0020 (U+00A0, U+3000). PR 1 takes the rule in `naming`, in the `mat.name_spacing` test of `walk` and in the list of `resolution`, with the rows the three specs add.
- Finding 5, design check of the second round: `naming` defines a line break as `str.splitlines` does. `walk` gets `split_patterns`, which splits a list at commas and line breaks outside double quotes, for `api_check.builder` and `scmd quickstart`; PR 1 takes it with its table. The walk's tests with a tab and a line break in a name run on Linux and macOS only, since Windows refuses U+0001 to U+001F in a name; the rows with U+2028 and U+2000 run everywhere.
- Finding 2, third round: `output_names.ref_addresses` and `name_addresses` take `suffix` (the builder's `out_suffix`), which the sibling rules use, and return addresses without a suffix; `address_uri(address, *, link_suffix)` is `quote(address) + link_suffix`; rule 5 escapes the first character of a folder name without a `.`. PR 1's `output_names` has `.html` fixed in both functions and in `address_uri`; it takes the changes and the table rows that output_names.md names. `config.runs_of` makes a build an HTML run when `out_suffix` is `.html` or equals `html_file_suffix`; PR 1's `config.runs_of` tests `out_suffix == ".html"` and takes the change.
- Finding 2, fourth round: `config.runs_of` tests the class's `out_suffix` (`type(builder).out_suffix == ".html"`) and keeps the `epub` name rule, with the table config.md names. The rest of the fourth round's changes are in modules of later PRs (`domain`, `html_output`).
- Finding 5, fourth round: on Windows, `walk` leaves out a name that ends in `.` or a space with `mat.parse_error`, before it opens or walks into it, and prunes such a folder (`os.walk` may ask for its type first, which is harmless); the tests walk.md names run on Windows only and make the names with extended paths. `docs/reference/warnings.rst` gets the message.
- Finding 2, fifth round: escape rule 2 of `output_names` tests the last segment of a stable address alone and with the address suffix after it (`nu` with the suffix `l` is `~6Eu`; `NUL` is `~4EUL` with every suffix), with the rows output_names.md names (fifth and sixth rounds).
- Finding 2, sixth round, from the design check after it: `owned_files` gets `is_link(status)`, the package's one test for a symbolic link or a Windows junction (`st_reparse_tag`), and `remove_empty_folders(folder, *, root, dry_run)`; `remove_owned` removes nothing reached through a link, and no link. PR 1's `walk.py` has the test as the private `_is_link`; it moves to `owned_files.is_link`, and walk.md's Imports line names `owned_files`. The tests owned_files.md names go with it.
- The merge of PR 0 into PR 1: PR 1 forked from PR 0 at `4570a31`, and the review rewrote parts of specs that PR 1 had corrected too. A trial merge of `big-update-try-2` into `1.0-pr-01-foundation` (`git merge-tree`) conflicts in 13 files: this ticket, `open-points.md`, `GLOSSARY.md`, `docs/developer-guide/architecture.md`, `pyproject.toml`, `tests/test_architecture.py`, and the specs `config.md`, `naming.md`, `objects.md`, `output_names.md`, `owned_files.md`, `resolution.md` and `walk.md`. Each is resolved the same way: the reviewed rules of PR 0 stand, and PR 1's own corrections are applied again on top, each checked against PR 1's code. `tests/test_architecture.py` takes both sides: PR 0's duplicate-id check and mutation row, and PR 1's check 4.
- Eighth round: `owned_files.remove_owned` also skips a path that is itself a link (a file symbolic link to a marked file), and `is_link`'s text leaves `walk` to follow a link inside the root as walk.md says; only a walk that removes prunes every link.
- Ninth round: `owned_files.remove_owned` does not stat a path of `keep` that is a link or has a link between `root` and it (it matches nothing), and its invariant says `root` itself may be a link.
- 2026-12-19: PR 0 (#380) merged into `1.0-rc`; merged into this branch as `ae5c1bf` (from `ticket-01-done`). Follow-up commits make the code meet the reviewed specs: `naming` (quoted references, `written_reference`), `config` (`runs_of` reads the builder class), `owned_files` (`is_link`, `remove_empty_folders`, nothing removed through a link, a `..` path read as given), `resolution` (quoted texts), `output_names` (the address suffix, rule 8, the case rule before the folder rule, a page number is 2 or more), `walk` (quoted patterns, `split_patterns`, refused names, `mat.name_spacing`). A name made only of escapes can still give two folders one address; `output_names.md`'s invariant states it as a condition.
