# 28: PR 50: The skill `writing-help-text`

**What to build:** A second shipped skill, `sphinxcontrib/matlab/skills/writing-help-text/`, that writes the **help text** of a project's MATLAB files to a **writing-help-text style guide**. A **writing-help-text director** splits the project into batches and gives each one to a **writing-help-text worker**. The workers change comments only. Along the way they record **writing-help-text code issues**, **writing-help-text help-text issues** and **writing-help-text inconsistencies** in three lists for the maintainer. Last, the director brings a strict build to no warning. The skill is the step after `setting-up-a-project`: that skill writes the Sphinx source folder, and this one fills in the help text.

Blocked by: 26 (PR 48), [the ticket of the argument sections](26-pr-48-argument-sections.md), matlabdomain's own parser of `Inputs`, `Name-Value Arguments` and `Outputs`. The style guide and its examples are written for that parser. It comes after [the `arguments` blocks](27-pr-49-arguments-blocks.md), whose command `scmd argument-sections` it runs. It is the first of the two PRs of the skills ([map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md)); [`migrating-from-0x`](29-pr-51-migrating-from-0x-skill.md) comes after it and hands over to it. Tickets 12 (PR 34, the quickstart this skill builds on) and 16 (PR 38, the kinds of object and namespaces in "See also" that the examples show) are done.

