---
name: doc-rewrite-eval
description: Rewrite a long document for one reader and measure whether it got better, with frozen questions, fresh blind readers, a lost-facts audit and a blind grader. Use when a PR of the 1.0 series rewrites a module spec, or when the user asks to rewrite a document and measure it.
---

# Rewrite a document and measure it

The user names a document, its **reader** (who they are, what they already know) and any sources to read first (review comments, specs). The measurement is a **reader test**: fresh subagents that see only the page answer frozen questions, and a blind grader scores them. Run it on the old page as the baseline and on every page you want to compare.

The user may give their own models, numbers of questions, word guide or file for moved material; theirs win. The default numbers are 10 open questions and 4 sealed questions (step 1). The default models:

| Role                   | Model  | Effort  |
| ---------------------- | ------ | ------- |
| Sealed-question writer | Opus   | medium  |
| Readers                | Haiku  | default |
| Lost-facts audit       | Opus   | high    |
| Grader                 | Sonnet | medium  |

Keep a working folder in the scratchpad: `questions.md`, `pages/<label>/<file>` (one read-only snapshot per measured version), `answers/` (each reader writes its answers there), `grader/` and `grader-sealed/` (one folder per blind grading: the blinded answers and the grader's two files), `sealed/` (sealed questions, grader keys; no grader is given a path in it). Run the commands below from that folder, with `SKILL` set to this skill's folder. In a prompt, give each path in full: a subagent may start in another folder.

## Steps

### 1. Questions: stop for approval

Read the sources the user named, then write the **open questions**, 10 by default: the questions this reader would ask of the document. For each, write key points (a), (b), (c) and the source file that settles each one. Take the key points from the specs and the code, never from the page, so a wrong page scores wrong. Format: [prompts/questions-template.md](prompts/questions-template.md).

Show the questions and stop. When the user approves, check that `score.py` can read the key points, then freeze the questions:

```bash
uv run --no-project python -I $SKILL/scripts/score.py --questions 10 --questions-file questions.md
chmod a-w questions.md
sha256sum questions.md > questions.sha256
```

The first command prints how many key points it found for each question. Compare that with what you wrote, and fix the layout of the file if it differs or the command stops. Check the hash before every later reader or grader run.

Then launch one fresh subagent with [prompts/sealed-questions.md](prompts/sealed-questions.md), with `{N}` set to the number of sealed questions. It writes that many more questions to `sealed/questions.md` and replies only that it is done. You write the page knowing the open questions, so the page can drift toward them; the **sealed questions** show whether it got better for a reader in general. Run the same check on `sealed/questions.md`, with the number of sealed questions: it prints only the numbers of key points, so the file stays unread. If it stops, ask the same subagent to correct the file. Leave the file closed until step 6, and tell the user where it is and that you have not read it.

Done when: the open questions are frozen, `sealed/questions.md` exists, unread by you, and both files pass the check.

### 2. Baseline reader test

Snapshot the old page into `pages/old/`. Launch 3 fresh readers in parallel with [prompts/reader.md](prompts/reader.md), filling in `{READER}` (the reader from the request), `{N}` (how many questions), `{PAGE}`, `{QUESTIONS}` (questions only, no key points) and `{OUT}` (`answers/old-r<N>.json`, one file per reader). Every later reader run uses this exact prompt; only the filled-in values change: the page and the answer file, and the questions for the sealed run of step 6.

Each reader writes its answers to its file and replies only "done". Check that each file is there and is valid JSON with one answer per question. If one is not, ask the same reader to write it again; do not repair it yourself. Then:

```bash
uv run --no-project python -I $SKILL/scripts/words_read.py pages/old/<file> answers/old-r1.json > answers/old-r1.words.json
```

**Words read** is the word offset of the end of the reader's quote. An answer without a place on the page counts as the whole page. Report separately how many were `not_on_page` (the reader found no answer) and `quote_not_found` (the reader misquoted).

Done when: 3 answer files are there, each valid JSON with one answer per question, and each has its words-read file.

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

Snapshot the final page into `pages/new/` and repeat step 2 with 3 **new** readers, the same model and the same prompt, with `{OUT}` set to `answers/new-r<N>.json`.

Blind and grade:

```bash
uv run --no-project python -I $SKILL/scripts/blind.py --answers answers --sets old-r1,old-r2,old-r3,new-r1,new-r2,new-r3 --seed <date> --out grader --key sealed/key.json
```

Give the grader only `questions.md` and `grader/grader-input.json`, with [prompts/grader.md](prompts/grader.md), and fill in `{OUT_DIR}` with `grader`. It must not learn which set is which. For each answer it sorts the key points of the question into stated, missing and contradicted, and gives a **grade** that follows from them: right, partial or wrong. It writes `grader/keypoints.json` and `grader/grades.json`, and replies only "done". Then unblind:

```bash
uv run --no-project python -I $SKILL/scripts/score.py grader/grades.json sealed/key.json --questions 10 --keypoints grader/keypoints.json --questions-file questions.md --compare old,new
```

Give `--questions` the number of questions in the grading; 10 is the default for the open questions. Give `--questions-file` the file that the grader read: the script takes the key points of each question from it.

`score.py` sums the per-question grades itself, because graders get their own totals wrong. With `--keypoints` it also prints the **key-point share** of each page. For one question, that is the key points stated out of all key points of the question, averaged over the page's readers. For the page, it is the mean of its questions. Each key point that a reader contradicted is listed below it, for example:

```text
key points, old: 47% stated, 3 contradicted
  per question, % stated: [67, 0, 58, 58, 25, 75]
  contradicted: Q2 (b) by 3 of 3 readers
```

With `--compare old,new` it lists the questions that **changed**, once by the grade and once by the key-point share: those where every reader of one page scored above every reader of the other. It lists them only for pages with at least 3 readers each.

The script stops when a grade or a key-point entry is missing, when a key point is in two lists, or when an entry does not name exactly the key points that the questions file gives its question: ask the same grader for a corrected file. It prints a note, and does not stop, where a grade and its three lists disagree under the grader's rules: ask the same grader to settle each note in both of its files, then run the script again. A note names the set beside its label: give the grader only the label and the question.

Now open `sealed/questions.md`, with the page final, and copy it to `grader-sealed/questions.md` for the grader. `score.py` wants the questions numbered from 1: if the sealed questions are numbered otherwise, renumber them in the copy for the grader and in what the readers get. Run 3 new readers on each page with the sealed questions, writing to `answers/old-sealed-r<N>.json` and `answers/new-sealed-r<N>.json`. Grade these six sets in a blind grading of their own, as above, with `grader-sealed` in place of `grader`, `sealed/key-sealed.json` in place of `sealed/key.json`, `--questions 4` (the default number of sealed questions), `--questions-file grader-sealed/questions.md` and `--compare old-sealed,new-sealed`. Use the same seed: `blind.py` mixes the set names and the answers into it, so no two gradings get the same shuffle.

Done when: both gradings have a grade and a key-point entry for every question of every set, `score.py` prints no note, and the per-page means and key-point shares are computed from them.

### 7. Report

Show the user:

- the mean grade per page on the open and on the sealed questions, and the per-question grades;
- beside them, the key-point share per page and per question, on the open and on the sealed questions;
- a verdict: **better**, **worse** or **no clear change**. It comes from the mean grade on the open questions; the key-point share does not change it. A difference in mean grade under a tenth of the maximum (1 point of 10) is no clear change. A question counts as changed only when all three readers moved the same way: every reader of one page scored above every reader of the other, as `score.py --compare` lists it. Chance alone gives that for at most one question in ten, so a single changed question among 10 is weak evidence. When the open questions improved and the sealed ones did not, say that the page was fitted to its questions. When nearly every answer is partial on both pages, say that the grade could not tell the pages apart and that the key-point share is the finer number;
- every contradicted key point, as a place where the page misleads its readers, with the reader wording;
- the length and mean words read, as side information. They mostly show how long the page is and how early the answer comes, and a good worked example raises words read;
- what regressed, with the reader wording that caused it: each question that changed for the worse, by the grade or by the key-point share. When the two disagree on a question, report both;
- the audit list in summary: counts per status, the lost items restored, the contradictions fixed;
- every departure from the approved outline;
- test and lint results;
- where the page and the evaluation report are.

Then ask the user to read the rendered page once, top to bottom, and mark every place they had to read twice. Their marks outrank the scores: the readers measure damage and lost answers, not whether the page is pleasant to read. The page is finished when those places are fixed.

Write the results into an evaluation report file the user can keep. Commit and push only when asked.

## Comparing later versions

When the user edits the page again and asks to rerun, snapshot it as a new label, run 3 fresh readers, and grade them together with the old page's answer sets in one new blind grading. Give each grading a folder and a key file of its own, such as `grader-2` and `sealed/key-2.json`: `blind.py` will not replace the key of another grading. The same answers can score half a point apart in two gradings, so compare pages only within one grading, and say so in the report. A fix that is not rerun is not measured: say that too.

Change the page for a regression only when a person would be misled too, not to win back a grade. Sealed questions are used up once you have read them and edited the page: have new ones written before the next comparison.

## Checking reader effort

This check is an option, not part of a normal run. Use it when the user asks whether reader effort matters.

The default reader is weak and hurried on purpose. A reader at high effort pieces the answer together from scattered places, and so hides the damage the test is meant to catch.

Rerun the open questions of one document once with Haiku at high effort: 3 readers on each page, writing to `answers/old-high-r<N>.json` and `answers/new-high-r<N>.json`. Grade them together with the default-effort sets in one new blind grading of 12 sets, because pages compare only within one grading. `score.py` takes the page of a set as everything before the last `-r`, so `old-high-r2` is a set of page `old-high`, and the output has four pages. Give `--compare` twice: `--compare old,new --compare old-high,new-high`.

Report both gaps: the mean grade of the new page minus that of the old page, at each effort. The gaps are the same when they differ by under a tenth of the maximum, as for the verdict. Then effort does not matter and the default stays. If they are not the same, say so and keep the default until the user decides.

## Gotchas

- Readers read the page in one call, so words read is a proxy: how far into the page the answer sits.
- Detailed key points, three or four to a question, put nearly every answer at partial on both pages. Then the key-point share is what tells the pages apart.
- Readers who reach a worked example tend to answer from it and skip a nearby rule; put the rule inside the example if a person would miss it too.
- A table row that names one path ("Is kept in: Sphinx's log") reads as the only path; state the general rule in a sentence before the table.
- A tool run inside the repo may create files such as `uv.lock`; remove what you created before committing.
