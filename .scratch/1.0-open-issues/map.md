# Map: what 1.0 left open, before 1.0.0

Label: wayfinder:map

## Destination

Every row of [triage.md](triage.md) has a decision; the ADR "Follow MATLAB" is in `.agents/adr/`; and `spec.md` in this folder describes the new stack of PRs that lands before PR 22, each PR batching several "before" rows, ready for `/to-tickets`. The "after" rows are tickets in topic folders of `.scratch/`.

## Notes

- **Repository:** `matlabdomain/`, branch `1.0-unaddressed-issues`, cut from `1.0-pr-21-migrating-from-0x-skill`. Its worktree is `matlabdomain/.claude/worktrees/1.0-unaddressed-issues`. The series' rules hold for the stack: merge commits, at most three open PRs, the review loop reviews each.
- **Skills:** every grilling ticket calls the Skill tool twice, for "grilling" and "domain-modeling". `GLOSSARY.md` is updated as terms settle; ADRs go in `.agents/adr/`.
- **The record:** [triage.md](triage.md) holds every row, its source, the recommendation and the decision. A ticket that decides rows writes the decision into the row's **Decision** cell, and its `## Answer` says which rows.
- **Choices for a row:** before (in the new stack), after (a ticket for after 1.0.0), drop, PR 21 (fixed in #404), PR 22 (text only, on #405's branch), release (a step on GitHub, PyPI or Read the Docs, not a change to the repository).
- **Sources:** the audits of 2026-12-21 (characterization issues, review feedback, planning documents, GitHub issues, the history of "not callable", the review of the quoting rule, two sets of MATLAB runs) are in [sources/](sources/).
- **Following MATLAB** (triage P1): where MATLAB defines a behaviour, matlabdomain does what MATLAB does. A claim about MATLAB is settled by running MATLAB on a small example (the `matlab` MCP server, R2026b), never from memory. The runs of 2026-12-21 are in each ticket's sources.
- **A MATLAB name first** (P8): a page uses a MATLAB name, and a quoted path reference only where a name is shared or there is none.
- **Out of the map, decided:** #405 (PR 22) goes back to draft and leaves the review loop; ticket 25 of `big-update-try-2` is blocked by the new stack. The maintainer does this on GitHub.
- **Later:** decision tickets live in `issues/` here. The implementation tickets of the stack go to a folder of their own, named in `spec.md`, so the two kinds don't mix.

## Decisions so far

Decided before this map, on 2026-12-21, and recorded in [triage.md](triage.md):

- [How the work runs](triage.md#how-the-work-runs): PR 22 waits; a new stack in this folder; the review loop reviews it.
- [P. Following MATLAB](triage.md#p-following-matlab): the rule and its one exception (no search path, so chooser pages), invalid names leave the index, paths in quotes with their details, the supported MATLAB releases (R2024a to R2026a), recorded MATLAB runs, one page of deviations, a MATLAB name first, help text follows MATLAB.
- [A. Open questions](triage.md#a-open-questions-from-the-characterization-needs-triage): A2 drop (old-style classes are deprecated), A3 resolved by P2, A4 drop (MATLAB lists by code point), A5 before (nested toctrees).
- [C. Resolution and lookup](triage.md#c-resolution-and-lookup): C2 before, both the property and the method file are documented.

- [01: Quoted paths in MyST directive options](issues/01-myst-quoted-options.md): MyST drops the quotes of an option value that starts with one, and every option when text follows; quotes survive in roles and argument lines. Recommended: no option depends on quotes.
- [02: Which files leave the index](issues/02-files-left-out-of-the-index.md): each file type says whether a file's own name is valid; invalid names (characters, length at `matlab_version`, keywords outside class folders) and invalid `+`/`@` folders (`+for/` first in a run included) are left out with `mat.invalid_name`; "not callable" keeps placement quirks only.

## Not yet specified

- **The shape of the nested toctrees (A5).** `apidoc/pages.md` proposes a pattern for deep and wide levels; it becomes a grilling ticket once the stack's PRs are drawn, since it is the largest "before" item after the quotes.
- **What the quotes PR reads from 0.x pages.** The skill `migrating-from-0x` rewrites 0.x names; once the P3 edge cases are settled, what it writes (a MATLAB name first, a quoted path on a collision) may need its own decision.
- **The page "Where matlabdomain differs from MATLAB" (P6).** Which deviations it lists depends on the section tickets. Ticket 02 adds two: keyword-named scripts left out, and invalid names that `what` lists.

## Out of scope

- Simulink, and the feature requests of `spec.md`'s "Out of Scope" and the GitHub milestone "Parked": they stay on GitHub ([triage, Future features](triage.md#future-features)).
- Writing the implementation tickets of the stack: that is `/to-tickets` on `spec.md`, after this map.