In the stack it follows PR 49, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-50-writing-help-text`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Entries of the inventory:** none. Decided by the maintainer on 2026-12-30, in a grilling session; every decision below is the maintainer's.

**Modules and their specs:** none of the package's modules changes. The PR also changes `skills/setting-up-a-project/SKILL.md` (below). The skill folder is package data, which `pyproject.toml` already ships (`"*/**/*"`), and `scmd skills` finds it by its folder: `skills.command` holds no list of skills.

## What the skill is

- A shipped skill, installed with `scmd skills install`, for any coding agent: it names no agent's own features. Where the agent cannot start sub-agents, the director runs the batches itself, one at a time, with the same steps.
- It writes **help text** only, **help-only files** such as `Contents.m` included. Docs pages are out of scope, but for the edits that clear a warning (step 6).
- Workers never change code. A **writing-help-text code issue** is recorded, never acted on.
- Where help text and code disagree, the code is taken as right: the worker rewrites the help text to match it and records a **writing-help-text inconsistency**, with the old text quoted, in case the code is what is wrong.
- It needs a working setup. Without `<docs>/conf.py` it stops and points to `setting-up-a-project`. For warnings it refers to that skill's step 6 table and its `group_warnings.py`, and copies neither; when that skill is not installed, it says to run `scmd skills install setting-up-a-project`. The table of help-text fixes is this skill's own (`worker.md`, below).
- It makes no commit on its own. At each stop (after the style guide and the headings pass, after the pilot, after each group of batches, at the end) it asks the user what to do; no answer, no commit.
- It never runs `--force`, of `scmd argument-sections` or any other command: `--force` is the user's, at their own risk. It asks the user to commit once, after the headings pass, and a second time at the last stop only when workers added headings after that; never once per batch.

## The files of the skill folder

| File             | What it holds                                                                                                                                                      |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `SKILL.md`       | The director's steps, below.                                                                                                                                       |
| `worker.md`      | The fixed brief each worker gets: comments only, the style guide, the checklist of code issues, the table of help-text fixes, the format of an entry in each list. |
| `style-guide.md` | The default rules of the style guide, below, and a short note on napoleon.                                                                                         |
| `examples/`      | Three MATLAB files in a namespace folder, written to the default rules: a script, a function, and a class with properties, a constructor and methods.              |
| `templates/`     | The three lists, `progress.md` and `report.md`.                                                                                                                    |

The worker brief is a file so that the director passes it as it is, and does not write a new one each time. The hyphenated names `writing-help-text-director` and `writing-help-text-worker` are identifiers only: the label the director gives each worker it starts.

## The steps

0. **Decisions to ask for first**, each recorded with who made it:
   - The scope: (1) only the files that the **API check** or the style guide flags, (2) every file, or (3) the flagged files and what the user points out: paths, folders, **MATLAB names**, or kinds of problem ("every `Inputs:` heading", "missing units"). The director turns each into a list of files and shows it before the pilot.
   - Whether the project takes the default rules or keeps its own help-text style, as the survey of step 2 finds it.
   - Where the style guide goes, and the folder of the three lists, `progress.md` and `report.md`. The skill writes only where it is pointed.
   - The folders the workers must not touch, such as vendored or generated code.
   - Whether workers run in parallel or one at a time.
1. **Baseline.** A clean build, `make clean html SPHINXOPTS="--nitpicky --warning-file _build/warnings.txt"`, and `make matlab-api-check`. Their counts go in `progress.md`. Where `setting-up-a-project` left a baseline, it is read and compared.
2. **Style guide.** Survey the existing help text, take the project's best examples where there are any, else the shipped ones, and write the style guide. Where the project keeps its own style and that is napoleon's, set `matlab_help_argument_sections = False` in `conf.py` and say in the report that napoleon is discouraged. Where `migrating-from-0x` set it to `False` and the project takes the default rules, the setting is turned on again when the entries are rewritten.
3. **Headings pass** (the **writing-help-text headings pass**). Over the whole scope, in the batches of step 6 and with no stop between them, the workers write only the headings of the argument sections each help text needs, where the style guide puts them: an **empty argument section** where an `arguments` block declares the arguments. No prose, no argument entry.
4. **First stop.** The maintainer approves the style guide before any prose is written, sees the diff of the headings, and commits. This is the one request to commit.
5. **Argument entries from the blocks.** The director runs `scmd argument-sections` on the scope, without `--force`, which fills the empty argument sections from the `arguments` blocks. A file it reports `Not written` is listed in `progress.md` and waits for step 10.
6. **Pilot.** One batch, then the diff and the lists are shown to the maintainer; the style guide is changed if needed.
7. **Batches.** A batch is one folder (a **namespace folder**, **class folder** or **plain folder**) of at most about 10 files. A class folder is never split; a large class file can be a batch alone. Each worker gets the style guide, `worker.md`, and the baseline warnings and API-check findings of its files. It writes the summary, the syntax lines, the description and the examples, and argument entries by hand only where no `arguments` block declares the argument. It writes its lists to files of its own batch, so that no two workers write to one file.
8. **Merge.** The director merges the batch lists into the three lists, one entry per finding.
9. **Warnings.** A clean build with `--nitpicky --fail-on-warning` and no warning. Fixes are help text, settings in `conf.py` (`matlab_src_search_path`, `matlab_src_off_path_folders`, `matlab_external_names`) and toctrees. Nothing is muted with `suppress_warnings`. A warning that only a code change clears (`mat.property_and_method`, `mat.not_callable`) stays, is explained in the report, and goes into the code issues.
10. **Last stop.** Only when workers added headings after step 5, or step 5 left a file `Not written`: the second request to commit; then `scmd argument-sections` runs once more, without `--force`. Either way `scmd argument-sections --check` exits 0.
11. **Report.** `make matlab-api-check` again. `report.md` has the warnings before and after by type, the API-check counts before and after by rule, the rules that the help text now passes and can be raised to `"error"`, the files changed, the number of entries in each list, and each warning left with its reason.

`progress.md` holds the decisions, the baseline counts and the batches done and to do. The director reads it first whenever it starts, so that a later session goes on where the last one stopped.

## The three lists

`code-issues.md`, `help-text-issues.md` and `inconsistencies.md`, in the folder of step 0. Each entry has the file and line, the MATLAB name, a category and what was found. An inconsistency also quotes the old help text and the code it contradicts.

The table of help-text fixes in `worker.md` is the one that was step 4 of `setting-up-a-project` (a copyright block that runs into the help, `Label::` for an indented table, blank lines around lists and block quotes, `::` with no block, `|x|`, `word_`, `----` rules, a lone `*`, `text__`, commented-out code above a property, an unedited template help), moved here, with the napoleon wording gone. For code the project may not edit the fix is to exclude it; no `suppress_warnings`.

The checklist of code issues in `worker.md`: unused arguments or variables, dead or commented-out code, magic numbers, names that say other than what the code does, inputs without `arguments` validation, `eval` and `global`, copied blocks, and errors without an identifier. A worker records anything else it notices too.

## The default rules

reST help text that reads well in MATLAB's `help` and builds well in Sphinx, with matlabdomain's own parser for the **argument sections**: each **argument entry** is written as an `arguments` block declares the argument, then `-` and its description, `x (1,:) double {mustBeFinite} - Text`, as [its ticket](26-pr-48-argument-sections.md) says. A bullet in front of an argument entry is removed.

- The first line is the summary: one sentence, without the object's name in capitals. It ends with `::` when syntax lines follow, so that they are a code block on the page.
- **Function or method:** the summary; the syntax lines, indented and without a label; then `Inputs`, `Name-Value Arguments` (when there are any), `Outputs`, `Description:`, `Examples:`. In `Examples:` an introducing sentence ends with `::` and the code is indented under it.
- **Class:** at the top, the summary, `Description:` and `Examples:`. The constructor holds the docs of construction, laid out as a function's. A property has a short line, and more lines when needed, with its unit and its default where the code does not make them plain. Its help is before it or after it on its line.
- **Enumeration class:** as a class, and a line of help for each member. No example file of its own.
- **Script:** the summary and `Description:`, which also says the variables the script needs in the workspace and those it leaves there. A project may add `Inputs` and `Outputs`; the skill does not ask for them.
- **Private and local functions:** a short form, the summary and the `Inputs` and `Outputs` they have.
- Any help text may end with a `See also` line: one line, names separated by commas, last.
- Inputs are documented in the help text even when an `arguments` block has comments: MATLAB's `help` shows only the help text.

**Napoleon** is discouraged ([ADR 0008](../../../.agents/adr/0008-own-argument-section-parser.md)). It is named in a short note only, for projects already written for its Google style, and the skill rewrites them to the parser's form unless the maintainer keeps napoleon in step 0. The note says how a project uses napoleon and where it fails: every napoleon section is `params_style`, `Outputs` too (in a `returns_style` section napoleon does not part the name from the type); a napoleon entry is `name (type): text`; a size is written without a colon, `x ((1,-) double. More): text`, because napoleon parts an entry at its first colon; and `name (type) - text` loses its text without a warning, because napoleon finds no colon, takes the name and the type from the start of the line and drops the rest.

## What changes in `setting-up-a-project`

It stops changing help text, so that no step of one skill is copied in the other:

- The skill ends at a site that builds, with the warnings its settings clear (`conf.py`, toctrees, the search path) cleared, and a baseline: the help-text warnings and the `matlab-api-check` counts by rule.
- Step 4 (help text) and step 7 (help-text audit) become one handover: the help text is next, with `writing-help-text` (`scmd skills install writing-help-text`). Its table moves into this skill's `worker.md`.
- The rows of the step 6 table that pointed to step 4 point to `writing-help-text`. The table and `group_warnings.py` stay in `setting-up-a-project`.
- For code the project may not edit: exclude it. The advice `suppress_warnings = ["docutils"]` goes.
- The checklist and the description in its front matter follow.

## Tests and docs

- A test builds `examples/` with `--nitpicky --fail-on-warning` and runs the API check with every rule of `matlab_api_check_rules` set to `"error"`; both pass. So the shipped examples cannot drift from what the package accepts.
- The snapshot of `scmd skills list` and `docs/user-guide/skills.rst` name the new skill. The page explains the words a user meets (style guide, director, worker, the three lists) where it uses them; the glossary page of the docs gets none of them, and the list of shared words of PR 39's test does not change.
- Before the PR merges, a trial run on `bids-matlab`, with its `report.md` kept in this ticket's folder of measurements.

**Characterization snapshots that change:** the one of `scmd skills list`.

**Acceptance criteria:**

- [ ] `scmd skills list` lists `writing-help-text` with its description, and `scmd skills install writing-help-text` copies the folder with `SKILL.md`, `worker.md`, `style-guide.md`, `examples/` and `templates/`.
- [ ] `SKILL.md` has the decisions and steps above, with the headings pass before any prose and at most two requests to commit, and refers to `setting-up-a-project` for the step 6 table and `group_warnings.py` without copying them. No step runs `--force`.
- [ ] `setting-up-a-project` changes no help text, ends with the baseline, hands over to `writing-help-text` in place of its steps 4 and 7, and advises no `suppress_warnings`.
- [ ] `worker.md` says comments only, holds the checklist of code issues, the table of help-text fixes and the format of an entry in each list.
- [ ] The three example files build with `--nitpicky --fail-on-warning` and pass the API check with every rule at `"error"`, in a test.
- [ ] `style-guide.md` holds the default rules in the parser's form, and the note that napoleon is discouraged, with the size form and the lost-text trap.
- [ ] `docs/user-guide/skills.rst` describes the skill, and `docs/CHANGES.rst` has its release note.
- [ ] The trial run on `bids-matlab` is done, and its report is kept.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: drafted after a grilling session with the maintainer. Its number, branch and place in the stack are set when the tickets of this planning PR are put in order; the criterion that the stack is done then moves to the last of them. The parser is grilled in a session of its own.
- 2026-12-31: for the grilling of the skills ([map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md)): [`scmd argument-sections`](27-pr-49-arguments-blocks.md) writes argument entries only under a heading the help text has, and reports a missing one. So the skill decides which argument sections a help text has and where, and writes their headings (an **empty argument section** is valid), with the summary, the syntax lines, the description and the examples; the command fills and keeps the argument entries from the `arguments` blocks.
- 2027-01-01: grilled with the skills in [map ticket 09](../../1.0-after-39/issues/09-the-three-skills-together.md), and `ready-for-agent`: the first of two PRs, before [`migrating-from-0x`](29-pr-51-migrating-from-0x-skill.md); `setting-up-a-project` hands over to it and its help-text fixes move here; the headings pass, so that the maintainer is asked to commit once, at most twice, and no agent runs `--force` ("`--force` shall be 'use at your own risk' done by the user"); the build options in their long forms, as `AGENTS.md` asks.
