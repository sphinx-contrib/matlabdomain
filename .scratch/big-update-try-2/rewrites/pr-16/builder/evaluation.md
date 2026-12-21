# `api_check.builder`: the rewrite of the spec, measured

**Verdict: better** on the open questions; no clear change on the sealed ones, so part of the gain is fitted to the open questions. Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 3.33 → 4.00           | 65% → 76%                    |
| 3 sealed (of 3) | 2.50 → 2.50           | 78% → 85%                    |

| Open question | Grade, old → new (of 3) | Key points, old → new |
| ------------- | ----------------------- | --------------------- |
| Q1            | 2.0 → 3.0               | 89% → 100%            |
| Q2            | 2.0 → 1.5               | 78% → 67%             |
| Q3            | 1.0 → 2.0               | 22% → 67%             |
| Q4            | 1.5 → 1.5               | 67% → 67%             |
| Q5            | 1.5 → 2.0               | 67% → 78%             |
| Q6            | 2.0 → 2.0               | 67% → 78%             |

| Sealed question | Grade, old → new (of 3) | Key points, old → new |
| --------------- | ----------------------- | --------------------- |
| Q1              | 1.5 → 2.0               | 33% → 67%             |
| Q2              | 3.0 → 2.5               | 100% → 89%            |
| Q3              | 3.0 → 3.0               | 100% → 100%           |

- The mean grade on the open questions rose by 0.67, over a tenth of the maximum (0.6). No question changed by the rule of the skill (all three readers moving the same way).
- **Open Q2** (a), that `check_config` runs after the callbacks of `config`, `domain` and `html_output`: all three readers of the new page answered from `check_config`'s own section, which says "after the index stage"; the order is in "Layer and imports". What they said is right, so the page was not changed for it.
- **Sealed Q2** (a): one reader of the new page left out that the status 1 under `-W` is Sphinx's, not the builder's. The table says "1, set by Sphinx".
- **Contradicted:** open Q1 (c), by one reader of the old page; none on the new page.
- **Audit (Opus):** 168 items; 165 kept, 3 moved to the ticket, none deleted, none lost. It found one contradiction made by the rewrite (a heading "Each file is parsed once", untrue under `-j`), three that the old page had (`objects` in the Imports line, `ConfigError` of the selection file said to come from `config.bad_value`, `rules.Settings` and `rules.Outcome` missing from the invariant), and seven imprecisions. All were fixed before the readers of the new page.
- **Questions:** approved by a fresh agent in the first round.
- **Words** (the skill's counter): 3050 → 3272. Mean words read: open 1116 → 1261, sealed 1917 → 2125. Every answer was found on the page.
- **Corrected after grading:** sealed Q3 (b) said that the exit status is the same with `suppress_warnings`; under `-W` a check with only warning findings exits 0 with it (review thread 1 of round 1). Sealed Q2 (c) said that the reports are written when Sphinx 8.0 stops at the first warning under `-W`; a warning of the index or of a page stops it before the check, with no report (thread 2, rounds 1 and 2). The page was not graded again.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub.
