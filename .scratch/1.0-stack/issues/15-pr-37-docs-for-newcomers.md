# 15: PR 37: Docs for newcomers

**What to build:** A MATLAB user who has never used Sphinx can install the tools, build a first site and look up a word they do not know. Someone with several projects or versions finds a setup that works. The five pages come from the branch `big-update`, brought to the names and settings of 1.0.

Blocked by: 05 (PR 27), 07 (PR 29) and 12 (PR 34): the paths, the settings and the quickstart that the pages show; 10 (PR 32): what the docs say about `-E`; 13 (PR 35): the page on publishing that these link to.

In the stack it follows PR 36, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: ready-for-agent

**Branch:** `1.0-pr-37-docs-for-newcomers`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** none; it is R8 of [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md).

**Modules and their specs:** none. No change of the package is expected.

**The pages on `big-update`**, below `docs/`:

| Page                                   | Lines | What it holds                                                                                                   |
| -------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------------- |
| `getting-started/sphinx-primer.rst`    | 204   | the tools and their jobs, the terminal, install and build, git, the quickstart, how to read a page source       |
| `reference/glossary.rst`               | 140   | Sphinx's terms in other words, and terms for MATLAB users. Terms on other pages link to it                      |
| `getting-started/installation.rst`     | 83    | the requirements and what gets installed                                                                        |
| `user-guide/FAQ.rst`                   | 76    | why Sphinx says that `docs/docs` does not exist, why a wrong setting looks like a crash                         |
| `user-guide/projects-and-versions.rst` | 284   | several projects, links between them, sphinx-multiproject, search, several versions, API pages for each version |

- `docs/_ext/glossary_tips.py`, with a `.css` and a `.js` file, shows a term's definition when the reader hovers over a link to it. It is an extension of these docs only. Keep it if it is worth its upkeep, and say in the PR why it is kept or left out.
- The glossary page is for readers of the docs. The repository's `GLOSSARY.md` is for the people and agents who work on the package; where both have a word, they agree.
- **To check again, on several projects and versions:** sphinx-multiproject's issue 12, its default mode on Sphinx 9, was closed on 2026-12-15. sphinx-multiversion's issue 201 was open on 2026-12-23. A relative path in a project's settings is read from its Sphinx source folder.
- That page builds with `-b html docs/alpha docs/_build/alpha/html`, which leaves the doctrees in the HTML folder. The commands of the docs use `-M html docs/alpha docs/_build/alpha`.

**Characterization snapshots that change:** none.

**Decisions it rests on:** [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md), R8; the notes on [build commands](../../big-update-try-2/notes/build-commands-and-publishing.md).

**Acceptance criteria:**

- [ ] The five pages are in `docs/index.rst`, where a newcomer meets installation and the primer first.
- [ ] No page names a setting, a directive, a command or a path form that 1.0 does not have. Each has `matlab_src_search_path` where a `conf.py` is shown, and paths with a leading `/`.
- [ ] The primer is followed step by step in an empty folder on Linux and on Windows, in `cmd.exe` and in PowerShell, and ends in a site that opens.
- [ ] The page on several projects and versions is tried: two projects with links between them, sphinx-multiproject and sphinx-multiversion, each with the versions the page names. The page says what does not work, with the date and the upstream issue.
- [ ] What another page already says is linked and not repeated: the quickstart, the config errors in `building.rst`, publishing.
- [ ] `tests/test_build_commands.py` reads the commands of the new pages.
- [ ] When this PR merges, the stack is done and the maintainer can reopen PR 21, then PR 22: every other ticket of this folder is `done`.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-29: branch `1.0-pr-37-docs-for-newcomers`, from PR 36 (#430), which waits for the reviewer's check of its answers. PR 35 (#429) is merged into the branch, since PR 36 was cut before PR 34's last fixes reached PR 35. PR 34 (#428) is merged, and its ticket is set to `done`. The lessons added to `lessons.md` come from the reviews of PRs 34, 35 and 36, which all came after the PR above each had started.
