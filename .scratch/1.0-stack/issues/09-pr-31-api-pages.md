# 09: PR 31: The API pages: nested, with a MATLAB name first

**What to build:** `scmd apidoc` writes pages that a reader can walk down: the root page lists only the top namespaces or folders, each page lists the ones below it, and a namespace with several hundred files is one entry with an overview page. The directives in the pages say `geom.scale`, not a path, wherever the name finds the file.

Blocked by: 07 (PR 29): it decides which file a name finds.

In the stack it follows PR 30, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-31-api-pages`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E66 (F3), E67 (A5, CHF-66), E69 (P8).

**Modules and their specs:** [`apidoc.pages`](../../../sphinxcontrib/matlab/apidoc/pages.md), [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md) with the templates, [`output_names`](../../../sphinxcontrib/matlab/output_names.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md) (`advice`) and the other modules whose advice names a path.

**The nested pages (A5):**

- A page's parent is the nearest namespace or folder above it that has a page. A namespace or folder without files or sidecar docs of its own gets a page when two or more child pages would stand below it; with one it gets none.
- Global, or the project's root folder, is an entry of the root page and no parent.
- **An overview page for a split group.** A group with more items than `matlab_apidoc_page_size` gets an overview page (`global`, `+geom/index`), and its items go on ranged pages numbered from 1 (`global-1`, `global-2`). The overview page holds the description, the README, the child pages and the list of the ranged pages. The page above lists only the overview page. Today the first page is `global` and the second `global-2`.
- Every toctree of the API pages has `:titlesonly:`, and `matlab_apidoc_maxdepth` is 2 by default, not 4.
- The child pages stand after the description and the README and before the page's own files, under the heading "Namespaces" or "Folders". On an overview page the ranged pages follow under "Pages".
- Ranged pages keep their titles with numbers, "Global (401-500)". A title stays the whole name, `namespace nm1.nm2.nm3`.
- A wide level stays wide: no page groups it by letter or number.
- The root page links to the MATLAB Folder Index, which lists every described folder and namespace. There is no new index.
- With `matlab_apidoc_separate`, the pages of single files stay in the toctrees of their group's page or ranged pages.

**The template variables.** None is renamed or removed after 1.0.0. An overview page uses the template of its group.

| Variable        | In `namespace.rst.jinja` and `folder.rst.jinja`                                                              |
| --------------- | ------------------------------------------------------------------------------------------------------------ |
| `children`      | new: the names of the child pages                                                                            |
| `parts`         | in place of `pages`: the names of the ranged pages, empty when the group is not split                        |
| `part`          | in place of `page`: the number of a ranged page, `None` on the group's own page, which holds the description |
| `first`, `last` | unchanged: the numbers of the first and last item                                                            |

`root.rst.jinja` keeps `pages`, which lists the top pages only.

**A MATLAB name first (P8).** `ref`, what a template writes after a directive, is today the text of the file's path reference. It becomes the MATLAB name where the search path finds that file by it, and the path reference elsewhere: for a shadowed, an off-path or a private file. Advice texts follow the same rule.

**The name of the root page (F3).** `matlab_apidoc_tocfile` takes only a name that the rules of `output_names` for one segment leave unchanged: ASCII letters, digits and `_ . + @ -`, no name of a Windows device, no `.` at the end, at most 180 characters. A name that ends in `.rst` or `.md`, in any letter case, is refused too. Today `..`, `a:b`, `aux` and `index.rst` are taken. A refused value stops a run that uses it with a `ConfigError`, and is one `mat.config` warning in any other run.

**Characterization snapshots that change:** CH-APIDOC-01, 02 and 05 (the shape), CH-APIDOC-07 (the values of `tocfile`). The other pages with a toctree or a directive: CH-APIDOC-06 and 08, CH-QSTART-01 and 03, likely CH-QSTART-05. CH-CONFIG-10 only if the text about `matlab_apidoc_maxdepth` changes.

**Decisions it rests on:** [ticket 18](../../1.0-open-issues/issues/18-large-projects.md) (A5), with the measurements in [the checks of large projects](../../1.0-open-issues/sources/large-projects-checks.md); [ticket 07](../../1.0-open-issues/issues/07-rows-f-and-g.md) (F3); [ADR 0006](../../../.agents/adr/0006-follow-matlab.md), "A MATLAB name first"; [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R9); [CHF-66](../../characterization/issues/66-apidoc-flat-root-toctree.md), whose proposed pattern the above replaces where they differ.

**Acceptance criteria:**

- [x] Each rule of the nested pages has a test in both groupings, with a namespace seven deep whose parents hold no file, a level where branches meet, a group one item over the page size, and `matlab_apidoc_separate`.
- [x] `index-1` stays free as `index-2` does: no folder or file of a project takes the name of a ranged page.
- [x] Every page is in exactly one toctree, and the written pages build strictly.
- [x] `scmd apidoc` on a project with the pages of an earlier run removes those that are gone, and `--check` says so.
- [x] Each directive in the pages finds the file it stands for, with a shared name, an off-path folder and `matlab_apidoc_private`. A test builds the pages and compares.
- [x] A template with `page` or `pages` in the namespace or folder template fails with a text that a user can act on, or the user guide says what to change. The copies in `tests/characterization/projects/apidoc-example/templates/` have the new variables.
- [x] The values of `matlab_apidoc_tocfile` named above are refused, `global` and `api` are taken, and the text says which characters are allowed.
- [x] `docs/user-guide/apidoc.rst` describes the shape of the pages and the template variables, and says that the name and the content of an API page can change with the project and between releases, and that the stable addresses are for a lasting link. `docs/reference/configuration.rst` has the new default.
- [x] CHF-66 is `done`. "Open (CHF-66)" is gone from `apidoc/pages.md` and `apidoc/command.md`.

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [x] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [x] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [x] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-28: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/423.
- 2026-12-25: built on `1.0-rc` with PRs 24 to 29 merged in, in two commits: `9f2c22ac` (the advice texts) and `00577c43` (the pages, the templates and `matlab_apidoc_tocfile`). How points that the ticket leaves open were read, for the maintainer to check. The first two freeze at 1.0.0:
  - `children` is empty on a ranged page, and `parts` is the same on every page of a split group.
  - The root template has a new variable, `folder_index`: whether a page describes a folder or a namespace. Without it the root page of a project with only Global would link to an index that is not written.
  - With `matlab_warn_shadowed = True`, the directive of the file that MATLAB chooses warns `mat.shadowed` on its API page, since it now has the shared name.
  - Files of one name in one namespace keep their paths as titles, also the one whose directive has the name. Decided otherwise, see the last comment.
  - On the page of a folder whose private folder has a file of the same name, the directive of the folder's own file has the path, because the name finds the private file there.
  - With `html_domain_indices = False` the link of the root page to the folder index leads nowhere; the user guide says how to take it out.
  - The namespace `self`, and one whose name ends in `md` or `rst` after a dot, were in no toctree: Sphinx reads `self` as the page itself and drops the suffix. Their pages are `~73elf` and `x~2Emd` now.
- 2026-12-25: a fresh agent reviewed the whole diff. What it found is fixed, but for the first two:
  - The warning `mat.shadowed` on an API page, in the list above, was a question for the maintainer. Decided, see the last comment.
  - The page of a namespace `a.txt` is in no toctree when a project adds `.txt` to `source_suffix`. It was so before; the spec of `output_names` says it.
  - A current folder or namespace that a README, help text or the content of a description sets now ends with that text. It held to the end of the page, so a generated directive with a MATLAB name could describe another file without a warning. A current folder in `rst_prolog` still can; the user guide says not to set one.
  - The hint for what to write outside the content of a class looks the name up from the page's current folder and namespace.
- 2026-12-25: what waits until PR 30 is in `1.0-rc`: the merge, the snapshots again, the gauntlet with its new baseline, and the agent review on the PR. Also to check then: a class that inherits a property and a method of one name documents both, the second with a path such as `/Sub.m.level@Tank`. An advice text must not give that member a MATLAB name that finds the other one.
- 2026-12-25: the maintainer decided the points above that were open questions:
  - The template variables `children`, `parts` and `folder_index` stay as built, with their names and what they hold, and freeze at 1.0.0.
  - The link of the root page to the folder index stays, also where the index is not written (`singlehtml`, `html_domain_indices = False`). The user guide says how to take it out.
  - `mat.shadowed` stays on API pages as on every other page, with no exception for a page that `scmd apidoc` wrote. It is there until the project renames or excludes one of the files, or takes one off the search path.
  - In namespace grouping the title of a file that shares its name is what its directive says: the name for the file that the name finds, the path for each other one. The warning `mat.apidoc` names the file that the name finds. In folder grouping, where the files are on different pages, both titles stay the name.
- 2026-12-26: [the design of inherited members](../../inherited-members/spec.md) is built in PR 30. The API pages write no option for it, and the setting `matlab_inherited_members` works on them. The hints of PR 30 that named a path first (`domain._inherited_paths` and its callers) are gone. The one that stays, `documenters._inherited`, says `write Tank.drain`, a MATLAB name, or a path where the name does not find the member.
- 2026-12-27: PR 30 is in, and `1.0-rc` is merged into the branch. What waited for it is done:
  - PR 30 dropped the path `/Sub.m.level@Tank`. An auto directive that names an inherited member is told `write Tank.level`, the name in the class that declares it.
  - Of a property and a method of one name, the hint of an auto directive wrote the MATLAB name for both, so `mat:autoattribute:: @C/area.m` was told `write C.area`, which finds the property there. It writes the name for the one that the directive finds by it, and the path for the other. The warning `mat.property_and_method` keeps the paths of both, since the name finds one or the other by the role.
  - The snapshots are made again. Only CH-NSPACE-04 differs, by two texts of PR 30.
  - The gauntlet at `765d5f53` on Linux: 0 problems in 16 projects. `test_slow/gauntlet/README.md` explains each difference, and this run is the baseline. It is not run on Windows.
- Superseded: 2026-12-25: branch `1.0-pr-31-api-pages`, from PR 30. Only planning files are changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 07 (PR 29), which is not built and waits for the maintainer. E69 writes a MATLAB name where the search path finds that file by it, and the path reference for a shadowed or an off-path file. There is no search path yet, so neither the rule nor its tests (a shared name, an off-path folder) can be built. The other two entries do not need PR 29, by the inventory's list of dependencies: E66 (the names `matlab_apidoc_tocfile` takes) and E67 (nested pages). E67 and E69 change the same files. PR 28 is merged now, so nothing holds PR 29 any more. The branches of PRs 29 and 30 were cut before the code of PRs 25 to 28; it comes in when `1.0-rc` is merged into PR 29. PR 30 had no review, so there is no lesson to add. The agent review of PR 28 had six findings, whose lessons are not in `lessons.md` yet: PR 29 was opened before that review. The session that builds PR 29 adds them. Ticket 06 here is the version of `1.0-rc`, set to `done`.
