# `quickstart.write`: the rewrite of the spec, measured

**Verdict: no clear change** on the open questions; better on the sealed ones. Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 2.00 → 1.83           | 33% → 26%                    |
| 3 sealed (of 3) | 0.83 → 2.00           | 33% → 67%                    |

| Open question | Grade, old → new (of 3) | Key points, old → new |
| ------------- | ----------------------- | --------------------- |
| Q1            | 1.5 → 1.5               | 67% → 33%             |
| Q2            | 0.0 → 0.0               | 0% → 0%               |
| Q3            | 1.5 → 1.5               | 56% → 56%             |
| Q4            | 1.5 → 1.5               | 33% → 44%             |
| Q5            | 1.5 → 1.0               | 44% → 22%             |
| Q6            | 0.0 → 0.0               | 0% → 0%               |

| Sealed question | Grade, old → new (of 3) | Key points, old → new |
| --------------- | ----------------------- | --------------------- |
| Q1              | 0.5 → 1.0               | 11% → 22%             |
| Q2              | 0.0 → 2.5               | 0% → 89%              |
| Q3              | 2.0 → 2.5               | 89% → 89%             |

The means are recomputed from the per-question grades above: open, old (1.5 + 0.0 + 1.5 + 1.5 + 1.5 + 0.0) = 6.0, so 2.00, and new (1.5 + 0.0 + 1.5 + 1.5 + 1.0 + 0.0) = 5.5, so 1.83; the key-point shares are the means of the six per-question shares, (67 + 0 + 56 + 33 + 44 + 0) / 6 = 33% and (33 + 0 + 56 + 44 + 22 + 0) / 6 = 26%. Sealed: old (0.5 + 0.0 + 2.0) = 2.5, so 0.83, and new (1.0 + 2.5 + 2.5) = 6.0, so 2.00; key points (11 + 0 + 89) / 3 = 33% and (22 + 89 + 89) / 3 = 67%.

- **Changed** by the rule of the skill: sealed Q2, better, by the grade and by the key points; open Q1, worse, by the key points only.
- **Sealed Q2**, how `quickstart.command` and this module work together around git: no reader of the old page could say it; every reader of the new page did, from the numbered steps added under Public interface.
- **Open Q1** (b), that `make.bat` is CRLF because `cmd.exe` misreads labels with LF: the three readers of the old page gave the reason, the three of the new page gave the CRLF but not the reason. The sentence is on both pages, word for word; a person is not misled, so the page was not changed.
- **Open Q2 and Q6** scored 0 for every reader of both pages: each answer gave a part of each key point (the submodules, MyST, `missing_lines` and `append_lines`) but never all of one, as these key points join several facts. The grade could not tell the pages apart there.
- **Open Q5**, one reader of the new page fewer gave `--no-optional-locks` and the index file. The sentence is unchanged; not changed for it.
- One key point was contradicted, sealed Q3 (c), by one reader of the old page; none on the new page.
- **Audit (Opus):** 163 items; 158 kept, 4 moved to the ticket (history of `big-update`), 1 deleted on purpose (the uv folder "built without warnings": the build test built another folder; it now builds both), none lost. It found that the new paragraph on the order of a run contradicted `command.md` (the order of `uv add`, the lines for git and `write_files`; a question to the user that does not exist) and seven imprecisions in it and in Purpose; three more were carried over from the old page (a line break that makes a name not raw, "edit freely" said of every file, "asks before"). All were fixed before the readers of the new page: the paragraph is now the numbered steps that follow `command.md`.
- **Questions:** not approved in the first two rounds. The first approver found Q6 (c) repeating Q4 (c); the second found that Q4 (a) missed the CRLF case of `owned_files`, that the empty `.gitkeep` says nothing, and that a commented external name is not `json.dumps`. Approved in the third round.
- **Words** (the skill's counter): 2668 → 3064. Mean words read: open 1199 → 1052. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub. The self-review of the code changed rules of this spec after its old readers and before its new ones: git's stderr, `--untracked-files=normal`, a byte-order mark, the characters `shell` quotes, the make files' escapes and labels, a line break as a space.
