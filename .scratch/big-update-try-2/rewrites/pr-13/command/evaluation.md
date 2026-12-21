# Evaluation of the rewrite of `sphinxcontrib/matlab/command.md` (PR 13)

Reader: a maintainer who knows Sphinx and Python but not this module. Six open questions (`questions.md`), approved in the second round by fresh agents (the first round fixed the sources of Q2 and Q3 and dropped a clause of Q3 (a) on `-h`), and three sealed questions, written by a fresh agent and read here only after the page was final. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**Better on the open questions, fitted to them.** The mean grade on the open questions went from 4.17 to 4.83 of 6, a ninth of the maximum, and the key-point share from 74% to 81%; Q1 (what `read_conf` does and leaves out) changed for every reader. On the sealed questions nothing moved: 1.50 to 1.50 of 3, and 44% to 44% of the key points. So the page was fitted to its open questions.

The ninth: `uv run --no-project python -c "from fractions import Fraction as F; print((F(29, 6) - F(25, 6)) / 6)"` prints `1/9` (the sums of the three readers' grades are 12.5 and 14.5).

|                                 | Old                           | New                            |
| ------------------------------- | ----------------------------- | ------------------------------ |
| Open, mean grade (of 6)         | 4.17                          | 4.83                           |
| Open, per question (of 3)       | 1.5, 2.5, 3.0, 1.5, 2.5, 1.5  | 3.0, 2.5, 3.0, 1.5, 2.5, 2.0   |
| Open, key points stated         | 74% (67, 89, 100, 33, 89, 67) | 81% (100, 89, 100, 33, 89, 78) |
| Open, key points contradicted   | 0                             | 0                              |
| Sealed, mean grade (of 3)       | 1.50                          | 1.50                           |
| Sealed, per question (of 3)     | 1.5, 1.5, 1.5                 | 1.5, 1.5, 1.5                  |
| Sealed, key points stated       | 44% (67, 33, 33)              | 44% (67, 33, 33)               |
| Sealed, key points contradicted | 0                             | 0                              |
| Length, words                   | 1,997                         | 2,275                          |
| Mean words read, open questions | 699                           | 976                            |

The new page opens with what the module promises and who calls it, and gives a sketch of a command that uses the nine names in order, with `read_conf` inside a `count_warnings` block. The rest is the old page, with the fixes of the audit.

## Where the page misled its readers

No key point was contradicted on either page.

## What regressed

Nothing, by the grade or by the key-point share. Open Q4 (how `count_warnings` prints and counts) stayed at 33% on both pages: no reader of either page said that a suppressed record is not counted and that the `mat.folder_name` error cannot be hidden, though both pages give both in the section and in Invariants.

## Audit

126 items of the old page: 125 kept, 1 moved verbatim to the ticket's `## Comments` (where `big-update` had the tests), none lost. Fixed on the page: two contradictions of the new text (its promise said a command reads `conf.py` "with the same errors" as a build, where a value only a build uses is a warning and the missing `conf.py` has an error of its own; and it called the error line "one-line", where a traceback in it is printed as it is), the count of names ("seven" for nine), and eight imprecisions (the promise without `-D`, tags and extensions, and without the two differences of `count_warnings`; "every command" reads `conf.py`; the sketch without `check_builder`, the `mat.config` warnings, `EXIT_PROBLEMS`, the file types and a `Path`; "in this order"; the version in the sketch; the fixtures "and the docs"). Three old imprecisions were fixed on the way: the printed line has `<LEVEL>` and any type, a type without a subtype ends in `[<type>]`, and several removed names end in `Remove them`. Two old rows of the exit-code table that word other modules' cases (a skill folder that is a file; `scmd quickstart` when a file could not be written) are left to those modules' PRs. The sketch reads `conf.py` inside a `count_warnings` block, which `apidoc.command`'s spec does not yet; ticket 15 notes it.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The page was measured after the fixes of the audit.

Tests and linters pass on the final page.
