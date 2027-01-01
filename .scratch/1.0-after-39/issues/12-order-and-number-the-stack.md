# 12: Order and number the stack, and take #441 out of draft

Type: task
Status: resolved
Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 13, 14, 15, 16, 17

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

AFK. Once every other ticket is resolved: give each `xx-` ticket of `.scratch/1.0-stack/issues/` its number, PR number (from 40 on) and branch `1.0-pr-NN-<slug>`, in the draft order; add its row to the table and its section to [spec.md](../../1.0-stack/spec.md), with the new count of PRs; move the box "the stack is done" from ticket 17 to the last ticket; check that every ticket is `ready-for-agent` or `ready-for-human`; update the body of #441 and ask the maintainer before it leaves draft.

## Sources

- The checklist "Before it leaves draft" in the body of #441.

## Answer

Done on 2027-01-01. The fourteen `xx-` tickets of `.scratch/1.0-stack/issues/` are numbered in the draft order, tickets 18 to 31, PRs 40 to 53, each on a branch `1.0-pr-NN-<slug>`:

| Ticket | PR  | Branch                                   |
| ------ | --- | ---------------------------------------- |
| 18     | 40  | `1.0-pr-40-look-site-first-round`        |
| 19     | 41  | `1.0-pr-41-code-below-a-class-subfolder` |
| 20     | 42  | `1.0-pr-42-apidoc-loose-ends`            |
| 21     | 43  | `1.0-pr-43-two-folders`                  |
| 22     | 44  | `1.0-pr-44-myst-parser-5-2-floor`        |
| 23     | 45  | `1.0-pr-45-docs-ground-work`             |
| 24     | 46  | `1.0-pr-46-sphinx-autobuild-docs`        |
| 25     | 47  | `1.0-pr-47-ready-for-file-types`         |
| 26     | 48  | `1.0-pr-48-argument-sections`            |
| 27     | 49  | `1.0-pr-49-arguments-blocks`             |
| 28     | 50  | `1.0-pr-50-writing-help-text`            |
| 29     | 51  | `1.0-pr-51-migrating-from-0x-skill`      |
| 30     | 52  | `1.0-pr-52-docs-for-four-readers`        |
| 31     | 53  | `1.0-pr-53-look-site-second-round`       |

- **The tickets:** renamed with `git mv` to `NN-pr-NN-<slug>.md`, every link in the repository follows (the map's closed tickets, the characterization and open-issues tickets, `tests/matlab_runs/matlab-checks-29.md`). Each gets its number in its title, its branch, and the line "In the stack it follows PR NN" that tickets 01 to 17 have. All fourteen were already `ready-for-agent`.
- **[spec.md](../../1.0-stack/spec.md):** the stack is "PRs 23 to 53", thirty-one PRs; a row and a section for each of PRs 40 to 53; "After PR 39: the draft order" keeps the reasons for the order, and its numbered list became the sections. The gauntlet line names PRs 41, 43, 47 and 48 of the new ones: CHF-72 and ready for file types change the lookup, the argument sections the parser and the output, and the two folders change the call of `scmd apidoc` that the gauntlet makes. Tickets 21, 25 and 26 got their gauntlet box with this answer; ticket 19 had it.
- **The criterion that the stack is done** moved from ticket 17 to ticket 31 (PR 53). It now says that PR 22 is rebuilt, not that PRs 21 and 22 are reopened, since PR 21 is PR 51 and #405 stays closed (map ticket 11).
- **`big-update-try-2/README.md`:** the stack sits between PR 20 and PR 22 and holds PR 21 as PR 51.
- **#441:** a new body is drafted for the maintainer, and he is asked before the PR leaves draft.
