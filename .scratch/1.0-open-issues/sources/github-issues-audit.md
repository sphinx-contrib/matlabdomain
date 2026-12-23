# Audit of open issues on sphinx-contrib/matlabdomain against 1.0 (through PR 21)

Date: 2026-12-21. Checkout: `matlabdomain/.claude/worktrees/1.0-unaddressed-issues` at `877bc6a`
(Sphinx 9.2.0, Python 3.15.2 venv). Open issues: 50 (`gh issue list --state open`).

How it was checked:

- Claims map: the "Closes" list in the body of #373, the "Upstream issues it closes:" lines of the
  tickets in `.scratch/big-update-try-2/issues/`, `tests/test_upstream_issues.py`, and
  `.scratch/big-update-try-2/spec.md` lines 167-168 (upstream requests 1.0 does not build).
- `uv run pytest tests/test_upstream_issues.py`: the run covered the whole suite; 4701 passed, 31 skipped,
  so every `test_issue_*` passes.
- Reproducers written from the issue text, built with `sphinx-build -n -E` in the scratchpad
  (`/tmp/claude-1000/s/291969294072/scratchpad/repro/r1.py` to `r6.py`, with the helper `lib.py`).
  "Repro OK" below means the issue's own example (or a close copy of it) builds with no warnings and gives
  the output the issue asked for.
- Side effect: the first `uv run` created an untracked `uv.lock` in the checkout. I deleted it.
  Later runs used `.venv/bin/python` directly. The untracked `.scratch/1.0-open-issues/` in the checkout
  appeared during the session; I did not create it and left it alone.

Classes: FIXED = FIXED-BY-1.0, STILL-VALID = NOT-FIXED-STILL-VALID, FEATURE = FEATURE-REQUEST,
TRACKING = tracking issue or release task (I added this class; it fits none of the six).

## Table

