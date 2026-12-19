# The rewrite of `output_names.md`, measured

The spec of `output_names` was rewritten in PR 1 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: no clear change.** The open mean stayed at 3.17 of 6, and the sealed mean fell by 0.17 of 3, under a tenth of its maximum (0.3), which the skill counts as no clear change. Nearly every open answer was partial on both pages (34 of 36), so the grade could hardly tell the pages apart there; the key-point share is the finer number, and it moved by a few points only. No question changed for all three readers.

## The pages

- **Old:** the spec at commit `c36499f`, the parent of the rewrite. 3240 words.
- **New:** the spec at commit `d63df8d`, `docs(specs): rewrite the spec of output_names`. 3689 words.

Word counts are `wc -w`. No commit changed the page between the two: the readers of the old page and the lost-facts audit read the page as it is at `c36499f`. The audit read a draft of the new page, and its findings were fixed before the readers saw the page. The readers measured the page at `d63df8d`.

After the measurement, `8424770` gave the page a read-twice pass, from a read-through that marked each place a reader had to read twice. The read-through marked nine places. The pass reworked them, among others: it says what a chooser page, a sidecar doc and `tocfile` are at first use, splits rules 2 and 6 into their cases, rewrites the root folder rule, gives the namespace steps bullets in place of numbers, and names each review finding by what its tests cover. It also added to the `address_uri` sentence that only `+` and `@` change, so `donn~C3~A9es` stays as it is. Two later fixes of the code, `20e2f71` and `348a0cc`, changed the reservations of rule 7 and of the namespace pages on the page. That pass and those fixes are not measured.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 3.17 → 3.17 of 6      | 64% → 68%                    | 0 → 0                   |
| 3 sealed  | 2.50 → 2.33 of 3      | 85% → 81%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                               | Grade, old → new | Key points, old → new |
| ------------------------------------------------------ | ---------------- | --------------------- |
| Open 1: what it names, its callers, its imports        | 1.5 → 1.5        | 22% → 33%             |
| Open 2: how one segment is escaped                     | 1.5 → 1.5        | 89% → 100%            |
| Open 3: two names that clash in one folder             | 2.0 → 2.0        | 83% → 92%             |
| Open 4: a long name within 255 bytes                   | 1.5 → 1.5        | 67% → 67%             |
| Open 5: a stable address, its inputs, and 1.0.0        | 1.5 → 1.5        | 75% → 67%             |
| Open 6: the names of API pages, and `tocfile`          | 1.5 → 1.5        | 50% → 50%             |
| Sealed 1: `données/`: the file name, URL and anchor    | 3.0 → 2.0        | 100% → 78%            |
| Sealed 2: the method `m` of `Odd.m` and file `Odd.m.m` | 2.5 → 3.0        | 89% → 100%            |
| Sealed 3: can a new file rename pages that exist       | 2.0 → 2.0        | 67% → 67%             |

- **Changed** (every reader of one page above every reader of the other): none, by the grade or by the key-point share.
- **Sealed question 1** fell from 3.0 to 2.0, the one regression. All three old readers were right. Two of three new readers missed that the URL is `address_uri`, `quote(address) + link_suffix`, so that only `+` and `@` change. One wrote: "The file name and the URL both use the escaped address `donn~C3~A9es`". Both answered the rest right and called the mismatch intended (CHF-21). The sentence is the same on both pages ("`~XX` is the form for file names, and `address_uri` the form for URLs"), at line 227 of the new page against line 169 of the old. It is not a change by the skill's rule, since the third new reader was right. A person would likely not be misled, so the measured page was not changed for it; the read-twice pass later stated the rule in that sentence.
- **Open question 5** fell from 75% to 67% of key points, because one new reader of three missed that `suffix` is still an input of an address. It is not a change by the skill's rule.
- **Open question 1** is the lowest on both pages. Five readers said what the module names, and one old reader did not. No reader gave its layer and imports or its four callers.
- **Open question 6** stayed at 50% for all six readers. Each gave the folder-grouping names and the root folder rule, and none gave all of the namespace-grouping rules or `ranged_page_name`.
- **No key point was contradicted** on either page, so no place of the page misleads its readers by these questions.

Side information: the mean words read on the open questions were 1019 → 1180, of a page of 3105 → 3518 words of prose as the skill's `words_read.py` counts them. The rise is spread over the questions and follows the longer page. Words read were not counted for the sealed answers. Every open answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 121 rules, names and numbers of the old page: 120 kept, none moved, 1 deleted on purpose and none lost. The deleted one is a wrong statement: the old page said that rule 6 lengthens two long names that differ only in case. The code and its test (`lengthened-by-rule-5`) say rule 5, and the new page says so. Every pointer resolves, and the signatures, constants and example tables are unchanged.

It found five faults of wording in the draft, all fixed before the readers saw the page:

- Four imprecisions: "Rule 8 shortens folder names, member keys, MATLAB names and the names of namespace pages alike" left out the pages of files and sidecar docs; the condition "no name is made only of escapes" did not say "after rule 5"; "it gets the own page of its folder" could be read as the parent folder; and "a name for every input" did not fit `api_page_names` or `ranged_page_name`.
- One change of strength: "The module raises nothing" is again "raises no exception of its own", as the old page had it.

The [ticket](../../../issues/02-pr-01-foundation.md) has no moved text for this spec.

## The questions

- The six open questions, with their key points and sources, are in [questions.md](questions.md), frozen with [questions.sha256](questions.sha256) before the rewrite.
- The maintainer approved them, with the questions of the other two measured specs, in one approval, as spec-rewrite.md asked at the time. The approval by a fresh agent came into spec-rewrite.md later.
- The three sealed questions were written by Opus and stayed unread until the page was final. They are the three named in the table above; they are used up now.

## How it was run

- Models: the sealed questions by Opus, the readers by Haiku, the audit by Opus at high effort, the graders by Sonnet at medium effort. The graders were blind: the six answer sets were shuffled and labelled A to F.
- No outline stop, as spec-rewrite.md sets it for the series. The six sections, their titles and their order are unchanged.
- Tests and linters after the three measured rewrites, at `a42eb38`: `uv run pytest` 2313 passed, 14 skipped; lint-imports 8 contracts kept; ruff clean; pyright 0 errors; pre-commit clean; tox `py311-sphinxmin` and `py312-sphinx8` pass. CI run 50509046910 passed, with 100% combined coverage.

## How this run differed from the skill

- The readers and the graders wrote their JSON to a file and replied "done", in place of replying with the JSON. The prompt was the same for every run.
- The grader also recorded, in the same blind pass, which key points each answer states, misses or contradicts. The skill had no key-point count then; it took this one afterwards. The verdict uses the grade only.
- The sealed questions were written as questions 7 to 9. They were renumbered 1 to 3 for the readers and the grader.
