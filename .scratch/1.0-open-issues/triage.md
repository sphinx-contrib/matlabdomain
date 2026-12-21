# What the 1.0 series left open: triage

Everything the series through PR 21 left unaddressed, from four sources, each with a recommended choice. The maintainer accepts the clear ones in bulk and decides the rest one by one. The **Decision** column is empty until he does.

The items that stay are planned as a new stack of PRs before PR 22.

## How the work runs

Decided on 2026-12-21:

- **PR 22 waits.** #405 goes back to draft and out of the review loop; its branch stays as it is. Ticket 25 is blocked by the tickets of the new stack. When the stack is merged, `1.0-rc` is merged into PR 22's branch and PR 22 goes on. Nothing is closed or rebased.
- **The new stack** lives in `.scratch/1.0-open-issues/`: this file, then a spec and `issues/NN-*.md`, one ticket per PR. The rules of the series hold: merge commits, at most three open PRs, the review loop reviews each. Items are batched into PRs, not one PR each.
- **The review loop** stays where it is, `.scratch/big-update-try-2/loop/`, and reviews the new stack. Where it goes for good is decided when PR 22 goes on.

Audited on 2026-12-21 against `877bc6a`, the tip of PR 21's local branch. PR 22's branch (`37ea264`) was checked too, and an item it already handles says so.

## Sources

- **Characterization issues**, `.scratch/characterization/issues/`. The 58 issues the tickets said they resolve are all resolved: each has a test or snapshot that pins the fixed behaviour, and the full suite passes (4701 passed). Their `Status:` lines were never set to `done`. What is left are the 5 `needs-triage`, the 6 `wontfix` and CHF-70.
- **Review feedback on #380 to #406.** 117 agent findings on the merged PRs, all closed (about 9 by documenting, not by changing behaviour). Left are the findings deferred, declined or put to the maintainer without an answer, and the open threads of #404 and #405.
- **Planning documents**: `open-points.md`, the tickets' comments, `module-map-notes.md`, `spec.md`, the notes, the loop's lessons, `matlabdomain-ai-files/open-items.md`.
- **Open GitHub issues** on sphinx-contrib/matlabdomain: a fresh check of each of the 50 against the code (section N).

## Choices

| Choice      | Meaning                                                                                         |
| ----------- | ----------------------------------------------------------------------------------------------- |
| **before**  | Fixed in the new stack of PRs, before PR 22 and 1.0.0.                                          |
| **after**   | A ticket for after 1.0.0, in a folder of `.scratch/` named after its topic.                     |
| **drop**    | No ticket. Where the behaviour stays, the docs or the spec already say so.                      |
| **PR 21**   | Finished in #404 itself: open threads of that PR.                                               |
| **PR 22**   | Release polish that PR 22 already covers or should: text only, no behaviour.                    |
| **release** | A step of the release itself, on GitHub, PyPI or Read the Docs, not a change to the repository. |
| **grill**   | No clear recommendation: to decide one by one.                                                  |

## P. Following MATLAB

Raised while triaging A3, on 2026-12-21. These become an ADR.

