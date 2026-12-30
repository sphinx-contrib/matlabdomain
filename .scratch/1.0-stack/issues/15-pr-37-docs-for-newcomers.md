# 15: PR 37: Docs for newcomers

**What to build:** A MATLAB user who has never used Sphinx can install the tools, build a first site and look up a word they do not know. Someone with several projects or versions finds a setup that works. The five pages come from the branch `big-update`, brought to the names and settings of 1.0.

Blocked by: 05 (PR 27), 07 (PR 29) and 12 (PR 34): the paths, the settings and the quickstart that the pages show; 10 (PR 32): what the docs say about `-E`; 13 (PR 35): the page on publishing that these link to.

In the stack it follows PR 36, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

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
- 2026-12-29: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/434, from `1.0-pr-37-docs-for-newcomers` into `1.0-pr-36-test-systems`.
- 2026-12-29, built. What came out differently than the ticket says, or what it left open, for the maintainer to check:
  - **`docs/_ext/glossary_tips` is left out.** It is 230 lines of Python, JavaScript and CSS that only these docs use, that no test of the suite runs, and that depend on the markup of the theme. Without it every glossary word on a page is still a link to its entry; only the preview on hover is gone. A preview can come later from a maintained extension, without code of our own. The glossary page says nothing of a preview.
  - **The pages are where `big-update` had them**, with one change: the FAQ is `user-guide/faq.rst`, in lower case like every other page name. `docs/index.rst` has a new first caption, "Getting started", with installation and the primer.
  - **The primer puts the extension into the `docs` group** (`uv add --group docs "sphinxcontrib-matlabdomain>=1.0"`, then `uv run --group docs scmd quickstart`), where quickstart puts it too, so the project has it in one group only. `>=1.0` keeps 0.x out, as the lesson of PR 19 asks. Git Bash is left out of the primer: quickstart prints commands for `cmd.exe` and PowerShell only.
  - **Tried on Linux only.** The primer, in an empty folder, with git and without it, with a wheel of this head built as 1.0.0 (1.0 is not on PyPI yet), ends in a site that opens; its last example builds with `-n -W` once it has `:no-index:`, which the page now says. The pages on several projects and versions were tried with Python 3.13, Sphinx 8.2.3 and 9.2.0. Windows, in `cmd.exe` and in PowerShell, is left to the user pass of the agent review, which runs there.
  - **What the page on several projects says now:** sphinx-multiproject's issue 12 is fixed in its repository (2026-12-15) but in no release: 1.0.0, of 2024, still fails on Sphinx 9 in its default mode, and its `config` option works on both and gives the same HTML as one build per project. sphinx-multiversion's newest release is 0.2.4, not the 0.2.5 that `big-update` named; it works on Sphinx 8.2 and fails on 9.2 with `Config.read()`, and issue 201 is still open. Relative paths of a project are read from its Sphinx source folder, in both tools.
  - **Left out of that page, since they were not tried again:** `PYTHONSAFEPATH=1` (it matters only for a repository with a top folder named `sphinx` or `sphinxcontrib`), the `html_context` recipe for the version of matlabdomain, and the Pagefind template of alabaster. The claim on options of `sphinx-build` is narrowed to what was seen: `-b dirhtml` fails, `-bdirhtml` works.
  - **The FAQ has a third question**, a second build without warnings, which links to "What is read again" for `-E` (ticket 10). `building.rst` gets the label `a-wrong-setting`, which the FAQ links to.
- 2026-12-29: a fresh agent reviewed the diff. Fixed: the glossary said that no two objects share a path reference (CHF-19 has two) and that the search path decides which files are documented (off-path folders are listed apart); the installation page said that every Python runs on macOS before a merge (one does); the recipe of a throwaway clone wrote `conf.py` outside the clone, named `docs/api` where quickstart writes `API`, and named no shell; the new test only repeated what the test of the docs files checks, and is now two names in that test's set. Left:
  - **`>=1.0` keeps out a release candidate**: someone who tries `1.0.0rc1` from PyPI writes `>=1.0.0rc1`. The pages are for the release.
  - **"When this PR merges, the stack is done"** no longer holds: ticket 16 (PR 38) was added on 2026-12-24 and comes after this PR. The stack is done when PR 38 merges.
- 2026-12-30: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/434.
