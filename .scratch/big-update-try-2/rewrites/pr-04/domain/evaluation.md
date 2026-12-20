# The rewrite of `domain.md`, measured

The spec of `domain` was rewritten in PR 4 as [spec-rewrite.md](../../../spec-rewrite.md) says, with the skill `doc-rewrite-eval`, on 2026-12-19. This is its evaluation report.

**Verdict: no clear change.** The mean grade on the open questions moved by less than a tenth of the maximum, and on the sealed questions it did not move. No question changed for every reader, either way, by the grade or by the key-point share.

## The pages

- **Old:** the spec at commit `2130923`, as the design wrote it, with what the code of this PR had shown it lacked. 6094 words, as `wc -w` counts them.
- **New:** the spec at commit `50af268`. 6569 words.

Between the audit and the new readers, the review fix `99d7475` changed three sentences of both pages alike (a name with an extension is a path; `process_doc` notes the links; a member's content keeps its class), so the two pages measured differ by the rewrite alone.

## The numbers

Three readers a page for each set of questions, and one blind grading for each set. A grade is 1 for right, 0.5 for partial and 0 for wrong.

| Questions | Mean grade, old → new | Key points stated, old → new | Key points contradicted |
| --------- | --------------------- | ---------------------------- | ----------------------- |
| 6 open    | 2.67 → 2.50 of 6      | 38% → 33%                    | 0 → 0                   |
| 3 sealed  | 1.17 → 1.17 of 3      | 44% → 33%                    | 0 → 0                   |

For each question, the sum of the three readers' grades (3 is the most) and the key-point share:

| Question                                            | Grade, old → new | Key points, old → new |
| --------------------------------------------------- | ---------------- | --------------------- |
| Open 1: what is stored, for how long, the version   | 2.0 → 1.5        | 83% → 75%             |
| Open 2: what a hand-written directive describes     | 0.5 → 0.0        | 8% → 0%               |
| Open 3: what a role becomes                         | 1.5 → 1.5        | 25% → 25%             |
| Open 4: the text of a role and its `()`             | 1.5 → 1.5        | 33% → 25%             |
| Open 5: where a text stands                         | 1.0 → 1.5        | 25% → 33%             |
| Open 6: the events and `-j`                         | 1.5 → 1.5        | 50% → 42%             |
| Sealed 1: what a module above calls, and from when  | 0.5 → 0.0        | 22% → 0%              |
| Sealed 2: a documenter's directives and a duplicate | 1.5 → 2.0        | 67% → 56%             |
| Sealed 3: a new object type and its words           | 1.5 → 1.5        | 44% → 44%             |

- **Changed** (every reader of one page above every reader of the other): no question, by the grade or by the key-point share. The small falls come from one old reader (open set `old-r1`) who scored above every other reader of both pages on four questions.
- **Nearly every answer is partial on both pages**, with four key points to an open question, so the grade could not tell the pages apart; the key-point share is the finer number, and it too moved within one reader's spread.
- **Open question 2** has almost no key point stated on either page. The readers of both pages gave the three steps in order and when the directive describes nothing, in the page's words; the grader held each key point to its whole wording (the owner's separator, `note_lookup`, the quoted name), which no reader repeated in full. A person is not misled here: the new page has the steps as a numbered list and a worked example.
- **Sealed question 1** fell to 0 on the new page although the new readers name `of(env)`, its five fields, that it is valid from `builder-inited` in a worker too, and that `records` is noted into and never replaced. The grader held (b) to the error message and (c) to "the very objects stored in `env.domaindata`", which both pages give in other sections. The page was not changed to win the grade back.
- **No key point was contradicted** on either page.

Side information: the mean words read were 2296 → 2716 on the open questions and 999 → 1327 on the sealed ones; the new page is longer by its list of promises, the table of what is stored where and the worked example. Every answer quoted a place that is on its page.

## The lost-facts audit

A fresh session listed 261 rules, names and numbers of the old page: 255 kept, 6 moved, none deleted and none lost. The six moved are remarks on `big-update` and on the signed-off outline, now under `## Comments` of the [ticket](../../../issues/05-pr-04-domain.md); five other such remarks went into the Status column of the Scenarios table, which may keep them.

It found faults of wording in the draft, all fixed before the new readers saw the page:

- Three contradictions. Purpose promised a directive for every object type, where only a type with an object class gets one. Step 2 of "The object" kept "unless `:reference:` gives another" after the new "the first of these that applies" made step 1 take every `:reference:`. The signature of `excluded_target` takes `Domain | None`, as the code does, which the ticket now says.
- Six imprecisions: which directives look a name up, "at its end" for `env-updated`, "around each build" for a callback that runs for each missing reference, "while pickled" for data that is also merged from workers, a purpose given to `const` and `enum` that no source states, and "before" in the example of the current folder.
- Two changes of strength: "All of these must hold" is "It is true when all of these hold" again, and the first promise is no stronger than the body.
- One pointer: "the helpers of the last section" names "For the modules above".
- In both pages, a row of the warnings table had no location and did not name every case of its text; both are fixed.

## The questions

- The six open questions, with their key points and sources, are in [questions.md](questions.md), frozen with [questions.sha256](questions.sha256) before any reader ran.
- A fresh session approved them in the second round. Round 1 refused open question 4 only: its key points (a) and (b) did not say that an explicit text gets no `()` and that a quoted target is shown without its quotes. No question was frozen without approval.
- The three sealed questions were written by a fresh session and stayed unread until the page was final. They are the three named in the table above; they are used up now.

## Found in the agent review

The first review of #386 found that key point (d) of open question 2 leaves out a case: a name that ends in an extension of the file types (`other.m`) is a path and has no MATLAB name, as the code, the ticket and both measured pages say. The questions were frozen before the review fix `99d7475` added that rule to the code and to both pages.

`questions.md` stays as it was frozen, with its hash: it is the record of what the readers and the grader had. The fault does not change the verdict. Both pages state the rule in the same words, so the old and the new readers were held to the same key point; the grader marked no key point contradicted on either page, so no answer lost a grade for stating the rule; and open question 2 has 8% → 0% of its key points stated, below the spread of one reader. A later rewrite of `domain.md` writes (d) with the case.