| ID  | What                                                                                                                                                                                                                                                                                                                                                                                                                            | Recommendation | Decision                                                                                                                                                                                                                               |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P1  | **The rule.** Where MATLAB defines a behaviour, matlabdomain does what MATLAB does. The one standing exception: the docs have no search path, so a name that several files share gets a chooser page or `mat.ambiguous`, not MATLAB's winner by path order. A deviation is also allowed where following MATLAB would copy a MATLAB bug.                                                                                         | before (ADR)   | accepted                                                                                                                                                                                                                               |
| P2  | **A file whose name is not a valid MATLAB name** (`Odd.m.m`, `run-analysis.m`) never enters the index. "Not callable" is kept for the placement quirks of valid names, such as a file in a subfolder of an `@` folder. The history of "not callable" on `big-update` is being checked.                                                                                                                                          | before         | accepted: a file whose own name is not a valid MATLAB name is left out, one warning each. Keyword names (`for.m`) follow the calling rules and leave the index too: a deviation from `what`, since no project calls `for` (2026-12-21) |
| P3  | **Paths in quotes.** In every directive and role, a path reference is written in double quotes and unquoted text is a MATLAB name. The two mix: `"Odd.m".m` is the member `m` of the file `Odd.m`; `Odd.m` is the member `m` of the class `Odd`; `"Odd.m.m"` is a file that is not in the index. Single quotes only if double quotes clash with something. A review of every place that reads or writes a reference is running. | before         | accepted with Q2 to Q6 and Q8 of 2026-12-21 (below). Open: MyST option values                                                                                                                                                          |
| P4  | **Which MATLAB.** matlabdomain supports a fixed range of releases, up to the newest it supports, which is not the newest MATLAB. A new MATLAB release is assessed before it is supported; when it changes behaviour, the change applies only when `matlab_version` names that release, and an older configured release keeps its own behaviour. Where no release difference is modelled, the newest supported release decides.  | before (ADR)   | accepted: supported releases R2024a to R2026a; a later value is a `mat.config` error; default R2026a; assessing R2026b is an after ticket                                                                                              |
| P5  | **How "what MATLAB does" is settled.** Each claim is a recorded run of MATLAB on a small example, kept beside the test that pins it.                                                                                                                                                                                                                                                                                            | before (ADR)   | accepted                                                                                                                                                                                                                               |
| P6  | **Deviations are listed** on one docs page, "Where matlabdomain differs from MATLAB", each with its reason. The ADR points to the page.                                                                                                                                                                                                                                                                                         | before         | accepted                                                                                                                                                                                                                               |
| P7  | **Rows already triaged are checked again against P1** (A4, C1, C2, B3, B4, K1), with MATLAB runs.                                                                                                                                                                                                                                                                                                                               | before         | accepted; running                                                                                                                                                                                                                      |
| P8  | **A MATLAB name first.** A page uses a MATLAB name; a path reference only where a name is shared and the page must say which. Generated pages (`scmd apidoc`, the skill `migrating-from-0x`) and advice texts follow this. Path references stay the way to reach what has no MATLAB name, private files above all, for docs written for developers.                                                                             | before (ADR)   | accepted                                                                                                                                                                                                                               |
| P9  | **Help text follows MATLAB.** The quotes are for directives and roles only. "See also" links what `help` links, bare: `scale.m`, `tools/scale.m`, `Cls.m` (shown as `Cls`), `Cls.method`.                                                                                                                                                                                                                                       | before (ADR)   | accepted                                                                                                                                                                                                                               |

Details of P3, accepted on 2026-12-21:

- A page writes `"Cls.m".area`: after the closing quote, the file type's member separator and the key, which ends at `(`, so `"Odd.m".m(a) -> out` works in a signature. Anchors, `objects.inv` and `mat/ref/` keep the identity text `Cls.m.area`; warnings and advice print the written form. `"Cls.m.area"` is not found, with the hint to write `"Cls.m".area`.
- Unquoted text that can only be a path (`tools/f.m`), or `f.m` when the name finds nothing and `"f.m"` would, warns with the quoted form as the hint.
- A quoted path is read from the root; `"./f.m"` and `"../x/f.m"` from the current folder only.
- A quoted text is never a namespace object: `"+a/+b"` is the folder; the namespace is `a.b`.
- `mat:currentfolder` takes `"tools/"`, `"tools"` or `"./"`; `None`, unquoted, resets it; anything else warns.
- `:any:` into another project shows no quotes; intersphinx's own lookups and `nitpick_ignore` use the identity text, which the docs say.

## A. Open questions from the characterization (needs-triage)

| ID  | What                                                                                                                                                                                                                                                                                   | Source | Recommendation | Decision                                                                                  |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | -------------- | ----------------------------------------------------------------------------------------- |
| A1  | Signatures show inputs only; outputs and `arguments` blocks are in the model but in no signature. The specs recommend leaving it for 1.0.                                                                                                                                              | CHF-10 | after          |                                                                                           |
| A2  | Files in an `@` folder without a `classdef` (old-style classes) are documented as functions with dotted names, with no class object. Are old-style classes in scope at all?                                                                                                            | CHF-11 | grill          | drop: old-style classes are deprecated; neither `big-update` nor 1.0 supports them        |
| A3  | The method `m` of `Odd.m` wins over the file `Odd.m.m`, which is never documented, without a warning. `index` already sees the collision; the proposal is a warning. Small.                                                                                                            | CHF-19 | before         | resolved by P2: `Odd.m.m` is not a valid MATLAB name, so it never enters the index        |
| A4  | Members are sorted by code point, upper case first. The proposal is case-insensitive, with case as the tie-break. Small in code, but it reorders many snapshots and every user's pages.                                                                                                | CHF-38 | grill          | drop: `methods()`, `what` and `help ns` list by code point, upper case first, as 1.0 does |
| A5  | `scmd apidoc` writes one flat toctree of every page, which makes large sites slow to build with most themes. Nested toctrees were decided on 2026-12-13; the pattern for deep and wide levels is only proposed (`apidoc/pages.md`). Medium. The large-projects docs page waits for it. | CHF-66 | grill          | before; the pattern is settled in its ticket                                              |
| A6  | A dotted abstract method signature is a syntax error in tree-sitter-matlab 1.3.4. Listed in the known issues; PR 22 moves the issue to `.scratch/tree-sitter-matlab/`. The fix is a new pin when upstream ships one.                                                                   | CHF-70 | after          |                                                                                           |

