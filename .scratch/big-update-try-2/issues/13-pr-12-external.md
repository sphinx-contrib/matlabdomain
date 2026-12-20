# 13: PR 12: Links into other projects

**What to build:** A `mat` role whose name no described object of the project has is looked up in the inventories that intersphinx loaded, by the same lookup order as in the project, and links to the other project's object or chooser page. `lib:name` and the `:external:` roles name one inventory. Names that match `matlab_external_names` stay quiet under `-n`.

Blocked by: 05 (PR 4), 10 (PR 9). In the series it follows PR 11, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`external`](../../../sphinxcontrib/matlab/external.md).

**Estimated package lines:** 230.

**Characterization scenarios it brings over and makes pass:** CH-REFS-05, 06, 07, 08.

**Wiring:** `extension.setup_with` connects the two `missing-reference` callbacks and adds the post-transform.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-13](../../characterization/issues/13-refs-folder-without-slash-intersphinx.md): :mat:folder: without a trailing slash resolves locally but not through intersphinx
- [CHF-14](../../characterization/issues/14-refs-intersphinx-link-classes.md): Intersphinx links without their own text lose the xref classes
- [E2E-F8](../../characterization/issues/E2E-F8-external-shadowed-name-silent.md): An :external: role to a shadowed name without a chooser entry is silent text
- [G4-u](../../characterization/issues/G4-u-external-namespace-list-ignores-rules.md): Another project's mat.ambiguous for a namespace lists folders that are not that namespace

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] A lookup in an inventory gives what `resolution.resolve` gives on the same rows; one test compares them.
- [ ] Inventories of a 0.x project and of a 1.0 project are both read.
- [ ] The core is complete with this PR: 104 scenarios pass.
- [ ] An inventory item whose name does not parse gets its reference from `naming.written_reference`, and one that gives `None` too (`a//b`) is left out, with no exception (finding 6 of the agent review of #380).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-20: PR 9 (ticket 10) brought over CH-CLASS-01, 04 and 07, whose snapshots pin a `ref.class` warning under `-n` for the `Bases:` line's role to `handle`, `int32` and `matlab.mixin.Copyable`: `matlab_external_names` is checked but not used until `keep_quiet` arrives here. This PR takes those warnings out of the three snapshots, removes the note in their rows of `class_documenters.md`, and the sentence "does not use it yet" from `matlab_external_names` in `docs/reference/configuration.rst`.
- 2026-12-20: CH-REFS-05 moves here from PR 10 (ticket 11). It pins that under `-n` a name that matches `matlab_external_names` gives no warning, which is `external.keep_quiet`; `external.md` lists the scenario in its own Scenarios table. Built in PR 10, its `nitpicky` and `external-names` cases warned for `double`, `containers.Map`, `matlab.mixin.Copyable`, `sltest.run` and `mylib.Widget`. The fixture `refs-basic`, with `missing.rst`, is on the branch from PR 10; the test is on `big-update-characterize`, `test_ch_refs.py`, where `DEFAULT_EXTERNAL_NAMES` is now the default of the row `matlab_external_names` of `config.table`.
- 2026-12-20: work is on the branch `1.0-pr-12-external`, stacked on `1.0-pr-11-mlapp` (PR 11, #394, whose user pass of the first round had three findings and whose contract pass was running). [lessons.md](../loop/lessons.md) gets the lessons of the first round of PR 10 (#393), which PR 11 started too early to take, and of the user pass of PR 11.
- Moved out of `external.md` by its rewrite for readers, verbatim (history of `big-update`):
  - "On `big-update` every folder whose last names start with `+` counted." (of the namespace name of a folder in an inventory)
  - "On `big-update` the name was looked up as written among the items of the role's types, then by shown name, with rules of its own." (of the lookup)
  - "The classes of the second row are new (CHF-14, ready): on `big-update` such a link was a bare `literal`, unlike a local link of the same role." (of what a link shows)
  - "On `big-update` the labels of the first row also had `<inventory>:` when more than one inventory was searched. `resolution.advice` words the whole message from the candidates' references, so they have none here; a reference alone finds the object, since only one inventory has it." (of the `mat.ambiguous` warning)
- 2026-12-20: what the build showed against the spec, each corrected in `external.md`:
  - The only folder of a namespace has the namespace's name as its shown name in an inventory (`domain._shown_name`), so "the shown name is `-`" did not single out folders: a link to a folder shows the role's text whatever its shown name, as a local link does (d7350c9).
  - The hint of `resolution.advice` for the folders of a namespace offers `mat:namespace`, `mat:autonamespace` and `:mat:namespace:`, which reach only a namespace of this project. When the inventory has no namespace object of the name, the hint is `use a path reference for one folder`; CH-REFS-07 takes that hint (d7350c9).
  - `keep_quiet` reads a quoted name as a role does, and the suffix form is not looked up after a `lib:` prefix either (d7350c9).
  - `output_names.is_name_address` took the object of a file in a folder `mat/name/` of the other project for a chooser item; an address is a name address when `/mat/name/` comes before any `/mat/ref/` (f31c905, with `output_names.md`).
  - With `keep_quiet` connected, a quiet node never reaches `warn-missing-reference`, so `domain.excluded_target` no longer answers it (3608925, with `domain.md`).
  - CH-CLASS-01, 04 and 07 lost their `ref.class` warnings for `handle`, `int32` and `matlab.mixin.Copyable`, the notes in their rows of `class_documenters.md` are gone, and `matlab_external_names` in `docs/reference/configuration.rst` says what it does (b053703, df97e3c). The fixture `refs-intersphinx/consumer/index.rst` is wrapped for doc8, so its line numbers differ from `big-update-characterize`.
- 2026-12-20: the review in a fresh session before the review was asked for found seven faults, each fixed with a test: the folder link and the hint above, the chooser item of a folder `mat/name/`, the quoted name, a two-inventory warning that quoted the text before cleaning, two tests that passed with the kept tables or the suffix check removed, and four sentences of the user docs (a wrong role finds nothing in another project, a 0.x item shows its text with `()`, `~` shortens nothing for a 1.0 item, intersphinx warns without `-n` too) (f31c905, d7350c9, e689687).
- 2026-12-20: the rewrite of `external.md`: the six open questions went through three rounds of approval; the question on what a link shows was not approved (its key point said a folder's shown name is `-`) and is left out, so five open questions and three sealed ones were measured (`rewrites/pr-12/external/`). Q4 (c) was corrected to the folder hint before the grading. The sentence on the address of a local inventory was made exact after the grading, where two of three readers of each page misread it.
- 2026-12-20: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/395, from `1.0-pr-12-external` into `1.0-pr-11-mlapp`. Its description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-20: merged into `1.0-rc` as dc1e912: https://github.com/sphinx-contrib/matlabdomain/pull/395. Its agent review had two findings in the first round, both closed in the second.
