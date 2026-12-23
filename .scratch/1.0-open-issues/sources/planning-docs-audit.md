# Audit: what the 1.0 series' planning and code left open

Checkout: `matlabdomain/.claude/worktrees/1.0-unaddressed-issues`, HEAD `877bc6a` (PR 21's branch; `1.0-rc` is at `e7ccd2f`, PR 20 merged).
PR 22's draft branch `1.0-pr-22-polish-for-1.0.0` (#405, 24 commits ahead, unmerged) was checked too: an item it handles says "PR 22 branch".
Excluded by brief: `.scratch/characterization/issues/` (CHF-_, FT1-R_, E2E-F*) and PR review threads. Where an item depends on one, it says "(cross-ref)" and is not counted.

Paths below are relative to the checkout. `S/` = `.scratch/big-update-try-2/`. `W/` = the maintainer's folder `matlabdomain-ai-files/`, outside this repository.

Verdict key: **pre** = plausibly belongs before 1.0.0; **post** = after 1.0.0 is fine; **decide** = needs a word from the maintainer and can go either way.

---

## 1. Resolution and lookup semantics (4 open)

1. **What a class folder or namespace folder sees as its current folder (bases lookup).** `S/open-points.md:23`. With `v1/Near.m` and `v2/Near.m`, `Fold < Near` in `v1/@Fold/Fold.m` finds no base and inherits nothing, with no warning. `Plain < Near` in `v1/Plain.m` does find it. Deferred because it needs a decision: change `resolution` step 2.4, or have `objects.bases` look from `visible_from`. Still as described: `objects.md:162` looks "from the folder of the class", and `objects.py:228` does the same. **decide**: a silent wrong answer, but rare and additive to fix, so post is acceptable.
2. **`filetype.classify_file` accepts an object type with no object class.** `S/issues/03-pr-02-objects.md:43`. A parse of such a file then breaks `ObjectStore.get` (`ObjectType.empty()` raises `ValueError`). It was raised "for PR 1's `filetype`" and never fixed: `_classify_problem` (`filetype.py:594-613`) has no such check, and `extension.setup_with` does not refuse such a declaration either. Only a custom file type can reach it. **post**.
3. **Stale link titles after a namespace gains a second folder (incremental builds).** `S/issues/05-pr-04-domain.md:72`. A folder's shown name changes from the namespace name to its path reference. `page_records.pages_to_write` (`page_records.md:241`) compares the MATLAB name and other fields, not the shown name, so pages that link to the folder keep the old title until they are rewritten. The inventory and the index are right. Deferred with "`html_output` may compare the shown names too". **post** (or add it to known issues).
4. **`mat:currentfolder` of a folder that is not indexed gives no warning (E2E-13).** `W/open-items.md:104-112` asked the maintainer to confirm, or to have it warn `mat.not_found`. The 1.0 spec makes it silent: `domain.md:157`, step 5. Never confirmed in the try-2 docs. **post** (confirm only).

- (cross-ref) CHF-10, 11, 19 and 38 are `needs-triage` (`S/open-points.md:21`). CHF-66 is also open (`S/open-points.md:22`; `apidoc/pages.md:166`). Not counted.

## 2. Architecture and import contract (4 open)

1. **The `env.relfn2path` swap contradicts the architecture rule "Sphinx comes in through `setup()` only".** `S/issues/06-pr-05-help-text-and-embedded.md:73`. `embedded.md:21` names the swap as the one exception, but `docs/developer-guide/architecture.md:81` does not, and the PR 22 rewrite of that page (`2c543c3`, line 105) does not either. PR 5 asked the maintainer whether to keep the swap or to word the exception. **pre** (one sentence of docs; the PR thread may hold the answer: cross-ref).
2. **Contract leftovers on HEAD.** `pyproject.toml:142-146` still marks `(skills)`, `(external)` and `(documenters)` optional, though all three modules exist. `skills` is missing from "The commands import no page code". The layers contract "quickstart: the command over its parts" is missing. `S/module-map-notes.md:132-136` still lists these as waiting. The PR 22 branch fixes them (`0916c45`). **pre** (lands with PR 22).
3. **F5: `scmd apidoc` no longer reports a wrong API-check rule name.** `S/module-map-notes.md:316`. Only a build reports it. This came from the rule that `config` imports no tool. No scenario pins it. **post** (known limitation).
4. **Roadmap-fit notes B to E, "known for later".** `S/open-points.md:35`; `S/notes/roadmap-fit.md:29-35`. B: only builders named `html` or `dirhtml` write stable addresses, and another builder cannot opt in or out. C: a new tool edits `config`. D: a second help format is a branch in `documenters`. E: each new tool that runs a program needs a line in the `subprocess` contract. **post**.

## 3. apidoc (2 open, 1 cross-ref)

1. **`matlab_apidoc_tocfile` accepts `..` and `index.rst`.** `S/issues/14-pr-13-command-and-apidoc-pages.md:62` ("Left as they are"). The check in `config.md:176,327` refuses only an empty value, `/` and `\`. Raised in PR 13's self-review and left as it was. **decide**: cheap now, and a check is harder to tighten after release. It needs its own PR, because PR 22 changes no behaviour.
2. **`command.count_warnings` quirks.** Same comment: a record above error level prints `ERROR`, a record logged with `once=True` prints each time, and the blocks do not nest. `command.md` documents them. **post**.

- (cross-ref) CHF-66 nested toctrees. The template variable `children` "may be added in a later release" (`docs/user-guide/apidoc.rst:260`).

## 4. quickstart (3 open)

1. **A `uv.cmd` or `uv.bat` found first on `PATH` gets mangled arguments** (`cmd.exe` reads `>=` and `<` as redirections). `S/issues/20-pr-19-quickstart-command.md:57`. It was "left to the review of PR 18's `write.run_uv`". `write._run` (`quickstart/write.py:618-637`) still runs `shutil.which(...)` with no shell guard. The real uv is an `.exe`. **post** (known limitation).
2. **Nobody has looked at a rendered shibuya page.** `S/open-points.md:45`; `S/notes/navigation-build-time.md:105,109`. The quickstart suggests shibuya above 1,000 files, but its fit rests on HTML structure only. PR 18's tests replaced it with a Sphinx theme (`S/issues/19-…:53`). **pre** (a cheap check of a default users will meet).
3. **`quickstart.detect` keeps string fields of a fixed set as `str`** (`Install.form`, `ProjectPath.source`, `Facts.uv`). `S/issues/18-pr-17-quickstart-detect.md:46`. **post** (typing nit).

- With Simulink: a slot for a file type's own quickstart steps (`S/module-map-notes.md:302-304`, F3). Counted under section 10.

## 5. API check (1 open)

1. **On a disk that ignores case, an entry that differs from a file only in case gets `NOT_INDEXED`.** `S/issues/17-pr-16-api-check-builder.md:58`. Left as it is, because matching is case-sensitive everywhere. **post** (consider a line in the docs).

- API-check rules for a file type's own object class (F3) are counted under section 10.

## 6. Performance (1 open)

1. **`owned_files.remove_owned` costs about 2.3 s in every build, even a no-change one.** `html_output` calls it twice. `S/module-map-notes.md:362`; `S/issues/10-pr-09-folder-documenters.md:85` ("a matter of its own"). Measured on matpower and fieldtrip; no follow-up was found in `git log`. **post** (but it is the largest build cost the series measured).

## 7. Docs pages (5 open)

1. **Ticket 23: a page for large projects.** `S/issues/23-docs-large-projects.md` is `ready-for-agent`, with 8 unticked boxes. It needs the CHF-66 pattern and numbers measured on `scmd apidoc` pages. The PR 22 branch moves it to `.scratch/docs-large-projects/`. **post** (allowed by the ticket).
2. **Ticket 24: a page on publishing a site.** `S/issues/24-docs-publishing-a-site.md` is `ready-for-agent`. Its facts are still unverified (`S/notes/build-commands-and-publishing.md:74-79`): whether `scmd` is found in RTD's `pre_build` with uv, whether GitHub Pages runs Jekyll for a workflow deploy, sphinx-autobuild `-M` support, and sphinx-multiversion with `-d`. **post**.
3. **No roadmap page in the 1.0 docs.** `S/open-points.md:36` said the roadmap's words ("file-type registry", the `arguments` "builder") would be reworded "when the page comes over". It never came over: `docs/` has no `roadmap` page on HEAD or on the PR 22 branch. The future features live only in `spec.md` Out of Scope and the GitHub "Parked" milestone. **decide**.
4. **No maintainer or release docs.** `big-update` had `contributing.rst` with "Project roles", which `W/open-items.md:140-165` (PUB1, RTD1) relies on. 1.0-rc has only `DEVELOPMENT.rst`, and the PR 22 branch adds `before-you-push.md`. Neither documents how to tag and publish a release. **post** (or with the release).
5. **The blog (BL1) is not carried over.** `W/open-items.md:300`. `docs/blog/` existed on `big-update` and is absent from 1.0-rc. **decide** (drop or ticket).

- Pre-release notes in `README.rst:21`, `docs/index.rst:9` and several user-guide pages are removed on the PR 22 branch (`7c10d76`, `c54feb0`). Counted as addressed.

## 8. Release and merge process (7 open)

1. **The approval for the merge into `master`.** `S/open-points.md:20`; decision 33 (`S/decisions.md:57`). `master` still requires an approval from another maintainer, and how the last merge gets it is unsettled. **pre: blocks the merge.**
2. **The gauntlet box cannot be met as written.** `S/issues/25-pr-22-polish-for-1.0.0.md:44` says "The gauntlet passes on its real projects". No gauntlet harness exists in 1.0-rc or on the PR 22 branch: no tracked `test_slow/`, and no ticket ported one. Decision 17 and `spec.md:154` only keep it outside PR CI. F12 was measured ad hoc against `big-update` (`S/module-map-notes.md:362`). **pre: decide before PR 22 merges** (port a runner, run an ad hoc check, or drop the box).
3. **Upstream issues will not close by themselves.** The tickets close about 31 upstream issues (`tests/test_upstream_issues.py` covers #44 to #347), plus #73 and #349, and supersede PRs such as #346. PRs merge into `1.0-rc`, which is not the default branch, so "closes #N" does not fire. Ticket 25's notes name only "close PR #373, delete the branches". **pre** (at the master merge: list them in its PR body, or close them by hand).
4. **Maintainer steps after the merge.** `S/issues/25-…`, Notes and box at line 32: propose `1.0-rc` to `master`, close #373, delete the series' branches, and delete the `review:` labels. **pre** (at release).
5. **PyPI publishing residue (PUB1).** `W/open-items.md:147-159`. Trusted publishing is in `push-master.yml:50-70` (commit `b318b2a`, 2026-12-06). Still unconfirmed: whether the old `PYPI_API_TOKEN` secret is deleted, whether the PyPI trusted-publisher entry exists, the bypass of the `release-tags` ruleset for the 1.0.0 tag, and the follow-up on the two admins' roles. **pre** (check before tagging).
6. **The owner of the Read the Docs project is unknown (RTD1).** `W/open-items.md:160-164`. `readthedocs.yml` now builds with uv and `fail_on_warning`, but whether the RTD project builds the 1.0 docs, and who controls it, is unrecorded. **pre** (check before release).
7. **Ticket status drift.** `S/issues/20-…:7` and `S/issues/21-…:7` still say `ready-for-agent`, though #402 and #403 are merged. PR 21 (#404) and PR 22 (#405) are unmerged. The README treats the `Status:` lines as the state (`S/README.md:7`). **pre** (bookkeeping; moot once PR 22 removes the folder).

- Ticket 25's other boxes are PR 22 scope and in progress on its branch: wheel and sdist install on Linux and Windows, CHANGES read-through, no `big-update` (0 hits on the branch), ADR 0001 removed, and the workflow removed. Ticket 25:25 ("each issue … and each open point is listed for the maintainer") is what this audit feeds.

## 9. Review loop tooling and process (3 open)

1. **The review loop has no home after PR 22.** `S/loop/` (`loop.py`, `author.md`, `test_loop.py`) runs from a checkout of `1.0-rc` (`S/loop/README.md`, "Both systems"). PR 22 removes `.scratch/big-update-try-2/` (`e2da0df`) and moves nothing of the loop. `review.md` and `review-prompt.md` go with it. The lessons move to `before-you-push.md` (`181cdc8`). Agent review of PRs after 1.0 (decision 33) then has no tool. **decide** (before PR 22 merges, if it should be kept).
2. **The spec-rewrite questions were approved by an agent only, never by a person.** `S/review-prompt.md:62`; `S/spec-rewrite.md:18`. The `rewrites/` evidence is deleted with PR 22. **post** (accepted risk; listed for the record).
3. **`pytest` `addopts` ends in a bare `--cov`**, which takes the first test path as its value. `S/issues/19-pr-18-…:53` says it is older than the series. `pyproject.toml:299`, unchanged on the PR 22 branch. **post** (tooling nit).

- (cross-ref) Late reviews from other maintainers become tickets (`S/review.md:79`). That is the PR-comments agent's area.

## 10. Choices awaiting a final word (3 open groups)

1. **Eight "Accepted for now" items.** `S/open-points.md:5-16`: MATLAB-following help rules, `matlab_src_dir=None` as an error, no `DEFAULT_EXTERNAL_NAMES`, CHF-44 exit status 1, three pinned behaviour changes, the class-signature and autofolder rules, quickstart writing outside the docs folder, and the new warning texts. Accepted on 2026-12-13 "for now". Ticket 25:25 asks that each be listed again. **decide** (confirm in one pass; they are hard to change after 1.0).
2. **About 19 "smaller choices in the specs", none put to the maintainer one by one.** `S/open-points.md:58-79`. Examples: one rule for relative paths in embedded text, autodoc events getting the written type, an `Access` value that is neither a level nor a list being public, no XML depth limit, apidoc exit codes, the API-check JSON `kind`, and a dangling link counting as existing in `skills`. **decide** (skim and confirm).
3. **Three MATLAB R2026b checks run by a subagent and not repeated.** `S/open-points.md:84`: "See also" only at the start of a line, the errors for `Access` values, and an app in a class folder that has no MATLAB name. **pre** (cheap to rerun with the `matlab` MCP).

## 11. Roadmap and future features (6 open groups, all post)

1. **Simulink** (`.slx`, `.mdl`) stays on the `simulink` branch (`S/spec.md:159`; decision 7). Its two gaps in the contract are a quickstart slot and API-check rules for its own object class (`S/module-map-notes.md:297-307`, F3). **post**.
2. **The Out of Scope list** (`S/spec.md:167-168`): app source #132, autosummary #37, MATLAB-style help #140, `arguments` docs #265 (an `scmd` command, not a builder: `S/open-points.md:36`), `properties` blocks as sections #260, the matlab-help builder #374 and #364, Simscape #371, live scripts #372, `Contents.m` #363, releases before R2024a #365, a release-aware parser #366, and P-code #367. **post**.
3. **Moving the MATLAB parser to the core** when `.mlx` or app code arrives (`S/open-points.md:34`; `S/notes/roadmap-fit.md:25-27`). **post**.
4. **Parked items the try-2 design never names** (`W/open-items.md:602-680`): Pagefind search I5/#368 and I4/#369, a faster walk W1/#370 (likely moot, since 1.0 uses `os.walk` with pruning: measure before closing), and P8 (`mat:data` kept with minimal support; still shipped). **post** (close or keep on GitHub).
5. **Waiting on others** (`W/open-items.md:546-600`). U7, the deprecation of Sphinx's class-based Documenter: decision 26, with `tests/test_deprecation_tripwire.py`. Furo pins `sphinx<10`. U6-w: tree-sitter wheels for cp315, which matter for the 3.15 support in decision 29. I6: sphinx-multiversion and sphinx-multiproject on Sphinx 9. MyST #1249 and #1165: the CH-SIDECAR-05 skip and the LOC-2 workaround. tree-sitter-matlab #178 is the known issue in `docs/reference/known-issues.rst` (cross-ref to CHF-70). **post** (watch).
6. **Stakeholder feedback and trials, O1-O3 and QA1** (`W/open-items.md:137-138, 550-560`): no feedback has been recorded, and the collaborators' repos are not yet on the new plugin. **post**.

---

## Addressed by the series (counted, not listed): 24

- Ticket 04:49: sidecar rows left out of the role table (`domain.py:1446-1449`).
- Ticket 15:57: CH-QSTART rows and the template-error wording (`apidoc/command.md:226,258`).
- Ticket 07:75: the `mat:autonamespace` hints are restored (`resolution.md:243-245`).
- Ticket 07:83: the commands contract has replaced the xfail.
- Ticket 07:92: the `setup_with` refusal test (`tests/test_extension.py:264`).
- Ticket 05:80: chooser pages arrived with PR 7.
- Tickets 08:52 and 08:55: the `-E`/`-a` advice is removed.
- Ticket 13:45: `matlab_external_names` "not used yet" is gone.
- Ticket 21: the skill names `migrating-from-0x`, which PR 21 now brings.
- Ticket 19:44: the stop on uncommitted changes is in PR 19.
- Ticket 14:60: CHF-41 no longer happens.
- `S/open-points.md:83`: the upstream issues were not verified; `tests/test_upstream_issues.py` now has regression tests for 31 of them.
- `S/open-points.md:85`: no test, type check or docs build had run (moot now).
- The rule for build commands (`S/open-points.md:52`, `tests/test_build_commands.py`).
- F6, the glossary's member separator (`GLOSSARY.md:123`).
- F11, mermaid rendered through `sphinxcontrib-mermaid`.
- F12, the cost of re-parsing: measured and kept.
- F13, `group_warnings.py` kept as a tested copy.
- F14, the wheel exclusion (`tests/test_wheel.py`).
- LAY1, one package (decision 15).
- PUB1's core switch to trusted publishing (`b318b2a`). Its residue is open, under 8.5.
- The PR 22 branch handles `big-update` mentions, pre-release notes, ADR 0001, the `pr-1.0.0-rc` workflow and `CLAUDE.md`'s "Current work".
- `spec.md` Out of Scope names the roadmap (`S/open-points.md:37`).

## Summary

| Theme                               | Open                                                                 |
| ----------------------------------- | -------------------------------------------------------------------- |
| 1. Resolution and lookup semantics  | 4                                                                    |
| 2. Architecture and import contract | 4                                                                    |
| 3. apidoc                           | 2                                                                    |
| 4. quickstart                       | 3                                                                    |
| 5. API check                        | 1                                                                    |
| 6. Performance                      | 1                                                                    |
| 7. Docs pages                       | 5                                                                    |
| 8. Release and merge process        | 7                                                                    |
| 9. Review loop tooling and process  | 3                                                                    |
| 10. Choices awaiting a final word   | 3 groups                                                             |
| 11. Roadmap and future features     | 6 groups                                                             |
| **Total**                           | **39** (24 more addressed; characterization and PR threads excluded) |

### Candidates to block 1.0.0

1. **8.1:** how the `1.0-rc` → `master` merge gets its required approval.
2. **8.2:** ticket 25's gauntlet box has no gauntlet to run in 1.0-rc. Decide before PR 22 merges.
3. **8.3 and 8.4:** close the upstream issues and superseded PRs by hand or through the master merge's PR body. `1.0-rc` merges do not auto-close them.
4. **8.5 and 8.6:** check PyPI trusted publishing, the tag ruleset and the RTD project before tagging.
5. **9.1:** decide whether the review loop survives PR 22's removal of `.scratch/big-update-try-2/`.
6. **2.2:** the import-contract leftovers on HEAD (fixed on the PR 22 branch; they land with it).
7. **10.1, 10.2 and 10.3:** the maintainer's final word on the "accepted for now" items and the unratified spec choices. Most are hard to change after 1.0, because of names, exit codes and anchors.

Cheap items worth doing before 1.0 that block nothing: 2.1 (one sentence on the architecture page), 4.2 (look at shibuya), 10.3 (rerun three MATLAB checks), and 3.1 (tighten `tocfile`, which needs its own small PR).
