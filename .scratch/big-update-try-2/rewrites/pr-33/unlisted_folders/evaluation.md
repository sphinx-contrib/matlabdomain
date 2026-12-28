# `unlisted_folders`: the rewrite of the spec, measured

**Verdict: no clear change.** Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus. The old page is the spec as commit 71754124 left it, the first version, written with the code. The new page is the rewrite of a249bf25, measured before one sentence was changed (below).

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 2.67 → 2.67           | 39% → 43%                    |
| 3 sealed (of 3) | 1.17 → 1.17           | 31% → 31%                    |

The mean grade is the sum of the six question grades of a reader (right 1, partial 0.5), averaged over the three readers: old (2.5 + 3.0 + 2.5) / 3 = 2.67, new (2.5 + 3.5 + 2.0) / 3 = 2.67. The key-point share is the mean of the six per-question shares: old (33 + 78 + 33 + 56 + 0 + 33) / 6 = 39%, new (33 + 56 + 67 + 56 + 33 + 11) / 6 = 43%.

| Open question | Grade, old → new (sum of 3 readers, of 3) | Key points, old → new |
| ------------- | ----------------------------------------- | --------------------- |
| Q1            | 1.5 → 1.5                                 | 33% → 33%             |
| Q2            | 2.0 → 1.5                                 | 78% → 56%             |
| Q3            | 1.5 → 2.0                                 | 33% → 67%             |
| Q4            | 1.5 → 1.5                                 | 56% → 56%             |
| Q5            | 0.0 → 1.0                                 | 0% → 33%              |
| Q6            | 1.5 → 0.5                                 | 33% → 11%             |

- **No question changed** by the rule of the skill, by the grade or by the key points: in no question did every reader of one page score above every reader of the other.
- **One key point was contradicted:** Q6 (a), by one reader of the new page. The page said "Every line below goes to stderr" above the table of errors, and the reader wrote "Every line the command prints goes to stderr". A person could read it so too. The sentence now says "The lines of this section go to stderr; stdout holds only the lines of the folders." The page was not measured again after that change.
- **Q6** is lower on the new page: the readers of the old page gave the error line, those of the new page the count line. Neither page's readers named the prefixes of the warnings.
- **Q5** rose: the new page states the promise "Pasting is enough" in the Purpose, and two readers of the new page gave it; no reader of the old page did.
- **Q3** rose with the section "The lines", which gives the three forms of the escape.
- **Q2** fell by one reader, who gave the folders that are named but not those left out by the exclude patterns.
- **Sealed questions:** the same on both pages, 1.17 and 31%. Q1 asks how the work is split with `walk.unlisted_folders`, Q2 what a folder in another letter case does, Q3 the layer and the import contract. Each page answers each in part.
- **Audit (Opus):** 90 facts of the old page, all 90 kept, none moved, deleted or lost. It found two contradictions: "one line" for an error, while the error without `matlab_src_search_path` holds the export code over several lines; and "each error of the table" for the tests, which cover only some. It found five imprecisions: the order of `genpath` "for the folders it gives" was dropped; the walk's warnings are those of a walk of every folder, not a build's; "Without the setting" did not say which; `-h` and `-V` were not described; `@Shape` sits in `+geom/`. And one modal change: "the user's to decide" had become an instruction. It also found the `FileTypeError` missing from the table of errors. All were fixed before the readers of the new page.
- **Also changed before the readers of the new page:** the rule found by the review of the diff, that a folder below a class folder is not named from R2026a (112ac147), which the new page states.
- **Questions:** approved in the third round. The first approver refused Q1 (a), since `cli` passes `<program> unlisted-folders`, and Q6 (c), since a bad command line is argparse's and not `command.fail`'s. The second refused Q3 (c), since `backslashreplace` gives `\x`, `\u` or `\U`, and Q6 (a), since `command.counted` writes `1 folder`.
- **Words** (`wc -w`): 1273 → 1757. Mean words read: open 620 → 643, sealed 580 → 693. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub. It is longer: it has a worked example and a section on the lines.

## Notes after the agent review

The questions are frozen, so these notes stand beside them. From the contract pass of round 1 on PR 427, and the fixes of that round:

- **Key point Q6 (c) is wrong in part.** An error is the line `<prog>: error: <message>`, with the message printed as it is, so it is not always one line: a `conf.py` that fails gives Sphinx's traceback over several lines. The page says so. An answer that gives what the page says is right on (c).
- **Key point Q4 (c) is out of date.** Since 038ae5ec the command checks `matlab_src_search_path` itself, before `config.project_settings`, and its error is one line that says to set `matlab_src_search_path = []` and run the command again. It no longer passes on `config`'s error with the MATLAB code of the export.
- **The sources of Q1 and Q4 name a test that was renamed.** `test_an_error_of_conf_py_is_one_line_and_exit_code_2` is `test_an_error_of_conf_py_is_an_error_line_and_exit_code_2` since 112ac147, in `tests/test_unlisted_folders.py`.

## Notes after the maintainer's review

Decided by the maintainer on 2026-12-28, after the agent review:

- **Key point Q1 (b) is incomplete now.** A folder that cannot be read also gives the exit code 1, with a line on stderr that names it. An answer that gives only "1 when some are printed" is still right on (b) for what it says.
- **Key point Q2 (a) is incomplete now.** A folder of sidecar docs only is printed when `matlab_src_sidecar_suffixes` has their suffix, so "a folder that holds no project file is not printed" holds only without that suffix.
- **Key point Q6 (a) is out of date.** The count line is `<prog>: <n> folders in no list; ...`, without "with MATLAB code", since a printed folder may hold only sidecar docs. A second kind of line names a folder that cannot be read.
- **Key point Q5 (a)** holds for a tree in which every folder can be read.
