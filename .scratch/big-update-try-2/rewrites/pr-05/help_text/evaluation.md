# The rewrite of `help_text.md`, measured

Done as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`: 6 open and 3 sealed questions, 3 readers (Haiku) on each page, a blind grader (Sonnet), a lost-facts audit (Opus).

**Verdict: no clear change.** Mean grade on the open questions 3.33 → 3.17 of 6, under the tenth of the maximum that counts; key points stated 51% → 53%. Sealed questions 1.83 → 2.00 of 3, key points 59% → 67%. No question changed for every reader either way, and no key point was contradicted on either page.

- The old page is the spec as the code had corrected it before the review in a fresh session; that review then changed the code (markup of the help text, lines left as written), so the old page lacks rules the new one has. The questions were written against the code after the review.
- The questions were approved by a fresh session in the second round.
- Per question, open, grade (max 3) old → new: Q1 1.5 → 1.5, Q2 2.5 → 2.0, Q3 1.5 → 1.5, Q4 1.5 → 1.5, Q5 1.5 → 1.5, Q6 1.5 → 1.5. Key points stated, %: Q1 33 → 50, Q2 92 → 83, Q3 25 → 25, Q4 42 → 25, Q5 42 → 58, Q6 75 → 75. Nearly every answer is partial on both pages, so the grade cannot tell the pages apart.
- Q4 (where a name is linked with `"all"`) fell from 42% to 25% of key points: every reader of the new page, and two of the three of the old, named where nothing is linked (b) and left out the run rule (a), the characters that stop a link (c) and the members written with `()` (d); one old reader had three. Those rules stand in step 5, the list of what is never linked in the section after it. Not changed: a person reads the step and the list together.
- Sealed, grade: Q1 1.0 → 1.5, Q2 1.5 → 1.5, Q3 3.0 → 3.0.
- Length 2,876 → 3,325 words; mean words read 1,056 → 1,271. Every answer was found on the page.
- Audit: 148 items, 140 kept, 6 moved to the ticket, 2 deleted on purpose (replaced by the rules the code now has), 0 lost. It found one fault of the code (a "See also" continuation took a following line of explicit markup, a field or an option), fixed with a test before the new readers ran, and four wordings, fixed.

**Changed after the measurement**, in rounds 1 and 2 of the agent review: key point (a) of Q3 said that "See also" goes on to a blank line or a line without a word character. The code had been changed before the readers ran to end it also at a line left as written and at explicit markup, a field or an option, and the rewritten spec says so; the key point now does too, and adds that "See also" inside markup of the help text starts nothing, which the review's fixes made true. Key point (b) of Q4 now names the quoted literal block and emphasis, strong emphasis and a substitution reference, which the review's fixes leave as written. The source lists of Q3 and Q4 name the tests and the helpers as they are now. `questions.sha256` is the hash of the corrected file.

**Graded again against the corrected questions.** The same six sets of answers to the open questions, in a new blind grading of their own (a fresh grader, Sonnet, a new key), as `doc-rewrite-eval` says for a later comparison. The grades above come from the first grading; compare pages only within one grading.

- Mean grade 3.50 → 3.17 of 6, under the tenth of the maximum that counts: the verdict stays **no clear change**. Key points stated 63% → 67%; none contradicted.
- Per question, grade old → new: Q1 1.5 → 1.5, Q2 2.0 → 2.0, Q3 1.5 → 1.5, Q4 2.0 → 1.5, Q5 1.5 → 1.5, Q6 2.0 → 1.5. Key points stated, %: Q1 50 → 75, Q2 83 → 83, Q3 25 → 50, Q4 83 → 58, Q5 50 → 58, Q6 83 → 75.
- Changed, every reader of one page above every reader of the other: by the grade none; by the key points Q3, better on the new page, which states the rules of the corrected (a).
- The sealed questions did not change and were not graded again.
