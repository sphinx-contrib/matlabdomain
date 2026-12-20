# Evaluation of the rewrite of `sphinxcontrib/matlab/apidoc/pages.md` (PR 13)

Reader: a maintainer who knows Sphinx and Python but not this module. Five open questions (`questions.md`) and three sealed questions, written by a fresh agent and read here only after the page was final. Six open questions were written; three rounds of approval by fresh agents fixed Q2 (c) (the module names `FOLDER`, `NAMESPACE` and `SIDECAR`, but no object type of a file) and the sources of Q6. The question on the errors and warnings was not approved in the third round (its key point (c) said that the command reports the index's warning as it is, which only the spec of `apidoc.command` says) and is left out, so five open questions were measured. Q4 (c) still has the collision warning. Readers: Haiku, three for each page and each set of questions. Audit: Opus. Grader: Sonnet, blind, one grading for the open and one for the sealed questions.

## Verdict

**No clear change.** The mean grade on the open questions went from 2.83 to 3.00 of 5, a thirtieth of the maximum, and the key-point share from 64% to 71%, with no question changed for every reader. On the sealed questions the mean grade went from 1.67 to 2.00 of 3, a ninth of the maximum, and the key-point share stayed at 70%.

The fractions: `uv run --no-project python -c "from fractions import Fraction as F; print((F(9, 3) - F(17, 6)) / 5, (F(2) - F(5, 3)) / 3)"` prints `1/30 1/9` (the sums of the three readers' grades are 8.5 and 9.0 on the open questions, 5.0 and 6.0 on the sealed ones).

|                                 | Old                       | New                      |
| ------------------------------- | ------------------------- | ------------------------ |
| Open, mean grade (of 5)         | 2.83                      | 3.00                     |
| Open, per question (of 3)       | 2.0, 3.0, 1.5, 0.5, 1.5   | 2.5, 2.5, 1.5, 1.0, 1.5  |
| Open, key points stated         | 64% (78, 100, 67, 11, 67) | 71% (89, 89, 67, 44, 67) |
| Open, key points contradicted   | Q4 (b), by 1 of 3 readers | 0                        |
| Sealed, mean grade (of 3)       | 1.67                      | 2.00                     |
| Sealed, per question (of 3)     | 2.0, 1.5, 1.5             | 3.0, 1.5, 1.5            |
| Sealed, key points stated       | 70% (78, 67, 67)          | 70% (100, 44, 67)        |
| Sealed, key points contradicted | 0                         | 0                        |
| Length, words                   | 3,405                     | 3,629                    |
| Mean words read, open questions | 1,005                     | 1,211                    |

The new page opens with what the module promises and who calls it, and gives one worked example: a project of six files and the pages of both groupings. The history of `big-update` moved to the ticket.

## Where the page misled its readers

Open Q4 (b), on the old page, by one of three readers: how the root page's name and a group's are kept apart. The reader wrote that a toc file that would clash with a group name gets a `-number` suffix; the group's page is escaped (`~67lobal`), and `-<n>` names the pages of a split group. No reader of the new page contradicted it.

## What regressed

- Open Q2 (which files are listed): 100% → 89%. One new reader left out (c), that the module names no object type of a file, so a file type's own object type with a section is listed; the new page gives it in "Which files are listed" as the old one did.
- Sealed Q2 (folder grouping of `a/` with `README.md`, `readme.rst` and `guide.md`): 67% → 44%. Two new readers left out that `readme.rst` and `guide.md` are items of `a/index`, each with a page of its own and a `docname` relative to it. One of them doubted that `.rst` was a sidecar suffix, since the worked example says "with the sidecar suffix `.md`". A person could doubt it too, but the question names the files as sidecar docs, so the page is left as it is.

## Audit

167 items of the old page: 160 kept, 7 moved verbatim to the ticket's `## Comments` (the history of `big-update`), none lost. Fixed on the page: one contradiction of the new text (its promise said every sidecar doc is on exactly one page, where one that is no README has a page of its own besides), and imprecisions of the new text: the promise without the file types, the grouping sentence without "that has a listed file or a sidecar doc", the global namespace, the class folders and the ranged pages, `quickstart.command` takes `GROUPS` too, the example's order (the groups', where `PageModel.pages` is sorted by name), and the three points about the warnings without a lead-in. The contract "apidoc: the command over the page model" is named before it exists; the page now says it arrives with `apidoc.command` in PR 14.

## Departures

The six sections are fixed (decision 14), so there was no outline stop. The page was measured after the fixes of the audit.

Tests and linters pass on the final page.
