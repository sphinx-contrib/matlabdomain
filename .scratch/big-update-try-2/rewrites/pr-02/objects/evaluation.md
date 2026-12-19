# The rewrite of `objects.md`, measured

The spec of `objects` was rewritten in PR 2 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: better** on the open questions. The sealed questions show no change, so by the skill's rule the page was fitted to its open questions: it got better where the rewrite knew what would be asked, and stayed as good elsewhere.

## The pages

- **Old:** the spec at commit `8a1c229`, as the design wrote it, with what the code of this PR had shown it lacked. 2532 words.
- **New:** the spec at commit `64747c5`. 3083 words.

Between the two, the fix `24a5c66` changed five sentences of the old page: the left-out method files, the `ValueError` row, one `str` as `stop`, and the base that several files define. None is on a key point. The lost-facts audit compared the new page with the page at `24a5c66`.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 4.00 → 5.33 of 6      | 79% → 94%                    | 0 → 0                   |
| 3 sealed  | 2.50 → 2.50 of 3      | 81% → 78%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                       | Grade, old → new | Key points, old → new |
| ---------------------------------------------- | ---------------- | --------------------- |
| Open 1: what `get` gives, and when it parses   | 1.5 → 3.0        | 67% → 100%            |
| Open 2: how long a store keeps what it parsed  | 3.0 → 3.0        | 100% → 100%           |
| Open 3: a method file in its class             | 1.5 → 1.5        | 75% → 75%             |
| Open 4: a method file with a declared name     | 2.0 → 2.5        | 78% → 89%             |
| Open 5: what `inherited` gives, and its order  | 2.0 → 3.0        | 75% → 100%            |
| Open 6: `member`, `bases`, and a bad reference | 2.0 → 3.0        | 78% → 100%            |
| Sealed 1: the store, the index, the file types | 1.5 → 1.5        | 44% → 33%             |
| Sealed 2: a file type with its own class       | 3.0 → 3.0        | 100% → 100%           |
| Sealed 3: an `@` folder without a `classdef`   | 3.0 → 3.0        | 100% → 100%           |

- **Changed** (every reader of one page above every reader of the other): open question 1, for the better, by the grade and by the key-point share. No question changed for the worse.
- **Open question 3** stayed at partial for all six readers: none named the `files` and the `warnings` of the class, key point (d). Each stopped at the list of the method's fields. Both pages say it in the paragraph after that list.
- **Sealed question 1** asks three things at once. Every reader of both pages gave the read settings; one reader of the old page also gave the `ValueError` of a store with other file types, and none gave the lookup of a base class. Both pages hold all three, in three sections.
- **No key point was contradicted** on either page, so no place of the page misleads its readers by these questions.

Side information: the mean words read were 844 → 1010 on the open questions and 1034 → 1606 on the sealed ones. The new page is longer by its two examples and by the summary that opens Public interface. Every answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 131 rules, names and numbers of the old page: 128 kept, 3 moved, none deleted and none lost. The three moved are the remarks on `big-update`, now under `## Comments` of the [ticket](../../../issues/03-pr-02-objects.md). Every pointer resolves.

It found eight faults of wording in the first draft, all fixed before the readers saw the page:

- Two contradictions. The summary said that a reference that is no file of the index raises, which `member` does not. "No exception for a bad file" promised one warning, which a file without a classification does not get.
- Three places where a rule had lost its place: the order of a method that no member's key has, and the two rules on `get` of a method file, which stood only in the example.
- Three changes of strength: a "must" on the file types of a store, and "raises only", are plain statements again. "The module promises three things" stays, as `index.md` has it.

## The questions

- The six open questions, with their key points and sources, are in [questions.md](questions.md), frozen with [questions.sha256](questions.sha256) before any reader ran.
- A fresh session approved them in the third round. Round 1 refused three: a key point on which method files get into a class, one on a base that several files define, and the sources of two key points on the life of a store. Round 2 refused the first of these once more. No question was frozen without approval.
- The three sealed questions were written by a fresh session and stayed unread until the page was final. They are the three named in the table above; they are used up now.

## How it was run

- Models: the sealed questions by Opus at medium effort, the readers by Haiku, the audit by Opus at high effort, the graders by Sonnet at medium effort.
- No outline stop and no stop at the end, as spec-rewrite.md sets it for the series. The six sections and their order are unchanged.
- The page was looked at as GitHub renders it, at `64747c5`: the headings, the lists, the code blocks and the two examples read as meant. The two wide tables are those of the old page.
- Tests and linters at the rewrite: `uv run pytest` 2418 passed, 14 skipped; every pre-commit hook passes.
