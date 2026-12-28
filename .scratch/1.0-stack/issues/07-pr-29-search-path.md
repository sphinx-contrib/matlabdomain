# 07: PR 29: The search path

**What to build:** A name in the docs finds the file MATLAB finds. The user exports the project's search path from MATLAB into `conf.py` and lists the folders to document that are not on it. Where files share a name, the path chooses: links, stable addresses and `objects.inv` go to the chosen file, and the others are documented and reached by their path. `scmd quickstart` writes a first list, so what it writes builds.

Blocked by: 02 (PR 24): the run on Windows, for the order of `genpath` and letter case; 03 (PR 25) and 04 (PR 26): only callable files are found by name and shadow others; 05 (PR 27): the entries are path references; 06 (PR 28): the table of hints gets two rows.

In the stack it follows PR 28, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-29-search-path`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E30, E31, E32, E33, E34, E35, E37, E39 (K5), E40, E41 (J7), E43 (N3), a part of E38, E73 and E74. PR 34 has the rest of the three.

It is one PR because neither half stands alone: with the settings and no order, the docs would promise what the lookup does not do, and once the path chooses, the chooser pages of shared names have no use. Commit the settings first, then the lookup with the addresses, and run the gauntlet after each half.

**Modules and their specs:** [`config`](../../../sphinxcontrib/matlab/config.md), [`walk`](../../../sphinxcontrib/matlab/walk.md), [`index`](../../../sphinxcontrib/matlab/index.md), [`naming`](../../../sphinxcontrib/matlab/naming.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md), [`objects`](../../../sphinxcontrib/matlab/objects.md), [`domain`](../../../sphinxcontrib/matlab/domain.md), [`documenters`](../../../sphinxcontrib/matlab/documenters.md), [`class_documenters`](../../../sphinxcontrib/matlab/class_documenters.md), [`folder_documenters`](../../../sphinxcontrib/matlab/folder_documenters.md), [`help_text`](../../../sphinxcontrib/matlab/help_text.md), [`sidecars`](../../../sphinxcontrib/matlab/sidecars.md), [`external`](../../../sphinxcontrib/matlab/external.md), [`html_output`](../../../sphinxcontrib/matlab/html_output.md), [`output_names`](../../../sphinxcontrib/matlab/output_names.md), [`page_records`](../../../sphinxcontrib/matlab/page_records.md), [`reporting`](../../../sphinxcontrib/matlab/reporting.md), [`embedded`](../../../sphinxcontrib/matlab/embedded.md) (words), [`extension`](../../../sphinxcontrib/matlab/extension.md) (likely), [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md), [`api_check.builder`](../../../sphinxcontrib/matlab/api_check/builder.md), [`quickstart.detect`](../../../sphinxcontrib/matlab/quickstart/detect.md), [`quickstart.command`](../../../sphinxcontrib/matlab/quickstart/command.md), [`quickstart.report`](../../../sphinxcontrib/matlab/quickstart/report.md), [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md) with `conf.py.jinja` and `BUILDING_DOCS.md.jinja`.

## The settings and the index

```python
matlab_src_code_project_root = "../src"
matlab_src_search_path = ["/tools/", "/v2/", "/v1/"]
matlab_src_off_path_folders = ["/examples/", "/examples/advanced/"]
matlab_src_search_path_changes = {
    "/v1/Plain.m": {"current_folder": "/v1/"},
    "/tools/report.m": {"top": ["/v1/"], "bottom": ["/examples/"]},
}
matlab_warn_shadowed = False
```

1. `matlab_src_search_path`: the project's folders in MATLAB's order, first wins. Folders only, no patterns. Required whenever `matlab_src_code_project_root` is set: leaving it out is a config error that shows how to export it. `[]` is allowed.
2. `matlab_src_off_path_folders`: folders to document that are not on the path. It replaces `matlab_src_include_patterns`, which becomes a removed name.
3. `matlab_src_search_path_changes`: what a file's code does to the path (`addpath`, `cd`). The key is a file, or a folder for the files that folder brings. A file's own entry replaces its folder's completely. The value has `top`, `bottom` (lists of folders) and `current_folder`, each optional. A folder in `top` or `bottom` that is on the path moves there.
4. **What a listed folder brings:** its own files and what is in its `+`, `@` and `private/` folders, never a plain subfolder. A file that no folder brings is not in the index, and the build does not report it. The folder of a sidecar doc must be listed too. A folder above a listed one is a folder of the project without files of its own: with only `/src/tools/` listed, `/src/` and `/` can be described and set as current folder.
5. An entry is a path reference with its leading `/`; a missing final `/` is accepted.
6. **A config error**, in all three settings, checked first: a `+`, `@`, `private` or `resources` folder as a folder, a folder outside the root (through a link too), wrong letter case, a folder twice in one list or in both `top` and `bottom`, a folder in both the search path and the off-path folders, and an entry of the changes that names something in neither list. A plain folder inside a `+`, `@` or `private` folder is allowed. One below a private folder that is on the search path (`/private/x/`) is an ordinary folder in every respect: a name finds its files, and `scmd apidoc` lists them without `matlab_apidoc_private`, with those of its `+` and `@` folders. Files directly in a private folder still need that setting, and so do those of a folder below a private one that is not on the search path. (Added on 2026-12-24, see the comments.)
7. **A folder or file that does not exist** gives `mat.config` and brings nothing; an excluded one is not checked. One of the two lists of folders also fails the API check (K5), as an entry of `matlab_api_check_files` that matches nothing does. Other builds only warn.
8. **Excludes win**, and apply before the path chooses: the next file of that name is found. `node_modules` is in the default of `matlab_src_exclude_patterns`, at any depth (N3), which closes GitHub issue #375.
9. `mat.folder_name` for a folder such as `tools.m/` is given when a list names it or a listed folder brings it.

**The export (E37).** The docs show how to export the path from MATLAB, with the project open and its start-up code run, and how to read a long list from a text file in `conf.py`. The snippet resolves links in the root, because `path` holds resolved folders, and drops folders outside the root, folders without MATLAB code, and everything below a folder whose name starts with `.`.

**The projects (E40, E41).** A required setting breaks each project without it: 88 files below `tests/` name `matlab_src_code_project_root`, 55 of them a `conf.py` of the characterization projects, and the 15 projects of the gauntlet, the README and the examples of the docs need a list too.

**The quickstart (E38, first part).** It writes the search path from `matlab.toml`, in its order with the project root first, since MATLAB puts it there though it is not listed; else from a `.prj` project, sorted folder by folder; else the folders that `genpath` would give for the root, without those the export drops. In the last case a comment says that the order is a guess and how to export the real one. The answers file has the optional keys `search_path` and `off_path_folders`. The suggestions to exclude folders because they are not on the project path go: such files are not in the index. `BUILDING_DOCS.md` says that a new folder has to be listed.

## The lookup

The first step that has a match decides, and it has one object:

1. **A path** names its object. In a file's text `./` and `../` are read from the file's own folder.
2. **A MATLAB name:**
   1. a member of the current class;
   2. `<current namespace>.<text>`, through steps 4 to 7; before it `<text>` itself, through steps 4 to 8, when both start with the same part (`Cls.f` after `mat:namespace:: Cls`; from PR 28). A whole name that a file or its member has is never read as `<current namespace>.<text>`;
   3. the private folder beside the text: `private/` in the file's own folder, or that folder itself when the file is private; on a page the same for the current folder;
   4. the current folder;
   5. the folders of `top`;
   6. the search path, in its order;
   7. the folders of `bottom`;
   8. the namespace object of that name, wherever its folders are.

- **The current folder of help text and directive content.** A file on the path has none but the one its entry gives. An off-path file has its entry's, or else its own folder. On a page `mat:currentfolder`, `mat:folder` and `mat:autofolder` set it; a page takes no entry of the changes. Setting the namespace clears the current folder, and the other way round.
- **What a folder has:** its own files and those of its `+` and `@` folders, by MATLAB name, and their members. Only callable files count, never those of a private folder. A plain folder below a private folder that the search path lists has its files like any listed folder, and those of its `+` and `@` folders. A `+` or `@` folder as the current folder has what the plain folder above its run has, without that folder's `private/`. A private folder as a page's current folder has only the files in it; an off-path file in one has the plain folder above.
- **Precedence:** between folders the first wins. Within one folder: `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m`. The file is chosen first, then its member. With a class `Cls` and a namespace `+Cls/`, the name is the object MATLAB runs (below). The contents of a namespace's folders are merged.
- **The type does not choose.** With `/v1/thing.m` a class and `/v2/thing.m` a function, `` :mat:func:`thing` `` links the class, and `.. mat:autofunction:: thing` warns that it is a class. This reverses a part of FT1-R8 (CH-FTYPE-03). Between members of one class the type still chooses.
- **A class and a namespace of one name** (`/Cls.m` beside `/+Cls/`; [checks 20](../../../tests/matlab_runs/matlab-checks-20.md), sections 1 and 2). Users have both on purpose. Whatever step has each of them:
  - `Cls` is the class. The namespace object is found by step 8, so last.
  - `Cls.f` is the function or class `f` of the namespace when the class has a member `f` too: a static method, a constant, an enumeration member or an ordinary method.
  - `Cls.sub` is the static method, the constant or the enumeration member `sub` when `+Cls/+sub/` is a namespace too. What is in that namespace is still found: `Cls.sub.x`.
  - The type of a role or directive does not choose between a member and the namespace's function or class: `` :mat:meth:`Cls.f` `` links the function. The member is written by its path reference (`/Cls.m.f`), or as `f` inside the class's description.
  - `` :mat:namespace:`Cls` `` finds the namespace object, although `Cls` is the class: nothing else can link it.
- **Listings.** A shadowed file and an off-path file are documented and listed by apidoc like any other, and an off-path file gets no `mat.not_callable` for being off the path. The items of `:members:` are not looked up, so in a namespace whose folders both have `f.m`, `f` lists both. The `mat.ambiguous` that such a listing gives today goes.
- **A superclass** is looked up only when a page uses `:show-inheritance:` or `:inherited-members:`. It is a full MATLAB name and is looked up through steps 4 to 7 of the class's file. A chosen file that is no class gives no superclass, and the "Bases:" line shows the name as text. A name that finds nothing, such as `handle`, gives no warning, unless an off-path file has it.
- **Help text:** a name that no step finds is tried once more without regard to case, through the same steps; two such files in one folder give no link. `Class/method` in "See also" is read as `Class.method`.

**The warnings:**

| Type              | Default                            | When                                                                                                                                                               |
| ----------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `mat.shadowed`    | off; `matlab_warn_shadowed = True` | a name is used and the path chose one of several files; it names them all. None for a name nobody uses, or one used in a file with an entry in the changes         |
| `mat.off_path`    | on                                 | a superclass or a name in help text is found nowhere, but an off-path file has it; it names the file and the entry to add                                          |
| `mat.undescribed` | on                                 | the chosen file has no page, and a shadowed file of that name has one. The name stays text and never links the shadowed file. None when the chosen file is private |
| `mat.ambiguous`   | on, always                         | a name matches objects in several other projects' docs, and nothing else any more                                                                                  |

Two hints join those of PR 28: the name of an off-path file on a page gives its path reference, each one when several files have it; the path of a file or folder that no list brings gives the advice to list its folder.

**The words (E30).** The docs and specs say "superclass", not "base" or "base class". The line `Bases:` on a page stays.

## The addresses and the inventory

- A file's MATLAB name, and those of its members, have an address (`mat/name/Near`) only when the path chooses that file and a page describes it. A shadowed, off-path or private file has only its `mat/ref/` address. There is no chooser page for a shared name, and `matlab_link_shadowed_files_to_chooser_pages` becomes a removed name. Chooser pages stay for case twins (ADR 0005).
- A namespace object and an object without a file keep their name's address, unless the path chooses a file of that name.
- In `objects.inv` an object's shown name is its MATLAB name only when the path finds that object by it, else its path reference. No item with priority -1 is written for a shared name. Another project that writes `Near` gets the chosen file, and never an off-path file.

These freeze at 1.0.0.

**Characterization snapshots that change:** the settings: CH-CONFIG-02, 05 and 09, CH-APIDOC-07, likely CH-APICHECK-06. The lookup and the warnings: CH-FTYPE-03, CH-REFS-02, 03, 04, 06, 07 and 08, CH-NAMES-06 and 07, CH-NSPACE-02, 04 and 08, CH-ANCHORS-05 and 06, CH-CLASS-07. The addresses: CH-ANCHORS-02 and 04, CH-INCR-04, and every `objects.inv` with a shared, off-path or private name. The quickstart: CH-QSTART-01 to 06. Others change only where a shared name or a file type decides.

**Decisions it rests on:** [the search path](../../1.0-open-issues/search-path.md), all of it; [the lookup rules](../../1.0-open-issues/lookup-rules.md), sections 2, 7, 9 and 12; [ticket 15](../../1.0-open-issues/issues/15-model-the-matlab-path.md), [ticket 16](../../1.0-open-issues/issues/16-search-path-into-the-lookup-rules.md) (Q62 to Q65), [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R2, R10), [ticket 09](../../1.0-open-issues/issues/09-choices-frozen-at-1.0.md) (K5), [ticket 10](../../1.0-open-issues/issues/10-rows-l-m-and-n.md) (N3), [ADR 0006](../../../.agents/adr/0006-follow-matlab.md). What becomes redundant is in [the review of the search path](../../1.0-open-issues/sources/search-path-review.md), section 5.

**Acceptance criteria:**

The settings and the index:

- [x] Each of the nine rules has tests. The errors and warnings name the setting and the entry. The error for a missing `matlab_src_search_path` shows the export.
- [x] `matlab_src_include_patterns` in `conf.py` stops the build with an error that names the new settings.
- [x] The API check ends with exit status 1 when a folder of one of the two lists does not exist.
- [x] The snippet of the export is run in MATLAB on a small project with a link, an outside folder and a folder below a name that starts with `.`, and the run is recorded. The docs say that it was not run on macOS, and on Windows what PR 24's run shows.
- [x] In a scratch project of each kind (`matlab.toml`, `.prj`, neither), what `scmd quickstart` writes builds without a config error. An answers file without the two new keys still works.
- [x] A `node_modules` folder at any depth is left out, and `conf.py` from the quickstart shows the new default.

The lookup:

- [x] Every row of this example has a test. The path is `["/", "/tools/", "/lib/"]`, the off-path folder `/examples/`, and the files are `+geom/Circle.m` (a class with the method `scale`), `+geom/scale.m`, `tools/scale.m`, `lib/scale.m`, `tools/private/fit.m`, `examples/scale.m` and `examples/demo.m`:

  | Text    | Where                                   | Finds                         |
  | ------- | --------------------------------------- | ----------------------------- |
  | `scale` | inside the description of `geom.Circle` | its method                    |
  | `scale` | after `mat:namespace:: geom`            | `/+geom/scale.m`              |
  | `scale` | after `mat:currentfolder:: /lib/`       | `/lib/scale.m`                |
  | `scale` | the help text of `lib/scale.m`          | `/tools/scale.m`              |
  | `scale` | the help text of `examples/demo.m`      | `/examples/scale.m`           |
  | `scale` | anywhere else                           | `/tools/scale.m`              |
  | `fit`   | after `mat:currentfolder:: /tools/`     | `/tools/private/fit.m`        |
  | `fit`   | anywhere else on a page                 | nothing; the hint is its path |
  | `demo`  | anywhere else on a page                 | nothing; the hint is its path |
  | `geom`  | anywhere                                | the namespace object          |

- [x] With a class and a namespace of one name, each of these has a test that names `matlab-checks-20.md`, for `:mat:obj:`, an auto directive and "See also", with the class and the namespace in one folder and in two folders of the path, in both orders:
  - `Cls` finds the class.
  - `Cls.f` finds the function of the namespace, and `Cls.K` its class, against a static method and against a constant.
  - `Cls.f` finds the function of the namespace against an enumeration member and against an ordinary method.
  - `Cls.sub` finds the static method, the constant and the enumeration member against a nested namespace, and `Cls.sub.x` the function in that namespace.
  - `` :mat:meth:`Cls.f` `` and `` :mat:attr:`Cls.f` `` link the function of the namespace, and `/Cls.m.f` the member.
  - `` :mat:namespace:`Cls` `` links the namespace object, and `` :mat:namespace:`Cls.sub` `` the nested one.
- [x] The section "A class and a namespace of one name" of the user guide says how each part is written now, with the path for a member that the namespace hides, and the entry "A role does not choose between a class and a namespace of one name" leaves the page of deviations.
- [x] With `/private/x/` on the search path, `ax`, `q.f` and `K` anywhere on a page find `/private/x/ax.m`, `/private/x/+q/f.m` and `/private/x/@K/K.m`, and a function in `/private/` itself is still found only from `/` and `/private/`.
- [x] Without `matlab_apidoc_private`, the API pages have those three files. They do not have a file directly in `/private/`, nor one of a folder below it that is not on the search path. With the setting they have all of them.
- [x] No name of the project gives `mat.ambiguous`, and `docs/reference/warnings.rst` describes the four warnings of the table.
- [x] No text of the docs, the specs, the quickstart or the skill advises to exclude one of two files with a shared name. The report's line of duplicate names loses that advice; PR 34 replaces the line.
- [x] The entry "An ordinary folder below a private folder is private too" of the page of deviations changes: it no longer holds for such a folder on the search path, neither for names nor for the API pages. This PR words what still differs for one that is not on the path.
- [x] The page of deviations loses "no search path" and gets: before R2026a MATLAB prefers a class folder to a function or script of the same name, whatever the path order; a `.p`, `.mlx`, MEX or Simulink file can win in MATLAB, and the tool finds the next file; a file that calls `addpath` halfway through has one path; an entry of the changes does not carry over to the files that its file calls; there is one search path for each docs build, and no setting for `rmpath`; a page whose current folder is a `+` or `@` folder finds what the plain folder above has; two files of one folder that match a name in help text only without regard to case are not linked; a namespace object off the path is found by its name.
- [x] "The lookup order of ADR 0004" is ADR 0006's in `resolution.py`, `resolution.md`, `naming.md` and `objects.md`. `config.py` and `config.md` cite ADR 0004 for the removed names, which stays.
- [x] `matlab-checks-5.md` and `matlab-checks-6.md` move to `tests/matlab_runs/`. The runs that only `search-path-review.md` holds (sections 1 and 4) are recorded there too: the order of the current folder, `addpath`, the path and `addpath -end`; a namespace over two folders; `run` on a folder off the path; the order in a `matlab.toml` and a `.prj` project; `genpath`; and a `.p`, `.mlx`, MEX or `.slx` file that wins. The tests of the lookup name the runs behind them, `matlab-checks-9.md` and `matlab-checks-10.md` included.

The addresses and the inventory:

- [x] A test with intersphinx shows that `Near` from another project is the chosen file, and that a link to an off-path file shows its path reference.
- [x] `matlab_link_shadowed_files_to_chooser_pages` stops the build with an error that says what happens now. No chooser page of a shared name is written, and an earlier one is removed.

Around it:

- [x] The skill `setting-up-a-project` tells how to export the path and to list a new folder, and does not name the include patterns, excluding a copy, or `mat.ambiguous` for the project's own names. Its table of warnings has the new ones.
- [x] The older entries of `docs/CHANGES.rst` that link a removed setting are corrected; the strict docs build finds them.
- [x] The gauntlet writes a `matlab_src_search_path` for each of its 15 projects. It is run after each half, each difference is explained, and a new Linux baseline is committed.
- [x] The time and the memory of a build of the largest project are in the PR, before and after.

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [x] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-25: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/420.
- 2026-12-24, decided by the maintainer: a plain folder below a private folder that the user lists on the search path counts as an ordinary folder. Its files, and those of its `+` and `@` folders, are found by name as those of any listed folder. Before, rule 6 allowed such a folder in the lists, while "What a folder has" left out every private file, so a listed `/private/x/` would have brought files that no name finds. MATLAB finds them once the folder is on the path ([matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md), section 3b).
- 2026-12-24: PR 26 adds the entry "An ordinary folder below a private folder is private too" to the page of deviations. It changes with this PR.
- 2026-12-24, decided by the maintainer: `scmd apidoc` lists the files of a folder such as `/private/x/` that is on the search path without `matlab_apidoc_private`. The decision covers only a folder that is on the search path. Files directly in a private folder, and those of a folder below one that is not on the search path, still need the setting.
- 2026-12-24: branch `1.0-pr-29-search-path`, from PR 28. Only planning files are changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 06 (PR 28), which is not built and waits for the maintainer. The table of hints that gets two rows here does not exist yet, and neither does the refusal of a path that names no file, which this PR needs for a file or folder that no list brings. PR 28 waited for PR 27, which is built now and in its agent review. The branch of PR 28 was cut before the code of PRs 25, 26 and 27, which this ticket builds on too; it comes in when PR 27 is merged into PR 28. The run on Windows that the ticket names is recorded on `1.0-rc` (`tests/matlab_runs/windows-R2026b.md`, sections 2 and 3). PR 28 had no review, so there is no lesson to add. This file is the version of `1.0-rc`, with the rules added there today on a plain folder below a private one; the record they link comes in with the code of PR 26.
- 2026-12-24, decided by the maintainer: with a class and a namespace of one name, `:mat:obj:` finds what MATLAB runs. PR 28 found the cases and left them for this PR ([its ticket](06-pr-28-refusals-and-hints.md)). The rule about `pkg.f` covered a static method only; it now covers constants, enumeration members and ordinary methods, and says that a static method, a constant or an enumeration member wins over a nested namespace.
- 2026-12-24, decided by the maintainer: whether "The type does not choose" (Q62) also holds between a class and a namespace of one name.
  - For the namespace object it does not: `` :mat:namespace:`Cls` `` goes on finding it. A namespace object has no path to write instead (`/+Cls` is refused), so nothing else could link it.
  - For a member it does, as Q51 says: `` :mat:meth:`Cls.f` `` links the function or class of the namespace, which MATLAB runs, and the member is written `/Cls.m.f`. PR 28 tells users to write the typed role, so the user guide's section changes with this PR.
- 2026-12-25: the block is lifted: PRs 24 to 28 are merged into `1.0-rc`, and `1.0-rc` is merged into this branch. The building starts from there. This file has the rules and the acceptance criteria of `1.0-rc`, with the comments of both sides.
- 2026-12-25, built in two halves, `ab476cb1` (the settings and the index) and `d2a6a4ea` (the lookup, the warnings and the addresses), and `68c0b0a1` with what two fresh reviews found. How points that the ticket leaves open were read, for the maintainer to check. The first four touch what freezes at 1.0.0:
  - An object without a file that has the name of a namespace (`mat:function:: geom` beside `/+geom/`) is found by no name, since step 8 has the namespace first. Its reference is its name, so `objects.inv` has two items that say `geom`.
  - In `objects.inv` a folder of a namespace has `-` in two cases: the namespace has several folders, or a class has its name. Another project cannot tell them apart, so `geom` finds the described folder there in both cases.
  - `Cls.sub` is the static method also when no page describes it, so the namespace `+Cls/+sub/` then has no address of its name. The name does not move when the method gets help text.
  - A nested namespace object is found by its short name after `mat:namespace::` by `:mat:namespace:`, not by `:mat:obj:`. After `mat:namespace:: geom`, the name `geom` finds `/+geom/geom.m` where there is one.
  - A class's own name in its own content is the class for `:mat:class:`, a directive and "See also", and its constructor for `:mat:obj:` and `:mat:meth:`.
  - A namespace's name links its one described folder when no page describes the namespace, and nothing when several are described.
  - Roles know the members that the pages describe. So an undocumented method of the current class does not keep a role from a file of its name. In the content of a class, `mat:autofunction:: plain` is refused when the class has a method `plain`.
  - The own name in the help text of a shadowed file links the file that shadows it, as the example of the ticket has it.
  - The second try without letter case is for "See also" only.
  - A name in "See also", in help text and in a `classdef` line warns once in a build, at its line in the MATLAB file, in every build until the cause is gone.
  - `mat.shadowed` and `mat.undescribed` count only files in the folders that are searched. The type of a parameter (`:param Near a:`) gives `mat.undescribed` too.
  - A Markdown link of MyST that names no file, `[](f)`, gives MyST's own warning, not `mat.undescribed`.
  - A superclass that an off-path file and another project both have is text with `mat.off_path`, no link to the other project.
  - A role to a shadowed, off-path or private file of another project shows its path with `()`. An external link falls back to an object of another type.
  - A hint for the name of an off-path or private file is given only when a page describes that file.
  - An object described with the `:reference:` of a file the project lacks is found by name last.
  - A listed folder whose name, or that of one above it, starts with `.` gives `mat.config`. A listed Sphinx output folder brings nothing and gives no warning. A file in a plain folder that no list names is silent, also with a bad name, and so is a link out of the root that no list names. An entry of the changes for a file that is no MATLAB file is silent.
  - The advice to list a folder looks only at files directly in it, and is not given for a folder that cannot be listed.
  - `scmd quickstart` leaves out folders of the MATLAB project that are excluded, missing or refused by the setting, and names them in its report.
  - `scmd apidoc` still warns `mat.apidoc` for each name of several files.
- 2026-12-25: MATLAB was run for the export ([checks 21](../../../tests/matlab_runs/matlab-checks-21.md), R2024b and R2026b) and for the order of the lookup ([checks 22](../../../tests/matlab_runs/matlab-checks-22.md), also R2025b), on Linux. Nothing was run on macOS or for the export on Windows.
- 2026-12-25: the full Windows gauntlet with `--jobs` ran from the `1.0-rc` head `0503548c`, deliberately before the PR 29 package changes. It reports 0 problems across all 15 projects; every repeated `scmd apidoc` changes nothing, every build has the expected exit code, and every serial and `-j auto` build is identical. Its `results.json` replaces `test_slow/gauntlet/summaries/windows.json` on this branch. All 15 projects differ from the old PR 26 baseline: PR 27 changes the bytes of every page and adds three matpower warnings; PR 29's link changes are still in the Linux baseline only.
- 2026-12-25: the full Linux gauntlet with `--jobs` ran again at `e4efe871`, after the review's fixes: 0 problems, and all 15 projects are identical to the baseline of `68c0b0a1`. Its `results.json` is the new `linux.json`. The 21 `mat.off_path` of matnwb stay. With the entries that they advise, each name finds its script and the warning is gone, but the name becomes code text and no link: the four scripts are in a plain folder inside `/tutorials/private/`, which `scmd apidoc` leaves out, so no page describes them. With a page that describes them, all are links. The docs said that the entry makes the name a link. Decided on 2026-12-25: the warning stays, and the docs now say that the name finds the file and is a link when a page describes it. Checked with builds with and without that page, for "See also" and for a superclass.
- 2026-12-25: the full Windows gauntlet with `--jobs` ran at `e4efe871`, after the review's fixes: 0 problems in all 15 projects, and every `-j` build is identical to the serial one. Its `results.json` is the new `windows.json` (`ba068701`). It differs from the run at `0503548c` in 14 projects, not in matlab2tikz, with the causes of the Linux run after the lookup: `mat.ambiguous` falls to 0 (with `all`, 3168 in matpower, 344 in fieldtrip, 22 in vhlab-toolbox-matlab, 4 in WEC-Sim and 1 in chebfun; with `conf`, 615 in matpower), matnwb has 21 `mat.off_path`, widgets-toolbox has 3 HTML files fewer, and the bytes of the HTML change. Each warning type has the same count as on Linux, but for the `-j` builds of matpower.
- 2026-12-25: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/420.
