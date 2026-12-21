# `quickstart.command`: the rewrite of the spec, measured

**Verdict: no clear change.** Readers: Haiku, three on each page. Graders: Sonnet, blind. Sealed questions: written by Opus. The old page is the spec with the corrections the code asked for.

| Questions       | Mean grade, old → new | Key points stated, old → new |
| --------------- | --------------------- | ---------------------------- |
| 6 open (of 6)   | 3.33 → 3.33           | 59% → 59%                    |
| 3 sealed (of 3) | 0.00 → 0.00           | 0% → 0%                      |

| Open question | Grade, old → new (of 3) | Key points, old → new |
| ------------- | ----------------------- | --------------------- |
| Q1            | 1.5 → 1.5               | 67% → 67%             |
| Q2            | 1.5 → 1.5               | 33% → 33%             |
| Q3            | 1.5 → 1.0               | 33% → 22%             |
| Q4            | 1.5 → 2.0               | 67% → 78%             |
| Q5            | 1.5 → 1.5               | 67% → 67%             |
| Q6            | 2.5 → 2.5               | 89% → 89%             |

- **No question changed** by the rule of the skill, by the grade or by the key points.
- **Sealed questions:** every answer to all three was graded 0 on both pages. Each key point joins several facts, and no answer gave all of one. The grade could not tell the pages apart.
- **One key point was contradicted, sealed Q1 (c), by all six readers, on both pages.** The page said that every file is written by `quickstart.write` or `apidoc.command.generate`; the command writes the saved answers file itself. The page was wrong, and the sentence under Purpose is fixed. The fix was made after the readers, and no reader has read it: it is not measured.
- **Sealed Q2** (c), the answers file read back: the key point said that `-q -a FILE` writes the same docs folder, without the same `-o`; the docs folder is no answer, and without `-o` it is `ROOT/docs`, as the page says under Purpose and Invariants. It was corrected after round 1 of the agent review. The readers' answers were not kept, so Q2 was not graded again; every answer to it was graded 0 on both pages.
- **Open Q4** (a), when `uv add` runs: round 1 of the agent review found that `uv add` edited a project above `ROOT` when `ROOT` had `uv.lock` but no `pyproject.toml`. The page now counts a uv project only with `ROOT/pyproject.toml`, under "The docs dependencies". The key point says "a uv project" and stays true by that definition, so the open questions and `questions.sha256` did not change; the new sentence was not measured.
- **Audit (Opus):** about 189 facts; 184 kept, 3 moved, 0 lost, 2 doubtful. It found contradictions (the answers file and the promise that no file is written over; one rule for exit codes; `page_size`; the step that stops on a `FileTypeError`), imprecisions and one broken pointer, and two table rows had run into one. All were fixed before the readers of the new page. The moved text is in ticket 20.
- **Questions:** not approved in the first two rounds. The first approver refused Q3 (c) and Q5; the second only the wording of Q2 (c). That wording was changed as it asked, and the questions were frozen without a third round.
- **Words** (the skill's counter): 3281 → 3508. Mean words read: open 1256 → 1580, sealed 1122 → 1005. Every answer was found on the page.
- **Departures:** no outline stop and no stop at the end, as `spec-rewrite.md` says. The page was not looked at rendered on GitHub.
