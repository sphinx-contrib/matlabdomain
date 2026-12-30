# 17: PR 39: The two glossaries agree

**What to build:** The project has two glossaries for two readers, and they stay two. `GLOSSARY.md` holds the words of the package for the people and agents who work on it. The glossary page of the docs, `docs/reference/glossary.rst`, holds Sphinx's words and the first words of the extension for users. Where both define a word, `GLOSSARY.md` is the authority, and a test keeps the overlap in sight.

Blocked by: 15 (PR 37): it adds the glossary page.

In stack order it follows PR 38, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-39-glossaries`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Entries of the inventory:** none. Decided by the maintainer on 2026-12-30, after the agent review of PR 37: of its findings, the two on the glossary page were where the page said other than `GLOSSARY.md`.

**Modules and their specs:** none. No change of the package is expected.

## Why two

They are written for different readers, and they overlap little. On PR 37's head, `GLOSSARY.md` has 72 terms, about 3,400 words, with _Avoid_ lists, edge cases and internal words that a user never meets (documenter, page records, in step). The glossary page has 34 terms, about 1,000 words; 25 of them are words of Sphinx and Python (directive, role, builder, toctree, inventory, virtual environment) that `GLOSSARY.md` leaves out on purpose. Nine are in both: API page, help text, MATLAB name, object, path reference, project root, search path, sidecar doc and signature.

One page cannot be exact enough for the developers and plain enough for a user who has never opened a terminal. A page generated from `GLOSSARY.md` would be the first kind.

## What to build

1. **The rule, in both files and in `AGENTS.md`.** For a word that both define, `GLOSSARY.md` is the authority. The glossary page says it in plain words and never says other than `GLOSSARY.md`; it may leave out what a user does not need. A change of such a word changes both, in one commit. `GLOSSARY.md` names the page in its opening paragraph, and the page names nothing internal (it is for users).
2. **A test of the overlap.** It reads the terms of both files (the `**Term**:` lines of `GLOSSARY.md`, the entries of the `glossary` directive, aliases included) and checks that the terms in both are exactly a list that the test holds. A term added to both fails until someone adds it to the list, which is the moment to read the two definitions side by side.
3. **A test of the _Avoid_ words.** The glossary page uses no word that `GLOSSARY.md` lists under _Avoid_, but those in a list of exceptions that the test holds, each with its reason. The first one: "source directory", in "which Sphinx calls the source directory", Sphinx's own name for the Sphinx source folder. Whether the test also reads the other pages of the docs is for the session that builds it to propose: a word such as "kind" is common there in other senses.
4. **Two words in `GLOSSARY.md`: Sphinx source folder, and configuration folder.** The docs use the first eight times on PR 37's head, and it is the word that people take for the project root; `GLOSSARY.md` lists "source directory" under _Avoid_ for **Project** but has no word for the folder of the pages. The second was wrong twice in PR 37's review: which relative paths start at which folder. The definitions agree with the glossary page as PR 37 leaves it: `html_static_path` and `templates_path` start at the configuration folder; `exclude_patterns`, an inventory in `intersphinx_mapping`, `matlab_src_code_project_root` and `matlab_apidoc_output_dir` at the Sphinx source folder. Both words then join the list of the test of the overlap.

**Characterization snapshots that change:** none.

**Acceptance criteria:**

- [ ] `GLOSSARY.md`, the glossary page and `AGENTS.md` state the rule of item 1, in the words above or shorter.
- [ ] The test of the overlap fails when a term is added to both files and not to its list, and when a term of its list leaves either file; a table has both rows.
- [ ] The test of the _Avoid_ words fails for a word of an _Avoid_ list on the glossary page, and passes for each exception, with its reason beside it.
- [ ] `GLOSSARY.md` defines Sphinx source folder and configuration folder, each with an _Avoid_ line, and the glossary page says the same of both.
- [ ] Each of the eleven shared words is read side by side in both files, and the PR says which, if any, changed.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new. A change of the glossary page alone needs none.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.
- [ ] When this PR merges, the stack is done and the maintainer can reopen PR 21, then PR 22: every other ticket of this folder is `done`.

## Comments

- 2026-12-30: added by the maintainer's decision, after PR 37's agent review closed. Left out of PR 37, which was ready to merge: the change is no fault of its pages. The criterion that the stack is done moves here from ticket 15, since tickets 16 and 17 come after it.
- 2026-12-30: branch `1.0-pr-39-glossaries`, from PR 38 (#436), which waits for the maintainer's merge. PRs 36 (#430) and 37 (#434) merged, so tickets 14 and 15 are done. The lessons of the review of PR 38 are added to `lessons.md`.
