# `quickstart.report`: the rewrite of the spec, measured

**Verdict: no clear change** on the open questions and on the sealed ones. Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 3.50 → 3.67           | 59% → 69%                    |
| 3 sealed (of 3) | 1.50 → 1.50           | 61% → 57%                    |

| Open question | Grade, old → new (of 3) | Key points, old → new |
| ------------- | ----------------------- | --------------------- |
| Q1            | 1.5 → 1.5               | 33% → 67%             |
| Q2            | 1.5 → 1.5               | 67% → 67%             |
| Q3            | 2.0 → 3.0               | 67% → 100%            |
| Q4            | 1.5 → 1.5               | 33% → 33%             |
| Q5            | 2.5 → 2.0               | 89% → 78%             |
| Q6            | 1.5 → 1.5               | 67% → 67%             |

| Sealed question | Grade, old → new (of 3) | Key points, old → new |
| --------------- | ----------------------- | --------------------- |
| Q1              | 1.5 → 1.5               | 67% → 56%             |
| Q2              | 1.5 → 1.5               | 67% → 67%             |
| Q3              | 1.5 → 1.5               | 50% → 50%             |

The means are recomputed from the per-question grades above: open, old (1.5 + 1.5 + 2.0 + 1.5 + 2.5 + 1.5) = 10.5, so 3.50, and new (1.5 + 1.5 + 3.0 + 1.5 + 2.0 + 1.5) = 11.0, so 3.67; the key-point shares are the means of the six per-question shares, (33 + 67 + 67 + 33 + 89 + 67) / 6 = 59% and (67 + 67 + 100 + 33 + 78 + 67) / 6 = 69%. Sealed: (67 + 67 + 50) / 3 = 61% and (56 + 67 + 50) / 3 = 57%.

- **Changed** by the rule of the skill (all three readers of one page above all three of the other): open Q1, better, by the key points only. No question changed by the grade, and none for the worse.
- **Open Q1** (b), that `lines` calls `detect.inventory` once, reads no file and keeps no state: the new page says it in Purpose and again under Public interface, and all three of its readers gave it.
- **Open Q3**: every reader of the new page gave the whole first row of the inventory and why its numbers add up; the new page shows the row as an example above its table.
- **Open Q5**, one reader of the new page fewer gave every condition of the step about uv. The page has the same table as before; a person is not misled, so it was not changed.
- No key point was contradicted by any reader, on either page.
- **Audit (Opus):** 111 items; 109 kept, 2 moved to the ticket (history of `big-update`), none lost. It found two contradictions made by the rewrite ("four parts" counted two ways; the tests said to show the noun of the made-up file type, which they do not) and three imprecisions (the report printed "at the end" of a run, before the summary line in fact; the `Report` built from the answers alone; an example that needs make files without uv), one new "should", and a contract named before it exists. All were fixed before the readers of the new page.
- **Questions:** not approved in the first two rounds. The first approver found that Q6 (c) was taken from the page (the report lists the files with a warning, so it does repeat something of them); the second found that Q4 (c) missed the duplicate names, whose limit is a row of its own. Approved in the third round.
- **Words** (the skill's counter): 1809 → 2142. Mean words read: open 826 → 1043. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub. The self-review of the code changed one sentence of this spec before its new readers: `WIDTH` counts characters, not columns.

## Graded again after rounds 1 and 2 of the agent review

The frozen key of open Q4 (b) says that rows are wrapped to `WIDTH` (79) **columns**; `_wrapped` counts **characters**, as the page says, so a wide character counts as one. `questions.md` stays as it was frozen, so that `questions.sha256` still holds; the key point is corrected here. What the readers wrote for (b): the three of the old page, "wrapped at spaces to `WIDTH` (79) columns"; the three of the new page, "to `WIDTH` characters" (two with "(79)"), each with "a wide character counting as one".

The six saved answers to Q4 were graded again twice, blind (Sonnet, one question, each grading its own shuffle):

| Grading                                                             | Old: grade, (b) | New: grade, (b) |
| ------------------------------------------------------------------- | --------------- | --------------- |
| The first, with the frozen key                                      | 1.5, 3 of 3     | 1.5, 3 of 3     |
| Round 1: (b) as "characters"                                        | 1.5, 3 of 3     | 1.5, 3 of 3     |
| Round 2: (b) as "characters, not display columns (a wide one is 1)" | 0.0, 0 of 3     | 0.0, 0 of 3     |

The round 1 grader counted "columns" as stating (b). The round 2 grader gave (b) to no reader of either page. (b) also holds that no line ends in a space, which none of the six answers says; the first two graders let that pass. Neither grading tells the pages apart on Q4. A reading that takes (b) from the old page alone, for "columns", would give old 0 and new 1.5 on Q4, and open means of 3.00 and 3.67 of 6: a gap of 0.67, above a tenth of the maximum, so **better**. No blind grader gave that reading, so it is **not verified**. The measured verdict stays **no clear change**, and Q4 is a question that the grade could not settle.
