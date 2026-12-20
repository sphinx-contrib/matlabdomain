# Evaluation of the rewrite of `sphinxcontrib/matlab/external.md` (PR 12)

Reader: a maintainer who knows Sphinx and Python but not this module. Five open questions (`questions.md`) and three sealed questions, written by a fresh agent and read here only after the page was final. Six open questions were written; three rounds of approval by fresh agents fixed Q4 (c) (a quiet lookup still gets the chooser link), the sources of Q1 (Sphinx's priorities 9 and 500), Q3 (c) (`:mat:obj:` reaches step 4 too) and Q6 (b) (intersphinx's own lookup before its warning). The question on what a link shows was not approved in the third round (its key point said that a folder's shown name is `-`, where the only folder of a namespace has the namespace's name) and is left out, so five open questions were measured. After the review fixes, Q4 (c) was corrected to the folder hint before the grading. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**No clear change.** Every answer to the open questions was partial on both pages, so the grade could not tell the pages apart; the key-point share is the finer number, and it went from 47% to 42%, with no question changed for every reader. On the sealed questions the mean grade went from 0.83 to 1.17 of 3, a ninth of the maximum ((7/6 - 5/6) / 3 = 1/9), and the key-point share from 48% to 56%.

|                                 | Old                       | New                       |
| ------------------------------- | ------------------------- | ------------------------- |
| Open, mean grade (of 5)         | 2.50                      | 2.50                      |
| Open, per question (of 3)       | 1.5, 1.5, 1.5, 1.5, 1.5   | 1.5, 1.5, 1.5, 1.5, 1.5   |
| Open, key points stated         | 47% (44, 56, 67, 33, 33)  | 42% (33, 56, 56, 33, 33)  |
| Open, key points contradicted   | 0                         | 0                         |
| Sealed, mean grade (of 3)       | 0.83                      | 1.17                      |
| Sealed, per question (of 3)     | 1.5, 0.5, 0.5             | 1.5, 1.5, 0.5             |
| Sealed, key points stated       | 48% (67, 11, 67)          | 56% (67, 44, 56)          |
| Sealed, key points contradicted | Q3 (a), by 2 of 3 readers | Q3 (a), by 2 of 3 readers |
| Length, words                   | 2,539                     | 2,914                     |
| Mean words read, open questions | 1,006                     | 1,030                     |

The new page is longer: it opens Public interface with a table of the three things Sphinx calls, gives the two callers and `keep_quiet` their own subsection before the details, and took in the fixes of the code review (a folder link shows the role's text, the hint for folders of another project, quoted names in `keep_quiet`, the suffix form after a prefix) and of the audit.

## Where the page misled its readers

Sealed Q3 (a), on both pages, by two of three readers each: the address of an inventory mapped to a local folder. The readers took "taken from the folder of the page" to give `../lib/mat/ref/...` on the page `a/b/page`, where the module puts one `../` in front for each `/` of the page's name (`../../../lib/...`). A person could read it the same way, so after the grading the page says how the address is made, with that example. The fix is not measured.

## What regressed

- Open Q1 (what `resolvers()` returns, its wiring and its state): 44% → 33%. One old reader stated (a), that `role_resolver` runs at priority 8 before intersphinx's own resolver at 9; no new reader did, though the new page gives both numbers in its first table. No reader of either page stated (c): that a table is made again when intersphinx holds another inventory under the name, and that nothing is kept in a module-level variable or the environment; both pages say it, in Public interface and in Invariants.
- Open Q3 (which inventories, with what context): 67% → 56%. One new reader left out (b), that the context has the role only and that `.area` is not looked up, which the new page gives in step 1 of the lookup.

## Audit

142 items of the old page: 135 kept, 5 moved verbatim to the ticket's `## Comments` (the history of `big-update`), 2 deleted on purpose because the review fixes changed the code (d7350c9): the plain `resolution.advice` for folders of a namespace that the other project does not describe, and "a folder's shown name is `-`". None lost. One contradiction fixed: the reason given for a folder link said that a local link shows the folder's path, where it shows the role's text. Seven imprecisions fixed: Purpose named the chooser page without its two conditions; Public interface said both callers make a link; `keep_quiet`'s row left out `matlab_external_names`; `role_resolver`'s row said it replaces every node; the outcome row for several candidates pointed "below" for the folder hint; "only where this section says so" narrowed the old "only in what is said above"; the hint text was given without its condition. One pointer outside the page is stale and left as it is: the frozen questions of PR 1's rewrite of `output_names` cite lines 66 and 123 of the old page.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The page was measured after the fixes of the code review and of the audit; the sentence on local addresses changed after the grading.

Tests and linters pass on the final page.

## Changed after the measurement

In round 1 of the agent review, two key points stopped being true, and are corrected in `questions.md`; `questions.sha256` is the hash of the corrected file. Q2 (a): a chooser item is told by its address as the other project's `objects.inv` holds it, which starts with `mat/name/`, so where that project is deployed changes nothing (e392bf5). Q3 (c): the one public folder of a namespace is found by the text as `resolution` cleans it, so `q()` and `"q"` find it too (1d043b4).

The round also changed the page: the target URI (e392bf5), the opt-out of `intersphinx_disabled_reftypes` as step 3 of the lookup (ad5e65d), and the folder step, now step 5 (1d043b4). The readers' answers of the measurement were not kept, so the corrected key points were not graded again, and the page as it is now was not measured.

In round 2, step 3 changed: `intersphinx_disabled_reftypes` leaves out the inventory's items of a type, and no longer narrows what the role accepts (db8988a). No key point names the setting, so none changed.
