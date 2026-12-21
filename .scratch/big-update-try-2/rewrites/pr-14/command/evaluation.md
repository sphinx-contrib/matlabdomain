# Evaluation of the rewrite of `sphinxcontrib/matlab/apidoc/command.md` (PR 14)

Reader: a maintainer who knows Sphinx and Python but not this module. Six open questions (`questions.md`) and three sealed questions, written by a fresh agent and read here only after the page was final. Readers: Haiku, three for each page and each set of questions. Questions approved by fresh Opus agents; sealed-question writer and audit: Opus; grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**No clear change.** The mean grade on the open questions went from 3.33 to 3.67 of 6, and the key-point share from 54% to 59%. The grade difference is 0.33 of 6, under a tenth of the maximum (0.6). No question changed (no question had all three readers of one page above all three of the other, by the grade or by the key-point share). On the sealed questions the mean grade went from 0.83 to 0.67 of 3 (a difference of 0.17, under 0.3) and the key-point share from 19% to 15%; nothing changed there either.

The arithmetic, from the displayed scores (right = 1, partial = 0.5, wrong = 0; the script sums the grades of the three readers):

- Open, old: readers 3.0 + 3.5 + 3.5 = 10.0; mean 10.0 / 3 = 3.33. Per question: 1.5, 1.5, 1.5, 1.5, 2.5, 1.5, sum 10.0.
- Open, new: readers 3.5 + 3.5 + 4.0 = 11.0; mean 11.0 / 3 = 3.67. Per question: 1.5, 1.5, 1.5, 2.0, 3.0, 1.5, sum 11.0.
- Open gap: 3.67 - 3.33 = 0.33 (exactly 1/3); a tenth of 6 is 0.6, so it is no clear change.
- Sealed, old: readers 1.0 + 1.0 + 0.5 = 2.5; mean 2.5 / 3 = 0.83. Per question: 1.0, 1.5, 0.0.
- Sealed, new: readers 1.0 + 0.5 + 0.5 = 2.0; mean 2.0 / 3 = 0.67. Per question: 0.5, 1.5, 0.0.
- Sealed gap: 0.67 - 0.83 = -0.17; a tenth of 3 is 0.3, so it is no clear change.
- Key points, open, old: stated counts of the three readers per question 3, 4, 6, 4, 8, 4 of 9 each; shares 33, 44, 67, 44, 89, 44 %; mean (3 + 4 + 6 + 4 + 8 + 4) / 9 / 6 = 29 / 54 = 53.7%, shown as 54%.
- Key points, open, new: 3, 4, 5, 7, 9, 4 of 9; shares 33, 44, 56, 78, 100, 44 %; mean 32 / 54 = 59.3%, shown as 59%.
- Key points, sealed, old: 2, 3, 0 of 9; shares 22, 33, 0 %; mean 5 / 27 = 18.5%, shown as 19%.
- Key points, sealed, new: 1, 3, 0 of 9; shares 11, 33, 0 %; mean 4 / 27 = 14.8%, shown as 15%.

|                                            | Old                                | New                                |
| ------------------------------------------ | ---------------------------------- | ---------------------------------- |
| Open, mean grade (of 6)                    | 3.33                               | 3.67                               |
| Open, per question (of 3)                  | 1.5, 1.5, 1.5, 1.5, 2.5, 1.5       | 1.5, 1.5, 1.5, 2.0, 3.0, 1.5       |
| Open, key points stated                    | 54% (33, 44, 67, 44, 89, 44)       | 59% (33, 44, 56, 78, 100, 44)      |
| Open, key points contradicted              | 0                                  | 0                                  |
| Sealed, mean grade (of 3)                  | 0.83                               | 0.67                               |
| Sealed, per question (of 3)                | 1.0, 1.5, 0.0                      | 0.5, 1.5, 0.0                      |
| Sealed, key points stated                  | 19% (22, 33, 0)                    | 15% (11, 33, 0)                    |
| Sealed, key points contradicted            | 0                                  | 0                                  |
| Length, words (counter of `words_read.py`) | 3,048                              | 3,568                              |
| Mean words read, open questions            | 1,306 (23,506 words in 18 answers) | 1,457 (26,218 words in 18 answers) |

Nearly every answer is partial on both pages (only open Q5 is right, and open Q4 for one new reader), so the grade could hardly tell the pages apart; the key-point share is the finer number, and it moved up by 5.6 points on the open questions and down by 3.7 on the sealed ones. All readers found an answer place for every question (no `not_on_page`, no `quote_not_found`).

The new page opens with what the module promises (six checkable points), then an example run with its output, the stages of a run, the rules of writing before the steps, and a project template example. It is 520 words longer than the old page, because of the promises, the example run and the three short rule paragraphs; nothing was cut.

## Where the page misled its readers

