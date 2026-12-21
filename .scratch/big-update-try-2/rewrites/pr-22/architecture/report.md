# Evaluation report: docs/developer-guide/architecture.md (label: architecture)

Reader: a maintainer who knows Sphinx and Python well but has never seen this package, and needs to find where a change goes, what may import what, and how to add a file type.

Settings: 6 open questions (`questions.md`, frozen, sha256 in `questions.sha256`), 3 sealed questions written by a fresh opus subagent and opened only after the page was final. Readers haiku (3 per page and question set), lost-facts audit opus, graders sonnet, all fresh subagents. Seed for `blind.py`: 2026-12-21.

## Verdict

**Better on the open questions; no clear change on the sealed ones.** Open mean grade 3.00 -> 4.00 of 6 (grading 2), a gain of 1.0, above the 0.6 threshold. Sealed mean grade 1.83 -> 2.00 of 3, a gain of 0.17, under the 0.3 threshold. The open questions improved and the sealed ones did not, so by the skill's rule **the page was fitted to its questions**. The sealed key-point share moved slightly up (74% -> 78%), and no sealed key point is contradicted on either page.

## Measured versions

- `pages/old/`: the page before the rewrite.
- `pages/new/`: the rewrite after the audit fixes. Measured once (grading 1). Then one sentence was added (see "Regressions"), so this snapshot is superseded.
- `pages/new2/`: the final page, identical to the file in the worktree. Measured on the open questions in grading 2 (with the same old answer sets) and on the sealed questions.

Pages compare only within one grading. The same old answers scored 2.00 in grading 1 and 3.00 in grading 2, so grader noise is about a point.

## Open questions

Grading 2 (old vs final page), per question, max 3 per question:

| Page | Mean | Q1  | Q2  | Q3  | Q4  | Q5  | Q6  |
| ---- | ---- | --- | --- | --- | --- | --- | --- |
| old  | 3.00 | 1.5 | 1.5 | 3.0 | 1.5 | 1.5 | 0.0 |
| new2 | 4.00 | 2.5 | 1.5 | 2.0 | 3.0 | 1.5 | 1.5 |

Grades per reader (r right, p partial, w wrong): old r1-r3 all `p p r p p w`; new2 r1 `r p r r p p`, r2 `r p p r p p`, r3 `p p p r p p`.

Key-point share, grading 2: old 47% -> new2 74%. Per question: old [42, 33, 100, 50, 58, 0], new2 [92, 67, 83, 100, 25, 75].

Changed (every reader of one page above every reader of the other): by grade Q4 and Q6 better; by key points Q1, Q2, Q4, Q6 better and **Q5 worse**.

Grading 1 (old vs the first new snapshot): old 2.00 -> new 3.67; key points 35% -> 68%; by grade Q2, Q4, Q6 better; by key points Q1, Q2, Q4, Q6 better; no question worse by either measure. Q5 key points went 67% -> 33% there too, but not for all three readers.

## Sealed questions

| Page | Mean (max 3) | Q1  | Q2  | Q3  | Key points        |
| ---- | ------------ | --- | --- | --- | ----------------- |
| old  | 1.83         | 2.5 | 1.5 | 1.5 | 74% [89, 67, 67]  |
| new2 | 2.00         | 3.0 | 1.5 | 1.5 | 78% [100, 67, 67] |

No question changed by grade or by key points. The sealed questions asked what to add with a new module, how a warning from a module that does not import Sphinx reaches the user, and where the naming rules are and what that module may import. On both pages every reader missed the same two key points: `reporting` words no warning, keeps no state and does not deduplicate; and `naming` names no file type and gets the extensions as a `ReferenceSyntax`. Neither page says either thing. They belong to the specs of those modules more than to this page, so the page was not changed for them. The sealed questions are now used up.

## Contradicted key points

- Old page, open Q6 (a), contradicted by 3 of 3 readers: the old page put every refusal under `setup_with`, starting with the words "`setup_with()` refuses parts that clash or are incomplete" and then listing "an extension given twice; two different object types of one name ...". So readers said that `setup_with` refuses an extension given twice. In fact `FileTypes(...)` raises `FileTypeError` for that, before `setup_with` is called. The new page splits the refusals between `FileTypes(...)` and `setup_with`.
- New page: none, on the open or the sealed questions.

## Regressions

