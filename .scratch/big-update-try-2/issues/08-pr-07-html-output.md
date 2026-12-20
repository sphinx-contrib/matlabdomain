# 08: PR 7: Stable addresses, chooser pages and the inventory

**What to build:** An HTML build gives every described object a stable address, writes a chooser page for a MATLAB name that several objects have, points the inventory and the "¶" links to these addresses, and serves an old page address through a small script. It writes a page again when what it links to moved, and removes the HTML of an API page whose source is gone. It never writes over a file it did not write.

Blocked by: 07 (PR 6).

Status: done

**Modules and their specs:** [`html_output`](../../../sphinxcontrib/matlab/html_output.md).

**Estimated package lines:** 730.

**Characterization scenarios it brings over and makes pass:** CH-NAMES-10; CH-REFS-03; CH-ANCHORS-04, 05, 06; CH-FAULT-03, 04.

**Wiring:** `extension.setup_with` connects the six callbacks.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-32](../../characterization/issues/32-incr-stale-stable-addresses.md): Turning matlab_stable_urls off leaves the old stable-address files in the output

**Ready issues of other PRs that it has a part in, or first shows:**

- [E2E-F1](../../characterization/issues/E2E-F1-shadowed-name-without-chooser-silent.md): With chooser pages on, a name of several objects without a chooser page stays text silently
- [CHF-25](../../characterization/issues/25-fault-empty-file-kind.md): mat.empty_code_file says "documented as a script" while autofunction documents a function

**Kept as pinned (`wontfix`):**

- [CHF-21](../../characterization/issues/21-anchors-non-ascii-encoding.md): Non-ASCII folder names are encoded three different ways

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The files this module writes or removes equal those of a clean build, byte for byte, with the same builder and settings; the HTML of a removed page that is no API page is Sphinx's and is not counted (fifth round). After a change of builder or of `html_file_suffix` in one output folder, the files with the marker equal a clean build's, and Sphinx's own files are not counted (finding 2 of the agent review of #380, third round).
- [ ] A file in the way of a file the build would write is an error, and nothing is written over.
- [ ] With `matlab_stable_urls` off, an HTML build removes every file an earlier build wrote for the stable addresses.
- [ ] A `singlehtml` build writes no stable address and removes those of an earlier build, as a build with `matlab_stable_urls` off does; the user docs of `matlab_stable_urls` say that only `html` and `dirhtml` write them (finding 2 of the agent review of #380).
- [ ] With `html_file_suffix = ".htm"` the stable addresses end in `.htm`, and with `html_link_suffix = ""` the links, the inventory and the script's redirect use no suffix; a build that changes the suffix removes the address files of the old one. The user docs of `matlab_stable_urls` say that the addresses follow both settings (finding 2 of the agent review of #380, third round).
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-20: until this PR, moving a description does not make Sphinx write the pages that link to it, so after a description moved to another page the links to it on the pages that Sphinx does not otherwise write again lead to the old page (finding 1 of the second pass of the first review of #386). The user guide says so under "What is read again", with the advice to build with `-E` or `-a`; this PR, which calls `pages_to_write`, takes that paragraph out.
- 2026-12-20: work is on the branch `1.0-pr-07-html-output`, stacked on `1.0-pr-06-documenters` (PR 6, #388, under review). [lessons.md](../loop/lessons.md) gets the lessons of PR 5 (#387), whose threads came after PR 6 started, and of PR 6 (#388).
- 2026-12-20: draft PR https://github.com/sphinx-contrib/matlabdomain/pull/389, based on `1.0-pr-06-documenters` until #388 merges.
- 2026-12-20: the paragraph "What is read again" of the user guide no longer advises `-E` or `-a` after moving a description: `updated` calls `pages_to_write`, and a page that links to a moved object is written again (`test_a_page_that_links_is_written_again_when_its_target_moves`).
- 2026-12-20: found on the way, in PR 4's `domain`: a link to a chooser page had no title, where CH-ANCHORS-04 pins the MATLAB name. `domain._ambiguous` gives it the name, with the rows of `test_a_shared_name_links_to_its_chooser_page`; `domain.md` says it.
- Moved out of `html_output.md` by its rewrite for readers, verbatim (history of `big-update` and of the agent review of #380):
  - "On `big-update` this module imported the modules of `scmd apidoc` for both and was called by the domain; both edges are gone."
  - "It is kept by this one result and not by the module; `big-update` kept it in attributes of the builder and of the domain."
  - "`<path>` is the absolute path with `/`; `big-update` printed it as Python writes a text, with `\\` on Windows."
  - "On `big-update` only `mat/choosers.json` was removed, and a site copied from the folder served the old redirect files."
  - The rounds of the agent review of #380 that each rule of "Ownership" and of the test list came from: the check at `updated` with `os.lstat` alone (ninth round); a junction named as a file of the build (tenth round); the empty folder `SCALE.M.HTM/` and the EPUB build after an HTML build (fifth round); a junction and a symbolic link below `mat/` (sixth round); a link at `mat/ref/<folder>` (eighth and ninth rounds); a symbolic link `404.html` and `_static/` as a link (ninth round); the suffixes and the 21-byte suffix (finding 2, third round); `html_link_suffix = "/"`, the folder `SCALE.M.HTM/` in a second build on Sphinx 8.0 (fourth round).
- 2026-12-20: the review in a fresh session before the push found five faults, each fixed with a test that fails without it (113fa72): a page that only describes objects kept an old "¶" link when another object took its MATLAB name; a `mat_urls.js` of `html_static_path` replaced the script without an error; a file where a folder goes was no error; the writes did not pass the marker; a state file that is no JSON stayed without stable addresses. The spec rewrite measured worse by one question (evaluation in `rewrites/pr-07/html_output/`). The PR description opens with the 20-minute path; the agent review is asked for once CI is green.
- 2026-12-20: merged into `1.0-rc` as 5fb4e68: https://github.com/sphinx-contrib/matlabdomain/pull/389. Its agent review had three findings, all closed; the case twins of the first went into ADR 0005.