## B. Behaviour kept on purpose (wontfix)

The docs or the specs state each. PR 22 asks "Drop all six?".

| ID  | What                                                                                    | Source | Recommendation | Decision |
| --- | --------------------------------------------------------------------------------------- | ------ | -------------- | -------- |
| B1  | Every `matlab_*` config error is shown through Sphinx's crash report.                   | CHF-01 | drop           |          |
| B2  | An explicit `matlab_src_encoding` of `latin-1` reads a UTF-8 file silently as mojibake. | CHF-06 | drop           |          |
| B3  | Non-ASCII folder names are encoded three different ways.                                | CHF-21 | drop           |          |
| B4  | A method file takes the help block before its function line.                            | CHF-31 | drop           |          |
| B5  | A reST link to a missing file in a sidecar doc is silent, even under `-n`.              | CHF-35 | drop           |          |
| B6  | The API check's guide quotes Sphinx's last line (docs corrected).                       | CHF-43 | drop           |          |

## C. Resolution and lookup

| ID  | What                                                                                                                                                                                                                                                                                                                                                                        | Source                  | Recommendation | Decision                                                                                                                                 |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | -------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| C1  | The current folder of a class folder or a namespace folder. With `v1/Near.m` and `v2/Near.m`, `Fold < Near` in `v1/@Fold/Fold.m` finds no base and inherits nothing, without a warning; `Plain < Near` in `v1/Plain.m` finds `v1/Near.m`. Change `resolution` step 2.4, or have `objects.bases` look from `visible_from`. A change after 1.0 changes what links resolve to. | open-points; #384; #405 | grill          | open: asked for "same as `big-update`, (a)", but `big-update` behaves as 1.0 does now (no base, silently); to settle                     |
| C2  | A property next to a method file with the same name: only the property is documented; the method shows only as a function of its own file. "A decision for later PRs"; none took it.                                                                                                                                                                                        | #384                    | grill          | before: document both; `:mat:attr:` finds the property, `:mat:meth:` the method, a role that takes both the method, as `help Odd.m` does |
| C3  | `excluded_target` reads a role's text from the project root, not its current folder: after `mat:currentfolder:: sub`, `` :mat:func:`../excluded/hidden.m` `` gets Sphinx's plain warning with no hint about the exclude patterns. "Jason decides"; never answered. `domain.py:1761`. Small.                                                                                 | #386                    | before         |                                                                                                                                          |
| C4  | `domain.source_file` returns no file for an included file whose docutils source is relative, so a warning or a description written there has no file. Deferred to a PR that had already merged. Small.                                                                                                                                                                      | #387                    | before         |                                                                                                                                          |
| C5  | `mat:currentfolder` of a folder that is not indexed is silent; a typo there changes every lookup after it. Confirm silent, or warn `mat.not_found`.                                                                                                                                                                                                                         | open-items E2E-13       | grill          |                                                                                                                                          |
| C6  | `filetype.classify_file` accepts an object type with no object class, and `ObjectStore.get` then raises. Only a custom file type can reach it, and custom file types are not a public interface.                                                                                                                                                                            | #384; ticket 03         | after          |                                                                                                                                          |
| C7  | After a namespace gains a second folder, pages that link to its first folder keep the namespace's name as the link title in an incremental build; `pages_to_write` does not compare shown names.                                                                                                                                                                            | ticket 05               | after          |                                                                                                                                          |

## D. Names and behaviour users meet, declined without the maintainer

