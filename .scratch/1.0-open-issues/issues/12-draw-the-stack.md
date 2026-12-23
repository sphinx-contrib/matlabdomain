# 12: Draw the new stack of PRs

Type: grilling
Status: resolved
Blocked by: 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 15, 16, 17, 18, 19, 20, 21

## Question

Batch every "before" row into PRs: which rows go together, in which order, what each PR is called, its rough size, and where the implementation tickets go. Write `spec.md` in this folder so that `/to-tickets` can cut it. The shape of the nested toctrees (A5) is settled in [ticket 18](18-large-projects.md).

What is fixed already ([How the work runs](../triage.md#how-the-work-runs)): the PRs start from `1.0-rc` and are numbered from 23 in the order they merge; each ticket of a PR is named `NN-pr-NN-<slug>.md` and its branch `1.0-pr-NN-<slug>`, so the review loop finds them. Also to decide here: how the planning files get onto `1.0-rc` without PR 21's commits (a branch cut from `1.0-rc` with the planning commits copied onto it, as its own PR before PR 23, or as part of PR 23), and what happens to `.scratch/1.0-open-issues/` once the stack has merged (ticket 25 removes it with the other planning folders unless this ticket says otherwise).

## Sources

- [triage](../triage.md)
- [the search path](../search-path.md): "before" work that no triage row holds
- [ticket 16](16-search-path-into-the-lookup-rules.md), Q62: the path chooses before the type, which changes merged behaviour (FT1-R8, CH-FTYPE-03)
- [ticket 11](11-adr-follow-matlab.md), "For the stack": what ADR 0006 leaves to the PR that writes the rules into the specs
- [ticket 17](17-classes-matlab-refuses.md), "For the stack": the warning for a class in a private folder, which no triage row holds
- [ticket 20](20-private-folder-below-a-class-subfolder.md), "For the stack": the names of private files below a subfolder of a class folder, which no triage row holds either
- `.scratch/big-update-try-2/README.md`, "How a PR is done"

## Answer

Decided with the maintainer on 2026-12-23: [the spec of the stack](../../1.0-stack/spec.md), with [the inventory](../../1.0-stack/inventory.md) of the work behind it. Fifteen PRs, 23 to 37, ready for `/to-tickets`.

- **The cut:** by boundaries of work, not by size. The maintainer reviews every PR; the 20-minute path stays.
- **The order** was checked against the code by a fresh reviewer. It holds. The proposal had three PRs for the search path (settings, lookup, addresses), which could not stand alone; they are one, PR 29.
- **The planning files** reach `1.0-rc` in a PR without a number before PR 23, copied and not merged. Tried on 2026-12-23 in a clone, before the commits of tickets 12 and 21: the planning commits apply to `1.0-rc` without a conflict.
- **The spec and the tickets** are in `.scratch/1.0-stack/`, tickets numbered from 01. PR 22 removes that folder with `1.0-open-issues/`.
- **The answers file of the quickstart** gets the optional keys `search_path` and `off_path_folders`, which no ticket had named.
- **MATLAB on Windows** is run by the maintainer before PR 25, from a script that PR 24 brings.
- **Specs** that a PR changes are edited in place; only a new module's spec is rewritten and measured.
- **The last PR**, 37, brings five docs pages of `big-update`; PR 36 before it gives macOS back to the checks of a PR.
