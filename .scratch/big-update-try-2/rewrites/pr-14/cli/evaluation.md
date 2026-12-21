# Evaluation of the rewrite of `sphinxcontrib/matlab/cli.md` (PR 14)

Reader: a maintainer who knows Sphinx and Python but not this module. Six open questions (`questions.md`), approved in the first round by a fresh agent, and three sealed questions, written by a fresh agent (Opus) and read here only after the page was final. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions. No key point was corrected after grading.

## Verdict

**No clear change.** The mean grade on the open questions went from 3.17 to 3.67 of 6, a difference of 0.5, under a tenth of the maximum (0.6). The key-point share went from 57% to 63%. On the sealed questions the mean grade is 1.50 to 1.50 of 3, and the key-point share went from 54% to 46%. No question changed (no question had every reader of one page above every reader of the other), by the grade or by the key-point share, on either set.

Almost every answer is partial on both pages (30 of the 36 open answers of both pages together are partial or wrong, and 16 of the 18 sealed answers are partial), so the grade could not tell the pages apart; the key-point share is the finer number, and it moved by a few points only. The old page was already short and exact (957 words by `wc`), and the rewrite adds an opening that states the four promises, a worked example of how the command line is cut, and a column "In this PR" in the table of commands.

The arithmetic, from the displayed scores:

- Open grades (right 1, partial 0.5, wrong 0), sum per reader: old 3.0, 3.5, 3.0 give 9.5 / 3 = 3.17; new 4.0, 3.0, 4.0 give 11.0 / 3 = 3.67. Difference 3.67 - 3.17 = 0.5 (exactly 1.5 / 3); a tenth of 6 is 0.6, so 0.5 < 0.6.
- Open per question, sum of three readers (of 3): old 1.5, 1.0, 1.5, 2.5, 1.5, 1.5 (sum 9.5); new 1.5, 2.5, 1.5, 2.5, 1.5, 1.5 (sum 11.0).
- Open key points stated, per question, exact: old 2/3, 5/9, 1/3, 8/9, 2/3, 1/3 = (6 + 5 + 3 + 8 + 6 + 3) / 9 = 31/9; 31/9 / 6 = 31/54 = 57.4%. New 2/3, 8/9, 1/3, 8/9, 2/3, 1/3 = (6 + 8 + 3 + 8 + 6 + 3) / 9 = 34/9; 34/9 / 6 = 34/54 = 63.0%.
- Sealed grades, sum per reader: old 1.5, 1.5, 1.5 give 4.5 / 3 = 1.50; new 2.0, 1.5, 1.0 give 4.5 / 3 = 1.50. Per question (of 3): 1.5, 1.5, 1.5 on both pages.
- Sealed key points stated, exact: old 4/9, 1/2, 2/3 = (8 + 9 + 12) / 18 = 29/18; 29/18 / 3 = 29/54 = 53.7%. New 1/3, 1/2, 5/9 = (6 + 9 + 10) / 18 = 25/18; 25/18 / 3 = 25/54 = 46.3%.
- Words read: mean of the 18 open answers (3 readers, 6 questions) and of the 9 sealed answers, by `words_read.py`. Old open 485 of 876 words, new open 653 of 1,206; old sealed 289, new sealed 528. All answers were found on the page (0 `not_on_page`, 0 `quote_not_found`). The script counts 876 and 1,206 words; `wc -w` counts 957 and 1,292.

|                                 | Old                           | New                           |
| ------------------------------- | ----------------------------- | ----------------------------- |
| Open, mean grade (of 6)         | 3.17                          | 3.67                          |
| Open, per question (of 3)       | 1.5, 1.0, 1.5, 2.5, 1.5, 1.5  | 1.5, 2.5, 1.5, 2.5, 1.5, 1.5  |
| Open, key points stated         | 57% (67, 56, 33, 89, 67, 33)  | 63% (67, 89, 33, 89, 67, 33)  |
| Open, key points contradicted   | 1 (Q2 (a), by 1 of 3 readers) | 0                             |
| Sealed, mean grade (of 3)       | 1.50                          | 1.50                          |
| Sealed, per question (of 3)     | 1.5, 1.5, 1.5                 | 1.5, 1.5, 1.5                 |
| Sealed, key points stated       | 54% (44, 50, 67)              | 46% (33, 50, 56)              |
| Sealed, key points contradicted | 0                             | 1 (Q3 (b), by 1 of 3 readers) |
| Length, words (script)          | 876                           | 1,206                         |
| Mean words read, open           | 485                           | 653                           |
| Mean words read, sealed         | 289                           | 528                           |

## Where the page misled its readers

