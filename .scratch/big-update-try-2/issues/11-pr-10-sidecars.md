# 11: PR 10: Sidecar docs

**What to build:** `mat:autosidecar` renders a reST or Markdown file that sits beside the code into a page, with a title, a section and a link target, and with warnings that name the sidecar doc's own file and line. Sidecar docs are kept out of Sphinx's own documents. MyST is needed only by a project that has Markdown sidecar docs.

Blocked by: 06 (PR 5), 10 (PR 9). In the series it follows PR 9, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

**Modules and their specs:** [`sidecars`](../../../sphinxcontrib/matlab/sidecars.md).

**Estimated package lines:** 480.

**Characterization scenarios it brings over and makes pass:** CH-SIDECAR-01 to 07; CH-REFS-01, 02; CH-ANCHORS-01, 02, 03, 07; CH-INCR-01 to 06. CH-REFS-05 moved to PR 12 (Comments).

**Wiring:** `extension.setup_with` adds the directive and connects the exclusion and the heading slugs.

**Upstream issues it closes:**

- #147: Why is `parallel_read_safe` False? The extension is safe to read and write in parallel, and the `-j` scenario gives the output of a serial build.
- #282: Use pickled environments to optimize build time. The index is kept between builds, and only the pages that used a changed file are read again.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-33](../../characterization/issues/33-incr-sidecar-conf-warning.md): "is not a sidecar doc (see matlab_src_sidecar_suffixes)" when a conf.py is the cause
- [CHF-34](../../characterization/issues/34-incr-autosidecar-page-not-reread.md): Adding a .m file does not re-read a page with a hand-written mat:autosidecar
- [E2E-F5](../../characterization/issues/E2E-F5-included-file-reported-at-sidecar.md): A broken link or missing image in an included file is reported with the sidecar's path
- [E2E-F6](../../characterization/issues/E2E-F6-conf-py-does-not-reread-autosidecar.md): Adding a conf.py to a folder does not re-read a page with a hand-written mat:autosidecar
- [LOC-1](../../characterization/issues/LOC-1-rst-include-in-sidecar-wrong-line.md): Warnings in and after .. include:: in an .rst sidecar doc are reported at the wrong place
- [LOC-2](../../characterization/issues/LOC-2-eval-rst-include-in-md-wrong-line.md): Warnings from .. include:: inside {eval-rst} in a Markdown sidecar doc are reported at the wrong place
- [LOC-3](../../characterization/issues/LOC-3-myst-include-names-sidecar.md): A MyST warning in an {include}d Markdown file names the sidecar doc

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-17](../../characterization/issues/17-refs-sidecar-role-text-style.md): :mat:sidecar: renders its default title as inline and explicit text as literal
- [CHF-32](../../characterization/issues/32-incr-stale-stable-addresses.md): Turning matlab_stable_urls off leaves the old stable-address files in the output

**Kept as pinned (`wontfix`):**

