# 12: PR 11: The `.mlapp` file type

**What to build:** A MATLAB app is documented like any other file: `mat:application`, `mat:autoapplication` and `:mat:app:` exist, an app is in listings and in the inventory, and an app beside a function of the same name does not hide it. The PR adds one module and one line in the list of file types, and changes no other module.

Blocked by: 10 (PR 9). In the series it follows PR 10, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`filetypes.mlapp`](../../../sphinxcontrib/matlab/filetypes/mlapp.md).

**Estimated package lines:** 100.

**Characterization scenarios it brings over and makes pass:** CH-FTYPE-01 to 06; CH-NAMES-08; CH-FAULT-01; CH-REFS-09.

**Wiring:** `file_type_list.file_types()` gets its second file type. Nothing else changes: the app has no page part, because the core's documenter of plain files renders it.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-12](../../characterization/issues/12-refs-role-any-kind-fallback.md): A role that finds nothing of its own kind links an object of any kind
- [FT1-R8](../../characterization/issues/FT1-R8-new-type-gets-m-behaviour.md): A file type other than .m gets .m behaviour: naming, kind directives, unknown files
- [FT1-R9](../../characterization/issues/FT1-R9-autoclass-of-function-crashes.md): mat:autoclass of a function with "See also" and auto-linking stops the build
- [FT1-R10](../../characterization/issues/FT1-R10-folder-page-drops-same-name-files.md): A folder page lists one of several files with the same name, without a warning
- [CHF-26](../../characterization/issues/26-fault-nul-byte-escape.md): A NUL byte in help text acts as a reST escape

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The diff outside the file type's own module, its spec, its tests and its docs is one line of code.
- [ ] A file that is no zip container has no classification and gives one `mat.parse_error` with its location.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

**Notes:**

- This PR is the proof of decision 18: a file type is an add.

## Comments

- 2026-12-20: PR 10 (ticket 11) brought over CH-REFS-01 and CH-ANCHORS-01, 02, 03 and 07 without their app, since `.mlapp` is not a file type before this PR: the fixture `anchors` lost `src/tools/Application.mlapp`, the `mat:autoapplication` line of `index.rst` and its `:mat:app:` role, and `refs-basic` lost the `mat:autoapplication` line of `api.rst` and the `app:` item of `roles.rst` (on `big-update-characterize` its test copies the app in from `tests/test_data/Application.mlapp`). This PR puts them back from `big-update-characterize`, with the app's items in the snapshots of those five scenarios and their notes in `tests/characterization/test_ch_refs.py` and `test_ch_anchors.py` taken out.
- 2026-12-20: work is on the branch `1.0-pr-11-mlapp`, stacked on `1.0-pr-10-sidecars` (PR 10, #393, whose first round of the agent review was running with no thread yet). [lessons.md](../loop/lessons.md) gets no line from it.
- 2026-12-20: moved out of `filetypes/mlapp.md` by its rewrite for readers, verbatim (history of `big-update`):
  - "On `big-update` every `.mlapp` file was an app without being opened, so `scmd quickstart` counted a file that is no zip container as an app and said nothing (CHF-45, ready)."
  - "On `big-update` the core named every file by the `.m` rule for a function file, so `@Cls/Panel.mlapp` was `Cls.Panel`, the name of a method, though nothing made it one. Outside class folders the names are the same as there."
  - Of the messages of the table of reasons under "Errors and warnings": "On `big-update` these read `cannot be parsed (BadZipFile: File is not a zip file)`, `(KeyError: "There is no item named ...")` and `(ContainerFileError: ...)`, and had no location. With CHF-22 (ready) they are in words and name the file."
- 2026-12-20: CH-FAULT-01 builds the corpus `tests/test_data` of `big-update-characterize`, which is now the fixture `tests/characterization/projects/test_data`; CH-NAMES-08 uses `projects/roots/test_apidoc_basics`, and the apps of CH-FTYPE-01 to 06 and of `refs-basic` and `refs-autolink` are copies of the corpus's `Application.mlapp`, written at run time. CH-FAULT-01 has five warnings, not four: the parser of PR 1 finds a syntax error in `f_inputargs_error.m`, and `ClassWithErrors.m`, which reads as a script, is documented as a class.
- 2026-12-20: the review in a fresh session before the review was asked for found one fault, fixed (a294390): the user guide said that an app whose details cannot be read warns when its page is written; it warns in every build while a page documents it. It also found that CH-NAMES-08 documents no app, so the spec no longer names it among the scenarios of an app. The approver of the rewrite's questions found that `parse` said it raises for a file that cannot be read; only a file that cannot be found or opened raises, a failure while reading is a warning, and the docstring and the spec say so now.
- 2026-12-20: the rewrite of `filetypes/mlapp.md`: the questions were approved in the second round; no clear change on the open and on the sealed questions (`rewrites/pr-11/mlapp/`).
- 2026-12-20: the PR description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-20: merged into `1.0-rc` as a44302d: https://github.com/sphinx-contrib/matlabdomain/pull/394. Its agent review had four findings in the two passes of the first round, all closed.
