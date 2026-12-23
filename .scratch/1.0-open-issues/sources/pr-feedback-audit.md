# 1.0 series: review feedback the series did not address

Audit date 2026-12-21 (data pulled ~16:25 UTC). Sources: every review thread (GraphQL `reviewThreads`), every review body, issue comments and PR body of #380–#406. Code checks were made against `37ea264`, the head of #405 (PR 22), so "still there" means still there at the top of the stack.

How to read the threads. The loop posts everything from the `jasonnicholson` account. A finding starts `### N. [severity] ...`. The author answers with "Confirmed ... <commit>", "Partly right ..." or "Left as it is ...". The reviewer then posts "Round N check: closed/still open/disputed". "Maintainer's decision: ..." is the human ruling. Each merged PR ends with an "Answer to the agent review" table: fixed, or left and why. Human reviewers other than the loop: only `apozharski`, on #380.

Labels used below: **OPEN** (thread unresolved, no answer yet), **AWAIT** (answered and fixed, but the reviewer hasn't re-checked it yet), **DEFERRED** (moved to a later PR or ticket, and no later commit did it), **DECLINED** (left with a reason the maintainer might revisit), **ASK** (a "Jason decides" question that got no answer), **GAP** (a known gap from a PR body or note), **UNVERIFIED** (changed after the review closed and not re-checked by the reviewer).

---

## Per PR

### #380 PR 0 design (merged): 9 agent findings fixed (+4 round 8–10 follow-ups fixed), 18/18 threads resolved

- DECLINED, apozharski: keep `.agents/` and `.scratch/` out of git ("none of this should be checked in"). Author kept both on purpose. https://github.com/sphinx-contrib/matlabdomain/pull/380#discussion_r4909822472 and #discussion_r4909845127. Partly moot: #405 deletes `.scratch/big-update-try-2/` and `.scratch/characterization/`, but `.agents/` and the new `.scratch/<feature>/` folders stay.
- DECLINED (partly), apozharski: "We should not be including giant `.scratch` and `.agents` text dumps" in the architecture page. https://github.com/sphinx-contrib/matlabdomain/pull/380#discussion_r4909873722. The page was rewritten (12.6k to 2.9k words), and #405 rewrites it again. apozharski never re-reviewed. His review shows as DISMISSED.
- ASK (to humans), jasonnicholson: asked Anton and Remi whether they want the series or one PR, and what would clear "changes requested". No reply. https://github.com/sphinx-contrib/matlabdomain/pull/380#issuecomment-7718385405 and #issuecomment-7801269496.
- DEFERRED, agent (round 2 scope note): custom HTML builders can't write stable addresses. Author: "A way for other builders to opt in can come later without a break." No ticket found. https://github.com/sphinx-contrib/matlabdomain/pull/380#discussion_r4985869080
- UNVERIFIED: 3a25fd2 (a `404.html` that is a link) was checked by the design session only, not by the Windows reviewer. https://github.com/sphinx-contrib/matlabdomain/pull/380#issuecomment-7865829500
- DECLINED (partly right), agent #7: a no-read incremental build doesn't save the new index, so the next build classifies the file again. Documented as a cost, not fixed. https://github.com/sphinx-contrib/matlabdomain/pull/380#discussion_r4960580117

### #381 PR 1 foundation (merged): 3 findings, 2 fixed, 1 disputed

- Disputed, then decided, agent #1: the packaged README still gives the 0.x setup. Maintainer kept the pre-release note. The README rewrite was deferred to ticket 25. https://github.com/sphinx-contrib/matlabdomain/pull/381#discussion_r4989414395. Addressed by #405 (c54feb0), which is still open.
- GAP (body): CH-CONFIG-01..06 are skipped on Sphinx 8.0 and 8.1, where `ConfigError` prints in two lines without the crash report. No snapshot pins that form. The note says "Known, in ticket 02"; that ticket file is deleted by #405.

### #382 / #383 / #392 (merged), #406 (open): no reviews, no deferred items in the bodies. (#406 is still OPEN, not merged.)

### #384 PR 2 objects (merged): 1 finding, fixed

- DEFERRED, author ("What stays as it is"): a property next to a method file with the same name is documented only as the property; the method appears only as a function of its own file. Author: "a decision for later PRs, not for this one." No later PR took it. https://github.com/sphinx-contrib/matlabdomain/pull/384#discussion_r4989645417 (answer r4989822640), https://github.com/sphinx-contrib/matlabdomain/pull/384#issuecomment-7874864784
- GAP (body, "for `filetype` of PR 1"): `classify_file` accepts an object type that has no object class, and `ObjectStore.get` then raises `ValueError`. At `37ea264`, `filetype._classify_problem` still has no object-class check. It may be blocked earlier by the extension's setup checks; not verified.
- GAP → open point: "For the maintainer: what a class folder or a namespace folder sees as the current folder of a lookup." It is still open as #405's design point (`Fold < Near`).

### #385 PR 3 page_records (merged): 1 finding, fixed. Nothing open.

### #386 PR 4 domain (merged): 13 findings, all closed

- ASK, author on the contract-pass question: `excluded_target` reads a role's text from the project root, not from the role's current folder. After `mat:currentfolder:: sub`, `:mat:func:\`../excluded/hidden.m\``gets Sphinx's plain`[ref.func]`with no hint about the patterns. Author: "Jason decides whether it comes before the merge or in PR 5." Not done:`domain.py:1761`still calls`resolve_relative(text, ROOT)`. https://github.com/sphinx-contrib/matlabdomain/pull/386#issuecomment-7879936702
- DECLINED (partly right), agent U1: invalid `mat` directives warn in a strict build but not in the next unchanged one. Only the docs changed ("use `-E`"). https://github.com/sphinx-contrib/matlabdomain/pull/386#discussion_r4990544638
- DECLINED (partly right), agent U4: editing a file that is described by hand doesn't reread its page. Only the docs changed. https://github.com/sphinx-contrib/matlabdomain/pull/386#discussion_r4990544648
- (C1, stale incoming links after a move, was deferred to PR 7 and is done: `html_output.py:874` calls `pages_to_write`, and the `-E` caveat is gone from the docs.)
- GAP (body): the link title of a namespace's only folder follows the index, which `pages_to_write` doesn't compare. "The ticket's comments hold it." Not verified as fixed.

### #387 PR 5 help_text / embedded (merged): 6 findings, all fixed

- ASK, unaddressed: `CHANGES.rst` doesn't say that "See also" is now found only at the start of a line (0.x found it anywhere), nor list the new `mat.directive` refusal of a help text included inside itself. Author: "Jason decides whether the line comes before the merge or in PR 6." At `37ea264`, `CHANGES.rst` still has neither. https://github.com/sphinx-contrib/matlabdomain/pull/387#issuecomment-7880527038
- DEFERRED, unaddressed: `domain.source_file` has the same blind spot as finding 1. A `mat.*` warning or a description written in an included file whose docutils source is relative gets no file (`source_file` returns `None` for a non-absolute path, `domain.py:233`). Author: "It is not fixed here; it belongs to PR 4 (#386)", but #386 had already closed. Same comment link.
- ASK, addressed by #405: the `env.relfn2path` exception wasn't on the architecture page or in ADR 0002. #405 (2c543c3) adds it to `architecture.md:105`.

### #388 PR 6 documenters (merged): 8 findings, all closed

- DECLINED (partly right), agent U2: a signature in help text for a different namespace can replace the real signature. The rule stays, as in Sphinx autodoc and 0.x; only the guide changed. https://github.com/sphinx-contrib/matlabdomain/pull/388#discussion_r4991110669
- DECLINED (left as on base/0.x): a comma inside a text, `f(delimiter=",")`, still splits the shown parameters. https://github.com/sphinx-contrib/matlabdomain/pull/388#discussion_r4991178367
- DECLINED (design), user-pass question: a reference on a continuation line of a NumPy entry is reported at the entry's line. https://github.com/sphinx-contrib/matlabdomain/pull/388#issuecomment-7881052666

### #389 PR 7 html_output (merged): 3 findings, all closed (case twins decided by the maintainer, ADR 0005)

- GAP (body): the `html_output` spec rewrite measured **worse**, and "the page was not changed to win it back".

### #390 PR 8 class_documenters (merged): 3 findings, all closed

- DECLINED (partly right), agent U2: `bysource` doesn't follow the declaration order for separately stored methods. Kept: the class file's members first, then the method files by name. https://github.com/sphinx-contrib/matlabdomain/pull/390#discussion_r4992797607

### #391 PR 9 folder_documenters (merged): 2 findings, fixed

- GAP: the F12 timings against `big-update` weren't reproduced by the reviewer (no datasets). https://github.com/sphinx-contrib/matlabdomain/pull/391#issuecomment-7889890426

### #393 PR 10 sidecars (merged): 9 findings, all fixed

- DECLINED (names users type), agent C2: `mat:autosidecar` has no `:no-index:`. The advice now says "remove one of them", and the author left out a new option as "a decision on names users type". Nobody asked the maintainer. https://github.com/sphinx-contrib/matlabdomain/pull/393#discussion_r4994341460

### #394 PR 11 .mlapp (merged): 4 findings, all fixed

- Handed on: no `.mlapp` note in `CHANGES.rst`; "PR 22 reads CHANGES.rst ... as a 0.x user." #405 did that pass, and the reviewer of #405 didn't flag an app gap. Treat as addressed. https://github.com/sphinx-contrib/matlabdomain/pull/394#issuecomment-7894732426

### #395 PR 12 external (merged): 5 findings, all fixed

- DECLINED: "the tests that the contract pass lists as missing" (members as rows of their own, competing local and remote names, inventory order and others). None added. https://github.com/sphinx-contrib/matlabdomain/pull/395#issuecomment-7895668566
- UNVERIFIED: 7970235 (two inventories of one site count as one folder) came after the review closed; "the reviewer has not checked it." Same link.
- Not from this PR, left: a `singlehtml` publisher's inventory gives `#document-index#mat-...` (two fragments), as Sphinx's writer does.

### #396 PR 13 commands / apidoc model (merged): 5 findings, all fixed

- DECLINED (behaviour left), agent #1: turning on API cleanup in a build that reads nothing leaves deleted pages online. Docs only: run `-E` first. https://github.com/sphinx-contrib/matlabdomain/pull/396#discussion_r4995453957
- DEFERRED, unaddressed: `matlab_apidoc_tocfile = "a:b"` passes the check but can't be written on Windows. "It is for PR 14, and no ticket has a line for it yet." At `37ea264`, `config._check_tocfile` still refuses only empty, `/` and `\`. https://github.com/sphinx-contrib/matlabdomain/pull/396#issuecomment-7897738970

### #397 PR 14 scmd apidoc (merged): 9 findings, all fixed. Nothing open.

### #398 PR 15 api_check.rules (merged): 5 findings, all fixed. Nothing open.

### #399 PR 16 api_check builder (merged): 5 findings, all closed

- Note: User 1 (suppressed findings let `-W` exit 0) and User 3 (a shared doctree hides warnings) were fixed by documenting the behaviour, not by changing it. https://github.com/sphinx-contrib/matlabdomain/pull/399#issuecomment-7902129385

### #400 PR 17 quickstart detect (merged): 5 findings, all fixed

- DECLINED (by design), question 1: a damaged `.prj` XML is read best-effort, tag by tag. https://github.com/sphinx-contrib/matlabdomain/pull/400#issuecomment-7902797321

### #401 PR 18 quickstart report/write (merged): 9 findings, all fixed (#2 and #4 decided by the maintainer)

- GAP: "Native GNU Make on POSIX: no test runs the rendered `Makefile`." https://github.com/sphinx-contrib/matlabdomain/pull/401#issuecomment-7907863053
- GAP (reviewer note): "the unchanged limitation of raw `facts()` on continued values" in `.gitmodules`, made explicit and not fixed. https://github.com/sphinx-contrib/matlabdomain/pull/401#discussion_r4997035644

### #402 PR 19 scmd quickstart (merged): 6 findings, all fixed

- ASK, unaddressed: `quickstart/command.py` `_toml` calls itself, against ADR 0002 and the spec line "nothing here is recursive". "Jason, say whether to write it without the call in this PR or in the next one." At `37ea264` it still recurses (`command.py:207`), and `command.md:180` still says "nothing here is recursive". https://github.com/sphinx-contrib/matlabdomain/pull/402#issuecomment-7907741006
- DECLINED: an absolute folder in `[tool.uv.sources]` (an editable install). The report doesn't say to replace it before sharing `pyproject.toml`. Same link.
- DECLINED: no test fails when `_finish` builds the index twice. Same link.
- GAP: GNU Make on Windows not checked.

### #403 PR 20 scmd skills (merged): 6 findings, all fixed

- DECLINED, contract question: `-d` given as a dangling Windows junction passes the `DIR` check, then the copy fails with exit 1. "The spec does not say whether the `DIR` check follows a link." https://github.com/sphinx-contrib/matlabdomain/pull/403#issuecomment-7908119590
- DEFERRED/unowned (from PR 19): after `scmd quickstart -n`, accepting the default of the save prompt overwrites an existing `scmd-quickstart.toml`. No later commit found. Same link.
- DEFERRED/partly addressed (from PR 19): the report and `BUILDING_DOCS.md` give `set SPHINXOPTS=...` and bare `make` for Windows, with no PowerShell form. #405 (80f7725) fixed only `docs/user-guide/quickstart.rst`. `quickstart/report.py:267,274` and `templates/BUILDING_DOCS.md.jinja:51` still print cmd-only, bare-`make` text, which is the same fault as #405 user finding 1. Same link.
- DECLINED (minor): "the guide's `pip install` line names `>=<version>` where the printed line names the install source ... I leave it." https://github.com/sphinx-contrib/matlabdomain/pull/403#discussion_r4998371675

### #404 PR 21 migrating-from-0x skill (OPEN): 6 threads, 0 resolved

- AWAIT, user #1: a module argument continued on the next line becomes the project root. Fixed b39107c. https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5000525461
- AWAIT, user #2: Python `:special-members:` removed from a mixed-domain page. Fixed 47f5790. https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5000525471
- OPEN, contract #1: a second rewrite turns `ping.m` into `ping.m.m`. No answer posted. A local commit, 877bc6a ("keep a path reference of 1.0 in rewrite_pages, also at the root"), is on the local `1.0-pr-21-migrating-from-0x-skill` and `1.0-unaddressed-issues` branches but isn't in the PR's commit list on GitHub (pushed or not unknown). https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5001410423
- OPEN, contract #2: a module inside a literal/code block changes the current module for later live links. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5001410448
- OPEN, contract #3: `:mod:` on a class folder becomes an unresolvable `:mat:folder:`. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5001410461
- OPEN, contract #4: `find_help_before_declaration.py` misses `%{ ... %}` block-comment headers. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/404#discussion_r5001410477

### #405 PR 22 polish (OPEN): 10 threads, 0 resolved

- AWAIT, user #1: bare `make` on Windows → `.\make.bat`, PowerShell form. Fixed 80f7725, docs page only (see #403). https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5002419824
- AWAIT, user #2: regenerate API pages when an edit changes a file's object kind. Fixed f6b263a. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5002419842
- AWAIT, user #3: the changelog overstated the syntax checks of undocumented files. Fixed 7a5ff8a. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5002419858
- AWAIT, user #4: an invalid setting for another builder gets Sphinx's type warning, not `mat.config`. Fixed 37ea264. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5002419874
- OPEN, contract #1: README says a relative root is relative to `conf.py`, but it is relative to the Sphinx source dir (`-c` case). No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427804
- OPEN, contract #2: CHANGES says only auto directives check syntax, but the API check builder also reports `mat.invalid_matlab` for undocumented files. The 7a5ff8a fix introduced the overstatement. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427821
- OPEN, contract #3: CHANGES says each build reads every selected file, but classifications are reused. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427835
- OPEN, contract #4: the frozen quickstart key Q1(b) says a dry run "writes nothing", ignoring the answers file. Regrade or qualify. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427844
- OPEN, contract #5: the frozen README key Q4(c) says any bad value stops a build. No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427851
- OPEN, contract #6: the frozen architecture key Q2(c) says "every call goes down a layer". No answer. https://github.com/sphinx-contrib/matlabdomain/pull/405#discussion_r5003427858
- GAP (review "Not from this PR"): `CHANGES.rst:31` names `sphinxcontrib.mat_tree_sitter_parser` as a removed module. 0.22.1 shipped `sphinxcontrib.mat_parser`. Still wrong at `37ea264`. https://github.com/sphinx-contrib/matlabdomain/pull/405 (contract-pass review body)
- GAP (body, "For the maintainer to decide"), with a ticket or drop still to choose for each:
  - Open questions: signatures show inputs only (outputs and `arguments` blocks unused); an `@` folder without `classdef` (old-style classes); `Odd.m.m` loses to method `m` of `Odd.m` silently (proposal: a warning from `index`); member order is code-point (proposal: case-insensitive); nested toctrees for `scmd apidoc` (the large-projects page waits on it).
  - Kept on purpose (wontfix?): config errors in Sphinx's crash report; `latin-1` reads UTF-8 silently; three forms of a non-ASCII name; a method file's lead block; a silent reST link to a missing sidecar file; the API check's last line.
  - Design: the current folder of a class or namespace folder (`Fold < Near` inherits nothing, with no warning); `owned_files.remove_owned` costs ~2.3 s per build on large projects; approval of merging `1.0-rc` → `master`; re-check the upstream issues pinned in `tests/test_upstream_issues.py` before closing them; bring the old roadmap page over or not.
- GAP (body, "Not done here"): the gauntlet (real projects) isn't on `1.0-rc`, so it wasn't run. The wheel and sdist were installed only on Linux by the author (the reviewer did it on Windows). `CHANGES.rst` still says "1.0.0 (Unreleased)", and the `CITATION.bib` year and DOI need checking at release. After the merge: delete the `review:` labels, propose `1.0-rc` → `master`, close #373, delete the series branches.

---

## Grouped by theme (de-duplicated)

1. **Windows shell commands in generated or printed output** (#401 C5, #403 note from PR 19, #405 user #1). Users get bare `make` and cmd-only `set SPHINXOPTS=...`. Fixed in `docs/user-guide/quickstart.rst` only. The quickstart report (`report.py:267,274`) and the `BUILDING_DOCS.md.jinja` template still print them. Nothing tests the rendered Makefile on POSIX or GNU Make on Windows (#401, #402).
2. **Release notes (`CHANGES.rst`) gaps and errors** (#387 "See also" and the self-include refusal, #405 contract #2 and #3, wrong 0.x module name `mat_tree_sitter_parser`). #386 U5, #388 C3 and #396 #5 were fixed; these four were not.
3. **Incremental-build behaviour documented rather than fixed** (#380 #7 no-read index save, #386 U1 warnings not repeated, #386 U4 hand-described file not reread, #396 #1 cleanup in a no-read build, #399 U3 shared doctrees). It's always "use `-E`". Consistent, but a maintainer may want one place that lists all of them.
4. **Questions left for "Jason decides" that got no answer** (#386 `excluded_target` from the current folder, #387 CHANGES "See also", #402 `_toml` recursion against ADR 0002 and the spec's "nothing here is recursive"). The loop posts these in the close summary, not through `loop needs-maintainer`, so they never blocked a merge.
5. **Deferred to a PR that had already merged, or to "later" with no ticket** (#387 `domain.source_file` relative-source blind spot → "PR 4", already merged; #396 `tocfile "a:b"` on Windows → "PR 14, no ticket"; #384 property + method file of one key → "later PRs"; #380 custom builders opting into stable addresses → "later"; #403 quickstart `-n` overwriting an existing answers file → nobody).
6. **Names users type, declined without asking the maintainer** (#393 no `:no-index:` on `mat:autosidecar`; #388 U2 signature namespace not checked; #390 U2 `bysource` order; #388 C3 comma split). These can't change after 1.0.0 without a break, so they're worth a look before release.
7. **Current folder of a class or namespace folder** (#384 body "for the maintainer", #405 design point `Fold < Near`). Raised twice and still undecided.
8. **Test gaps the reviewer listed and the author declined** (#395 missing table rows, #402 double index build, #384 classify guard without object class). The 100% gate passes, but these behaviours aren't pinned.
9. **Spec-rewrite measurements left stale** (#389 `html_output` measured worse and not reworked; #395, #397, #398, #399, #402, #403 key points corrected but not graded again; #405 contract #4–#6 frozen keys wrong). Low user impact. #405 deletes the rewrite folders, so only the PR text keeps them.
10. **Platform coverage the loop never had** (repeated in every review): no real `-j 2` parallel build on Windows (Sphinx limit), the Windows job reports 99% (the gate is the combined report), POSIX-only tests are skipped on Windows. The gauntlet on real projects wasn't run for 1.0-rc (#405).
11. **Human review (apozharski, #380)**: wants planning files out of git and a clearer architecture page. Partly met by #405 (planning folders deleted, page rewritten again). He never replied or re-reviewed, and his review is DISMISSED.
12. **Post-review changes nobody re-checked** (#380 3a25fd2, #395 7970235, #404 local 877bc6a).

---

## Counts

| PR                     | Findings (agent)  | Fixed and closed                               | Unaddressed / open items in this report                                                                     |
| ---------------------- | ----------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| #380 PR 0              | 9 (+4 follow-ups) | 9 (+4)                                         | 6 (3 apozharski/human, 1 deferred, 1 unverified, 1 partly declined)                                         |
| #381 PR 1              | 3                 | 2 (+1 maintainer-kept, now in #405)            | 1 gap                                                                                                       |
| #382, #383, #392, #406 | 0                 | –                                              | 0                                                                                                           |
| #384 PR 2              | 1                 | 1                                              | 3 (1 deferred, 2 gaps)                                                                                      |
| #385 PR 3              | 1                 | 1                                              | 0                                                                                                           |
| #386 PR 4              | 13                | 13 (2 by docs only)                            | 4 (1 ask, 2 declined, 1 gap)                                                                                |
| #387 PR 5              | 6                 | 6                                              | 2 (1 ask, 1 deferred); 1 more ask addressed by #405                                                         |
| #388 PR 6              | 8                 | 8 (1 by docs only)                             | 3 declined                                                                                                  |
| #389 PR 7              | 3                 | 3                                              | 1 gap                                                                                                       |
| #390 PR 8              | 3                 | 3 (1 by docs only)                             | 1 declined                                                                                                  |
| #391 PR 9              | 2                 | 2                                              | 1 gap                                                                                                       |
| #393 PR 10             | 9                 | 9                                              | 1 declined                                                                                                  |
| #394 PR 11             | 4                 | 4                                              | 0 (handed to #405, done)                                                                                    |
| #395 PR 12             | 5                 | 5                                              | 2 (1 declined, 1 unverified)                                                                                |
| #396 PR 13             | 5                 | 5 (1 by docs only)                             | 2 (1 declined, 1 deferred)                                                                                  |
| #397 PR 14             | 9                 | 9                                              | 0                                                                                                           |
| #398 PR 15             | 5                 | 5                                              | 0                                                                                                           |
| #399 PR 16             | 5                 | 5 (2 by docs only)                             | 0                                                                                                           |
| #400 PR 17             | 5                 | 5                                              | 1 declined (by design)                                                                                      |
| #401 PR 18             | 9                 | 9                                              | 2 gaps                                                                                                      |
| #402 PR 19             | 6                 | 6                                              | 4 (1 ask, 2 declined, 1 gap)                                                                                |
| #403 PR 20             | 6                 | 6                                              | 4 (1 declined-minor, 1 declined, 2 deferred)                                                                |
| #404 PR 21 (open)      | 6                 | 0 resolved (2 fixed, waiting for the reviewer) | 4 open, no answer (1 has a local fix)                                                                       |
| #405 PR 22 (open)      | 10                | 0 resolved (4 fixed, waiting for the reviewer) | 6 open, no answer, + 1 gap + maintainer list (5 open questions, 6 wontfix, 5 design points) + not-done list |

Total agent findings across the series: 133. Of the 117 on the merged PRs, every one was closed (about 9 of them by changing docs rather than behaviour). The 16 on the two open PRs have no resolved thread yet: 6 fixed and waiting for the reviewer, 10 with no answer.
