# The search path: how the tool picks the file MATLAB picks

Settled on 2026-12-23, from the grilling of [ticket 15](issues/15-model-the-matlab-path.md) and [the review](sources/search-path-review.md) of its draft (findings F1 to F17). [Ticket 16](issues/16-search-path-into-the-lookup-rules.md) brought [the lookup rules](lookup-rules.md) in line on the same day and settled four points this file left open (Q62 to Q65 there). Their section 7 is the lookup order in full.

Aim: a name in the docs finds the file MATLAB finds. The tool never runs MATLAB, so the user exports the search path from MATLAB and checks it in.

It lands before 1.0.0: a required setting cannot be added later without breaking every project.

## 1. The settings

```python
matlab_src_code_project_root = "../src"
matlab_src_search_path = ["/tools/", "/v2/", "/v1/"]
matlab_src_off_path_folders = ["/examples/", "/examples/advanced/"]
matlab_src_search_path_changes = {
    "/v1/Plain.m": {"current_folder": "/v1/"},
    "/tools/report.m": {"top": ["/v1/"], "bottom": ["/examples/"]},
    "/examples/advanced/": {"top": ["/examples/"]},
}
matlab_src_exclude_patterns = [...]
matlab_warn_shadowed = False
```

1. **`matlab_src_search_path`**: the project's folders in MATLAB's order, first wins. Folders only: no files, no patterns. Relative to the project root. MATLAB's own folders and folders outside the root are not in it. Required whenever `matlab_src_code_project_root` is set; leaving it out is a config error that shows how to export it. `[]` is allowed.
2. **`matlab_src_off_path_folders`**: folders to document that are not on the search path (examples, tests). The same kind of entry, and the same rule 4. It replaces `matlab_src_include_patterns`. A pattern would not do: `examples/*` misses what is in `+pkg/`, `@C/` and `private/`, and `examples/**` takes every plain subfolder too.
3. **`matlab_src_search_path_changes`**: what a file's code does to the path that a static tool cannot see (`addpath`, `cd`). The key is a file, or a folder for the files that folder brings (rule 4), so not those of its plain subfolders. A file's own entry replaces its folder's entry completely. The value has `top` and `bottom` (ordered lists of folders) and `current_folder` (one folder), each optional. A folder in `top` or `bottom` that is on the search path already moves there, as `addpath` moves it.
4. **What a listed folder brings**: its own files and what is in its `+`, `@` and `private/` folders. Never a plain subfolder, one inside a `+`, `@` or `private` folder included.
5. **A file in no list** is left out, and the build does not report it. A path reference to it is `mat.not_found`, with the hint to list its folder. A folder above a listed one is still a folder of the project, without files of its own (Q65).
6. **How an entry is written**: as a path reference, with a leading `/`; a missing final `/` is accepted. The root is `/`.
7. **A folder or file that does not exist** gives a `mat.config` warning, in all three settings, and brings nothing. An excluded folder is not checked. A folder of `matlab_src_search_path` or `matlab_src_off_path_folders` that does not exist also fails the API check ([ticket 09](issues/09-choices-frozen-at-1.0.md), K5).
8. **A config error**, in all three settings: a `+`, `@`, `private` or `resources` folder (`addpath` refuses each) as a folder, a folder outside the root, wrong letter case, the same folder twice in one list or in both `top` and `bottom`, a folder in both the search path and the off-path folders, and an entry of `matlab_src_search_path_changes` that names something in neither list. A plain folder inside a `+`, `@` or `private` folder is allowed, as in MATLAB. One below a private folder that the search path lists counts as an ordinary folder: its files and those of its `+` and `@` folders are found by name, and apidoc lists them without `matlab_apidoc_private` (decided on 2026-12-24). These are checked before rule 7: a folder that exists in another letter case is an error, not missing, and so is one in `top` or `bottom` that is in neither list.
9. **Excludes win**, and apply before the path chooses: an excluded file is treated as if it did not exist, so the next file of that name is found.
10. **Sidecar docs**: the folder of a sidecar doc must be in one of the two lists too.

## 2. Lookup of a MATLAB name

For a name in a file's help text or in the content of its description, after members of the current class and names in the current namespace:

1. the file's private folder
2. `current_folder`
3. `top`
4. the search path
5. `bottom`

- **A superclass** skips the current class, the current namespace and step 1: MATLAB refuses a private superclass and never tries the class's namespace.
- **An off-path file** has its own folder as `current_folder`, unless its entry sets `current_folder`. For a file in a `+`, `@` or `private` folder that is the plain folder above, from which MATLAB runs a test there ([MATLAB checks 6](../../tests/matlab_runs/matlab-checks-6.md), check 1). An entry with only `top` or `bottom` keeps that default. This is what MATLAB's `run` does.
- **A file on the search path** has no current folder unless its entry gives one. MATLAB gives a file's own folder no precedence.
- **On a page**, `mat:currentfolder` is the current folder and comes before the search path. It does not take the folder's entry in `matlab_src_search_path_changes`. The content of a file's description uses that file's lookup.
- **A relative path** (`./f.m`) in a file's text is read from the file's own folder, also when the file has no current folder for names.
- **A name in a namespace** (`pkg.f`) that several listed folders have goes by the same order. The contents of a namespace's folders are merged.
- **An off-path file is found by its bare name** only through a current folder or an entry. A path reference always finds it. A namespace object is no file: its name finds it wherever its folders are (Q64).
- **Two files of one name in one folder**: MATLAB's fixed order: `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m` ([MATLAB checks 9](../../tests/matlab_runs/matlab-checks-9.md)).
- **The type a role or directive names does not choose**: the path chooses the file, then the type is checked (Q62).
- So two files of the project never tie, and `mat.ambiguous_superclass` (ticket 05, not written yet) is dropped.

