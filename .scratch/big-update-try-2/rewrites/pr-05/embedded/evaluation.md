# The rewrite of `embedded.md`, measured

Done as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`: 6 open and 3 sealed questions, 3 readers (Haiku) on each page, a blind grader (Sonnet), a lost-facts audit (Opus).

**Verdict: no clear change** on the open questions; **better** on the sealed ones. Mean grade on the open questions 3.83 → 3.50 of 6, under the tenth of the maximum that counts; key points stated 63% → 58%. Sealed questions 1.00 → 1.67 of 3, key points 33% → 59%; Q3 changed for every reader. No key point was contradicted on either page.

- The old page is the spec as the code had corrected it before the review in a fresh session; that review then changed the code (which lines are embedded text, the `:target:` of an image, nodes kept rather than ids), so the old page states some rules the code no longer has. The sealed Q3 (the `:target:` of a figure) has no answer on the old page for that reason, and its change says more about the code than about the writing.
- The questions did not pass the third round of approval: the third approver failed Q2 on one source that it named itself (the test that shows the `image.not_readable` warning). That source was added and the questions were frozen without a fourth round. After the freeze, Q4 (a) was changed once, before any reader ran, to the rule of embedded text that the review had just put in the code.
- Per question, open, grade (max 3) old → new: Q1 1.5 → 1.5, Q2 1.5 → 1.5, Q3 2.5 → 1.5, Q4 1.5 → 1.5, Q5 3.0 → 3.0, Q6 1.5 → 1.5. Key points stated, %: Q1 33 → 42, Q2 25 → 25, Q3 92 → 67, Q4 50 → 50, Q5 100 → 100, Q6 75 → 67.
- Q3 (what a relative link becomes) fell from 92% to 67% of key points without changing for every reader: each reader of the new page left out one or both of the first two rows of `link_node`'s table (a sidecar doc, a file of the index), which two of the three old readers gave. Both rows are in the table; not changed.
- Sealed, grade: Q1 2.0 → 1.5, Q2 1.0 → 1.5, Q3 0.0 → 2.0.
- Length 2,471 → 2,818 words; mean words read 996 → 1,358. Every answer was found on the page.
- Audit: 135 items, 125 kept, 8 moved to the ticket, 2 deleted on purpose (replaced by the rules the code now has), 0 lost. It found one contradiction (the promise that a path means the same on every page, beside targets left as written) and seven imprecisions, all fixed before the new readers ran.
