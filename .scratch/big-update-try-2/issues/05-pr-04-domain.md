# 05: PR 4: The domain `mat`: directives and roles written by hand

**What to build:** A page can describe a function, a class and its members, a folder and a namespace with hand-written directives, link to them by MATLAB name or by path reference, and list folders and namespaces in the folder index. An ambiguous name warns with advice; a build reads again only the pages whose files changed.

Blocked by: 03 (PR 2), 04 (PR 3). In the series it follows PR 3, as every PR is stacked on the one before (decision 5); the tickets named are the ones that really gate it.

Status: done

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
- 2026-12-19: the code corrected `domain.md` in these places, each with a test: `:reference:` that does not parse is read with `naming.written_reference` from the root, and gives `mat.directive` when that fails too; a signature that cannot be read gives `mat.directive`; a folder argument that names no folder gives `mat.directive`, with a new text; a leading dot in a role gives `mat.not_found`, with a new text (CHF-71, which also takes the suffix step out of `resolution`); a member in its owner's content shows its key also without a MATLAB name; `excluded_target` keeps a quiet node silent under `-n`, and takes `domain: Domain | None`, since Sphinx passes `None` for a node of no domain; `process_doc` notes every page with a `mat` or `:any:` node.
- 2026-12-19: found on the way, for PR 7's `html_output`: the shown name of a folder object in a link's title is its namespace's name only while the folder is the only one of its namespace, which the index says, not the page records. When a namespace gets a second folder, the page that describes the folder is read again (it looked a name up), but its `Described` does not change, so `pages_to_write` does not write the pages that link to it again, and their link titles keep the namespace's name until they are written for another reason. The inventory and the folder index are made in every build and are right. `domain` is not changed for it; `html_output` may compare the shown names too.
- 2026-12-19: the rewrite of `domain.md` moved its remarks on `big-update` and on the signed-off outline here (spec-rewrite.md, "Move the history out"); the Scenarios table keeps its notes of the pinned behaviour, and took the remarks on CHF-08, CHF-09, CHF-12, CHF-36 and CHF-37 into its Status column.
  - From Layer and imports: `process_doc` and `warn-missing-reference` are not in the signed-off outline's list; the first finds the pages with links that no role of this module made, the second is how CHF-05 (ready) is met.
  - From Object types, directives and roles: `big-update` has the two [roles `const` and `enum`] for pages written for 0.x.
  - From Folders, namespaces and where a text stands: each of the three directives replaces what the last one set, as on `big-update`.
  - From The chooser page: when 1 and 2 hold and 3 does not, the role warns `mat.ambiguous` (E2E-F1, ready); `big-update` was silent.
  - From The callbacks: the order on one event is the order it connects in; `big-update` gave a priority number only at `env-updated`. At `env-updated`, `updated` is alone; `big-update` had two callbacks, at 400 and 500.
- 2026-12-19: the review in a fresh session before the push found a fault and gaps, all fixed in one commit with a row of an existing table each: a method's content lost its class, so roles there did not find the class's members; the pages with links, the lookups of folder arguments and namespaces, where content stands, the `:reference:` name rule, the shown folder of a namespace of two folders, the order of the folder index, the role `:any:` gives, `..` as no leading dot, the sidecar role's NFC and the chooser's "candidates among them" had no test that would fail. The role no longer notes its page itself: `process_doc` notes every page with a `mat` or `:any:` node, and a second note could not be tested. A name with an extension of the file types that finds nothing is a path, so the shown name is never split at the dot of `.m`.
- 2026-12-19: the chooser pages are `html_output`'s (PR 7). Until it lands, a link to a chooser page leads to a page that is not written; the user docs say so. The invariant "the domain links to a chooser page only when `html_output` writes it" holds from PR 7 on.
- 2026-12-19: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/386, from `1.0-pr-04-domain`, first into `1.0-pr-03-page-records`; PR 3 merged while this PR was built, and GitHub moved its base to `1.0-rc`, which is merged into the branch.
- 2026-12-20: merged into `1.0-rc` as f667667: https://github.com/sphinx-contrib/matlabdomain/pull/386. Its agent review had thirteen findings in two passes of the first round, all closed.