| #   | title (short)                                | labels      | class                 | evidence (one line)                                                                                                                                                           | conf.    |
| --- | -------------------------------------------- | ----------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| 375 | ignore .venv, node_modules by default        |             | FEATURE (partly)      | the walk always skips dot-folders (`.venv`, `.git`); `node_modules` is not in the default `matlab_src_exclude_patterns`                                                       | high     |
| 374 | matlab-help builder (MATLAB doc window)      |             | FEATURE (not in 1.0)  | spec.md:167 lists it as not built; no builder in the package                                                                                                                  | high     |
| 372 | assess live scripts (.mlx)                   |             | FEATURE (not in 1.0)  | only `.m` and `.mlapp` file types (`file_type_list.py`)                                                                                                                       | high     |
| 371 | document Simscape components (.ssc)          |             | FEATURE (not in 1.0)  | no file type; spec.md:168 roadmap; same bucket as Simulink (kept off 1.0)                                                                                                     | high     |
| 370 | speed up folder walk (scandir)               |             | FEATURE (not in 1.0)  | `walk.py` uses `os.walk`, then `os.lstat` and `os.stat` on each entry (lines 680-683); the extra stats are still there                                                        | high     |
| 369 | Pagefind sub-results to objects              |             | FEATURE (not in 1.0)  | no `data-pagefind-title` in the output; builds on #368                                                                                                                        | high     |
| 368 | unified search over several sites            |             | FEATURE (not in 1.0)  | the "Several projects and versions" page it cites (on big-update) is not in 1.0's `docs/`                                                                                     | high     |
| 367 | document P-code files                        |             | FEATURE (not in 1.0)  | no `.p` handling; spec.md:168                                                                                                                                                 | high     |
| 366 | parser aware of MATLAB release               |             | FEATURE (not in 1.0)  | `matlab_version` drives naming rules only                                                                                                                                     | high     |
| 365 | support releases before R2024a               |             | FEATURE (not in 1.0)  | `matlab_version` accepts R2024a or newer (configuration.rst)                                                                                                                  | high     |
| 364 | docs for MATLAB help browser                 |             | FEATURE (not in 1.0)  | superseded by #374 (comment); not built                                                                                                                                       | high     |
| 363 | Contents.m as folder description             |             | FEATURE (not in 1.0)  | auto-directives.rst:298-300 says Contents.m help is not shown as the folder's                                                                                                 | high     |
| 360 | read docs end to end 3-4 times               |             | TRACKING              | release task; checklist unchecked                                                                                                                                             | high     |
| 357 | migrate test projects with skills            |             | TRACKING              | release task; comments report bids-matlab, spm_2_bids, bidspm, regularizeNd migrated; checklist still open                                                                    | high     |
| 349 | modernize matlabdomain (1.0 tracker)         | enhancement | TRACKING              | ticket 22 says it closes when `1.0-rc` merges to master                                                                                                                       | high     |
| 339 | Sphinx 11 deprecation warning                |             | FIXED                 | `test_issue_339_no_deprecation_warning_of_sphinx`; ticket 02 claims it, but #373's Closes list leaves it out                                                                  | high     |
| 338 | uv install fails, Python >= 3.13             |             | FIXED (unclaimed)     | pins tree-sitter 0.27.0 and tree-sitter-matlab 1.3.4; PyPI has wheels for cp311-cp315 and 314t (tree-sitter-matlab); venv on 3.15 installs; CI runs 3.11-3.15                 | med      |
| 337 | folders starting with `_` fail               |             | FIXED                 | test_issue_337; repro OK with `src/scooby/doo/_where/are/you.m` (autofunction and autofolder)                                                                                 | high     |
| 336 | block comment on same line as property       |             | FIXED                 | test_issue_336 covers `arguments`; repro OK for a `properties` block too: trailing `%{...}` is a line comment, as in MATLAB                                                   | high     |
| 335 | namespaced validators on properties          |             | FIXED                 | test_issue_335; repro OK for `{myNamespace.f(Prop1)}` and for the `x {a.b.v}` arguments case from the comment                                                                 | high     |
| 299 | private method in separate file shown        |             | FIXED                 | test_issue_299; repro OK with the exact `+package1/+package2/@MyClass` layout (helper1 left out)                                                                              | high     |
| 282 | keep pickled env to cut build time           |             | FIXED                 | test_issue_282 (only pages of a changed file are read again); ticket 11                                                                                                       | med-high |
| 281 | `ParameterCombination="sequential"` hangs    |             | FIXED                 | test_issue_281; repro OK, no hang, with both "sequential" and class-level `(TestTags={'SomeTag'})`                                                                            | high     |
| 280 | unexpected attribute TestParameterDefinition |             | FIXED                 | test_issue_280; repro OK, no warning, method shown as static                                                                                                                  | high     |
| 279 | conversation with apozharski                 |             | FEATURE (mostly done) | discussion; enumerations, events, property specs and defaults are in 1.0; arguments-block docs are not (#265)                                                                 | med      |
| 276 | hang: block comment and local function       |             | FIXED                 | test_issue_276 (subprocess, timeout); exact repro OK                                                                                                                          | high     |
| 275 | parse fails: method with nested function     |             | FIXED                 | test_issue_275; exact repro (with `iscell`) OK                                                                                                                                | high     |
| 274 | static method AttributeError (#114)          |             | FIXED                 | test_issue_274; repro OK, `methods(Static)` in `+nla/+edge` class, autoclass and autonamespace                                                                                | high     |
| 273 | only first docstring line rendered           |             | FIXED                 | test_issue_273; repro OK: every line plus `:param:`/`:returns:` fields, for class, constructor and function                                                                   | high     |
| 272 | error on non-existing module                 |             | FIXED                 | test_issue_272; repro: missing `autofolder`/`autonamespace` give `mat.not_found` and the build goes on; old `mat:module` is now docutils "Unknown directive", not a crash     | high     |
| 271 | take exclude_patterns into account           |             | FIXED (own setting)   | test_issue_271 via `matlab_src_exclude_patterns`, not Sphinx's `exclude_patterns`; #373's Closes list leaves it out (ticket 07 claims it)                                     | high     |
| 269 | help header above `function` (EEGLAB)        |             | FIXED                 | test_issue_269; EEGLAB-style repro OK: header is the help, stops before the copyright block                                                                                   | high     |
| 265 | auto-document arguments blocks               |             | FEATURE (partly)      | auto-directives.rst:90: what an `arguments` block declares is not shown; the API check reads arguments-block comments                                                         | high     |
| 264 | return version from `setup`                  |             | FIXED                 | test_issue_264                                                                                                                                                                | high     |
| 260 | properties blocks as sections                |             | FEATURE (not in 1.0)  | sections are per member kind (Property Summary, ...), not per block; spec.md:167                                                                                              | high     |
| 247 | class folder + short_links fatal error       |             | FIXED (setting gone)  | test_issue_247; repro OK, including a dashed folder `my-target/@ClassFolder` (comment), with links; #373's Closes list leaves it out (ticket 09 claims it)                    | high     |
| 246 | role fails beside same-name section          |             | FIXED                 | test_issue_246; repro with `mat:currentfolder` + sections, as in the issue: both roles link to the objects                                                                    | high     |
| 243 | can't link function named like module        |             | FIXED                 | test_issue_243; repro OK for plain folder, `+foo/foo.m`, class `foo/foo.m`, and `matlab_auto_link='all'`                                                                      | high     |
| 222 | document abstract methods                    |             | FIXED                 | test_issue_222; exact repro: both abstract methods shown with the comment above them as help (the comment below the signature is not used)                                    | high     |
| 184 | :attr:/:meth: need class name                |             | FIXED                 | test_issue_184 covers links from class, property and method help, which the last comment asked for                                                                            | high     |
| 180 | :inherited-members: for autoclass            |             | FIXED                 | test_issue_180_and_pr_346 (needs `matlab_inherited_members = True`)                                                                                                           | high     |
| 149 | no recursive folder/module docs              |             | FIXED (via apidoc)    | test_issue_149 (`scmd apidoc` writes every folder and namespace); a directive listing still never recurses, by design; #373's Closes list leaves it out (ticket 15 claims it) | med      |
| 147 | why parallel_read_safe False                 |             | FIXED                 | test_issue_147 (`-j` gives the serial output)                                                                                                                                 | high     |
| 140 | one classdef doc for MATLAB `doc` and Sphinx |             | FEATURE (partly)      | done: member sections, auto-link, `X Properties:` lists (repro links a, b, doThis), inherited members; not done: MATLAB-markup help format (spec.md:167)                      | med      |
| 132 | autoapplication skips app source code        | help wanted | FEATURE (not in 1.0)  | auto-directives.rst:333-336: app help is the metadata summary and description only; an app has no members                                                                     | high     |
| 73  | update or overhaul documentation             |             | FIXED                 | docs rewritten (user guide, reference, developer guide, migration); ticket 22; judgment call, no test                                                                         | med      |
| 54  | auto-document enumerations                   | help wanted | FIXED                 | test_issue_54 ("Enumeration Values")                                                                                                                                          | high     |
| 53  | auto-document events                         | help wanted | FIXED                 | test_issue_53 ("Event Summary", `mat:autoevent`)                                                                                                                              | high     |
| 44  | attributes for methods in separate files     |             | FIXED                 | test_issue_44; repro OK: `@K/sm.m` shown static; protected one only with `:protected-members:`                                                                                | high     |
| 37  | autosummary with MATLAB domain               |             | FEATURE (partly)      | repro: `sphinx.ext.autosummary` still fails ("autosummary: failed to import func1", as in the issue); `scmd apidoc` and the summary sections cover part of it                 | high     |

## (a) Claimed fixed but not fixed

I found no issue that #373 or a ticket claims as fixed and that is still broken. Each claimed issue has a
passing `test_issue_*`. For 21 of them I also rebuilt the issue's own example (r1-r6), and all 21 behave
as claimed.

Problems with the claims themselves:

- #373's "Closes" list is out of step with the tickets. It leaves out **#149, #247, #271 and #339**.
  Tickets 15, 09, 07 and 02 each claim one, and each has a test. Edit #373's body, or close these four by
  hand after the merge.
- **#338** (uv install on Python >= 3.13) appears fixed by the new dependency pins, but nothing claims it.
  Python 3.14t (free-threaded) is the build from the report. tree-sitter-matlab 1.3.4 has 314t wheels;
  tree-sitter 0.27.0 has none, so 3.14t still builds tree-sitter from source. I did not verify that.
- **#284**: #373 claims it, but it is already closed (pyproject.toml). This is harmless.
- Partial fixes to word carefully when closing:
  - #271: the fix is a new setting, `matlab_src_exclude_patterns`, not Sphinx's `exclude_patterns`.
    apozharski made the same point in the thread.
  - #149: the fix is `scmd apidoc`. `mat:autofolder` and `mat:autonamespace` deliberately do not recurse.
  - #222: a comment under an abstract signature (the issue's "Perhaps a docstring here?") is not help;
    the comment above it is.
- Not an issue claim: the "What changes for users" section of #373 still lists "Simulink models and
  libraries". That conflicts with the decision to keep Simulink off 1.0.

## (b) Still-valid defects

None in the strict sense: no open bug report still shows its defect in 1.0. Three requests are written
like bugs and still behave as reported:

- **#37**: `sphinx.ext.autosummary` still cannot import MATLAB objects; I got the same warning as the
  issue. Making it work would mean an autosummary of the `mat` domain: a new directive plus a template
  path. That is medium-sized. `scmd apidoc` is the documented alternative.
- **#132**: `mat:autoapplication` documents only the app's metadata, not its code. Doing more needs the
  MATLAB parser inside the `.mlapp` file type. roadmap-fit.md calls it "small" but notes it crosses the
  rule that file types do not import each other.
- **#375**: `node_modules` (and similar) is still walked. Dot-folders are already skipped. Adding names
  to the default exclude patterns is small.

## (c) Feature requests 1.0 does not cover, by theme

The size estimates come from `.scratch/big-update-try-2/notes/roadmap-fit.md` where it has one.

- **More file types:** P-code `.p` (#367, none), live scripts `.mlx` (#372, small; needs the parser out
  of the `.m` file type), Simscape `.ssc` (#371, none to small), app source code (#132).
- **Help-text formats and content:**
  - MATLAB-markup help format, the rest of #140 (small to medium).
  - `arguments` blocks shown in the docs (#265). Planned as an `scmd` command that writes the comments
    into the help text, not as a builder. Small.
  - `properties` blocks as sections (#260). Needs one more model field. Small.
  - `Contents.m` as a folder's description (#363). Small, an add.
- **MATLAB help browser output:** the matlab-help builder (#374, #364). Small, but it runs MATLAB.
- **MATLAB releases:** releases before R2024a (#365, data only), a parser that knows the release (#366).
- **Search and multiple sites:** unified Pagefind search (#368), Pagefind sub-results to objects (#369).
  The "Several projects and versions" page that #368 cites is on `big-update`, not in 1.0's docs.
- **Performance and defaults:** `os.scandir` folder walk (#370; walk.py still runs lstat and stat on
  each entry), more default excludes (#375).
- **Sphinx integration:** autosummary (#37).
- **Close as answered:** #279 is a discussion thread; most of what it asks for shipped (enumerations,
  events, property specs). The remainder is #265.

## Counts

- FIXED-BY-1.0: 29 (#44 53 54 73 147 149 180 184 222 243 246 247 264 269 271 272 273 274 275 276 280 281 282 299 335 336 337 338 339)
- FEATURE-REQUEST: 18. Partly or mostly done (5): #37 140 265 279 375. Not in 1.0 (13): #132 260 363 364
  365 366 367 368 369 370 371 372 374.
- TRACKING (release tasks): 3 (#349 357 360)
- NOT-FIXED-STILL-VALID: 0. OBSOLETE: 0 (#243, #246, #247 and #272 refer to removed settings or directives,
  but their scenarios work in 1.0 terms, so they are counted FIXED). NEEDS-INFO: 0. OUT-OF-SCOPE: 0
  (Simscape #371 is counted as a not-in-1.0 feature request).