- [CHF-21](../../characterization/issues/21-anchors-non-ascii-encoding.md): Non-ASCII folder names are encoded three different ways
- [CHF-35](../../characterization/issues/35-sidecar-rst-missing-link-silent.md): A reST link to a missing file in a sidecar doc is silent, even under -n

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] Importing the module does not import `myst_parser`.
- [ ] The exclusion adds the same patterns in the same order for the same files, so an unchanged project does not make Sphinx read every page again.
- [ ] The incremental and `-j` scenarios pass here, because their fixture has a sidecar page. 91 scenarios pass in all (92 less CH-REFS-05).
- [ ] A test that builds with `-j 2` asserts that `sphinx.util.parallel.parallel_available` is true on Linux and macOS. Sphinx builds `-j` serially on Windows, so the merge of worker data is tested on Linux and macOS only, and the Windows job shows that the same test passes serially.
- [ ] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [ ] `mat:autosidecar:: " notes/intro.md"` renders the sidecar doc ` notes/intro.md` and not `notes/intro.md` (finding 5 of the agent review of #380).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-20: work is on the branch `1.0-pr-10-sidecars`, stacked on `1.0-pr-09-folder-documenters` (PR 9, #391, whose agent review is closed). [lessons.md](../loop/lessons.md) gets the lessons of PR 7 (#389), which PR 8 did not take in, and of PR 9.
- 2026-12-20: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/393, from `1.0-pr-10-sidecars` into `1.0-pr-09-folder-documenters`.
- What the build showed against the plan:
  - CH-REFS-05 is `external`'s: its `-n` cases pin that names matching `matlab_external_names` give no warning, which `external.keep_quiet` does (`external.md`, Scenarios). Built here they warn. It moves to PR 12 (ticket 13), so 91 scenarios pass here and 104 still pass with PR 12.
  - CH-REFS-01 and CH-ANCHORS-01, 02, 03 and 07 document an app, which needs the `.mlapp` file type of PR 11. They are brought over without the app; ticket 12 says what PR 11 puts back.
  - CHF-32 is resolved by PR 7's `html_output`: CH-INCR-04 now asserts that an incremental build with `matlab_stable_urls` off equals a clean one. Sphinx keeps the old `.buildinfo` as `.buildinfo.bak` from some release on; the scenario leaves that file out of the comparison.
  - The scenarios hold on the oldest dependencies too (Sphinx 8.0, myst-parser 4.0): the harness gives the toctree warning of Sphinx 8.0 and 8.1 its later subtype, and the `em` annotation of Sphinx before 9.0 the later `span`; CH-SIDECAR-07 reads myst-parser 4's `refid` of a missing link as `refuri`; CH-SIDECAR-05 is skipped before myst-parser 5.2, whose line in a file included with `{include}` is one too high (MyST #1165). For `{eval-rst}`, the renderer itself gives the block its own lines on every release (LOC-2).
  - The `markdown` extra (`myst-parser>=4,<6`) is added to `pyproject.toml`, which the error for `.md` without MyST names; the pyright hooks get myst-parser to check the renderer.
- Moved out of `sidecars.md` by its rewrite for readers, verbatim (history of `big-update`):
  - "On `big-update` the directive noted a dependency on the path it did not find, which missed a sidecar doc that stopped being one." (of the lookup that `mat:autosidecar` notes)
  - "On `big-update` they were kept per page in a part of the domain's data of their own." (of the missing targets)
  - "On `big-update` each was reported at a later line of the sidecar doc." (of the warnings in an `{eval-rst}` block, a file it includes, and a file included with `{include}`)
  - "On `big-update` the domain's `process_doc` did this; `domain.md` no longer has it there." (of `merge_slugs`)
  - "The second row is new (CHF-33, ready): on `big-update` the first text was given, which names the wrong setting. The issue gives no text; this one is proposed."
  - "The warning for a file that cannot be read had no location on `big-update` (CHF-22, ready)."
- 2026-12-20: the review in a fresh session before the review was asked for found two faults, each fixed with a test that fails without it (7c3cd6a): a fragment link to a heading of a Markdown sidecar doc went to another sidecar doc of the page with a heading of the same name, and a project root linked into the Sphinx source folder got no exclude pattern. It also asked for a build after an edit of a sidecar doc, under `-n -W`, and for the tests of paths to run from the build's folder (lessons of PR 4 and PR 5); both are in `test_sidecars.py`.
- 2026-12-20: the rewrite of `sidecars.md` measured no clear change on the open questions and one tenth worse on the sealed ones; the page grew with the facts that the review and the audit added (`rewrites/pr-10/sidecars/evaluation.md`). All six open questions were approved in the first round.
- 2026-12-20: merged into `1.0-rc` as 27876e6: https://github.com/sphinx-contrib/matlabdomain/pull/393. Its agent review had nine findings over three rounds, all closed.
