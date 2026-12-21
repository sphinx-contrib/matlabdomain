# `skills.command`: the rewrite of the spec, measured

**Verdict: no clear change.** Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus. The old page is the spec as the first commit of the PR left it (eec022d); the fixes of f84d0de came after the old page was read.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 2.33 → 2.83           | 43% → 52%                    |
| 3 sealed (of 3) | 0.50 → 0.50           | 11% → 11%                    |

The mean grade is the sum of the six question grades of a reader (right 1, partial 0.5), averaged over the three readers: old 7.0 / 3 = 2.33, new 8.5 / 3 = 2.83. The difference, 0.5, is under a tenth of the maximum (0.6), so it is no clear change. The key-point share is the mean of the six per-question shares: old 255 / 6 = 43%, new 312 / 6 = 52%.

| Open question | Grade, old → new (sum of 3 readers, of 3) | Key points, old → new |
| ------------- | ----------------------------------------- | --------------------- |
| Q1            | 1.0 → 1.5                                 | 33% → 33%             |
| Q2            | 1.5 → 1.5                                 | 67% → 67%             |
| Q3            | 1.5 → 1.5                                 | 44% → 67%             |
| Q4            | 0.0 → 0.5                                 | 0% → 11%              |
| Q5            | 2.0 → 2.0                                 | 78% → 78%             |
| Q6            | 1.0 → 1.5                                 | 33% → 56%             |

- **No question changed** by the rule of the skill, by the grade or by the key points. No question regressed.
- **No key point was contradicted**, on the open or the sealed questions.
- **Q4** scored low on both pages. The answers of the new page give the existing folder, file and link, the exit code 1, that nothing is copied, the folders made above, the same bytes and no `__pycache__`; the grader held each key point unstated for want of one part of it (the exact `exists` line, the default `DIR`, `/` in the printed path). Each key point joins several facts, as the skill's gotchas warn.
- **Sealed questions:** the same on both pages. Q1 and Q2 got no key point from any reader: they ask about the ticket and decision 7 (skills may slip past 1.0.0) and about the import-linter layer and what `fail` does, which a module spec gives only in part. Q3 (a), that the wheel carries every file of a skill folder, was stated by all six readers.
- **Sealed Q3** (a) was corrected after round 1 of the agent review: the glob `*/**/*` matches no name that starts with `.`, so the wheel carries every file of a skill folder but a hidden one (tried with setuptools: `.options` and `.metadata/notes.txt` stayed out). The key point now says so, and the spec says it under the skill folders. The readers' answers were not kept, so Q3 was not graded again; the question asks about `scripts/check_links.py`, which the glob takes, so the answer to it does not change.
- **Audit (Opus):** 129 facts of the old page; 113 kept, 9 moved, 6 deleted on purpose (the code of f84d0de and the line counts), 1 lost: the escape `資`, which the rewrite had decoded into the character. It also found three contradictions (the escape; "every error is one line", where the unknown name prints the usage line first; "two skills ship", where this PR ships one) and three imprecisions (where `command.fail` is named; what "the tests of the scripts" cover; a quoted fragment of the old last line). All were fixed before the readers of the new page. The moved text is in ticket 21.
- **Questions:** approved in the second round. The first approver refused Q1 (a), since `cli` passes `<program> skills`, which is `sphinxcontrib-matlabdomain skills` under that name, and Q4, which overlapped Q1 (c).
- **Words** (`wc -w`): 2271 → 2583. Mean words read: open 577 → 654, sealed 1154 → 1374. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub. It is longer: the Purpose now lists five promises, and `list` and `install` each have an example.