All of these can be added or changed later without breaking a page, except where noted.

| ID  | What                                                                                                                                  | Source | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------------------------- | ------ | -------------- | -------- |
| D1  | `mat:autosidecar` has no `:no-index:`; the advice is "remove one of them". Adding the option later is not a break.                    | #393   | after          |          |
| D2  | A signature in help text for another namespace can replace the real signature. Kept, as in Sphinx autodoc and 0.x; the guide says so. | #388   | drop           |          |
| D3  | A comma inside a text default, `f(delimiter=",")`, splits the shown parameters. A defect, as in 0.x.                                  | #388   | after          |          |
| D4  | `bysource` puts the class file's members first, then the method files by name, not in the declaration order.                          | #390   | drop           |          |
| D5  | A reference on a continuation line of a NumPy entry is reported at the entry's line.                                                  | #388   | drop           |          |

## E. Incremental builds: limits documented as "use `-E`"

| ID  | What                                                                                                               | Source        | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------ | ------------- | -------------- | -------- |
| E1  | A build that reads nothing does not save the new index, so the next build classifies the file again (a cost only). | #380          | drop           |          |
| E2  | An invalid `mat` directive warns in a strict build but not in the next unchanged one.                              | #386          | after          |          |
| E3  | Editing a file that is described by hand does not re-read its page.                                                | #386          | after          |          |
| E4  | Turning on API cleanup in a build that reads nothing leaves deleted pages online.                                  | #396          | after          |          |
| E5  | Suppressed findings let `-W` exit 0, and a shared doctree hides warnings (documented).                             | #399          | drop           |          |
| E6  | One place in the docs that lists every "run `-E` when …" case, instead of one per page.                            | review themes | before         |          |

The recommendation for E2 to E4 is one ticket after 1.0.0, "incremental builds that miss a change".

## F. Quickstart, skills and apidoc

| ID  | What                                                                                                                                                                                                    | Source                     | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | -------------- | -------- |
| F1  | The quickstart report (`quickstart/report.py:267,274`) and the `BUILDING_DOCS.md` template print bare `make` and cmd-only `set SPHINXOPTS=...` for Windows. PR 22 fixed only the docs page.             | #401; #403; #405           | before         |          |
| F2  | After `scmd quickstart -n`, accepting the default of the save prompt overwrites an existing `scmd-quickstart.toml`.                                                                                     | #402; #403                 | before         |          |
| F3  | `matlab_apidoc_tocfile` accepts `a:b` (not writable on Windows), `..` and `index.rst`. A check is harder to tighten after a release.                                                                    | #396; ticket 14            | before         |          |
| F4  | `quickstart/command.py` `_toml` calls itself, while its spec says "nothing here is recursive". "Jason decides"; never answered. The recommendation is to keep the code and correct the spec's sentence. | #402                       | PR 22          |          |
| F5  | The quickstart suggests the shibuya theme above 1,000 files, but nobody has looked at a rendered page.                                                                                                  | open-points; notes         | before         |          |
| F6  | A `uv.cmd` or `uv.bat` found first on `PATH` gets mangled arguments (`cmd.exe` reads `>=` and `<`). The real uv is an `.exe`.                                                                           | ticket 20                  | after          |          |
| F7  | An absolute folder in `[tool.uv.sources]` (an editable install) is not flagged before `pyproject.toml` is shared.                                                                                       | #402                       | after          |          |
| F8  | No test runs the rendered `Makefile` with GNU Make, on POSIX or Windows.                                                                                                                                | #401; #402                 | after          |          |
| F9  | `scmd skills install -d` given a dangling Windows junction passes the check, then fails with exit 1.                                                                                                    | #403                       | drop           |          |
| F10 | A damaged `.prj` is read tag by tag; `.gitmodules` continued values are read raw; `Install.form` and two more fields are `str`; `count_warnings` quirks. All documented or minor.                       | #400; #401; tickets 14, 18 | drop           |          |
| F11 | `scmd apidoc` no longer reports a wrong API-check rule name; only a build does.                                                                                                                         | module-map F5              | drop           |          |
| F12 | On a disk that ignores case, an entry that differs from a file only in case gets `NOT_INDEXED`.                                                                                                         | ticket 17                  | after          |          |

## G. Performance

