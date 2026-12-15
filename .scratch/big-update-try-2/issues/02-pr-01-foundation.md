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
  - Not yet: import-linter runs 8 of the twelve contracts at commit 10. The other four name modules of later PRs (`command`, PR 13; the order inside `apidoc`, `api_check` and `quickstart`, PRs 14, 16 and 19) and wait in section 5 of the architecture page ("What waits"). The rest of commit 1 is done.
- [x] Commits 2 to 10 follow the map's table: `naming`; the four modules of layer 2; `model` and `filetype`; the `.m` parser, with tree-sitter and tree-sitter-matlab pinned exactly; the `.m` file type; `walk`; `resolution`; `index`; then `reporting`, `config`, `file_type_list` and `extension` with a first `setup()`.
  - The numbers are the map's. The branch also has `a047b0a` (`docs(specs)`, before the map's commit 2) and `a649b88` (`test(container)`, the fix of commit 3's CI on Windows and Python 3.16).
- [x] The wheel holds no module spec, and still holds the `.md` files of the skill folders when they arrive.
- [x] The modules below `reporting` and `config` import no Sphinx and no docutils, and are tested without a Sphinx application.
- [ ] The characterization harness arrives in commit 10 with CH-CONFIG-01 to CH-CONFIG-06, which pass.
  - Not yet: the six scenarios are skipped on Sphinx 8.0 and 8.1 (see the first criterion).
- [x] The made-up file type of the test suite is set up beside `.m` through `setup_with`, and a build with it indexes its files.
- [x] The config table has the rows of the core; the rows of `scmd apidoc` and of the API check come with PR 13 and PR 15.
- [x] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [x] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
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

- 2026-12-13: work is on the branch `1.0-pr-01-foundation`, stacked on `big-update-try-2` (PR 0, #380, under review). Commit 1, the tooling: import-linter runs six of the twelve contracts. The other six name modules that do not exist yet, which import-linter refuses; they wait in section 5 of the architecture page ("What waits"), each with the commit or PR that turns it on. Two of the six that run (tree-sitter and `subprocess`) run without their `ignore_imports` line until the module it names arrives.
- 2026-12-13: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/381, based on `big-update-try-2` until #380 merges. Before commit 2 the maintainer settled the parser's open issues: 23 and 28 follow MATLAB (`ready-for-agent`), 31 is `wontfix`, and 67 and 68, two more differences from MATLAB R2026b found in the same checks, follow MATLAB too. The parser spec and the scenario rows say so; the snapshots of CH-HELP-05, CH-HELP-06, CH-CLASSIFY-01 and CH-CLASS-02 change.
- 2026-12-14: commits 2 to 10 are on the branch. Issue 69 (`needs-triage`) was found in commit 5: the parser builds it as MATLAB does, and it waits for the maintainer. The oldest-dependencies job of CI tested Sphinx 8.2.3 until commit 10 fixed tox.
