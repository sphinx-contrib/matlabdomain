---
name: doc-rewrite-eval
description: Rewrite a long document for one reader and measure whether it got better, with frozen questions, fresh blind readers, a lost-facts audit and a blind grader. Use when a PR of the 1.0 series rewrites a module spec, or when the user asks to rewrite a document and measure it.
---

# Rewrite a document and measure it

The user names a document, its **reader** (who they are, what they already know) and any sources to read first (review comments, specs). The measurement is a **reader test**: fresh subagents that see only the page answer frozen questions, and a blind grader scores them. Run it on the old page as the baseline and on every page you want to compare.

The user may give their own models, word guide or file for moved material; theirs win. Defaults:

| Role                   | Model  | Effort  |
| ---------------------- | ------ | ------- |
| Sealed-question writer | Opus   | medium  |
| Readers                | Haiku  | default |
| Lost-facts audit       | Opus   | high    |
| Grader                 | Sonnet | medium  |

Keep a working folder in the scratchpad: `questions.md`, `pages/<label>/<file>` (one read-only snapshot per measured version), `answers/`, `sealed/` (sealed questions, grader keys; no grader is given a path in it). Run the commands below from that folder, with `SKILL` set to this skill's folder.

## Steps

### 1. Questions: stop for approval

Read the sources the user named, then write 10 questions this reader would ask of the document. For each, write key points (a), (b), (c) and the source file that settles each one. Take the key points from the specs and the code, never from the page, so a wrong page scores wrong. Format: [prompts/questions-template.md](prompts/questions-template.md).

Show the questions and stop. When the user approves, freeze them: `chmod a-w questions.md` and `sha256sum questions.md > questions.sha256`. Check the hash before every later reader or grader run.

Then launch one fresh subagent with [prompts/sealed-questions.md](prompts/sealed-questions.md). It writes 4 more questions to `sealed/questions.md` and replies only that it is done. You write the page knowing the 10 open questions, so the page can drift toward them; the **sealed questions** show whether it got better for a reader in general. Leave the file closed until step 6, and tell the user where it is and that you have not read it.

Done when: the open questions are frozen and `sealed/questions.md` exists, unread by you.

### 2. Baseline reader test

Snapshot the old page into `pages/old/`. Launch 3 fresh readers in parallel with [prompts/reader.md](prompts/reader.md), filling in `{READER}` (the reader from the request), `{N}` (how many questions), `{PAGE}` and `{QUESTIONS}` (questions only, no key points). Every later reader run uses this exact prompt; only the page changes, and the questions for the sealed run of step 6. Save each reply as `answers/old-r<N>.json`, then:

```bash
uv run --no-project python -I $SKILL/scripts/words_read.py pages/old/<file> answers/old-r1.json > answers/old-r1.words.json
```

**Words read** is the word offset of the end of the reader's quote. An answer without a place on the page counts as the whole page. Report separately how many were `not_on_page` (the reader found no answer) and `quote_not_found` (the reader misquoted).

Done when: 3 answer sets saved, each with 10 answers and its words-read file.

### 3. Outline: stop for approval

For each section of the current page, say **keep**, **move** (to which file) or **delete** (why). Give a word guide, as a range. Planning history, per-module detail and decision logs usually move to a notes file next to the specs, verbatim, so citations to them still resolve.

Show the outline and stop.

### 4. Rewrite

Write what the system does first. Main point first, short sentences, active voice, one name per concept. Keep diagrams, identifiers and must/should/may wording exactly. Put conditions in a list, and add a worked example where the idea is hard to picture. The word guide is for cutting material that belongs elsewhere: when every section earns its place and the page is still over, let it be over, and tell the user. Count words with the same counter every time.

Then fix inbound links: grep the repository for the old file name and every old section title, flag number and anchor, and update each reference. Apply the edits with a script that asserts each old string occurs the expected number of times, so a miss fails loudly.

Look at the page rendered where its reader will see it (GitHub, the built docs): diagrams, tables and links. A diagram can be right in the source and unreadable on the site.

Done when: every grep for an old name returns only intended hits, the rendered page has been looked at (or the report says why not), and the tests and linters pass.

### 5. Lost-facts audit

Launch one fresh subagent with [prompts/audit.md](prompts/audit.md). It lists every rule and decision of the old page and marks each **kept**, **moved** (where), **deleted on purpose** (why) or **lost**, and checks the new wording against the sources.

Fix every lost item and every contradiction on the page. Nothing may be lost. If the audit changed the page, any reader answers taken on the earlier version are void: snapshot the fixed page as a new label.

### 6. Reader test on the new page, then blind grading

Snapshot the final page into `pages/new/` and repeat step 2 with 3 **new** readers, the same model and the same prompt; save as `answers/new-r<N>.json`.

Blind and grade:

```bash
uv run --no-project python -I $SKILL/scripts/blind.py --answers answers --sets old-r1,old-r2,old-r3,new-r1,new-r2,new-r3 --seed <date> --out grader --key sealed/key.json
```

Give the grader only `questions.md` and `grader/grader-input.json`, with [prompts/grader.md](prompts/grader.md). It must not learn which set is which. Then unblind:

```bash
uv run --no-project python -I $SKILL/scripts/score.py grader/grades.json sealed/key.json --questions 10
```

`score.py` sums the per-question grades itself, because graders get their own totals wrong. It stops when a grade is missing: ask the same grader for the missing ones.

Now open `sealed/questions.md`, with the page final, and copy it to `grader-sealed/questions.md` for the grader. Run 3 new readers on each page with the sealed questions, saved as `answers/old-sealed-r<N>.json` and `answers/new-sealed-r<N>.json`, and grade these six sets in a blind grading of their own (`--out grader-sealed --key sealed/key-sealed.json`, `--questions 4`).

Done when: both gradings have a grade for every question of every set, and the per-page means are computed from them.

### 7. Report

Show the user:

- the mean grade per page on the open and on the sealed questions, and the per-question grades;
- a verdict: **better**, **worse** or **no clear change**. A difference in mean grade under a tenth of the maximum (1 point of 10) is no clear change. A question counts as changed only when all three readers moved the same way. When the open questions improved and the sealed ones did not, say that the page was fitted to its questions;
- the length and mean words read, as side information. They mostly show how long the page is and how early the answer comes, and a good worked example raises words read;
- what regressed, with the reader wording that caused it;
- the audit list in summary: counts per status, the lost items restored, the contradictions fixed;
- every departure from the approved outline;
- test and lint results;
- where the page and the evaluation report are.

Then ask the user to read the rendered page once, top to bottom, and mark every place they had to read twice. Their marks outrank the scores: the readers measure damage and lost answers, not whether the page is pleasant to read. The page is finished when those places are fixed.

Write the results into an evaluation report file the user can keep. Commit and push only when asked.

## Comparing later versions

When the user edits the page again and asks to rerun, snapshot it as a new label, run 3 fresh readers, and grade them together with the old page's answer sets in one new blind grading. The same answers can score half a point apart in two gradings, so compare pages only within one grading, and say so in the report. A fix that is not rerun is not measured: say that too.

Change the page for a regression only when a person would be misled too, not to win back a grade. Sealed questions are used up once you have read them and edited the page: have new ones written before the next comparison.

## Gotchas

- Readers read the page in one call, so words read is a proxy: how far into the page the answer sits.
- Readers who reach a worked example tend to answer from it and skip a nearby rule; put the rule inside the example if a person would miss it too.
- A table row that names one path ("Is kept in: Sphinx's log") reads as the only path; state the general rule in a sentence before the table.
- A tool run inside the repo may create files such as `uv.lock`; remove what you created before committing.
