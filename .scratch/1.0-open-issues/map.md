# Map: what 1.0 left open, before 1.0.0

Label: wayfinder:map

## Destination

Every row of [triage.md](triage.md) has a decision; the ADR "Follow MATLAB" is in `.agents/adr/`; and `spec.md` in this folder describes the new stack of PRs that lands before PR 22, each PR batching several "before" rows, ready for `/to-tickets`. The "after" rows are tickets in topic folders of `.scratch/`.

## Notes

- **Repository:** `matlabdomain/`, branch `1.0-unaddressed-issues`, cut from `1.0-pr-21-migrating-from-0x-skill`, so it holds PR 21's commits: nothing is merged from it into `1.0-rc` (see [How the work runs](triage.md#how-the-work-runs)). Its worktree is `matlabdomain/.claude/worktrees/1.0-unaddressed-issues`. The stack starts from `1.0-rc` at PR 23; the series' rules hold for it: merge commits, at most three open PRs, the review loop reviews each.
- **Skills:** every grilling ticket calls the Skill tool twice, for "grilling" and "domain-modeling". `GLOSSARY.md` is updated as terms settle; ADRs go in `.agents/adr/`.
- **The record:** [triage.md](triage.md) holds every row, its source, the recommendation and the decision. A ticket that decides rows writes the decision into the row's **Decision** cell, and its `## Answer` says which rows.
- **Choices for a row:** before (in the new stack), after (a ticket for after 1.0.0), drop, PR 21 (fixed in #404), PR 22 (text only, on #405's branch), release (a step on GitHub, PyPI or Read the Docs, not a change to the repository).
- **Sources:** the audits of 2026-12-21 (characterization issues, review feedback, planning documents, GitHub issues, the history of "not callable", the review of the quoting rule, two sets of MATLAB runs) are in [sources/](sources/).
- **Following MATLAB** (triage P1): where MATLAB defines a behaviour, matlabdomain does what MATLAB does. A claim about MATLAB is settled by running MATLAB on a small example (the `matlab` MCP server, R2026b), never from memory. The runs of 2026-12-21 are in each ticket's sources.
- **A MATLAB name first** (P8): a page uses a MATLAB name, and a path reference (`/tools/f.m`) only where a name is shared or there is none.
- **The lookup rules:** [lookup-rules.md](lookup-rules.md) says how a page names a file and how the tool finds it. Every later ticket uses its words and rules.
- **The search path:** [search-path.md](search-path.md) says how the user gives the project's search path and how a name finds the file MATLAB finds. Its settings, export and warnings are there; the lookup itself is in the lookup rules, section 7.
- **Out of the map, decided (2026-12-23):** #404 (PR 21) and #405 (PR 22) are closed without a merge and reopened, in that order, once the stack has merged; ticket 25 of `big-update-try-2` is blocked by the stack. The maintainer does this on GitHub.
- **Later:** decision tickets live in `issues/` here. The implementation tickets of the stack go to a folder of their own, named in `spec.md`, so the two kinds don't mix.

## Decisions so far

Decided before this map, on 2026-12-21, and recorded in [triage.md](triage.md):

- [How the work runs](triage.md#how-the-work-runs): PR 22 waits; a new stack in this folder; the review loop reviews it.
- [P. Following MATLAB](triage.md#p-following-matlab): the rule and its one exception (no search path, so chooser pages), invalid names leave the index and paths in quotes (both replaced by [the lookup rules](lookup-rules.md) on 2026-12-22), the supported MATLAB releases (R2024a to R2026a, R2024a to R2026b since [ticket 04](issues/04-rows-a-and-b.md)), recorded MATLAB runs, one page of deviations, a MATLAB name first, help text follows MATLAB.
- [A. Open questions](triage.md#a-open-questions-from-the-characterization-needs-triage): A2 drop (old-style classes are deprecated), A3 resolved by P2 and P3 (an accepted cost), A4 drop (MATLAB lists by code point), A5 before (nested toctrees).
- [C. Resolution and lookup](triage.md#c-resolution-and-lookup): C2 before, both the property and the method file are documented.

- [01: Quoted paths in MyST directive options](issues/01-myst-quoted-options.md): MyST drops the quotes of an option value that starts with one, and every option when text follows; quotes survive in roles and argument lines. Recommended: no option depends on quotes.
- [02: Which files leave the index](issues/02-files-left-out-of-the-index.md): reopened on 2026-12-22; only excluded files, control-character names and the contents of `tools.m/` are left out; a name MATLAB cannot call is in the index as not callable, with `mat.not_callable`; `mat.invalid_name` is dropped. The rules are in [the lookup rules](lookup-rules.md).
- [03: The edge cases of quoted paths](issues/03-quoting-edge-cases.md): quotes go; a path starts with `/`, `./` or `../`, any other text is a MATLAB name; the lookup order stays without its folder step ([the lookup rules](lookup-rules.md)).
- [04: Rows A and B under the MATLAB rule](issues/04-rows-a-and-b.md): before: outputs in signatures, as `help` shows them (A1), tree-sitter-matlab 1.3.5 (A6), `matlab_src_fallback_encoding` in place of `matlab_src_encoding` (B2); after: `arguments` blocks (A1), dead links in sidecar docs (B5); drop: B1, B3, B4, B6 (B3 and B4 checked in MATLAB). P4 changed: supported releases R2024a to R2026b, default R2026b.
- [05: Rows C: resolution and lookup](issues/05-rows-c.md): before: what a class folder or namespace folder sees, and `mat.ambiguous_superclass` (C1), the hint for excluded files (C3), warnings in included files (C4), `mat:currentfolder` of a folder the project does not have (C5), stale link titles (C7); after: an object type without an object class (C6).
- [15: Whether to model the MATLAB path](issues/15-model-the-matlab-path.md): yes, before 1.0.0 and required: `matlab_src_search_path`, exported from MATLAB, with `matlab_src_off_path_folders` in place of the include patterns and `matlab_src_search_path_changes` for what code adds; no name of the project is ambiguous any more. It replaces P1's exception and C1 of ticket 05 ([the search path](search-path.md)).
- [16: Bring the lookup rules in line with the search path](issues/16-search-path-into-the-lookup-rules.md): one set of rules; the path chooses before the type of a role does, `mat.undescribed` only when a shadowed file is described, namespace objects are always found by name, a folder above a listed one belongs to the project ([the lookup rules](lookup-rules.md), Q62 to Q65).
- [06: Rows D and E: names declined, incremental builds](issues/06-rows-d-and-e.md): before: commas and brackets in default values (D3), a page read again when the file of a hand-written member changes (E3), API cleanup turned on in a build that reads nothing (E4), one place in the docs for `-E` (E6); after: which page a link to a sidecar doc goes to (D1); drop: D2, D4, D5, E1, E2, E5.
- [07: Rows F and G: quickstart, skills, apidoc, performance](issues/07-rows-f-and-g.md): before: Windows commands for `cmd.exe` and PowerShell (F1), a question before an answers file is written over (F2), only safe names for `matlab_apidoc_tocfile` (F3), `_toml` without recursion (F4), a batch-file `uv` is not run (F6), a test that runs the `Makefile` (F8), `remove_owned` about ten times faster (G1); drop: F5 (shibuya looked at, it stays), F7, F9 to F12.
- [08: Rows H, I and J: release notes, PR 21, architecture and process](issues/08-rows-h-i-and-j.md): before: the gauntlet's runner in the stack's first PR (J7), a bare `--cov` (J4), `Access = {}` is private (J9), a tab after a command's name as a known issue (J10); PR 22: three texts (H1, H2, H4), and it removes the review loop once a copy is outside the repository (J6); done: H3, I1, J1, J8; drop: H5, J2, J3, J5.
- [09: Choices frozen at 1.0](issues/09-choices-frozen-at-1.0.md): the choices of K1 and K2 are confirmed or were replaced by earlier tickets (`matlab_external_names` goes on replacing the defaults); before: the quickstart's git lines go into the docs folder (K3), the API check fails for a file that is not parsed (K4) and for a listed folder that does not exist (K5), autodoc events get `method` for a static method (K6), `object_type` replaces `kind` in `api-check.json` (K7).
- [14: Naming rules of `.mlapp`](issues/14-naming-rules-of-mlapp.md): an app is named as a `.m` class file is, in all 35 cases and both releases, so the file type needs no rule of its own; the order of files of one name holds with real apps. Two gaps it found are [ticket 17](issues/17-classes-matlab-refuses.md).
- [17: Classes MATLAB refuses: in a private folder, and an app whose class has another name](issues/17-classes-matlab-refuses.md): before: a class or an app in a `private/` folder is not callable and gets `mat.not_callable`; it shadows nothing (a deviation). Callable depends on name, place and classification, not on valid code; an app's code is not read, so a misnamed class in one gets no warning (a deviation).
- [10: Rows L, M and N: docs pages, release, GitHub issues](issues/10-rows-l-m-and-n.md): before: the pages on large projects (L1) and on publishing a site (L2), a short roadmap page (L3), "Making a release" (L5), the four specs and plans that only `big-update` has (M3), a GitHub pre-release for a release candidate (M7), `node_modules` excluded by default (N3); release: [the release steps](../release-1.0.0/issues/01-release-steps.md); done: M5, M6; drop: the blog (L4), N2, N4, N5, N7.
- [11: Write the ADR "Follow MATLAB"](issues/11-adr-follow-matlab.md): [ADR 0006](../../.agents/adr/0006-follow-matlab.md) holds the rule, what follows from it, the supported releases, how a claim about MATLAB is settled and the rejected options; ADR 0004 is replaced in part; **Supported release** and **Deviation** are in the glossary.
- [13: File the "after" rows as tickets](issues/13-file-the-after-tickets.md): the four "after" rows (A1, B5, C6, D1) have a ticket, linked from the row; the blog (L4), a fifth, is dropped.
- [19: Run the release-dependent claims in R2024a and R2026a](issues/19-runs-in-r2024a-and-r2026a.md): all seven claims hold, so no rule changes; the path order decides from R2026a, and the syntax lines from `arguments` blocks are R2026b's only. One difference outside the claims is ticket 20 ([MATLAB checks 10](sources/matlab-checks-10.md)).

The "after" tickets: [sidecars 01: warn on a dead link in a sidecar doc](../sidecars/issues/01-warn-on-dead-fragment-links.md) (the lookup rules, widened by ticket 04), [arguments-blocks 01: document what `arguments` blocks declare](../arguments-blocks/issues/01-document-arguments-blocks.md) (ticket 04), [file-types 01: refuse an object type that has no object class](../file-types/issues/01-refuse-an-object-type-without-an-object-class.md) (ticket 05), [sidecars 02: which page a link to a sidecar doc goes to](../sidecars/issues/02-which-page-a-link-goes-to.md) (ticket 06).

## Not yet specified

- **What the paths PR reads from 0.x pages.** The skill `migrating-from-0x` rewrites 0.x names; what it writes (a MATLAB name first, a path with a leading `/` on a collision) may need its own decision.
- **The page "Where matlabdomain differs from MATLAB" (P6).** Which deviations it lists depends on the section tickets. Section 12 of [the lookup rules](lookup-rules.md) lists them, with the five of [the search path](search-path.md), section 6; [ticket 04](issues/04-rows-a-and-b.md) adds R2026b's syntax lines from `arguments` blocks.

## Out of scope

- Simulink, and the feature requests of `spec.md`'s "Out of Scope" and the GitHub milestone "Parked": they stay on GitHub ([triage, Future features](triage.md#future-features)).
- Writing the implementation tickets of the stack: that is `/to-tickets` on `spec.md`, after this map.
