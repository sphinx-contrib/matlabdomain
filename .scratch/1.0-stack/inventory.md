# Inventory: the work decided "before" 1.0.0

The facts behind [the spec](spec.md), which says what goes in which PR. Made on 2026-12-23 from the branch `1.0-unaddressed-issues` at `3087caf0`; what ticket 21 of `1.0-open-issues` settled afterwards is worked in. Files were found by grep: check them when a PR starts.

How to read it:

- **P/** is `sphinxcontrib/matlab/`, **T/** is `tests/`, **CH/** is `tests/characterization/`, **D/** is `docs/`. "x.py+md" is a module and its spec. (new) marks a file that does not exist yet.
- Files were found by grep on this checkout. "Likely" marks a file or snapshot inferred from what the module does, not from a direct hit.
- **Size** is an estimate of changed lines in package, specs, tests and docs, without recorded snapshots: S under 200, M 200 to 800, L above. Nothing was built.
- **PR** quotes what a ticket says about the PR; "none" when no ticket says anything.
- **Row** "no row" marks work that no triage row holds.
- LR is `lookup-rules.md`, SP is `search-path.md`.

Two facts hold for every entry:

- `1.0-rc` does not have the skill `migrating-from-0x`, `CH/test_ch_skills.py` or the `CH-SKILLS-*` snapshots. They are only on PR 21's branch (and here). An entry can change `setting-up-a-project`, not `migrating-from-0x`; that part is in E72.
- Each PR writes the release notes (`D/CHANGES.rst`) of what it changes, and nothing else in them (ticket 08).

---

## A. Ground work

**E01. Planning files on `1.0-rc`** (no row; triage "How the work runs", ticket 12)

- Changes: `.scratch/1.0-open-issues/`, the four topic folders, `release-1.0.0/`, ADR 0004 and 0006, `GLOSSARY.md`, the edited files of `big-update-try-2/` and CHF-66. Copied, never merged from this branch.
- Snapshots: no. Size: L in text, no code. After: nothing; the loop sees a ticket only once it is on `1.0-rc`.
- PR: its own PR before PR 23, or part of PR 23: ticket 12 decides.

**E02. The gauntlet's runner** (J7)

- Changes: `test_slow/gauntlet/` (new here): `gauntlet.py`, `compare.py`, `fetch.py`, `projects.py`, `projects.toml`, `projects.lock.toml`, `README.md` from `big-update`, and a new Linux baseline. Not `scenarios.py`, not `combine_coverage.py`. One module name changes (`sphinxcontrib.matlab_cli` to `sphinxcontrib.matlab.cli`). `test_slow/` is not on `1.0-rc`.
- Snapshots: no; a baseline of its own (the old one is 2,257 lines of JSON). Size: L (about 1,100 lines of Python).
- After: nothing. Before every change to lookup, parser or output, so the baseline is from before them.
- PR: "part of the first PR of the stack". Run by hand after each PR that changes lookup, parser or output, about 11 minutes.

**E03. `--cov` at the front of `addopts`** (J4)

- Changes: `pyproject.toml:299`. Snapshots: no. Size: S. After: nothing. PR: "fits any PR, the first best".

**E04. The four specs and plans of `big-update`** (M3)

- Changes: `.scratch/matlab-help/`, `.scratch/matlab-markup/` (new), from `big-update:docs/developer-guide/matlab-{help,markup}-{spec,plan}.rst` (347, 165, 539 and 256 lines). Copies only.
- Snapshots: no. Size: L in copied text. After: nothing; before the release step that deletes `big-update`. PR: none ("small, depends on nothing").

**E05. A pre-release tag makes a GitHub pre-release** (M7)

- Changes: `.github/workflows/push-master.yml`, job `github-release` (`gh release create` has no `--prerelease`).
- Snapshots: no. Size: S. After: nothing; before `1.0.0rc1` is tagged. PR: none.

## B. MATLAB releases and the parser

**E10. tree-sitter-matlab 1.3.5** (A6, CHF-70)

- Changes: `pyproject.toml:58`, `uv.lock`, `.pre-commit-config.yaml:78`, `T/test_m_parser.py` (the `BROKEN` and `BROKEN_OBJECTS` rows; `garbage-inside`, line 725, loses the type `double`), `D/reference/known-issues.rst` (`known-issue-chf-70` goes), `.scratch/characterization/issues/70-*.md` (`done`), `D/CHANGES.rst:26`.
- Snapshots: yes: CH-CLASSIFY-01 (`blockCommentIncomplete.m` warns at line 3). Size: S.
- After: E02 (the gauntlet compares the parser). `T/test_documentation.py` needs entry and issue changed together. PR: none.

**E11. Known issue: a tab after a command's name** (J10, tree-sitter-matlab 02)

- Changes: `D/reference/known-issues.rst` (label `known-issue-tree-sitter-matlab-02`), `Known issue: yes` in the ticket, in one commit. The report upstream is posted by the maintainer or with their word, and linked. No workaround.
- Snapshots: no. Size: S. After: "with or after the pin of 1.3.5".

**E12. R2026b is supported and the default; a later release is refused** (P4, ticket 04, ticket 11 "For the stack")

- Changes: P/naming.py+md (`DEFAULT_VERSION`, a newest-supported check in `MatlabVersion.parse`, a new message; today only "older than R2024a" is refused), P/config.py+md, P/quickstart/detect.py+md (`DEFAULT_VERSION`; also a project that names a later release), P/quickstart/command.md, P/walk.py+md; `D/reference/configuration.rst:86`; `T/test_naming.py`, `test_config.py`, `test_quickstart_detect.py`, `test_quickstart_report.py`, `test_filetype.py`, `test_m_file_type.py`, `test_mlapp_file_type.py`, `test_walk.py`.
- Snapshots: yes: 43 lines in 26 files name R2026a, mostly "not callable in MATLAB R2026a" (CH-ANCHORS-08, CH-APICHECK-02/03, CH-APIDOC-01/02, CH-CLASS-06, CH-CONFIG-06, CH-FAULT-01/08, CH-NAMES-04/06/08/10, CH-QSTART-04/06, CH-REFS-07).
- Size: M. After: E13. Shares snapshots with E24. PR: none.

**E13. The assessment of R2026b** (P4)

- Runs already recorded: checks 4 (ticket 04), 9 (ticket 14), 10 (ticket 19), 11 (ticket 20). Known differences from R2026a: only the syntax lines from `arguments` blocks. No ticket says what else has to be looked at or when it is done.
- Changes: text, unless something is found. Snapshots: no. Size: S. After: nothing; before E12. PR: "before work in the stack".

**E14. The recorded MATLAB runs get a place that lasts** (no row; P5, ADR 0006 line 29: "kept beside the test that pins the behaviour")

- Changes: a folder below `T/` (new) for `sources/matlab-checks*.md`, `release_claims.m`, `mlapp_naming_rules.m`, `class_sub_edges.m`, `priv_below_sub.m`, or for what the tests need of them. They are only in `.scratch/1.0-open-issues/sources/`, which PR 22 removes.
- Snapshots: no. Size: M in moved text. After: nothing; with or after the PRs whose tests cite the runs; before PR 22. PR: none.

## C. Paths written on a page and the path reference

**E20. A path reference starts with `/`** (P3; LR 1, 6.1, 6.2, 6.4, 6.7, 9)

- What: identity `/tools/f.m`, root `/`, namespace object `/+a/+b`; `./` and `../` relative; quotes go; `mat.name_spacing` goes; anchors `mat-/...` and `mat-` plus the MATLAB name for an object without a file; `mat/ref` followed by the reference; the inventory and all advice print the `/`; the index entry of a folder is `/+geo/ (folder)`; shown names (LR 6.12). `output_names.md` states B3's one rule per context with the leading `/`.
- Changes: P/naming.py+md, resolution.py+md, domain.py+md, documenters.py+md, class_documenters.py+md, folder_documenters.py+md, help_text.py+md, embedded.py+md, external.py+md, html_output.py+md (with its script and `mat/refs.js`), output_names.py+md, page_records.py+md, sidecars.py+md, objects.py+md, index.py+md, walk.py+md, model.md, reporting.md, api_check/{rules,builder}.py+md, apidoc/{command,pages}.py+md and its templates, quickstart/{report,detect}.py+md; most module tests; `T/domain_probe.py`, `T/embedded_probe.py`, `CH/charsnap.py` (likely); `D/user-guide/{directives-and-roles,auto-directives,help-text,sidecars,stable-addresses,apidoc,api-check}.rst`, `D/reference/{configuration,warnings}.rst`, `README.rst`; skill `setting-up-a-project`.
- Snapshots: yes, nearly all: 97 scenario folders hold an anchor or a `mat/ref` address. Also the pages of fixture projects that write a path without `/`.
- Size: L, the widest entry. After: E01, E02. Freezes at 1.0.0. PR: "the paths PR" (B3's sentence).

**E21. Reading order, white space, the whole argument line** (P3; LR 6.6, 6.7, 6.9)

- Changes: P/naming.py+md (`parse_reference`), domain.py+md (`split_signature`, the directives' argument, the roles' white space), documenters.py+md; tests of the three; `D/user-guide/directives-and-roles.rst`.
- Snapshots: few (likely CH-NAMES-06/07, CH-ANCHORS-07/08). Size: M. After or with E20.

**E22. Refusals and hints for near misses** (P3; LR 6.3, 6.5, 6.8, 6.13, 6.14; Q28, Q29, Q32, Q44, Q45, Q48, Q50, Q52, Q59)

- What: a hand-written path that names nothing is refused; the hint table of rule 8; a hand-written member its file lacks is refused outside the class; a member key in class content never starts with `/`; folder arguments. Members no file declares are described objects with a path reference (Q54).
- Changes: P/domain.py+md, documenters.py+md, folder_documenters.py+md, resolution.py+md, page_records.py+md (likely); their tests; `D/user-guide/{directives-and-roles,auto-directives}.rst`, `D/reference/warnings.rst`.
- Snapshots: yes: CH-REFS-02/04/05, CH-NAMES-07/08, CH-NSPACE-02/04 (likely more). Size: L.
- After: E20. The two hints about lists and off-path files need E31.

**E23. The items of `:members:` and `:exclude-members:`** (P3; LR 6.11, 4; Q26, Q44)

- Changes: P/folder_documenters.py+md, class_documenters.py+md, documenters.py+md (option parsing), their tests, `D/user-guide/auto-directives.rst`. An item may be a file name (`run-analysis.m`, `Contents.m`); one with `/` is refused.
- Snapshots: few. Size: S. After: E20.

**E24. Callable, by name, place and classification** (P2; LR 5.1, 5.2)

- What HEAD lacks: `matlab_name` and `not_callable_reason` take only `is_class`, so every keyword stem in a namespace has no name; the rules let a script and a function directly in a `+` or `@` folder have one (as decided on 2026-12-24).
- Changes: P/naming.py+md, filetypes/m/file_type.py+md, filetypes/mlapp.py+md, filetype.py+md (contract); `T/test_naming.py`, `test_m_file_type.py`, `test_mlapp_file_type.py`; `D/reference/warnings.rst`.
- Snapshots: few (likely CH-NAMES-06/08). Size: M. After: nothing in code. Together with E25 and E26.

**E25. `mat.not_callable`: its reasons and what such a file gets** (ticket 17, no row; LR 5.4, Q40)

- What: a private class or app gets the warning with a reason of its own; every other file below `private/` that is not callable is warned about too, and one that the folder above can call is not (Q40, and decided on 2026-12-24); shadows nothing; no apidoc entry, no listing unless named, no API check; one quickstart line "Not callable (N)".
- Changes: P/naming.py+md (reason 6), filetypes/m/file_type.py+md and filetypes/mlapp.py+md ("no warning below a private folder"), folder_documenters.py+md, apidoc/pages.py+md, api_check/builder.py+md (likely), quickstart/report.py+md; tests of each; `D/reference/warnings.rst`.
- Snapshots: yes: CH-APIDOC-01/02 (not-callable files leave the pages), CH-NAMES-08, CH-FAULT-01, CH-APICHECK-02/03 (likely). Size: M.
- After or with E24. PR: "the PR that changes `mat.not_callable`".

**E26. A private folder below a subfolder of a class folder** (ticket 20, no row)

- Changes: P/naming.py (`_private_name` loses its class-folder check), P/naming.md (the private row of "Names", the third case of reason 6), `T/test_naming.py` (the rows of `@C/sub/private/y.m`; `6-below-sub` and `6-below-sub-run` go).
- Snapshots: no. Size: S. PR: "the PR that changes `mat.not_callable`", beside E25.

**E27. Classification and files MATLAB reads by name** (P2; LR 3, 4)

- What HEAD lacks: a script with local functions first (Q53); a help-only file beside a P-file is a function (Q36); the names compared with their case, only in a plain folder, with `startup` and `finish` added (HEAD compares without case, anywhere); such a file is found by path only; no classification for a file that parses as another type (see the finding on LR line 47).
- Settled (ticket 21, R4): the index asks the parser for files that start with `function` or `classdef` and skips those whose type cannot change; a script whose local functions come first has the comment block at its top as help text, or none. `index.py+md` ("No parsing") changes with it.
- Changes: P/filetypes/m/file_type.py+md, filetypes/m/parser.py+md, index.py+md (siblings of a `.p` file), filetype.py+md, resolution.py+md; `T/test_m_file_type.py`, `test_m_parser.py`, `test_index.py`; `D/user-guide/auto-directives.rst`, `D/reference/warnings.rst`.
- Snapshots: yes: CH-CLASSIFY-04, CH-CLASSIFY-05/06, CH-APIDOC-* that hold `Contents.m` (likely). Size: M. After: nothing in code; the classification must be settled for E24.

**E28. Sidecar docs take a literal path** (P3; LR 8, 9, 6.14; Q17, Q33, Q50)

- Changes: P/sidecars.py+md, naming.py+md (`mat-sidecar-` anchor), domain.py+md, page_records.py+md; `T/test_sidecars.py`; `D/user-guide/sidecars.rst`.
- Snapshots: CH-SIDECAR-01/02/06/07, CH-APIDOC-01. Size: S to M. After or with E20.

**E29. Patterns may start with `/`** (P3; LR 5.4 rule 10; Q27, Q42)

- Changes: P/walk.py+md (`normalize_pattern`, `Selection`), config.py+md, api_check/{builder,rules}.py+md; tests; `D/reference/configuration.rst`, `D/user-guide/api-check.rst`. For `matlab_src_exclude_patterns`, `matlab_api_check_ignore_patterns`, `matlab_api_check_files`.
- Snapshots: no. Size: S. With E20, so a printed path can be pasted.

**E30. The wording: superclass** (no row; ticket 05, "The words")

- Changes: 92 lines of docs and specs have the word "base": `D/user-guide/{auto-directives,directives-and-roles}.rst`, P/class_documenters.py+md, config.py+md, documenters.md, embedded.md, index.md, objects.py+md, resolution.md, skill `setting-up-a-project`.
- Snapshots: only the skill's copy, on PR 21's branch. Size: S. PR: "the PR that touches them changes" the words.

## D. The search path

**E31. The settings, and what the index holds** (no row; ticket 15; SP 1, LR 2)

- What: `matlab_src_search_path` (required with a project root), `matlab_src_off_path_folders`, `matlab_src_search_path_changes`, `matlab_warn_shadowed`; `matlab_src_include_patterns` goes; the config errors and `mat.config` warnings of SP 1.7 and 1.8; a listed folder brings its own files and its `+`, `@` and `private/`; Q65; a sidecar doc's folder must be listed (SP 1.10).
- Changes: P/config.py+md (its rows, removed names, messages), walk.py+md (`ProjectSettings`, `Selection`, `literal_folders`), index.py+md, sidecars.py+md, domain.py+md (the hint for a file that is left out, `_left_out`), extension.py+md (likely); `T/test_config.py`, `test_walk.py`, `test_index.py`, `test_sidecars.py`, `test_domain.py`; `D/reference/configuration.rst`, `D/user-guide/{building,apidoc,directives-and-roles,sidecars}.rst`, `README.rst`.
- Snapshots: CH-CONFIG-02/05/09, CH-APIDOC-07 name `include_patterns`; every build through E40. Size: L.
- After: E20 (entries are written as path references). With E40, since a required setting breaks every project that does not have it.

**E32. The lookup order by the search path** (no row; C1 as replaced; ticket 16; SP 2, LR 7)

- What: steps 2.1 to 2.8, `top`, `bottom`, `current_folder`; precedence between folders and in one folder (`f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m`); the path chooses before the type (Q62, which reverses a part of FT1-R8); file before member; a namespace function before a static method; namespace objects always found (Q64); superclasses through steps 2.4 to 2.7; what a `+` or `@` folder has; a second try without case in help text (Q56); `Class/method` in "See also" (Q46).
- Changes: P/resolution.py+md, index.py+md (`find_file`, the name table), naming.py+md (`visible_from`), objects.py+md (`bases`), domain.py+md, documenters.py+md, folder_documenters.py+md, class_documenters.py+md, help_text.py+md, page_records.py+md (`names`); `T/test_resolution.py` and the tests of each; `D/user-guide/{directives-and-roles,help-text,auto-directives}.rst`; "the lookup order of ADR 0004" becomes ADR 0006 in resolution.py, resolution.md, naming.md, objects.md.
- Snapshots: yes: CH-FTYPE-03 (named in ticket 16), CH-REFS-02/03/04, CH-NAMES-06/07, CH-NSPACE-02/04/08, CH-ANCHORS-05/06, CH-CLASS-07. Size: L.
- After: E20, E24, E27, E31.

**E33. `mat.shadowed`, `mat.off_path`, `mat.undescribed`; `mat.ambiguous` only for other projects** (no row; SP 4 and 7, LR 7; Q63)

- Changes: P/resolution.py+md (`Ambiguous`, `advice`), domain.py+md, documenters.py+md, help_text.py+md (`link_ambiguous`), class_documenters.py+md (superclasses), folder_documenters.py+md, reporting.md, external.py+md; tests; `D/reference/warnings.rst`, `D/user-guide/{directives-and-roles,auto-directives,help-text}.rst`; skill `setting-up-a-project` (its table of warnings).
- Snapshots: yes: 16 `warnings.txt` hold `mat.ambiguous` (CH-ANCHORS-05/06, CH-FTYPE-03, CH-NAMES-06/07, CH-NSPACE-02/04, CH-REFS-03/04/06/07/08). Size: M to L. After or with E32.

**E34. Stable addresses of shared names; the chooser setting goes** (no row; SP 3 and 7, LR 9; Q64)

- Changes: P/html_output.py+md, output_names.py+md, page_records.py+md (`names`), config.py+md (`matlab_link_shadowed_files_to_chooser_pages` becomes a removed name), documenters.py+md, domain.py+md, external.py+md, help_text.py+md; `T/test_html_output.py`, `test_output_names.py`, `test_domain.py`, `test_external.py`, `test_config.py`; `D/user-guide/{stable-addresses,directives-and-roles,help-text}.rst`, `D/reference/configuration.rst`; projects `anchors-private`, `refs-intersphinx/chooser`, `refs-shadow`.
- Snapshots: yes: CH-ANCHORS-02/04/05/06, CH-INCR-04, CH-REFS-03/08. Size: M. After: E32. Chooser pages stay for case twins (ADR 0005). Freezes at 1.0.0.

**E35. `objects.inv` says which file the path chose; other projects read it** (no row; SP 3, LR 9)

- Settled (ticket 21, R2): the shown name of an object in `objects.inv` is its MATLAB name only when the search path finds the object by it, else its path reference. No item of priority -1 for a shared name.
- Changes: P/html_output.py+md (the chooser items of priority -1), domain.py+md (`get_objects`), external.py+md (rows 2 and 3 of its outcome table), `T/test_external.py`, `test_html_output.py`, `CH/test_ch_refs.py`; `D/user-guide/{stable-addresses,directives-and-roles}.rst`.
- Snapshots: yes: every `objects.inv` with a shared, off-path or private name; CH-REFS-06/07/08. Size: M. After: E32, E34. Freezes at 1.0.0.

**E36. The `scmd` command that lists folders in no list** (no row; SP 5)

- Settled (ticket 21, R3): `scmd unlisted-folders`, with the docs folder and no other option; exit status 0 for none, 1 for some, 2 for an error.
- Changes: P/cli.py+md, a new command module with spec (new), walk.py+md (a sweep outside the lists), config.py+md (reading `conf.py` as `apidoc.command` does); `T/test_cli.py`, `test_architecture.py`, a new test file; import contracts in `pyproject.toml`; `D/developer-guide/architecture.md`, a docs page.
- Snapshots: a new scenario; CH-SKILLS-05 (the list of commands) on PR 21's branch. Size: M. After: E31, E43 (`node_modules` would be named otherwise).

**E37. The docs of the export from MATLAB** (no row; SP 5.1)

- Changes: `D/user-guide/building.rst` or a new page, `D/reference/configuration.rst`; the MATLAB snippet (resolves links in the root; drops folders outside the root, without MATLAB code, or below a name that starts with `.`), and reading a long list from a text file in `conf.py`. The error for a missing `matlab_src_search_path` shows how to export.
- Snapshots: the config error's text. Size: S to M. After or with E31. Not run on Windows or macOS (SP 8).

**E38. The quickstart writes the search path** (no row; SP 5.3, 7)

- What: from `matlab.toml`, from a `.prj` (sorted folder by folder), or what `genpath` would give, with a comment that the order is a guess; the report lists the names whose file depends on the order; the exclude suggestions from the project path and the present duplicates line go.
- Changes: P/quickstart/detect.py+md (`_project_path`, `path_suggestions`, `inventory`), command.py+md, report.py+md, write.py+md, templates `conf.py.jinja`, `BUILDING_DOCS.md.jinja`; `T/test_quickstart_{detect,command,report,write}.py`, `T/quickstart_write/`; `D/user-guide/quickstart.rst`; skill `setting-up-a-project`. No ticket says whether the answers file gets a key for it.
- Snapshots: CH-QSTART-01 to 06. Size: L. After: E31, E32 (which file is chosen). Same files as E60 to E65. The quickstart cannot end in docs that build between E31 and this.

**E39. A listed folder that does not exist fails the API check** (K5)

- Changes: P/api_check/{builder,rules}.py+md; tests; `D/user-guide/api-check.rst`.
- Snapshots: a new case in CH-APICHECK-06 (likely). Size: S. After: E31. PR: "the PR that brings the search path".

**E40. Every fixture and example gets a search path** (no row; follows from E31)

- Changes: 88 files below `T/` name `matlab_src_code_project_root`; 55 `conf.py` files of the scenario projects set a `matlab_src_*` value; `CH/README.md`; `README.rst` and the docs' examples.
- Snapshots: only where a shared name or a file type decides. Size: L, mechanical. With E31.

**E41. The gauntlet's `conf.py` gets a search path, and a new baseline** (J7)

- Changes: `test_slow/gauntlet/{gauntlet,projects}.py`, `projects.toml`, the baseline: 15 projects need a list.
- Size: S to M. PR: "in the same PR" as the search path. After: E02, E31.

## E. Resolution rows

**E42. A property and a method file of one name are both documented** (C2)

- Settled (ticket 21, R1): the property is `/@C/C.m.area`, the method `/@C/area.m`; `mat/name/C.area` is the method's; one `mat.property_and_method` warning, on by default.
- Changes: P/objects.py+md (lines 340 to 418), model.py+md, class_documenters.py+md, domain.py+md, page_records.py+md, output_names.py+md (likely), api_check/rules.py+md; `T/test_objects.py` (line 595), `test_class_documenters.py`, `test_domain.py`; `D/user-guide/auto-directives.rst`.
- Snapshots: a new scenario; none named. Size: M. After: E20, E32. Freezes at 1.0.0 (anchors, addresses).

**E43. `node_modules` is excluded by default** (N3)

- Changes: P/walk.py (`DEFAULT_EXCLUDE`, line 43)+md, config.md:130; `D/reference/configuration.rst`; `T/test_walk.py`, `test_config.py`; the quickstart's `conf.py` (it prints the default). Closes #375.
- Snapshots: likely CH-QSTART-01, CH-CONFIG-*. Size: S. After: nothing, but E31 touches the same default.

**E44. The hint for excluded files reads the text as the lookup does** (C3)

- Changes: P/domain.py (`hint`, `missing_hint`)+md, `T/test_domain.py`, `D/user-guide/directives-and-roles.rst`. Second hint: a path no list brings.
- Snapshots: CH-CONFIG-09. Size: S. PR: "in the paths PR". The second hint is after E31.

**E45. `mat:currentfolder` of a folder the project does not have** (C5)

- Changes: P/domain.py+md, `T/test_domain.py`, `D/user-guide/directives-and-roles.rst`, `D/reference/warnings.rst`. Snapshots: no hit. Size: S. PR: "in the paths PR". Q65 needs E31.

**E46. `source_file` reads a relative docutils source** (C4)

- Changes: P/domain.py:230+md, `T/test_domain.py`; callers embedded.py, sidecars.py. Snapshots: no. Size: S. After: nothing.

**E47. Pages to write again also depend on shown names** (C7)

- Changes: P/page_records.py+md (`pages_to_write`), html_output.py+md (its caller), `T/test_page_records.py`, `test_html_output.py`; stored data grows (`T/test_stored_data.py`).
- Snapshots: likely a new CH-INCR case. Size: S. After: nothing; the title changes form with E20.

**E48. A page is read again when the file of a hand-written member changes** (E3)

- Changes: P/domain.py+md (`note_rendered` for hand-written members), page_records.py+md, `T/test_page_records.py`, `test_domain.py`. Snapshots: CH-INCR-* (likely). Size: S. After: E22 (Q52, Q59). PR: "in the paths PR".

**E49. Turning on API cleanup saves the environment** (E4)

- Changes: P/html_output.py+md (`updated` also returns the root document), `T/test_html_output.py` (line 494 names the paragraph); `D/reference/configuration.rst` (the "first full build" paragraph), `D/CHANGES.rst`. Snapshots: no. Size: S. After: nothing.

**E50. One place in the docs for `-E`** (E6)

- Changes: "What is read again" moves from `D/user-guide/directives-and-roles.rst:348` to `building.rst`; `sidecars.rst:137` and `api-check.rst` link to it.
- Snapshots: no. Size: S. PR: "with or after" E47, E48 and E49.

**E51. `matlab_src_fallback_encoding`** (B2)

- Changes: P/file_text.py+md (`decode`: byte-order mark, UTF-8, then the fallback), config.py+md (new row; `matlab_src_encoding` a removed value), filetypes/m/file_type.py+md (the two `mat.encoding` texts), sidecars.md, apidoc/command.md, filetype.py+md; `T/test_file_text.py`, `test_config.py`, `test_filetype.py`, `test_m_file_type.py`; `D/reference/{configuration,warnings}.rst`, `D/user-guide/{apidoc,sidecars}.rst`, `README.rst`; `CH/test_ch_config.py`.
- Snapshots: CH-CONFIG-11 and the encoding scenarios (CH-FAULT-*, likely). Size: M. After: nothing. The rename in `migrating-from-0x` is E72.

## F. Signatures, members, events

**E52. Outputs in signatures** (A1, first half; CHF-10)

- What: `[total, count] = f(x, y)`, `[r] = f(x)`; a written `-> out` renders the same way.
- Changes: P/domain.py+md (the signature nodes, `split_signature`), documenters.py+md (`format_args`), class_documenters.py+md, model.py+md (`Signature`); `CH/charsnap.py` (likely), `T/test_domain.py`, `test_documenters.py`, `test_class_documenters.py`; `D/user-guide/{auto-directives,directives-and-roles}.rst`, `README.rst`.
- Snapshots: yes, every page that documents a function with outputs; named: CH-NAMES-01, CH-FTYPE-07. Size: M. After: E02. PR: with E53.

**E53. Commas and brackets in default values** (D3)

- Changes: P/domain.py:633 (the parameter list)+md, `T/test_domain.py`, `D/user-guide/directives-and-roles.rst`. Snapshots: CH-CLASS-*/CH-FTYPE-07 (likely). Size: S. PR: "in the PR that shows outputs in signatures (A1)".