| ID  | What                                                                                                                                                                         | Source                      | Recommendation | Decision |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------- | -------------- | -------- |
| G1  | `owned_files.remove_owned` costs about 2.3 s in every build of a large project, even one with no change; `html_output` calls it twice. The largest cost the series measured. | module-map; ticket 10; #405 | grill          |          |

## H. Release notes and text

| ID  | What                                                                                                                                         | Source          | Recommendation | Decision |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------- | -------------- | -------- |
| H1  | `CHANGES.rst` does not say that "See also" is found only at the start of a line now, nor list the refusal of a help text included in itself. | #387            | PR 22          |          |
| H2  | `CHANGES.rst` names `sphinxcontrib.mat_tree_sitter_parser` as removed; 0.22.1 shipped `sphinxcontrib.mat_parser`.                            | #405            | PR 22          |          |
| H3  | #405's six open contract threads: a relative root in the README; two `CHANGES.rst` claims; three frozen keys of the rewrite tests.           | #405            | PR 22          |          |
| H4  | The `intent=` and `defects=` text of some characterization scenarios still describes the behaviour before the fix (CH-HELP-10 and others).   | audit           | PR 22          |          |
| H5  | The `html_output` spec measured worse after its rewrite; several rewrite keys corrected but not graded again.                                | #389 and others | drop           |          |

## I. PR 21's own threads

| ID  | What                                                                                                                                                                                                                                                   | Source | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------ | -------------- | -------- |
| I1  | Four contract findings without an answer: a second rewrite turns `ping.m` into `ping.m.m`; a module in a code block changes later links; `:mod:` on a class folder; `%{ ... %}` headers. The fix of the first, `877bc6a`, is only on the local branch. | #404   | PR 21          |          |

## J. Architecture, tests and process

