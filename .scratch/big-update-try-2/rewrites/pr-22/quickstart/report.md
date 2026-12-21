# Evaluation report: docs/user-guide/quickstart.rst (label: quickstart)

Date: 2026-12-21. Skill: `.agents/skills/doc-rewrite-eval`, steps 1 (freeze) to 7.
Reader: a MATLAB developer with a project and no documentation yet; knows MATLAB, little Python,
little Sphinx. Models: sealed writer Opus, readers Haiku, audit Opus, graders Sonnet. 6 open
questions (frozen, `questions.sha256`), 3 sealed questions. Blind seed `2026-12-21`.

## Verdict

**Better** on the open questions: mean grade 2.17 → 4.00 of 6 (difference 1.83, above the 0.6
threshold). Three questions changed for the better by both measures (Q4, Q5, Q6).

**No change on the sealed questions**: 0.00 → 0.00 of 3, 0% → 0% of key points, on both pages.
By the skill's rule, the open questions improved and the sealed ones did not, so the page was
fitted to its questions. In detail: none of the three sealed questions (how answers map into
`conf.py` and `make apidoc`; warnings and duplicate names after a run; whether anything goes over
the network) is answered by either page beyond the exit code, so the sealed test measured topics
both pages leave out, not a loss.

## Open questions (6, max 6)

| Page | Mean grade | Per reader      | Key-point share | Contradicted |
| ---- | ---------- | --------------- | --------------- | ------------ |
| old  | 2.17       | 2.5, 2.0, 2.0   | 42%             | 0            |
| new  | 4.00       | 4.0, 4.0, 4.0   | 78%             | 0            |

Per question, sum of 3 readers (max 3) and key-point share:

| Q  | Topic                         | old grade | new grade | old % | new % | Changed            |
| -- | ----------------------------- | --------- | --------- | ----- | ----- | ------------------ |
| Q1 | what to run, options          | 1.5       | 1.5       | 56    | 67    | no                 |
| Q2 | what it asks, what it finds   | 1.5       | 1.5       | 42    | 58    | no                 |
| Q3 | files written, also outside   | 2.0       | 1.5       | 78    | 67    | no (see below)     |
| Q4 | build and look at the result  | 0.0       | 1.5       | 0     | 75    | better, both       |
| Q5 | next steps, code changes      | 0.0       | 3.0       | 0     | 100   | better, both       |
| Q6 | overwrite, damage, refusals   | 1.5       | 3.0       | 75    | 100   | better, both       |

Per-reader grades: old r1 `p p r w w p`, r2 `p p p w w p`, r3 `p p p w w p`; new r1–r3 all
`p p p p r r`.

Still missing on the new page's answers: Q1 (c) (the saved file's default path, `-a` reads it
back) in all three; Q2 (a) or (d) in some; Q3 (c) (the printed commands or `pip install` lines
when `uv add` does not run) in all three; Q4 (b) (the `make clean html SPHINXOPTS="-n"` build),
which the page gives under "Next steps", not under "Build and look at the result".

## Sealed questions (3, max 3)

| Page | Mean grade | Key-point share | Contradicted | not_on_page |
| ---- | ---------- | --------------- | ------------ | ----------- |
| old  | 0.00       | 0%              | 0            | 3 of 9      |
| new  | 0.00       | 0%              | 0            | 3 of 9      |

Every answer was wrong on both pages (per question 0, 0, 0). Readers of both pages said the run
did not fail (exit code 0 with warnings), but not that warnings go to stderr and are counted in
the summary, nor what to do about duplicate names; no reader found anything about the network.

## Contradicted key points

None, on either page, open or sealed.

## Regressions

No question changed for the worse by grade or by key-point share. Q3 dropped from 2.0 to 1.5
and from 78% to 67% without meeting the "every reader" bar: one old reader stated Q3 (c) (old
page: "Elsewhere it prints what to run"); no new reader did, although the new page says
"Elsewhere it prints what to run instead: the ``uv`` commands in a uv project or with ``make``
set to ``uv``, else ``pip install`` lines." Readers stopped at the `uv add` sentence. No change
made: a person is not misled, and the sentence is in place.

## Length and words read

| Page | Words (words_read.py) | Mean words read, open | not_on_page, open | Mean words read, sealed |
| ---- | --------------------- | --------------------- | ----------------- | ----------------------- |
| old  | 944                   | 392                   | 4 of 18           | 763                     |
| new  | 1,863                 | 1,101                 | 0 of 18           | 1,656                   |