**E54. `Access = {}` is private** (J9)

- Changes: P/model.py (`access`)+md, `T/test_model.py:609`. Snapshots: no hit. Size: S. After: nothing.

**E55. Autodoc events get `method` for a static method** (K6)

- Changes: P/documenters.py+md (the table at line 264), class_documenters.py+md, `T/test_class_documenters.py`, `test_documenters.py`, `D/user-guide/auto-directives.rst`. The glossary (**Written type**) says it already. Snapshots: no. Size: S. After: nothing.

## G. API check

**E56. A file that is not parsed fails the check; the ignore patterns are asked first** (K4)

- Changes: P/api_check/{rules,builder}.py+md (`before_parse`), `T/test_api_check_{rules,builder}.py`, `D/user-guide/api-check.rst`. Snapshots: CH-APICHECK-06 and the project `apicheck-unparsed`. Size: S. PR: "one change" with E57.

**E57. `object_type` in `api-check.json`** (K7)

- Changes: P/api_check/rules.py+md, `T/test_api_check_rules.py`, `CH/test_ch_apicheck.py`, `D/user-guide/api-check.rst` (lists the values). Snapshots: `api-check.json` of CH-APICHECK-01, 03 (twice) and 04. Size: S. PR: with E56.

## H. Quickstart

**E60. Windows commands** (F1): P/quickstart/report.py:267,274+md, `templates/BUILDING_DOCS.md.jinja:51`; `T/test_quickstart_report.py:142`; the wording of commit `80f77254` on PR 22's branch, which `1.0-rc` does not have. Snapshots: CH-QSTART-01/02/03. S.

