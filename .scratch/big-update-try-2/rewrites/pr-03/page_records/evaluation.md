# The rewrite of `page_records.md`, measured

The spec of `page_records` was rewritten in PR 3 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: better** on the open questions. The sealed questions show no clear change, so by the skill's rule the page was fitted to its open questions: it got better where the rewrite knew what would be asked, and stayed about as good elsewhere.

## The pages

- **Old:** the spec at commit `251dddb`, as the design wrote it, with what the code of this PR had shown it lacked. 3075 words, as `words_read.py` counts them.
- **New:** the spec at commit `f2d1e21`. 3377 words.

The fix `eb54149` between the two changed the tests and one private sort key, and no sentence of the spec.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 2.83 → 3.83 of 6      | 49% → 57%                    | 0 → 0                   |
| 3 sealed  | 1.67 → 1.50 of 3      | 52% → 56%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                          | Grade, old → new | Key points, old → new |
| ------------------------------------------------- | ---------------- | --------------------- |
| Open 1: what the records keep, and may hold       | 1.0 → 1.5        | 33% → 25%             |
| Open 2: an object described again                 | 0.0 → 1.5        | 0% → 33%              |
| Open 3: which pages `outdated` reads again        | 2.0 → 2.5        | 83% → 83%             |
| Open 4: the chosen description and the name table | 1.5 → 1.5        | 33% → 44%             |
| Open 5: `purge`, `merge` and `-j`                 | 2.5 → 3.0        | 75% → 100%            |
| Open 6: when an output writes pages again         | 1.5 → 1.5        | 67% → 58%             |
| Sealed 1: where Sphinx reaches the module         | 2.0 → 1.5        | 56% → 56%             |
| Sealed 2: a parse-stage warning, from note to log | 1.5 → 1.5        | 33% → 44%             |
| Sealed 3: what a listing documenter must note     | 1.5 → 1.5        | 67% → 67%             |

- **Changed** (every reader of one page above every reader of the other): open question 2, for the better, by the grade and by the key-point share. The new page says that a description is stored however `note_described` answers, so `reconcile` can report it; every old reader stopped at "writes neither". No question changed for the worse.
- **Open question 1** lost key-point share while its grade rose. Every new reader gave the per-output parts (b) and stopped short of the whole per-page list (a), which two old readers gave; no reader of either page gave (c), plain data without an `ObjectType`, or (d), the test of the stored fields, though both pages state them. The new page opens with the list in Purpose, so a person is not misled; the page was not changed for it.
- **Open question 6** lost one key point: one new reader fewer gave the rule on `in_step` (c). No reader of either page gave `replace_output_pages` (d), which both pages hold under its own heading.
- **Sealed question 1** fell by one half grade: one old reader gave all three key points, with the calls at `env-updated`, from the Called-by line that both pages hold word for word. No question changed by the all-readers rule.
- **No key point was contradicted** on either page, so no place of the page misleads its readers by these questions.

Side information: the mean words read were 1636 → 1986 on the open questions and 1120 → 1353 on the sealed ones. The new page is longer by the list of what it promises, the table of the per-page fields and one example. Every answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 163 rules, names and numbers of the old page: 161 kept, 2 moved, none deleted and none lost. The two moved are the remark on `big-update` about when a duplicate and a parse-stage warning were reported, now under `## Comments` of the [ticket](../../../issues/04-pr-03-page-records.md). Every pointer resolves.

It found faults of wording in the first draft, all fixed before the readers saw the page:

- Two contradictions. The summary had `domain` call every rule after reading, though `outdated` runs before. The glossary's **chosen description** said that two pages always give `mat.duplicate`, without the exception of folders, namespaces and sidecar docs; the glossary is fixed in `0674a0a`.
- Four imprecisions: "a build equals a clean build" now names the two contracts it rests on, "warnings in every build" says that `domain` reports them, `sidecars` is among those who note, and links use `description` and `names` as well as `described_objects`.
- Two changes of strength: a heading had lost its "must", and is whole again. "The module promises three things" stays, as `index.md` and `objects.md` have it.

## The questions

- The six open questions, with their key points and sources, are in [questions.md](questions.md), frozen with [questions.sha256](questions.sha256) before any reader ran.
- A fresh session approved them in the second round. Round 1 refused three for their sources only: that `reconcile` runs in every build (Q2), what roles are resolved against (Q3) and what `replace_output_pages` is for (Q6) each needed `domain.md` or `html_output.md` named. No question was frozen without approval.
- The three sealed questions were written by a fresh session and stayed unread until the page was final. They are the three named in the table above; they are used up now.

## How it was run

- Models: the sealed questions by Opus at medium effort, the readers by Haiku, the audit by Opus at high effort, the graders by Sonnet at medium effort.
- No outline stop and no stop at the end, as spec-rewrite.md sets it for the series. The six sections and their order are unchanged.
- The page was looked at as GitHub renders it, at `f2d1e21`: the sixteen headings, the five code blocks and the four tables read as meant, and the link to "While a page is read" goes to its section. The two wide tables are those of the old page.
- Tests and linters at the rewrite: `uv run pytest` 2486 passed, 14 skipped; every pre-commit hook passes, and pyright with `--pythonplatform Windows` finds nothing in the new files.

## After the review

Round 1 of the agent review found key point (b) of open question 6 wrong. It says that a change of the synopsis writes no page, but the title of a link to a folder object or a namespace object shows its synopsis, platform and deprecated (`domain.md`, "Resolving"), so those changes must write the linking pages again. The code and the spec are fixed. The frozen questions stay as they were measured, so the hash still holds. The grades of question 6 above were taken against the wrong key point and were not taken again.