- **Q5 ("Which architecture rules does a machine check, and with what?")**, worse by key points in grading 2 (58% -> 25%; all three new readers stated only (d)), the same by grade. The new section "When a rule is broken" puts a short summary of the two tools ahead of "The import contract", and the readers answered from it. For example, one reader wrote "import-linter checks every contract in the [tool.importlinter] section of pyproject.toml ... The four conventions under Layers are not machine-checked". They left out the exhaustive layers contract, the forbidden contracts and how check 4 holds a page module to its own file type, all of which "The import contract" still gives. After grading 1, I added a sentence that sends the reader to "The import contract" and "The diagram" for the full lists (`new2`). Q5 did not recover. A person is not misled here, since the summary is correct and points to the details, so the page was not changed again.
- Grade and key points agree on every other question. Old Q3 scored 3.0 in grading 2 against 2.0 for the new page, but it was not "changed" by the rule (new2-r1 also scored right), and the key-point share is 100 vs 83.

## Length and words read

- Words (`wc -w`): 3,951 -> 5,102. The outline's guide was 3,300 to 4,000, so the page is over. The added material: a "where a change usually goes" list, a four-step overview of a build naming the module of each step, what lives only on the domain instance and `DATA_VERSION`, how layers are numbered and how the contract writes them, the refusals split by place, "Adding a file type" as numbered steps, and a new section "When a rule is broken" (a table and the guard's message forms). Each answers something the reader needs and the old page lacked or got wrong, so nothing was cut to reach the guide.
- Mean words read: open 1,848 -> 2,238; sealed 2,110 -> 2,828. These mostly follow the page length. There was one `quote_not_found` (grading 1, new-r3, Q5) and no `not_on_page`.

## Lost-facts audit (opus, on the first post-rewrite version)

Counts: kept 216, moved 0, deleted on purpose 1 (the old claim that `setup_with` refuses every clash, which `extension.md` contradicts), lost 2.

Lost items restored:

- "A build handles the project's files in two stages": the overview now says it again.
- "No other module changes" (adding a file type): restored word for word.

Contradictions fixed:

- "Only `env.domaindata["mat"]` is kept" became "What the domain keeps is ...", since `sidecars` also keeps heading slugs in `env.metadata`.
- "Each step names ... the functions connected to it" was wrong because some were left out. The steps now name the `class_documenters`, `html_output` and `api_check.builder` callbacks, and the sentence points to "What Sphinx calls".
- "four stages, each owned by one module": reworded around the two file stages.
- "Each rule on this page fails in one place": now limited to rules a machine can see, and it says the four conventions are held by review.
- The toy page part was described as having "a documenter ... and a `build-finished` callback", an error carried over from the old page. `tests/toy_pages.py` has two documenters and a `source-read` callback.

Imprecisions fixed:

- An `OSError` marks the file unreadable only at the index stage.
- The refusal lists are now examples, with pointers to the full lists in `filetype.md` and `extension.md`.
- The auto directive is `mat:auto<name>` "unless a documenter declares its own".
- "none raises" became "none raises an `Exception`".
- "Simulink is not in 1.0" and "1.0 ships no page module" are restored.

Modal changes fixed:

- "Only if no documenter renders" became "When no documenter renders ...", and the page now says that a page part also carries callbacks.
- "changes no core module" became "No other module changes".

Broken pointers: none.

## Departures from the outline

- The four-stage overview in "What a build does" says "two stages" for the files, as the audit asked.
- "When a rule is broken" got one more sentence after grading 1, pointing to the full lists.
- Otherwise the page follows the outline.

## Inbound links

All headings and phrases that other files quote are unchanged: "The import contract" (`pyproject.toml`, `.pre-commit-config.yaml`), "The diagram" and "Layers are counted from the bottom" (`tests/test_architecture.py`), "Adding a file type" (now a `###` heading; quoted in `tests/test_architecture.py`, `pyproject.toml` and `extension.md`), "Sphinx comes in through `setup()` only" (`embedded.md`), `#layers` (`config.md`) and "Where a warning goes" (`reporting.md`). No other file needed an edit.

## Tests and lint

- `uv run pytest -q -p no:randomly tests/test_architecture.py --no-cov`: 38 passed, after every edit.
- `uv run sphinx-build -W --keep-going -n -b html docs <working folder>/html -d <working folder>/doctrees -q`: exit 0, no warnings.
- `uvx pre-commit run --files docs/developer-guide/architecture.md`: passes. Prettier reformatted the tables once, and the reformatted file is the one measured.
- Rendered page: I checked the built HTML. It has 15 headings with the expected anchors, 5 tables and one mermaid block. The mermaid block is the same, byte for byte, as before the rewrite. I could not open the built HTML or GitHub in a browser, because the output is outside the project folder, so the diagram was not checked by eye.

## Files

- Page: `docs/developer-guide/architecture.md` in the worktree.
- Working folder: `/tmp/claude-1000/s/390888882913/scratchpad/rewrite/architecture/`. It holds `outline.md`, the `pages/`, `answers/`, `grader/`, `grader-2/` and `grader-sealed/` folders, `sealed/`, and the score outputs `score-open.txt`, `score-open-2.txt` and `score-sealed.txt`.