**E61. Ask before an answers file is written over** (F2): P/quickstart/command.py+md, `T/test_quickstart_command.py`, `D/user-guide/quickstart.rst`. Snapshots: no. S.

**E62. `_toml` without recursion** (F4): P/quickstart/command.py:201. The spec stays. Snapshots: no. S.

**E63. A batch-file `uv` is not run** (F6): P/quickstart/write.py:708 (and 624)+md, detect.py+md (`_uv`), `T/test_quickstart_write.py`, with a test on the Windows job that shows what `cmd.exe` does. Snapshots: no. S.

**E64. A test that runs the rendered `Makefile`** (F8): `T/test_quickstart_write.py`. A test of 2026-12-21 (`bbeb5227`) runs `make apidoc-check` with a recorder in place of uv; missing is a real run without uv. Snapshots: no. S.

**E65. The git lines go into the docs folder** (K3): P/quickstart/write.py+md, command.py+md, `T/test_quickstart_{write,command}.py`, `D/user-guide/quickstart.rst`, skill `setting-up-a-project`. Snapshots: CH-QSTART-01 to 03. S to M.

- PR for all six: F1, F2, F4, F6 and F8 "are one small PR on the quickstart" (ticket 07); K3 "touches the same files" (ticket 09). After: nothing in code; E38 changes the same modules and snapshots.

