# Evaluation of the rewrite of `sphinxcontrib/matlab/filetypes/mlapp.md` (PR 11)

Reader: a maintainer who knows Sphinx and Python but not this module. Six open questions (`questions.md`, approved by a fresh agent in the second round; the first round failed Q5 (c), which said that a file that cannot be read raises, where only one that cannot be found or opened does) and three sealed questions, written by a fresh agent and read here only after the page was final. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**No clear change.** On the open questions the mean grade went from 3.50 to 3.83 of 6, under a tenth of the maximum, and no question changed for every reader, by the grade or by the key-point share. On the sealed questions both pages scored 0.50 of 3, with the same key points stated.

|                                 | Old                           | New                           |
| ------------------------------- | ----------------------------- | ----------------------------- |
| Open, mean grade (of 6)         | 3.50                          | 3.83                          |
| Open, per question (of 3)       | 1.5, 3.0, 1.5, 1.0, 1.5, 2.0  | 1.5, 3.0, 1.5, 1.5, 2.5, 1.5  |
| Open, key points stated         | 59% (44, 100, 44, 33, 67, 67) | 61% (33, 100, 44, 33, 89, 67) |
| Open, key points contradicted   | 1 (Q4 (a), by 1 of 3 readers) | 0                             |
| Sealed, mean grade (of 3)       | 0.50                          | 0.50                          |
| Sealed, per question (of 3)     | 1.5, 0.0, 0.0                 | 1.5, 0.0, 0.0                 |
| Sealed, key points stated       | 11% (33, 0, 0)                | 11% (33, 0, 0)                |
| Length, words                   | 1,745                         | 1,930                         |
| Mean words read, open questions | 464                           | 515                           |

The new page is longer: it opens Public interface with what the three methods do, gives each a subsection, adds an example of a help text, and took in the corrections of the audit and of the code review (only a file that cannot be found or opened raises; a warning of `parse` comes in every build while a page documents the app; CH-REFS-09 in the Scenarios table).

## What regressed

- Open Q1 (the object type and what a build gets from it): the key-point share fell from 44% to 33%, though no reader of either page stated all three points. Two new readers left out that the core derives `mat:application`, `mat:autoapplication` and `:mat:app:` from the object type, which the new page says in Purpose and under the table, and one left out the table's values.
- Open Q6 (imports and promises): one old reader was right; every new reader left out one key point, the state the module does not keep (b) or the list of `file_type_list` (c). Both are on both pages, in Invariants and in Purpose.
- Sealed Q2 and Q3 (the same name for a `.m` file and an app; an app given to `mat:autofunction`) were wrong on both pages: the page of the module gives those cases only in the Scenarios table, as changes of the snapshots. The user guide's "Apps" section answers them.

## Audit

121 items of the old page: 115 kept, 5 moved verbatim to the ticket's `## Comments` (the history of `big-update`), 1 deleted on purpose: "the `OSError` of a file that cannot be opened or read", which `container.read_parts` contradicts. None lost. Fixed with it: the Public interface and the `classify` table said "cannot be opened" alone; `Cls.Panel` was named without its reason; CHF-22 lost its half about the location; the count of tests that turn a `ContainerError` into the warning (two, not one); the ticket's moved quote got its referent and its date. Carried over and fixed: CH-REFS-09 was missing from the Scenarios table, and CH-NAMES-08, whose page documents no app, is no longer named there. No pointer was broken.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The page was measured after the fixes of the audit and of the code review.

Tests and linters pass on the final page.

## Changed after the measurement

In round 1 of the agent review, two key points stopped being true, and are corrected in `questions.md`; `questions.sha256` is the hash of the corrected file. Q3 (a): an app is named as a class wherever it is, so one below a private folder has no MATLAB name; MATLAB R2026b refuses to call it (`MATLAB:m_mcos_private`). Q5 (a): the warning of `parse` ends in `it has no help text.`, since a folder listing without `:undoc-members:` leaves such an app out.

**Graded again against the corrected questions.** The same six sets of answers to the open questions, in a new blind grading of their own (a fresh grader, Sonnet, a new key), as `doc-rewrite-eval` says for a later comparison. The grades in the Verdict come from the first grading; compare pages only within one grading. The pages were not changed again, so the readers did not run again: both pages were read before the fix, and every reader of both still gives `tools/private/Dialog.mlapp` the name `Dialog`.

- Mean grade 2.33 → 2.33 of 6: the verdict stays **no clear change**. Key points stated 41% → 43%; contradicted 4 → 4 (Q3 (a) by every reader of both pages, then Q4 (a) by one old reader and Q5 (a) by one new reader).
- Per question, grade old → new: Q1 1.5 → 1.5, Q2 1.5 → 1.5, Q3 0.0 → 0.0, Q4 1.0 → 1.5, Q5 1.5 → 1.0, Q6 1.5 → 1.5. Key points stated, %: Q1 56 → 56, Q2 67 → 67, Q3 0 → 0, Q4 33 → 33, Q5 33 → 33, Q6 56 → 67.
- Changed, every reader of one page above every reader of the other: none, by the grade or by the key points.
- The sealed questions did not change and were not graded again.
