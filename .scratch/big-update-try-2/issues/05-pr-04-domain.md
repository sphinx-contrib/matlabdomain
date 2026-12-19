# 05: PR 4: The domain `mat`: directives and roles written by hand

**What to build:** A page can describe a function, a class and its members, a folder and a namespace with hand-written directives, link to them by MATLAB name or by path reference, and list folders and namespaces in the folder index. An ambiguous name warns with advice; a build reads again only the pages whose files changed.

Blocked by: 03 (PR 2), 04 (PR 3). In the series it follows PR 3, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: ready-for-agent

**Modules and their specs:** [`domain`](../../../sphinxcontrib/matlab/domain.md).

**Estimated package lines:** 850.

**Characterization scenarios it brings over and makes pass:** none.

**Wiring:** `extension.setup_with` adds the domain and connects its four callbacks.

**Upstream issues it closes:** none.

**Leaves red:** Nothing.

**Ready issues it resolves:**

- [CHF-05](../../characterization/issues/05-config-excluded-file-warning.md): A role to an excluded file warns like a role to a typo
- [CHF-08](../../characterization/issues/08-names-uncallable-root-signature.md): The signature of an uncallable file at the root splits at the dot of .m
- [CHF-09](../../characterization/issues/09-names-relative-path-references.md): Relative path references lose a leading dot
- [CHF-71](../../characterization/issues/71-refs-leading-dot-suffix-form.md): A reference with a leading dot resolves by name suffix; it becomes an error with advice (decided 2026-12-14)
- [CHF-12](../../characterization/issues/12-refs-role-any-kind-fallback.md): A role that finds nothing of its own kind links an object of any kind
- [CHF-16](../../characterization/issues/16-refs-ambiguous-advice-namespace-documented.md): mat.ambiguous advises mat:namespace when the namespace is already documented
- [CHF-17](../../characterization/issues/17-refs-sidecar-role-text-style.md): :mat:sidecar: renders its default title as inline and explicit text as literal
- [CHF-20](../../characterization/issues/20-anchors-private-help-and-any-role.md): A private file's own name links to the public file, and :any: ignores the current folder
- [CHF-36](../../characterization/issues/36-nspace-ambiguous-folder-still-documented.md): mat:folder of an ambiguous namespace name documents a folder that does not exist
- [CHF-37](../../characterization/issues/37-nspace-duplicate-index-entries.md): A namespace and its only folder get the same index entry
- [E2E-F1](../../characterization/issues/E2E-F1-shadowed-name-without-chooser-silent.md): With chooser pages on, a name of several objects without a chooser page stays text silently
- [E2E-F7](../../characterization/issues/E2E-F7-ambiguous-advice-namespace-role.md): mat.ambiguous advises :mat:namespace: when that role was written

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-04](../../characterization/issues/04-config-no-root-advice.md): Without a project root, mat.not_found does not mention matlab_src_code_project_root
- [CHF-18](../../characterization/issues/18-anchors-duplicate-on-one-page.md): An object described twice on one page gives no mat.duplicate
- [CHF-22](../../characterization/issues/22-warnings-without-location.md): Several warnings name no file or line
- [CHF-34](../../characterization/issues/34-incr-autosidecar-page-not-reread.md): Adding a .m file does not re-read a page with a hand-written mat:autosidecar

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-19](../../characterization/issues/19-anchors-method-and-file-share-reference.md): A method and a file can share one path reference

**Acceptance criteria:**

- [ ] Every object type of the file types gets its directive and its role without a line in this module that names it.
- [ ] The stored index is reused in the next build, and the index stage's warnings are reported in every build.
- [ ] Three real builds with a counting file type: a file that no page renders changes before the second, which reads no page and writes none, so Sphinx saves no environment; the third build classifies that file again, and its pages equal a clean build's (finding 7 of the agent review of #380).
- [ ] Parse warnings and `mat.duplicate` are reported once in every build, also with `-j 2` and for a page that was not read again.
- [ ] A test that builds with `-j 2` asserts that `sphinx.util.parallel.parallel_available` is true on Linux and macOS. Sphinx builds `-j` serially on Windows, so the merge of worker data is tested on Linux and macOS only, and the Windows job shows that the same test passes serially.
- [ ] The data version starts above the last one `big-update` used.
- [ ] `writes_stable_addresses` is true for the builders named `html` and `dirhtml` only, not for `singlehtml`, the help builders (`applehelp`, `devhelp`, `htmlhelp`, `qthelp`), EPUB, LaTeX or a subclass of the `html` builder under another name; it is true for `html` with `html_file_suffix = ".htm"`, and a link to a chooser page then ends in the builder's `link_suffix`, and an ambiguous name in a `singlehtml` build stays text without a warning (finding 2 of the agent review of #380).
- [ ] A hand-written signature that finds nothing gets its reference from `naming.written_reference`: `tools/written` is described with no MATLAB name, `Manual` and `nmpkg.sub.written` with their names, and `a//b` warns `mat.directive` and describes nothing (finding 6 of the agent review of #380).
- [ ] A quoted reference keeps its white space in a role (also after `~` and as `Text <"...">`), a directive's signature, a folder argument and `:reference:`: `"two  sp/g2.m"`, `" lead/f.m"` and `two sp/g2.m` in quotes with U+00A0 for its space each link to or describe their own file beside `two sp/g2.m` and `lead/f.m`. The role reads the quotes in `process_link`, before `XRefRole` squeezes the white space (finding 5 of the agent review of #380).
- [ ] The user docs of roles and directives say when a reference is written in double quotes (white space a page would lose, a leading `!`, `~` or `.`, and `(`, `)`, `<`, `>` or `,`), that `""` is one `"`, and that on Windows a name ending in `.` or a space is left out with a warning (finding 5 of the agent review of #380, second and fourth rounds).
- [ ] No scenario passes with this PR alone, because every fixture page uses an auto directive; small builds in the tests cover the directives, the roles and the folder index.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-19: work is on the branch `1.0-pr-04-domain`, from `1.0-pr-03-page-records`. [lessons.md](../loop/lessons.md) gets the lessons of PR 2 (#384), whose thread came after PR 3 started, and of PR 3 (#385).