## I. `scmd apidoc` and owned files

**E66. Names `matlab_apidoc_tocfile` takes** (F3)

- Changes: P/config.py+md, output_names.py+md (the rule for one segment), apidoc/command.py+md; `T/test_config.py`, `test_output_names.py`; `D/reference/configuration.rst`. Snapshots: CH-APIDOC-07 (`tocfile`). Size: S. After: nothing. Better before 1.0.0 than later.

**E67. Nested toctrees and overview pages** (A5, CHF-66)

- Changes: P/apidoc/pages.py+md ("Open (CHF-66)" goes), command.py+md, templates `namespace`, `folder` and `root.rst.jinja` (`children`, `part`, `parts`; `:titlesonly:`), output_names.py+md (`ranged_page_name` gives `-1`; `index-1` stays free), config.py+md (`matlab_apidoc_maxdepth` 4 to 2); `T/test_apidoc_pages.py`, `test_apidoc_command.py`, `test_output_names.py`; `CH/projects/apidoc-example/templates/`; `D/user-guide/apidoc.rst` (also: page names are not lasting), `D/reference/configuration.rst`.
- Snapshots: CH-APIDOC-01, 02, 05; likely 06, 08, CH-QSTART-01/03/05. Size: L. After: nothing in code; its page names and the references in the pages also change with E20 and E25. The template variables freeze at 1.0.0.

