# 09: Choices frozen at 1.0: K1 and K2

Type: grilling
Status: resolved

## Question

The eight items "accepted for now" on 2026-12-13 and about 19 smaller choices of the specs were never put to the maintainer one by one (`.scratch/big-update-try-2/open-points.md`, "Accepted for now" and "Smaller choices in the specs"). Most are names, exit codes and warning texts that 1.0.0 freezes. Confirm or flag each, checking against P1.

## Sources

- [triage K](../triage.md#k-choices-never-put-to-the-maintainer-one-by-one)
- `.scratch/big-update-try-2/open-points.md`

## Answer

Grilled on 2026-12-23. K1 and K2 of [the triage](../triage.md) are decided: every choice was checked against the specs, the code and P1, and all but three stand or were replaced by an earlier ticket. Five rows are new, K3 to K7, all **before**: K3, K6 and K7 change a choice, K4 extends one, and K5 closes a gap of the search path. No row is "after".

| Row | Decision                                                                                                    |
| --- | ----------------------------------------------------------------------------------------------------------- |
| K1  | **confirmed**, as below; item 4 is widened by K4 and K5, item 7 is changed by K3.                           |
| K2  | **confirmed**, as below, but for the type name in autodoc events (K6) and the JSON key `kind` (K7).         |
| K3  | **before**: the quickstart writes its git lines into the docs folder.                                       |
| K4  | **before**: a file that is not parsed fails the API check.                                                  |
| K5  | **before**, in the PR that brings the search path: a listed folder that does not exist fails the API check. |
| K6  | **before**: the autodoc events get `method` for a static method.                                            |
| K7  | **before**: `object_type` replaces `kind` in `api-check.json`.                                              |

### New work

**K3, the quickstart's git lines.** Today it adds `*.bat text eol=crlf` to the project's root `.gitattributes`, which covers every `.bat` file of the project: in a scratch repository a committed `build.bat` with CRLF line ends showed as modified right after. That breaks the promise that `git status` shows exactly the quickstart's edits. It writes `<docs>/.gitignore` (`/_build/`, and `/API/` when the API pages are generated before each build) and `<docs>/.gitattributes` (`make.bat text eol=crlf`) instead; in the same scratch test `build.bat` was left alone. The root's `.gitignore` and `.gitattributes` are not touched. Outside the docs folder it then writes only `pyproject.toml`, through `uv add`, still without a question, and the answers file when the user saves it. The guide, the skill `setting-up-a-project` and the `CH-QSTART` snapshots change with it.

**K4, files that are not parsed.** A file counted as "not parsed", such as a damaged `.mlapp`, was not checked, as an unreadable one was not, so it fails the check with exit status 1 too. The ignore patterns are asked before the "unreadable" and "not parsed" tests, so `matlab_api_check_ignore_patterns` is the way out for both. An unreadable folder fails as it does today.

**K5, a listed folder that does not exist.** In `matlab_src_search_path` or `matlab_src_off_path_folders` it gives `mat.config` in every build ([the search path](../search-path.md), section 1, rule 7). The API check fails too, as it does for an entry of `matlab_api_check_files` that matches nothing: a renamed folder would go unchecked otherwise.

**K6, static methods in autodoc events.** `autodoc-process-signature` and `autodoc-process-docstring` get `method` for a static method, as from Sphinx's autodoc and from 0.x. `staticmethod`, as built, is not among the values Sphinx documents, and a handler with `what == "method"` skipped static methods without a word. The page still writes `mat:staticmethod`. `autodoc-skip-member` gets the type of the class and does not change.

**K7, `object_type` in `api-check.json`.** Each finding has the name of its object type: `attribute` for a property (was `property`), `staticmethod` for a static method (was `method`), the others as before. In `summary.checked` the key `property` becomes `attribute`, and `method` goes on counting static methods with the others. The text report still says "properties". The API check guide lists the values.

### Confirmed as built

- **Config.** `matlab_src_dir`, also as `None`, is an error. An unknown `matlab_*` name is refused, also one that another extension registered; loosening that later breaks nobody. A project's `matlab_external_names` replaces the default list, because users may want to drop our defaults; there is no `DEFAULT_EXTERNAL_NAMES` to import.
- **Pages.** `matlab_class_signature` alone decides the class signature. A relative path in embedded text is read from the folder of the file it is written in. A listing leaves out a file without a classification. The index entry of a folder is `/+geo/ (folder)`, with the leading `/` of the lookup rules. A bad option is a `mat.directive` error; the rules for `autodoc_default_options` and for what a listing or a class hands on stand.
- **Builds.** Parse-stage warnings come in every build. A page that only has roles is written again, not read again. Turning stable addresses off removes every file that carries the marker.
- **Commands.** `scmd apidoc` exits with 2 for a template that fails and with 1 for a write that fails, and warns about page names that collide. `scmd skills install` counts a link that points nowhere as existing. A dry run of the quickstart writes nothing, and it counts the namespaces of the project index.
- **API check.** Anything unreadable fails it. A folder read only in part is warned about and does not fail it. A finding from an included file has no `file` key.
- **Parsing.** An `Access` value that MATLAB refuses counts as public ([checks 8](../../../tests/matlab_runs/matlab-checks-8.md), section 1). XML has no depth limit.
- **Other projects.** An ambiguous name warns for the plain role too, and the namespace name of a folder follows MATLAB's rules.
- **Warning texts** stand. They can change after 1.0.0; the subtypes cannot.

### Settled or replaced by something else

| Choice                                                                      | By                                                                                             |
| --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| MATLAB's results for the issues 23, 28, 31; help after the code of a script | decided on 2026-12-13                                                                          |
| `function = 1;` is a function without content                               | [the lookup rules](../lookup-rules.md), section 3: no classification, one `mat.invalid_matlab` |
| How `mat:autofolder` reads its argument; a name in `:members:`              | the lookup rules, section 6                                                                    |
| The hints of `mat.ambiguous`                                                | [the search path](../search-path.md), section 7: only names in other projects are ambiguous    |
| An app in a class folder                                                    | [ticket 14](14-naming-rules-of-mlapp.md)                                                       |
| Which PR closes which GitHub issue                                          | those PRs are merged                                                                           |

**For [ticket 12](12-draw-the-stack.md).** K3 touches the same files as F1, F2, F4 and F6. K4 and K7 are one change to the API check; K5 needs the search path. K6 is small and depends on nothing.
