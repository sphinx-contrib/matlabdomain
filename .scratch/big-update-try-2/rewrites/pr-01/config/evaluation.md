# The rewrite of `config.md`, measured

The spec of `config` was rewritten in PR 1 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: no clear change.** The open mean rose by 0.50 of 6 and the sealed mean fell by 0.17 of 3, each under a tenth of its maximum (0.6 and 0.3), which the skill counts as no clear change. Nearly every answer was partial on both pages (50 of 54), so the grade could hardly tell the pages apart; the key-point share is the finer number, and it rose on the open questions only. One question changed, for the better: open question 2, where the old page misled every reader.

## The pages

- **Old:** the spec at commit `cff308f`, the parent of the rewrite. 4337 words.
- **New:** the spec at commit `c36499f`, `docs(specs): rewrite the spec of config`. 5102 words.

Word counts are `wc -w`. No commit changed the page between the two: the readers of the old page and the lost-facts audit read the page at `cff308f`. The audit read a draft of the new page, and its findings were fixed before the readers saw the page. The readers measured the page at `c36499f`.

After the measurement, `7358bf3` gave the page a read-twice pass, from a read-through that marked each place a reader had to read twice. It reworked the nine marked places: it says what a run and `scmd` are, says what the index stage is, points Layer 8 to the module map, splits the second promise, writes "not a list or tuple" for "no list or tuple", says that `check_names` raises one error, explains the CHF IDs at first use, rewords the sentence on HTML builders, and names the lists that `own` keeps as given. That pass is not measured.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 2.50 → 3.00 of 6      | 47% → 57%                    | 6 → 0                   |
| 3 sealed  | 1.67 → 1.50 of 3      | 52% → 52%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                             | Grade, old → new | Key points, old → new |
| ---------------------------------------------------- | ---------------- | --------------------- |
| Open 1: what `config` does in a build                | 1.5 → 1.5        | 67% → 75%             |
| Open 2: the rows, and which are checked late         | 0.0 → 1.5        | 0% → 50%              |
| Open 3: an unknown or removed `matlab_*` name        | 1.5 → 1.5        | 58% → 42%             |
| Open 4: when a bad value stops the run               | 1.5 → 1.5        | 58% → 75%             |
| Open 5: the checks stricter than a user expects      | 1.5 → 1.5        | 25% → 25%             |
| Open 6: the project root and the refused settings    | 1.5 → 1.5        | 75% → 75%             |
| Sealed 1: a file type's `Setting`, and a taken name  | 1.5 → 1.5        | 67% → 67%             |
| Sealed 2: a new core value for HTML builds           | 1.5 → 1.5        | 33% → 33%             |
| Sealed 3: a tool that reads `conf.py` without Sphinx | 2.0 → 1.5        | 56% → 56%             |

- **Changed** (every reader of one page above every reader of the other): open question 2, for the better, by the grade (wrong → partial for all three readers) and by the key-point share. No question changed for the worse.
- **Open question 2** asks which rows the table holds and which are checked at `builder-inited`. All three readers of the old page said the `matlab_apidoc_*` and `matlab_api_check_*` rows are in the table now and checked late. One wrote: "Checked late, at `builder-inited`, are `matlab_stable_urls`, `matlab_apidoc_output_dir` and the six `matlab_api_check_*` rows." Each quoted the old page's sentence that says so. Those rows come with PR 13 and PR 15; today only `matlab_stable_urls` is checked late. The new page marks the tool rows with their PR, and every new reader said that only `matlab_stable_urls` is checked late. No reader on either page listed all 15 rows or the rules of `runs_of`.
- **Open question 3** fell from 58% to 42% of key points, though not for every reader. The new readers gave the `ConfigError`, and two added that a removed name is not registered with Sphinx. But none gave the order of the error (unknown names first, sorted, in one error, with the closing sentence) or the `-D` wording, which two old readers gave. Two of the new readers quoted the short form in Purpose: "A `matlab_*` name that is no row is a `ConfigError` in every run, whatever its value." Both pages hold the details in the Errors table. The short form is not wrong, so the page was not changed for it.
- **Open question 5** stayed at 25% for all six readers. Each gave the exact-type rule of a `bool` row and nothing else: not `matlab_auto_link` and `matlab_version`, not `matlab_src_encoding`, and not the pattern checks. Both pages give them in the tables of rows and of errors.
- **Sealed question 3** fell from 2.0 to 1.5 because one old reader was right; no new reader was. It is not a change by the skill's rule, and the key-point share did not move.
- **Contradicted key points:** six on the old page, all on open question 2: key points (b) and (d) by 3 of 3 readers. None on the new page.

Side information: the mean words read on the open questions were 1481 → 1171, of a page of 3861 → 4590 words of prose as the skill's `words_read.py` counts them. The new page is longer, but its Purpose now answers questions 1, 3 and 4 in short form, so readers stopped sooner: on question 4 at word 213 on average, against 1589. Words read were not counted for the sealed answers. Every open answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 209 rules, names and numbers of the old page: 207 kept, 2 moved, none deleted and none lost. The two moved are remarks on `big-update`, now under `## Comments` of the [ticket](../../../issues/02-pr-01-foundation.md). Every pointer resolves, and the row tables are identical cell for cell.

It found four faults of wording in the draft, all fixed before the readers saw the page:

- One contradiction. "Each bad value gets one message, never two" is false for a row checked at `builder-inited` when Sphinx's own type check warns first: `matlab_stable_urls = "yes"` in an HTML build gives Sphinx's warning and then the `ConfigError`. The sentence is now scoped to this module's messages.
- Three imprecisions: the second promise of Purpose dropped "in a build", Purpose said that `config-inited` checks the values every build uses where it checks every row not tied to a builder, and the scenario CH-APIDOC-07 had no PR mark.

The rewrite also corrected the old page where it did not match the code, each checked against the code, the tests or a run: the sixth pattern error "must end with its closing double quote", the sidecar error for a root that reaches the Sphinx source folder through a link, the `KeyError` of `bad_value`, a name that starts with `matlab` but not `matlab_`, the first bad value in table order, the hint for `matlab_srcdir`, the builder table of `runs_of`, and the `matlab_stable_urls` examples. Outside the page, the docstring of `config.py` still said that the table has the tools' rows; `3c598be` fixed it.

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
- The audit and its fixes came before the snapshot of the new page, so the measured page is the final one of the rewrite.