- Old page, open Q2 (a) (the usage line names `apidoc` only in this PR): one reader wrote "the usage line lists the three 1.0 commands". The old page showed the 1.0 usage line in a block and the PR 14 line only in the next paragraph. The new page says in its first sentence after the block that in this PR the usage line reads `scmd [-h] [-V] {apidoc} ...`, and no reader of the new page contradicted it.
- New page, sealed Q3 (b) (`scmd -c docs apidoc` ends in `invalid choice: 'docs'`, because `docs` is the first non-option): one reader wrote "`-q` and `-c` are both unknown and get the same error". The page gives the cutting rule and the `scmd --nope apidoc` example, but not the case of an option with a value before the name; two of the three readers said that the page does not describe `-c docs apidoc`. This is a place where a person could be misled too: a sentence on an option's value before the name is a candidate for a later edit. It was not made here (the sealed questions are read and the page was not graded again).

## What regressed

- Sealed key-point share, 54% to 46%: Q1 (where to change an option or an exit code of `scmd apidoc`; where to test) went from 44% to 33%, and Q3 from 67% to 56%. Q2 stayed at 50%. No question changed by the grade or the key-point share in the sense of the skill (all three readers moved the same way), so this is within the noise of three readers. The sealed questions ask about `apidoc/command.py`, `command.py` and the tests, which a spec of `cli` rightly does not answer; the answer to Q1 (a) to (c) is "not on this page" for both pages, and the new page's longer text did not change that.
- Open Q3 (file types) and Q6 (promises, imports, state) stayed at 33% on both pages. In Q3 every reader of both pages stated only (a); (b) was missed because no reader said that only the one call is guarded (one new-page reader gave the rest of it: the error line, exit code 2, command not called), and (c) (a test calls the command's `main` with its own `FileTypes`; `cli` cannot change the list) was not stated. In Q6 every reader stated only (c); (a) and (b) have several parts each (exit codes and output, the run as a program; the contract, the layer beside `extension`), and the graders marked them missing when a part was absent. All parts are in Invariants and in Layer and imports on both pages. The key points of Q3 (b) and Q6 (a) and (b) are compound, which makes them hard to state in full.

Improved: open Q2 (which commands, what a user sees for `quickstart`, how to add one) went from 56% to 89% and from 1.0 to 2.5 of 3; the three readers of the new page all stated that only `apidoc` ships and that the usage line names it.

## Audit

Old page: 91 items. 91 kept, 0 moved (nothing was moved out of the spec), 0 deleted on purpose, 0 lost. Three errors of the old page, which the audit found and which the rewrite had kept at first, were fixed on the page: the invariant on what `cli` prints now includes the error line of a `FileTypeError`; the errors section says that the program's name stands in place of `scmd` in the usage, error and version lines when the program was started as `sphinxcontrib-matlabdomain`; the last paragraph of Scenarios says that the unit test replaces `file_types` as `cli` imports it. The seven imprecisions of the new text were fixed (the promise of the file types "only for a command that takes them" and the long name; the `FileTypeError` case in the promise and in the interface paragraph; "until `quickstart` and `skills` arrive"; "up to and including" the command's name; a line on an unknown option before the name in Errors and warnings; "one of the three" became "one of the commands in the table (in this PR, `apidoc`)"). The audit's fourth contradiction (the usage line "of 1.0" against decision 7, which lets `quickstart` and `skills` slip past 1.0.0) is the shape the spec states on purpose, with "In this PR" saying what ships. No modal changes, no broken pointers. The page was measured after these fixes.

## Departures

The six sections are fixed (decision 14), so there was no outline stop and no stop at the end. Added to the page: the opening paragraph with four promises, a column "In this PR" in the table of commands, and the example of how `cli` cuts the command line. Nothing was moved out to the ticket: the spec has no remark on what `big-update` did outside the Scenarios table (CH-SKILLS-06, which keeps its history).

Tests and linters pass on the final page: `uv run pytest tests -q -k "architecture or spec" -x` (46 passed) and `uv run pre-commit run --files` on the spec and on this folder.

## Graded again after round 1 of the agent review

Two key points changed: Q5 (b), since the long name is now taken from the file name of the launcher and not from anywhere in its path, and Q6 (a), which left out the error line of a `FileTypeError`. `questions.sha256` is that of the questions as frozen, not of the file now. The saved answers to the open questions, old and new, were graded again, blind (Sonnet). The sealed questions were not.

| Open questions          | Old  | New  |
| ----------------------- | ---- | ---- |
| Mean grade (of 6)       | 2.83 | 3.83 |
| Key points stated       | 56%  | 61%  |
| Key points contradicted | 4    | 0    |

The difference in mean grade, 1.0 of 6, is now over a tenth of the maximum: the new page is **better** on the open questions, mainly by Q6, where all three readers of the old page contradicted the corrected key point (a).
