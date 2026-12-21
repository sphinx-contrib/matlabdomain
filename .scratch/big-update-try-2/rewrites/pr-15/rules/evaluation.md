# `api_check.rules`: the rewrite of the spec, measured

**Verdict: no clear change.** Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 3.17 → 3.67           | 66% → 71%                    |
| 3 sealed (of 3) | 1.67 → 1.17           | 56% → 44%                    |

| Open question | Grade, old → new (of 3) | Key points, old → new        |
| ------------- | ----------------------- | ---------------------------- |
| Q1            | 1.5 → 1.5               | 67% → 67%                    |
| Q2            | 1.5 → 2.0               | 67% → 78%                    |
| Q3            | 2.5 → 2.0               | 89% → 78%                    |
| Q4            | 1.0 → 1.0               | 56% → 56%                    |
| Q5            | 1.5 → 3.0               | 67% → 100% (changed: better) |
| Q6            | 1.5 → 1.5               | 50% → 50%                    |

| Sealed question | Grade, old → new (of 3) | Key points, old → new |
| --------------- | ----------------------- | --------------------- |
| Q1              | 1.5 → 1.5               | 67% → 67%             |
| Q2              | 1.5 → 0.5               | 33% → 11%             |
| Q3              | 2.0 → 1.5               | 67% → 56%             |

- **Sealed Q2** (how the builder and the module split the check of a sidecar doc): readers of the new page answered from the four steps near the top and left out the two findings of `check_sidecar`. What they said is right, so the page was not changed for it. No question changed by the rule of the skill (all three readers moving the same way).
- **Contradicted:** open Q4 (b), by one of three readers on each page. On the new page the reader took a list with `<built-in>` and `Eingaben` to suggest `Eingaben:`. The sentence now says when the built-in labels are in effect. That fix was made after the measurement and is not measured.
- **Audit (Opus):** 260 items; 240 kept, 8 moved to the ticket, 8 deleted on purpose, 4 lost (the list of unit tests the module has), restored. No contradiction; its 8 imprecisions and 2 modal changes were fixed where they were right.
- **Questions:** approved by a fresh agent in the third round; three rounds changed Q2, Q3, Q4 and Q6.
- **Words:** 4503 → 4744 before the fix of Q4.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub.

## Graded again after round 1 of the agent review

One key point changed: Q3 (c) now says when a method file of a class folder is checked as a method and when as a function, not only that abstract methods are not checked. `questions.sha256` is that of the questions as frozen, not of the file now. The saved answers to Q3, old and new, were graded again, blind (Sonnet). All six state (a) and (b) and not all of (c). The other questions keep their grades, and the sealed questions were not graded again.

| Open questions    | Old  | New  |
| ----------------- | ---- | ---- |
| Mean grade (of 6) | 2.83 | 3.50 |
| Key points stated | 62%  | 70%  |

The difference in mean grade, 0.67 of 6, is now just over a tenth of the maximum: by the rule of the skill the new page is **better** on the open questions. It is not better on the sealed ones (1.67 → 1.17 of 3), so the page may be fitted to its questions.