## 3. What stays documented

- A shadowed file is documented and listed like any other, and is reached by its path reference.
- An off-path file is documented and listed by apidoc like any other. One below a private folder still needs `matlab_apidoc_private`. It gets no `mat.not_callable` for being off the path; a bad name still does.
- **Stable addresses.** A name has an address (`mat/name/Near`) only when the search path chooses a file for it and a page describes that file. A namespace object and an object without a file keep theirs (Q64). Every object keeps its `mat/ref/` address. There is no chooser page for a shared name, and `matlab_link_shadowed_files_to_chooser_pages` goes. Chooser pages stay for case twins.
- **`objects.inv` follows the same rule**, so another project that writes `Near` gets the file this project's search path chooses, and never an off-path file. How the inventory says so is in [the lookup rules](lookup-rules.md), section 9.

## 4. Warnings

| Type              | Default                                    | When                                                                                                                                                                                                                                                                                           |
| ----------------- | ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mat.shadowed`    | off; on with `matlab_warn_shadowed = True` | A name is used and the path chose one of several files. It names the chosen file and the shadowed ones. A name nobody uses gives none, and neither does one used in a file that has an entry in `matlab_src_search_path_changes`.                                                              |
| `mat.off_path`    | on                                         | A superclass or a name in help text is found nowhere by the file's lookup, but an off-path file has it. It names that file and the entry to add. On a page, such a name is `mat.not_found`, with the path reference to write.                                                                  |
| `mat.undescribed` | on                                         | The chosen file has no page, and a shadowed file of that name has one (Q63). The name stays text and never links a shadowed file. It names the chosen file and the described one. None when the chosen file is private: `fieldtrip` has 91 private names that are also public names elsewhere. |
| `mat.ambiguous`   | on, always                                 | A name matches objects in several other projects' docs. No path settles that.                                                                                                                                                                                                                  |

## 5. How the user gets the lists

- **The export.** The docs show how to export the search path from MATLAB with the project open and its start-up code run, and how to read a long list from a text file in `conf.py`. It resolves links in the root, because `path` holds resolved folders, and drops folders outside the root, folders that bring no MATLAB code, and everything below a folder whose name starts with `.`.
- **`scmd unlisted-folders`** lists the folders below the root that hold MATLAB code and are in no list, as lines to paste. It needs no MATLAB. It is how the off-path folders are found (87 for `bidspm`, 141 for `fieldtrip`), and the docs propose it as the CI check for a stale list. The build does not run it. It takes the docs folder and no other option, and exits with 0 when there is none, 1 when it lists some and 2 for an error ([ticket 21](issues/21-what-the-recheck-found.md)).
- **The quickstart** writes the search path:
  - from `matlab.toml`, in its order, with the project root first, since MATLAB puts it there though it is not listed;
  - from a `.prj` project, sorted folder by folder, as R2025b and later do;
  - with neither, the folders `genpath` would give for the project root, so only folders below it, without those the export drops. A comment says that the order is a guess and how to export the real one, and the report lists the names whose chosen file depends on the order.

## 6. Deviations and limits

For the page "Where matlabdomain differs from MATLAB":

- Before R2026a, MATLAB prefers a class folder to a function or script of the same name, whatever the path order, in the current folder too. The tool goes by path order for every `matlab_version`. MATLAB warned about the case in those releases (run in R2024a, R2024b and R2025b; R2026a and R2026b go by path order: [MATLAB checks 10](../../tests/matlab_runs/matlab-checks-10.md), section 1).
- A `.p`, `.mlx`, MEX or Simulink file can win in MATLAB. The tool does not index those files, so it finds the next one.
- One state per file: a file that calls `addpath` halfway through has one path.
- An entry does not carry over to the files that its file calls. In MATLAB they see the changed path too.
- One search path per docs build. `rmpath` has no setting.

## 7. What goes

- Settings: `matlab_src_include_patterns`, `matlab_link_shadowed_files_to_chooser_pages`.
- `mat.ambiguous_superclass`, and the sentence "Members inherited from Near are not listed: several classes have this name".
- `mat.ambiguous`, its advice text and the chooser rule for the project's own names, help text included.
- The deviation "No search path", and P1's one standing exception.
- The quickstart's exclude suggestions made from the project path, and its duplicate names line in its present form.

[The review](sources/search-path-review.md), section 5, lists the code and specs these are in.

## 8. Not checked

- Windows and macOS: separators, letter case, the order of `genpath`.
