# 05: PR 27: Paths start with `/`, `./` or `../`

**What to build:** A page writes a path from the project root as `/tools/f.m`, and from the current folder as `./f.m` or `../f.m`; any other text is a MATLAB name. The same text is the object's identity, its anchor, its address and its entry in `objects.inv`, so what a warning prints can be pasted into a page. These forms freeze at 1.0.0.

Blocked by: 01 (PR 23): the baseline of the gauntlet; 04 (PR 26): which files have no MATLAB name and are written by path, and the page of deviations.

In the stack it follows PR 26, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-27-paths`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E20, E21, E23, E28 and E29 (P3), E44 (C3), E46 (C4), E71 (the known issues of the lookup rules).

**Modules and their specs:** [`naming`](../../../sphinxcontrib/matlab/naming.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md), [`domain`](../../../sphinxcontrib/matlab/domain.md), [`documenters`](../../../sphinxcontrib/matlab/documenters.md), [`class_documenters`](../../../sphinxcontrib/matlab/class_documenters.md), [`folder_documenters`](../../../sphinxcontrib/matlab/folder_documenters.md), [`help_text`](../../../sphinxcontrib/matlab/help_text.md), [`embedded`](../../../sphinxcontrib/matlab/embedded.md), [`external`](../../../sphinxcontrib/matlab/external.md), [`html_output`](../../../sphinxcontrib/matlab/html_output.md) with its script and `mat/refs.js`, [`output_names`](../../../sphinxcontrib/matlab/output_names.md), [`page_records`](../../../sphinxcontrib/matlab/page_records.md), [`sidecars`](../../../sphinxcontrib/matlab/sidecars.md), [`objects`](../../../sphinxcontrib/matlab/objects.md), [`index`](../../../sphinxcontrib/matlab/index.md), [`walk`](../../../sphinxcontrib/matlab/walk.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`model`](../../../sphinxcontrib/matlab/model.md) and [`reporting`](../../../sphinxcontrib/matlab/reporting.md) (text), [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md), [`api_check.builder`](../../../sphinxcontrib/matlab/api_check/builder.md), [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md), [`apidoc.pages`](../../../sphinxcontrib/matlab/apidoc/pages.md) with its templates, [`quickstart.report`](../../../sphinxcontrib/matlab/quickstart/report.md), [`quickstart.detect`](../../../sphinxcontrib/matlab/quickstart/detect.md).

**Writing a reference**, the same in reST and MyST, in every directive argument, directive option and role of the `mat` domain:

1. `/tools/f.m`, `/tools/` and `/@C/C.m` are read from the project root; the root is `/`. `./` and `../` are read from the current folder, or from the root when none is set; `../` above the root is not found.
2. Any other text is a MATLAB name. A plain folder has none, so `tools` does not find `tools/`: today's last step of the lookup, a folder path, goes. The rest of the lookup order stays until PR 29.
3. A folder ends in `/`. A namespace object is written by its MATLAB name only (`a.b`); `/+a/+b/` is the folder.
4. A member follows its file after the member separator: `/Cls.m.area`, `./Cls.m.area`. `/@C/C.m.run` and `/@C/run.m` name the same method in a method file.
5. **Reading order:** the file part is the shortest start of the text that ends in a file-type extension and is followed by the end, `(`, white space, or the member separator and a member key; then the key, which holds no `/` and runs to the first `(` or white space; then in a signature the arguments and, after `->`, the result. A folder and a namespace take no arguments. What cannot be written is an accepted cost: a file whose own name holds a file-type extension before its own (`Odd.m.m`, `App.mlapp.m`), which is not callable anyway, and a folder whose name holds an extension right before `(` (`v.m(2)/`).
6. White space inside a name is kept, and the text is stripped at its two ends only. Every `mat` directive takes its whole argument line, and the `mat` roles do not squeeze white space.
7. Quotes go, and `mat.name_spacing` with them.
8. The items of `:members:` and `:exclude-members:` are not references. In a folder or namespace listing an item is a file's name without its extension (`g`) or its file name (`run-analysis.m`); a file that MATLAB reads by name is listed only by its file name (`Contents.m`). One with `/` is refused, with a hint. In a class it is a member key.
9. **Sidecar docs:** `mat:autosidecar` and `:mat:sidecar:` take a path that starts with `/`, `./` or `../`, literally: `/Cls.m.md` is the sidecar doc there, and the member `md` of `/Cls.m` in every other directive and role.
10. A pattern of `matlab_src_exclude_patterns`, `matlab_api_check_ignore_patterns` and `matlab_api_check_files` may start with `/`, which is dropped.
11. A role without a title shows the object's shown name: its MATLAB name, else its path reference; `~` shows the last part. A role written as a MATLAB name shows it as written.
12. "See also" is no page: it goes on reading a path without a leading `/`, as `help` does.

**Anchors and addresses:**

- An object's anchor is `mat-` and its escaped path reference (`mat-/tools/f.m`), a sidecar doc's `mat-sidecar-` and its escaped path, a namespace object's `mat-/+a/+b`, and that of an object without a file `mat-` and its escaped MATLAB name (`mat-Manual`).
- The address by path is `mat/ref` followed by the path reference (`mat/ref/tools/f.m`). `objects.inv`, `:reference:` and every advice text print the reference with its `/`, without quotes. The index entry of a folder is `/+geo/ (folder)`.

**Also here:**

- **Excluded files (C3):** the hint that the exclude patterns leave a file out reads the text as the lookup does, from the root or the current folder. Today `domain.excluded_target` reads it from the root only. A bare MATLAB name gets no hint, which would mean searching the disk.
- **A relative docutils source (C4):** `domain.source_file` returns no file for an included file whose docutils source is relative. It reads it from the working directory.
- **Known issues (E71):** six places where markup outside matlabdomain changes the text first. `tests/test_documentation.py` compares each label with an open issue file marked `Known issue: yes`. The dead fragment link has a file, [sidecars 01](../../sidecars/issues/01-warn-on-dead-fragment-links.md), which gets the mark; the other five need one each.

| Where                                                 | What happens                                                              | Instead                              |
| ----------------------------------------------------- | ------------------------------------------------------------------------- | ------------------------------------ |
| `,` in a name, in `:members:` and `:exclude-members:` | Sphinx splits the list at every comma                                     | a directive of its own for that file |
| ` #` in a name, in a MyST option                      | YAML reads a comment                                                      | the whole value in quotes            |
| `%XX` in a name, in a Markdown link                   | MyST decodes it first; `*` is a wildcard in `inv:`                        | a MyST role                          |
| a Markdown link that starts with `/`                  | MyST makes a download link when the file lies below the source folder     | `[x](#/tools/f.m)` or a role         |
| a fragment-only link in a Markdown sidecar doc        | it points at the sidecar doc's own headings: a dead link, with no warning | a role, or a relative link           |
| two spaces in a name, in `:any:`                      | Sphinx squeezes them to one                                               | a `mat` role                         |

- **Where a warning points (R15):** the guide promises the right line in a file that MyST's `{include}` reads; before myst-parser 5.2 it is one line off. `embedded.md` promises `/` in Sphinx's own warnings on Windows, which Sphinx words itself.

**Characterization snapshots that change:** nearly all with a page: every anchor, address and `objects.inv`. By grep, `mat/ref` stands in CH-ANCHORS, CH-CLASS, CH-CLASSIFY, CH-CONFIG-08 and 09, CH-FAULT, CH-FTYPE, CH-INCR, CH-NAMES, CH-NSPACE, CH-REFS and CH-SIDECAR, and written paths in CH-APIDOC and CH-QSTART. CH-CONFIG-09 has the hint for excluded files. The pages of the fixture projects that write a path without `/` change too. The PR shows how a reviewer tells the changes of form from the others, for example with a script that rewrites the old snapshots and compares.

**Decisions it rests on:** [the lookup rules](../../1.0-open-issues/lookup-rules.md), sections 6, 8, 9 and 11; [ticket 03](../../1.0-open-issues/issues/03-quoting-edge-cases.md); [ticket 05](../../1.0-open-issues/issues/05-rows-c.md) (C3, C4); [ticket 04](../../1.0-open-issues/issues/04-rows-a-and-b.md) (B3); [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R11, R15); [ADR 0006](../../../.agents/adr/0006-follow-matlab.md).

**Acceptance criteria:**

- [x] Each of the twelve rules above has tests, in reST and in MyST where the markup could differ.
- [x] For every object of a test project, the text in `objects.inv`, in `:reference:`, in the warnings and in the advice is one text, and written on a page it finds that object. `:any:`, `:external:` and MyST's `inv:` find it from another project.
- [x] No quoted reference and no `mat.name_spacing` is left in the code, the specs, the docs, the templates or the skill.
- [x] `output_names.md` states one rule for non-ASCII and special characters in each context (anchor, address, page name), with the leading `/`.
- [x] A test says that "See also" reads `tools/scale.m` without a leading `/`.
- [x] After `mat:currentfolder:: ./sub/`, a role with `../excluded/hidden.m` gets the hint about the exclude patterns.
- [x] A warning and a description in an included file with a relative docutils source name that file.
- [x] The six known issues are in `docs/reference/known-issues.rst`, each with an issue file marked in the same commit.
- [x] The two sentences on where a warning points say what happens, with the version of myst-parser.
- [x] The pages that `scmd apidoc` and `scmd quickstart` write use the new form and build without a warning.
- [x] No spec this PR touches calls a decided question "Open": in `documenters.md` CHF-10, CHF-19 and CHF-38, in `domain.md`, `class_documenters.md`, `output_names.md` and `page_records.md` CHF-19, in `objects.md` CHF-11 and CHF-19. After this PR `/Odd.m.m` reads as the member `m` of `/Odd.m`, an accepted cost, and CHF-19 is `done`.

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [x] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [x] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/417.
- 2026-12-24: branch `1.0-pr-27-paths`, from PR 26. Only this file is changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 04 (PR 26), which is not built and waits for the maintainer. This PR writes a file without a MATLAB name by its path, in its anchor, its address and `objects.inv`, and PR 26 decides which files those are (a class in `private/`, keyword names by classification). The page of deviations is not there yet either. The branch of PR 26 also lacks what PR 25 has built since: rule 8 needs its files read by name, and its change touches 82 files of the package, the tests and the docs. PR 26 had no review, so there is no lesson to add.
- 2026-12-24: built, on PR 26 with its two rules of the same day. The rules hold as written. The five new known issues are in [page-markup](../../page-markup/issues/01-comma-in-members.md), one file each.
- 2026-12-24, how points that the ticket leaves open were read:
  - A **namespace object**'s `/+a/+b` is its item in `objects.inv` and its anchor. Written on a page it finds nothing, by rule 3; `:any:` and `inv:` from another project find it, since they look the text of an inventory up as it is.
  - A path that a role, `:reference:` or an inventory holds is read to its end, so `/v.m(2)/f.m` can be named there. In a signature the `(` after `.m` starts the arguments.
  - Rule 11 holds for links into other projects too, with `()` and `~`.
  - A path that starts with `./` or `../` is never looked up in another project.
  - A method file's own path finds the method inside its project only: an inventory holds `/@C/C.m.run`. When the class has a property of the same name, the path leads to the property until PR 30.
  - `mat:autofunction:: /@C/run.m` says that it cannot document a method, as for `/@C/C.m.run`; `mat:automethod` documents it.
  - In the content of a class a path names a member of that class, by its own path or that of its method file; any other path gives `mat.directive`.
  - A relative link to a folder in a sidecar doc leads to its description, or to the class of a class folder: rule 2 took away the step of the lookup that did this for some. One that no page describes gives `ref.obj`.
  - A comma in a pattern of `-D matlab_api_check_files=` is written as `?`, since quotes are gone.
- 2026-12-24, until PR 28: a hand-written path that names no file is still described, without a MATLAB name. `mat:function:: f.m` without a `/` is the member `m` of an object `f` without a file.
- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/417.
