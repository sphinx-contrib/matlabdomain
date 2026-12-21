# `quickstart.detect`: the rewrite of the spec, measured

**Verdict: no clear change** on the open questions and on the sealed ones. Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 3.67 → 3.67           | 72% → 76%                    |
| 3 sealed (of 3) | 1.50 → 1.17           | 39% → 39%                    |

| Open question | Grade, old → new (of 3) | Key points, old → new |
| ------------- | ----------------------- | --------------------- |
| Q1            | 2.5 → 1.5               | 89% → 67%             |
| Q2            | 1.5 → 1.5               | 75% → 75%             |
| Q3            | 1.5 → 1.5               | 25% → 42%             |
| Q4            | 1.0 → 0.5               | 75% → 75%             |
| Q5            | 3.0 → 3.0               | 100% → 100%           |
| Q6            | 1.5 → 3.0               | 67% → 100%            |

| Sealed question | Grade, old → new (of 3) | Key points, old → new |
| --------------- | ----------------------- | --------------------- |
| Q1              | 1.5 → 0.5               | 33% → 33%             |
| Q2              | 1.5 → 1.5               | 50% → 50%             |
| Q3              | 1.5 → 1.5               | 33% → 33%             |

The means are recomputed from the per-question grades above: open, old (2.5 + 1.5 + 1.5 + 1.0 + 3.0 + 1.5) = 11.0 and new (1.5 + 1.5 + 1.5 + 0.5 + 3.0 + 3.0) = 11.0, so 3.67 each; the key-point shares are the means of the six per-question shares, (89 + 75 + 25 + 75 + 100 + 67) / 6 = 72% and (67 + 75 + 42 + 75 + 100 + 100) / 6 = 76%. Sealed: (33 + 50 + 33) / 3 = 39% for both; the grades are worked out below. The sealed figures are those of the grading again after round 1 of the agent review (below). They supersede the first grading, which gave sealed 1.50 → 1.50 and 50% → 39%, with Q1 at 1.5 → 1.5 and 67% → 33%, against a key that was wrong.

- **Changed** by the rule of the skill (all three readers of one page above all three of the other): open Q6, better, by the grade and by the key points. No sealed question; the first grading had sealed Q1 worse by the key points, against the wrong key.
- **Open Q6** (d), the theme: no reader of the old page gave `suggested_theme`'s threshold with its question; all three readers of the new page did, from its own section.
- **Open Q1** (c), that `facts` only reads and that the facts that need `git` belong to `quickstart.write`: one reader of the old page and all three of the new left it out. The new page says both, in Purpose and in "Git."; the readers answered from the paragraph of `facts`, which does not repeat them. A person is not misled by it, so the page was not changed for it.
- **Open Q4** (d), contradicted: by one reader of the old page and two of the new, who put a label that reads as a sentence among the `unused` ones. The new page gave the rules as a table whose last row sent "not a sentence" to `unused`, and said only in a bullet below that a sentence is in no list. A person could read the table the same way, so the table now has a rule 6, "It reads as a sentence: in no list". **This fix came after the grading and was not measured again.**
- **Sealed Q1** (a), what the module finds: the key point put the install and MyST among the facts of the folder, which `facts` reads from the running Python. It was corrected after round 1 of the agent review, and Q1 was graded again (below).
- **Audit (Opus):** 143 items; 141 kept, 1 moved to the ticket, 1 deleted on purpose (the old page said that every path in the result is relative to the root, with `/`, which `submodules` and an editable install's folder are not), none lost. It found one contradiction made by the rewrite (a root that cannot be searched said to give "not found" for every field, also the install and MyST, which do not read it) and five imprecisions (the root case of `path_suggestions` placed after the search; a `vcs_info` without `vcs`; "in their order"; "stays in"; the order of the rows of the version table). All were fixed before the readers of the new page.
- **Questions:** not approved in the first two rounds. The first approver found three key points that were wrong or taken from the page (every path relative to the root; the survey "reads only" text files; the root case of `path_suggestions`); the second found that `facts` raised `PermissionError` for a root that cannot be searched on Python 3.11 to 3.13, which was a bug of the code and is fixed (0a37337). Approved in the third round, with a remark taken in: the small words of Q4 (d) count only in lower case.
- **Words** (the skill's counter): 2673 → 3122. Mean words read: open 1327 → 1641, sealed 890 → 1088. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub. After the audit, the self-review of the code changed four rules (a path that is no regular file, TOML nested too deep, the comments of `.gitmodules`, a share in an editable install); the new page took them in before its readers, and the old page got the same lines in the commit of the fix, after its readers.

## Graded again after round 1 of the agent review

One key point changed: sealed Q1 (a) now gives three places, the folder, the running Python (the install and MyST) and the index, as `facts` reads them; the frozen key put the install and MyST among the facts of the folder. `questions.sha256` is of the open questions, which did not change. The saved answers to sealed Q1, old and new, were graded again, blind (Sonnet). No reader of the old page states (a), as before. Of the new page, one reader states the running Python but not all of (a), and two give the install and MyST as facts of the folder, which now contradicts (a): the grade of new Q1 falls from 1.5 to 0.5 of 3, and its key points stay at 33%. The other questions keep their grades.

| Sealed questions  | Old  | New  |
| ----------------- | ---- | ---- |
| Mean grade (of 3) | 1.50 | 1.17 |
| Key points stated | 39%  | 39%  |
| Q1, grade (of 3)  | 1.5  | 0.5  |
| Q1, key points    | 33%  | 33%  |

Computed as above: a set's grade is the sum of its three questions, right 1, partial 0.5, wrong 0. Old, each set 0.5 + 0.5 + 0.5 = 1.5. New, Q1 is 0, 0 and 0.5 and Q2 and Q3 are 0.5 each, so (1.0 + 1.0 + 1.5) / 3 = 1.17. Key points: old (33 + 50 + 33) / 3 and new (33 + 50 + 33) / 3, both 39%. The earlier claim that every reader of the new page took the install and MyST from the running Python was wrong: one did.

No question changed by the rule of the skill, since not every reader of the new page scored below every reader of the old one; the verdict, from the open questions, stays **no clear change**. The new page did say "From the running Python, it adds ..." in the same bullet as the facts of the folder, and two readers ran them together. So Purpose now gives the three places as three bullets. **This change came after the grading and was not measured again.**