**E68. `remove_owned` is faster** (G1)

- Changes: P/owned_files.py+md (`_through_link` once a folder, compare with `keep` first), `T/test_owned_files.py`. Both calls in `html_output` stay. Snapshots: no. Size: S. After: nothing.

## J. Docs, skills, specs

**E70. The page "Where matlabdomain differs from MATLAB"** (P6)

- Changes: a new docs page, `D/index.rst`. Contents: LR 12 (13 entries of its own), SP 6 (5), and R2026b's syntax lines (ticket 04), which LR 12 lacks.
- Snapshots: no. Size: S to M. After: E24, E25, E27, E32 (it describes them). PR: none; no ticket names one.

**E71. The known issues of the lookup rules** (no row; LR 11)

- Changes: `D/reference/known-issues.rst`: six entries. `T/test_documentation.py` matches every label `known-issue-...` with an issue file that says `Known issue: yes`. Only the dead fragment link has a file (sidecars 01, which asks for the mark "when the PR that brings the rules adds its entry"); the other five need a file each or an entry without a label.
- Snapshots: no. Size: S. After or with E20.

**E72. The skill `migrating-from-0x`** (no row; P8, ticket 04 B2, ticket 11; the map's "Not yet specified")

- Changes: P/skills/migrating-from-0x/SKILL.md (names `matlab_src_include_patterns`, `matlab_src_encoding`, path references without `/`, `mat.ambiguous`), `scripts/rewrite_pages.py` (turns every dotted name that names a file into a path reference without `/`, where P8 wants the MATLAB name first), `compare_inventories.py`; `T/test_skills.py`; it must also tell how to export the search path.
- Snapshots: CH-SKILLS-01/02/05 (02 holds a copy of `setting-up-a-project`, which E30, E33, E38 and E65 change). Size: M.
- After: the whole stack, since the skill is only on PR 21's branch. No item holds it: ticket 22 says nothing of it. Before release step #357, which migrates the projects with the skill.

**E73. The skill `setting-up-a-project`** (no row; tickets 09, 15)

- Changes: P/skills/setting-up-a-project/SKILL.md: duplicates (lines 34, 187), the MATLAB path (88, 106), Windows commands (204), warnings (223 to 228), git lines. Size: S to M. With E33, E38, E60, E65.

**E74. The rules move into the specs; ADR 0006 loses its pointer** (no row; ticket 11 "For the stack")

- Changes: ADR 0006 line 39 (the sentence that names the two files of `.scratch/`), "ADR 0004" in P/resolution.py:1, resolution.md, naming.md:185, objects.md:162. (`config.py:227` and `config.md:114` cite ADR 0004 for the removed names and stay.) The specs themselves are in the entries above.
- Size: S. PR: "the PR that writes the rules into the specs". After: E20 to E35.

**E75. The architecture page and the import contracts** (no row)

- Changes: `D/developer-guide/architecture.md`, `pyproject.toml`, `T/test_architecture.py`, for E36's module and changed imports. Size: S. With E36.

**E76. The docs page on large projects** (L1, ticket 23, ticket 18 point 3)

- Changes: a new page, `D/index.rst`, links from `quickstart.rst` and `apidoc.rst`. Measurements on pages `scmd apidoc` wrote, `toc_object_entries` included.
- Size: M, plus measuring. After: E67.

**E77. The docs page on publishing a site** (L2, ticket 24)

- Changes: a new page, `D/index.rst`, `D/user-guide/apidoc.rst` and `directives-and-roles.rst` (pointers), perhaps the skill. Two facts are checked first (`scmd` in Read the Docs' `pre_build` with uv; Jekyll for a site a workflow deploys). `T/test_build_commands.py` reads the commands.
- Size: S to M. After: nothing in the stack.

**E78. A roadmap page** (L3): `D/developer-guide/roadmap.rst` (new; the old one has 67 lines), `D/index.rst`. Links the milestone, #409, #140, #265. S. After: nothing. A release step points links at it.

**E79. "Making a release"** (L5): `DEVELOPMENT.rst`. S. After: E05 (it describes the release candidate).

**E80. A hand-written directive checks the kind of object it finds** (no row; PR 28, 2026-12-24)

- What: `mat:attribute:: Cls.f` describes the function `/+Cls/f.m` as an attribute, without a warning. So do all nine hand-written directives with an object of any other kind. What they do instead is a question in [ticket 16](issues/16-pr-38-kinds-and-namespaces.md).
- Changes: P/domain.py+md, the user guide's "Describing an object", the release notes, `T/test_domain.py`. Size: S. After: E32 (which file a name finds).

**E81. "See also" links a namespace** (no row; PR 28, 2026-12-24)

- What: the lookup of help text accepts no folder and no namespace object, so "See also Cls.sub" stays text.
- Changes: P/help_text.py+md, P/documenters.py+md, `T/test_help_text.py`, the page of deviations. Size: S. After: E32.

**E69. Generated pages and advice write a MATLAB name first** (P8; ADR 0006 "A MATLAB name first")

- Accepted in P8 and held by no ticket. HEAD writes a path reference in every directive of an API page: `ref` in P/apidoc/pages.md:125 is "the text of the file's path reference". P8 wants the MATLAB name, and the path reference only where the name does not find the file (shadowed, off-path, private).
- Changes: P/apidoc/pages.py+md (`ref`, a template variable that freezes at 1.0.0), command.py+md, templates, resolution.py+md (`advice`), the advice texts of the other modules; `T/test_apidoc_pages.py`; `D/user-guide/apidoc.rst`.
- Snapshots: the page texts of CH-APIDOC-01, 02, 05, 06, 08 and CH-QSTART-01/03 (likely). Size: M. After: E32 (which file a name finds), or at least E31; the same files as E67. PR: none.

---

## Not in the stack, but made by its decisions

- PR 22's branch has files that the stack makes wrong, and ticket 25 has no box for them: `.scratch/tree-sitter-matlab/issues/01-*.md` and the entry `known-issue-tree-sitter-matlab-01` (fixed by E10), and `.scratch/docs-large-projects/`, `.scratch/docs-publishing-a-site/` (done by E76, E77).
- PR 22: H1, H2, H4, J6. Release: M1, M2, M3 (branches, labels), M4 (bypass), M7 (the candidate), N1, N6, N8, N9. All are boxes of ticket 25 or of the release steps.

## Dependencies

"A -> B": B comes after A, or in the same PR.

Hard (B cannot be built, or breaks the build, without A):

- E01 -> everything (the loop needs the tickets on `1.0-rc`)
- E20 -> E21, E22, E23, E28, E29, E31, E32, E42, E44, E45, E71
- E22 -> E48
- E13 -> E12
- E27 -> E24 -> E25, E26
- E31 and E40 in one PR; E31 -> E32, E36, E37, E38, E39, E41, E22's and E44's list hints, E45's Q65
- E24, E27 -> E32 (only callable files are found and shadow)
- E32 -> E33, E34, E38 (the report's names), E42
- E32, E34 -> E35
- E31 or E32 -> E69 (which name finds the file)
- E20 to E35 -> E74
- E47, E48, E49 -> E50
- E67 -> E76
- E05 -> E79
- the whole stack -> E72 -> PR 21's merge -> PR 22 -> release step #357

Set by a ticket:

- E02 in the first PR of the stack; E03 best there too
- E41 in the PR of E31; E39 in the PR of E31
- E44, E45, E48 in the paths PR (E20)
- E25 and E26 in one PR
- E52 and E53 in one PR
- E56 and E57 in one PR
- E60, E61, E62, E63, E64 in one PR; E65 touches the same files
- E11 with or after E10

Soft (the same files or snapshots are recorded twice otherwise):

- E12, E24, E25: the texts of `mat.not_callable`
- E20 and nearly every entry with snapshots (E10, E12, E52, E67)
- E38 and E60 to E65: the quickstart's modules and CH-QSTART
- E67 and E69: `apidoc.pages`, the templates and CH-APIDOC
- E31 and E43: the default of the exclude patterns; E43 -> E36
- E34, E35: `html_output`, `external` and the inventory snapshots
- E33 and E30, E73: the docs and the skill's table of warnings

Independent of all others: E03, E04, E05, E46, E47, E49, E51, E54, E55, E56 with E57, E66, E68, E77, E78.

Left open between E31 and E38: until the quickstart writes the required setting, the docs it writes do not build.