No key point was contradicted on either page, open or sealed.

## What regressed

By the grade, nothing changed for any question. By the key-point share:

- Open Q3 (which files `generate` writes over, renames or removes) fell from 67% to 56%. One new reader (`new-r1`) answered from the rules paragraph and the steps, and left out the warning text for a file without the marker and that each page is in exactly one of `created`, `updated`, `unchanged`, `kept` (key point (b)). The page says both. Per reader it is 2, 2, 2 key points of 3 on the old page and 1, 2, 2 on the new one; one reader's wording, not a change of every reader.
- Sealed Q1 (what `scmd apidoc` is for, and why it is separate from the build) fell from 22% to 11%. Two old readers stated key point (c), that a run loads no page code; one new reader stated (b), that it writes only where the user pointed it and leaves other files alone, and none stated (c). The line is in Invariants on both pages. Neither page says why the command is separate from a build (decision 30), so no reader could state that part.

Both are single readers on one key point and do not mislead a person. The page was not changed for them.

## Audit

166 items of the old page: 161 kept, 5 moved (to the ticket's `## Comments`, see below), none lost, none deleted. The audit found, and the page now fixes:

- a false sentence in the new text ("This module imports jinja2 only"; the old "the map lets this module import jinja2 only" meant the module renders with jinja2 and not with Sphinx's `ReSTRenderer`): now "The module renders with jinja2 and does not import `ReSTRenderer`, and a test compares the two.";
- a wrong pointer: the example of one project template cited CH-APIDOC-06, which uses three templates; it now says "CH-APIDOC-06 does so with three templates";
- three imprecisions of the new promises: the error promise left out the usage error of argparse (`SystemExit`, code 2) and the other `OSError` cases (read, rename, remove); the dry-run promise dropped "rename, remove and make"; and the example run's "0 warnings" holds for files without problems, which it now says.

The audit also named problems that both pages share and the rewrite leaves to the code and to other specs: the message of a template error names the package's template folder as `matlab_apidoc_templatedir` when the user set none, and only a `TemplateSyntaxError` gets the `<file>:<line>:` part; "the four `mat.apidoc` warnings of `apidoc.pages`" counts the two forms of `Collision` as one; the imports line leaves out `collections.abc`; the CH-QSTART rows are "As pinned" though PR 14 does not bring those scenarios over (ticket comment 3). They are not part of this rewrite and are reported to the maintainer. After the fixes the audit was not run again; the reader tests ran on the fixed page.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The approver passed the questions only in part: see below. The page was measured after the fixes of the audit.

## Approval of the questions

Three rounds of fresh Opus approvers. Round 1 failed Q1 (c) (the label `mat.config` was in no named source) and Q3 (c) ("in one `remove_owned` call" depends on how the code is written); round 2 failed Q2 (a) (`-V` and the source of `add_version_flag`) and Q4 (c) (the numbers of the exit codes had no source on the line); round 3 failed Q3 (a): the warning text it quoted holds for a file that would be written over, not for a case rename. All these were corrected in the question file. After round 3 the Q3 (a) key point was narrowed to the write-over case, as the approver asked, and the questions were frozen without a fourth round: **Q3 was not approved as frozen**. The other five passed in round 3.

## Tests and linters

`uv run pytest tests -q -k "architecture or spec" -x`: 46 passed. `uv run pre-commit run --files sphinxcontrib/matlab/apidoc/command.md`: passed (prettier, ruff, codespell and the others). No old name or anchor of the page is linked from elsewhere (the ticket names "step 1", "step 6" and "step 7", whose numbers are kept).

## Where things are

The page: `sphinxcontrib/matlab/apidoc/command.md`. The questions and this report: `.scratch/big-update-try-2/rewrites/pr-14/command/`. The scratch folder (answers, grader files, keys, snapshots) is `/tmp/claude-1000/s/800559706566/scratchpad/pr14-command/`.

## Graded again after round 1 of the agent review

Key point Q5 (a) was wrong: it named `matlab_apidoc_templatedir` for every template failure, but a default template is named as the package's, and an error without a template file is the message alone. It was corrected, so `questions.sha256` is that of the questions as frozen, not of the file now. The saved answers to the open questions, old and new, were graded again, blind (Sonnet). The sealed questions were not.

| Open questions          | Old  | New  |
| ----------------------- | ---- | ---- |
| Mean grade (of 6)       | 2.50 | 2.50 |
| Key points stated       | 43%  | 48%  |
| Key points contradicted | 3    | 3    |

The verdict stays: no clear change. All six readers contradict Q5 (a), because the pages they read gave one form of the message for every template failure. The spec now gives all the forms in "Errors and warnings"; it was not read by new readers. The other questions were also scored lower than in the first grading, which shows how much two gradings of the same answers differ.
