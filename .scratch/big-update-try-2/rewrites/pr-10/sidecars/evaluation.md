# Evaluation of the rewrite of `sphinxcontrib/matlab/sidecars.md` (PR 10)

Reader: a maintainer who knows Sphinx and Python but not this module. Six open questions (`questions.md`, approved by a fresh agent in the first round) and three sealed questions, written by a fresh agent and read here only after the page was final. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**No clear change** on the open questions: the mean grade went from 4.17 to 3.83 of 6, under a tenth of the maximum, and no question changed for every reader. On the sealed questions the page did worse: 1.00 → 0.67 of 3, one tenth of the maximum. Neither grading lists a question that changed for every reader.

|                                 | Old                           | New                           |
| ------------------------------- | ----------------------------- | ----------------------------- |
| Open, mean grade (of 6)         | 4.17                          | 3.83                          |
| Open, per question (of 3)       | 2.5, 2.5, 3.0, 1.5, 1.5, 1.5  | 1.5, 2.0, 3.0, 1.5, 1.5, 2.0  |
| Open, key points stated         | 81% (89, 89, 100, 67, 67, 75) | 75% (67, 78, 100, 67, 67, 75) |
| Sealed, mean grade (of 3)       | 1.00                          | 0.67                          |
| Sealed, per question (of 3)     | 1.5, 0.0, 1.5                 | 0.5, 0.0, 1.5                 |
| Sealed, key points stated       | 26% (44, 0, 33)               | 15% (11, 0, 33)               |
| Length, words                   | 3,063                         | 3,271                         |
| Mean words read, open questions | 840                           | 889                           |

The new page is longer: between the baseline and the final page the code review and the audit added facts (the per-file heading slugs, the linked project root, where a warning is made, the exceptions to the promises), so the rewrite did not only reword.

## What regressed

- Open Q1 (the argument and the not-found warning): two of the three new readers left out a key point; one the order of the lookup and the argument, two the `conf.py` form of the warning, which the new page moved into the Errors table only. The old page gave it under the directive too.
- Open Q2 (title and section): two new readers left out heading levels, which follow the title table on both pages.
- Sealed Q1 (where a build enters, and what a project must set): the new readers gave the wiring from "Layer and imports" less often. Its key point (c), what happens with no suffix configured, is only in the Scenarios table on both pages.
- Sealed Q2 (b), contradicted by all three readers of both pages: they wrote that the link goes to the sidecar doc's anchor from any page. The role uses the anchor only on the description's own page; from another page it links to the page itself. The page now says so in "What the role gets" (after this measurement, not measured). The key point also names `myst_slugs` as where a fragment is found; since the fix of the code review the role reads the slugs of the named file first (`domain.SIDECAR_SLUGS`).

## Audit

155 items of the old page: 147 kept, 6 moved verbatim to the ticket's `## Comments` (the history of `big-update`), 2 lost and restored (the API check knows where a sidecar doc is rendered; the lookup is noted first). Fixed with it: the claim that every warning is made with `domain.warning_at`, the directive's result when `render` gives `None`, the promise of re-reading on an added or removed sidecar doc (the directive's lookup, not the rendering), the exceptions to the promise on warning lines (MyST's `{include}` before 5.2), "never" read by Sphinx (below its source folder), and `config.bad_value` raising because a build of pages uses the setting. No pointer was broken.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The page was measured before the last sentence on where a role links was added.

Tests and linters pass on the final page.
