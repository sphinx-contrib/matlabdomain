# The rewrite of `naming.md`, measured

The spec of `naming` was rewritten in PR 1 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: no clear change.** The open mean stayed at 3.00 of 6 and the sealed mean at 1.50 of 3. Every answer on both pages was partial, so the grade could not tell the pages apart; the key-point share is the finer number. It rose from 46% to 59% on the open questions and from 50% to 54% on the sealed ones, and one open question changed by it, for the better.

## The pages

- **Old:** the spec at commit `d63df8d`, the parent of the rewrite. 5292 words.
- **New:** the spec at commit `ffd429e`, `docs(specs): rewrite the spec of naming`. 5584 words.

Word counts are `wc -w`. No commit changed the page between the two: the readers of the old page and the lost-facts audit read the page as it is at `d63df8d`. The audit read a draft of the new page, and its findings were fixed before the readers saw the page. The readers measured the page at `ffd429e`.

After the measurement, `75c3d1d` gave the page a read-twice pass, from a read-through that marked each place a reader had to read twice. Of the eleven marked places it reworked nine: it glosses the namespace run in the worked example, states the four steps of the lookup order, says in which order `parse_reference` tries the segments, rewrites `quote` and the sentence on white space, splits `visible_from` and the private-folder row of Names into plain cases, says which folders `not_callable_reason` looks at, and says which oracle rows were set aside. The `- Imports:` line and the IDs of the Scenarios table stayed as they are. That pass is not measured.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 3.00 → 3.00 of 6      | 46% → 59%                    | 0 → 0                   |
| 3 sealed  | 1.50 → 1.50 of 3      | 50% → 54%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                                 | Grade, old → new | Key points, old → new |
| -------------------------------------------------------- | ---------------- | --------------------- |
| Open 1: what it is for, what it refuses to know, callers | 1.5 → 1.5        | 33% → 56%             |
| Open 2: how a path reference is split                    | 1.5 → 1.5        | 33% → 50%             |
| Open 3: `./` and `../`, and the lookup                   | 1.5 → 1.5        | 67% → 67%             |
| Open 4: when and how a reference is quoted               | 1.5 → 1.5        | 42% → 50%             |
| Open 5: a file's MATLAB name, and `matlab_version`       | 1.5 → 1.5        | 25% → 50%             |
| Open 6: the errors, the warnings and the anchor          | 1.5 → 1.5        | 75% → 83%             |
| Sealed 1: the forms of a `PathReference`                 | 1.5 → 1.5        | 67% → 67%             |
| Sealed 2: the reference of a hand-written object         | 1.5 → 1.5        | 50% → 61%             |
| Sealed 3: which current folder sees a file's names       | 1.5 → 1.5        | 33% → 33%             |

- **Changed** (every reader of one page above every reader of the other): none by the grade. By the key-point share, open question 5, for the better. No question changed for the worse.
- **Open question 5** went from 25% to 50% of key points for every reader. All three old readers gave only the two rules that depend on the version. All three new readers also gave the folder kinds and that a plain folder ends the namespace run; two quoted the new page's definition of a run. No reader on either page gave the rules of a class folder or of keywords.
- **Sealed question 2:** four of the six grader entries name key point (a) both as partly stated and as missing ("a: no extension check"), so the share counts four key points where the question has three. These are the three old readers and one new reader. Counted as two stated of three, every reader of both pages is at 67%, and the sealed share is 56% on both pages.
- **Sealed question 3** stayed at 33% for all six readers. Each gave the rule of `visible_from`; none said that `index` stores it on each record, or how `resolution` uses it. Neither page says so; those key points come from the code of the two modules.
- **No key point was contradicted** on either page, so no place of the page misleads its readers by these questions.

Side information: the mean words read on the open questions were 1582 → 2039, of a page of 4848 → 5136 words of prose as the skill's `words_read.py` counts them. The rise is mostly on open question 5 (1192 → 3131): its new answers quote the definition of a run in Names, and it is the question that gained. Words read were not counted for the sealed answers. Every open answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 174 rules, names and numbers of the old page: 167 kept, 6 moved, 1 deleted on purpose and none lost. The six moved are remarks on `big-update`, now under `## Comments` of the [ticket](../../../issues/02-pr-01-foundation.md). The deleted one is a citation: the old page gave ADR 0004 for the rule on backslashes, which that ADR does not state; the new page cites CH-NAMES-07. Every pointer resolves, and every warning text, scenario ID and issue ID is still on the page.

It found four faults of wording in the draft, all fixed before the readers saw the page:

- Four imprecisions: "the `.m` file type words `mat.not_callable`" tied a contract for every file type to `.m`; "every value is frozen, hashable and picklable" was broader than the invariant it pointed to and dropped "compares by value"; the path of `index` for a file that no file type named left out a file type that failed to name it; and a "so" made the `QUOTE` case of `read_quoted` follow from the one-line rule.

It found no contradiction and no change of strength: must, may, never and cannot are counted the same on both pages, each on the same rule.

Every claim new to the page was checked against the code or a run, among them the names of the worked example and the error of `written_reference` for a reference that is no folder.

## The questions

- The six open questions, with their key points and sources, are in [questions.md](questions.md), frozen with [questions.sha256](questions.sha256) before the rewrite.
- The maintainer approved them, with the questions of the other two measured specs, in one approval, as spec-rewrite.md asked at the time. The approval by a fresh agent came into spec-rewrite.md later.
- The three sealed questions were written by Opus and stayed unread until the page was final. They are the three named in the table above; they are used up now.

## How it was run

- Models: the sealed questions by Opus, the readers by Haiku, the audit by Opus at high effort, the graders by Sonnet at medium effort. The graders were blind: the six answer sets were shuffled and labelled A to F.
- No outline stop, as spec-rewrite.md sets it for the series. The six sections, their titles and their order are unchanged, and so are the titles of the sub-sections.
- Tests and linters after the three measured rewrites, at `a42eb38`: `uv run pytest` 2313 passed, 14 skipped; lint-imports 8 contracts kept; ruff clean; pyright 0 errors; pre-commit clean; tox `py311-sphinxmin` and `py312-sphinx8` pass. CI run 50509046910 passed, with 100% combined coverage.

## How this run differed from the skill

- The readers and the graders wrote their JSON to a file and replied "done", in place of replying with the JSON. The prompt was the same for every run.
- `naming` was graded first, and its grade put all 54 answers at partial. The grader also recorded, in the same blind pass, which key points each answer states, misses or contradicts, and every grading of the three specs did the same. The skill had no key-point count then; it took this one afterwards. The verdict uses the grade only.
- The shares were computed by a short script of the run, not by the skill's `score.py`, which now stops on an entry that does not name exactly the key points of its question. That check would have caught sealed question 2.