No `quote_not_found` anywhere. The new page is over the word guide (1,300–1,700): every section
earns its place for this reader (install, a worked session from a real run, build, next steps
are new). Most of the rise in words read comes from the page's order: build and next steps sit
after the reference material on what it writes and when it stops.

## Lost-facts audit (Opus)

81 items of the old page: 81 kept, 0 moved, 0 deleted on purpose, 0 lost. No modal changes, no
broken pointers. Fixed after the audit, before the final readers:

- Contradiction: the sample session shortened a prompt with `...`; now the exact prompt text.
- Contradiction: "The report ends with these steps" listed a step the report does not have
  ("Commit the docs folder"); now the report's step about committed API pages.
- Contradiction: the `make` default said "in a uv project"; the code takes `uv` whenever there
  is a `uv.lock` or a `[tool.uv]` table. Now said so (the old page had the same gap).
- Imprecision: `uv add` also needs `uv` found and no dry run; added.
- Imprecision: the theme is not a dependency when it comes with Sphinx; added.
- Imprecision: lock-and-sync also applies with `make` set to `uv`; added.
- Imprecision: the Windows form of the strict build was missing; added.
- Imprecision: the stops list lacked "`ROOT` is not a folder, or the docs folder is not inside
  it"; added.
- Imprecision: removing API pages that are no longer pages happens with or without `-f` (the old
  page put it under `-f` only); corrected in the text and the options table.
- Imprecision: `matlab.toml` takes precedence over `resources/project`, and startup and shutdown
  files are suggested for exclusion too; added. Help-headings and inventory rows made less
  absolute ("lists what to look at, such as").

Left as is: the stops list keeps its three main cases plus `ROOT`; rarer exit-2 stops
(`.gitmodules`, file-type errors) are covered by the exit-code paragraph's "a bad command line, a
bad answer or one of the stops above". The `pip install` paths of `install_lines` (a
`[dependency-groups]` table for pip 25.1+, `pip install -e` for an editable install) are summed
up as "`pip install` lines".

## Departures from the approved outline

The outline (`outline.md`) was written and not stopped on, as the brief asked. Departures:

- "What it never does, and when it stops" also took the `-f` paragraph (from the old options
  row) and lists the stops as bullets, as planned; added the `ROOT` stop after the audit.
- The page came out at 1,863 words, over the 1,300–1,700 guide.
- Section titles changed: "The questions" → "What it asks", "Without questions" → "Answering
  without questions". No inbound link uses a section anchor; file name kept.

## Checks

- Worked session and build steps checked on a toy project in the scratchpad: `scmd quickstart -n`
  and a real run in a git repository, then `make clean html SPHINXOPTS="-n"`, `make
  matlab-api-check` and `make apidoc-check` (exit 0) in a venv with the printed dependencies.
- `uv run sphinx-build -W --keep-going -n -b html docs <working folder>/html -d <working
  folder>/doctrees -q`: passes.
- `uvx pre-commit run --files docs/user-guide/quickstart.rst`: all hooks pass (doc8, rst checks,
  codespell, whitespace).
- Rendered HTML checked for list and code-block nesting in "Build and look at the result" and
  "Next steps" (text extract of the built page; the browser pane cannot open scratchpad files).
- Inbound links: `docs/index.rst`, `docs/CHANGES.rst`, `docs/user-guide/skills.rst` and
  `README.rst` use the file name only; no change needed.
- No mention of how 1.0 was built, PR numbers, decision numbers, issue IDs or `.scratch` links.

## Possible follow-ups (not measured)

The sealed questions point at three gaps a reader may hit after a first run: where the answers
land in `conf.py` (`matlab_src_exclude_patterns`, `matlab_apidoc_*`) and that `make apidoc`
follows it; that warnings go to stderr, are counted in the summary and leave the exit code at 0,
and what to do about duplicate names; and that nothing is sent over the network but by `uv add`.
These questions are used up; new sealed questions are needed to measure any such change.

## Files

- Page: `docs/user-guide/quickstart.rst` in the worktree.
- Working folder: `/tmp/claude-1000/s/390888882913/scratchpad/rewrite/quickstart/` (pages,
  answers, grader, grader-sealed, sealed, outline.md, this report).
- Copies: `.scratch/big-update-try-2/rewrites/pr-22/quickstart/` (questions.md,
  questions.sha256, report.md).