| ID  | What                                                                                                                                                                                        | Source            | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------- | -------------- | -------- |
| J1  | `pyproject.toml` still marks `skills`, `external` and `documenters` optional, and two contracts are missing. Fixed on PR 22's branch (`0916c45`).                                           | module-map        | PR 22          |          |
| J2  | Other builders than `html` and `dirhtml` cannot opt into stable addresses. "Can come later without a break."                                                                                | #380; roadmap-fit | after          |          |
| J3  | Tests the reviewer listed and the author declined: #395's missing rows, #402's double index build, #384's classify guard. The 100% gate passes.                                             | #384; #395; #402  | drop           |          |
| J4  | `pytest` `addopts` ends in a bare `--cov`, which takes the first test path as its value. Older than the series.                                                                             | ticket 19         | after          |          |
| J5  | Commits after a review closed that no reviewer checked: `3a25fd2` (#380), `7970235` (#395).                                                                                                 | #380; #395        | drop           |          |
| J6  | The review loop lives in `.scratch/big-update-try-2/loop/`, which PR 22 removes. Keep it (where?) for the new stack and after 1.0, or let it go.                                            | planning          | grill          |          |
| J7  | The gauntlet: ticket 25 says "the gauntlet passes on its real projects", but no runner exists in `1.0-rc`. Port a runner, run it once by hand on `test_slow/repos/`, or drop the box.       | ticket 25         | grill          |          |
| J8  | Three MATLAB R2026b checks a subagent ran once: "See also" only at the start of a line, the errors for `Access` values, an app in a class folder. Cheap to repeat with the `matlab` server. | open-points       | before         |          |

## K. Choices never put to the maintainer one by one

| ID  | What                                                                                                                                  | Source      | Recommendation | Decision |
| --- | ------------------------------------------------------------------------------------------------------------------------------------- | ----------- | -------------- | -------- |
| K1  | The eight items "accepted for now" on 2026-12-13 (`open-points.md`, "Accepted for now"). Most are names, exit codes or warning texts. | open-points | grill          |          |
| K2  | About 19 smaller choices in the specs (`open-points.md`, "Smaller choices in the specs").                                             | open-points | grill          |          |

## L. Docs pages

| ID  | What                                                                                                                             | Source         | Recommendation | Decision |
| --- | -------------------------------------------------------------------------------------------------------------------------------- | -------------- | -------------- | -------- |
| L1  | Ticket 23, a page for large projects. Waits for A5. PR 22 moves it to `.scratch/docs-large-projects/`.                           | ticket 23      | after          |          |
| L2  | Ticket 24, a page on publishing a site. Its facts are not verified. PR 22 moves it to `.scratch/docs-publishing-a-site/`.        | ticket 24      | after          |          |
| L3  | The roadmap page of `big-update` did not come over; the future features are only in `spec.md` and the GitHub milestone "Parked". | open-points    | grill          |          |
| L4  | The blog of `big-update` (`docs/blog/`) did not come over.                                                                       | open-items BL1 | grill          |          |
| L5  | No page says how to tag and publish a release.                                                                                   | open-items     | before         |          |

## M. Release and people

| ID  | What                                                                                                                                                                       | Source          | Recommendation | Decision |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- | -------------- | -------- |
| M1  | How the merge of `1.0-rc` into `master` gets its required approval.                                                                                                        | decision 33     | grill          |          |
| M2  | Closing the upstream issues 1.0 fixes: merges into `1.0-rc` close nothing. List them in the master PR's body or close them by hand. Waits for section N.                   | tickets; #405   | release        |          |
| M3  | After the merge: delete the `review:` labels, close #373, delete the series' branches.                                                                                     | ticket 25       | release        |          |
| M4  | PyPI: is the old token secret deleted, does the trusted-publisher entry exist, does the tag ruleset let 1.0.0 through.                                                     | open-items PUB1 | release        |          |
| M5  | Who owns the Read the Docs project, and does it build the 1.0 docs.                                                                                                        | open-items RTD1 | release        |          |
| M6  | apozharski's review of #380 (planning files out of git, a clearer architecture page) is dismissed and never answered; the question to Anton and Remi on #380 got no reply. | #380            | grill          |          |

## N. Open GitHub issues

All 50 open issues were checked on 2026-12-21. No issue that #373 or the tickets claim as fixed is still broken: every `test_issue_*` passes, and for 21 of them the issue's own example was rebuilt and behaves as claimed. Nothing is still a defect. 29 are fixed by 1.0 (#44, #53, #54, #73, #147, #149, #180, #184, #222, #243, #246, #247, #264, #269, #271 to #276, #280, #281, #282, #299, #335 to #339); 3 are tracking or release tasks (#349, #357, #360). The rest are feature requests.

| ID  | What                                                                                                                                                                                                                                                                                                                                                                                                                                           | Source | Recommendation | Decision |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | -------------- | -------- |
| N1  | #373's "Closes" list misses #149, #247, #271 and #339, which tickets claim and tests pin; #338 (uv on Python 3.13+) is fixed by the new tree-sitter pins but claimed nowhere; #284 is claimed but closed already. Close the 29 by hand with a line each, worded carefully for #271 (a new setting, `matlab_src_exclude_patterns`), #149 (`scmd apidoc`; the folder directives do not recurse) and #222 (the comment above an abstract method). | GitHub | release        |          |
| N2  | #373's "What changes for users" still lists Simulink.                                                                                                                                                                                                                                                                                                                                                                                          | GitHub | release        |          |
| N3  | #375: `node_modules` is walked, while `.venv` and the dot-folders are skipped. Small.                                                                                                                                                                                                                                                                                                                                                          | GitHub | before         |          |
| N4  | #37: `sphinx.ext.autosummary` still fails with the issue's warning; `scmd apidoc` is the documented alternative. Medium.                                                                                                                                                                                                                                                                                                                       | GitHub | after          |          |
| N5  | #132: an app is documented from its metadata, not its code. Needs the MATLAB parser shared with `.mlapp` (the parser moving to the core).                                                                                                                                                                                                                                                                                                      | GitHub | after          |          |
| N6  | #140, #265, #279: partly done in 1.0; each issue gets a comment on what 1.0 does and stays open for the rest.                                                                                                                                                                                                                                                                                                                                  | GitHub | release        |          |
| N7  | #260, #363 to #372, #374: feature requests 1.0 does not cover. They stay on GitHub.                                                                                                                                                                                                                                                                                                                                                            | GitHub | drop           |          |

## Future features

Not triaged here; they stay on GitHub. Simulink on its own branch; the "Out of Scope" list of `spec.md` (#132, #37, #140, #265, #260, #374, #364, #371, #372, #363, #365, #366, #367); the parser moving to the core; Pagefind #368 and #369; a faster walk #370; what waits on others (Sphinx's class-based Documenter, furo's `sphinx<10`, tree-sitter wheels for 3.15, MyST #1249 and #1165).
