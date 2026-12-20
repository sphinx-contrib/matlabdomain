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

## Changed after the measurement

In round 1 of the agent review, four key points stopped being true, and are corrected in `questions.md`; `questions.sha256` is the hash of the corrected file. Q1 (a): a file name alone finds a sidecar doc directly below the project root, whose reference it is. Q1 (c): the not-found warning now says why, and names the include or exclude setting and the pattern that leaves the file out. Q2 (a): a first heading without text gives the file's name as title, with a warning. Q4 (c): a `.rst` sidecar doc is parsed with the directive's own state, so a MyST page needs the directive in an `{eval-rst}` block; the spec now says so too. The source list of Q1 names `_reference_of`.

**Graded again against the corrected questions.** The same six sets of answers to the open questions, in a new blind grading of their own (a fresh grader, Sonnet, a new key), as `doc-rewrite-eval` says for a later comparison. The grades in the Verdict come from the first grading; compare pages only within one grading. The pages were not changed, so the readers did not run again: the old page never stated the new rules, and the new page states them only since the review's fixes.

- Mean grade 3.83 → 3.83 of 6: the verdict stays **no clear change**. Key points stated 70% → 70%; none contradicted.
- Per question, grade old → new: Q1 1.5 → 1.5, Q2 2.5 → 2.0, Q3 3.0 → 3.0, Q4 1.5 → 1.5, Q5 1.5 → 1.5, Q6 1.5 → 2.0. Key points stated, %: Q1 33 → 33, Q2 89 → 78, Q3 100 → 100, Q4 67 → 67, Q5 67 → 67, Q6 67 → 75.
- Changed, every reader of one page above every reader of the other: none, by the grade or by the key points.
- The sealed questions did not change and were not graded again.
