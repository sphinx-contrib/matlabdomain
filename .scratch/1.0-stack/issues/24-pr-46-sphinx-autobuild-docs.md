# 24: PR 46: Documenting sphinx-autobuild with `-M` and with `-b`

**What to build:** the docs say how to run `sphinx-autobuild` directly, the `-M` way and the `-b` way: where each puts the HTML and the doctrees, which folder is served, and the order of the arguments that `-M` needs. The quickstart's `livehtml` moves to `-M` and stops running `scmd apidoc` before each build. Today the docs describe only `make livehtml`, and sphinx-autobuild's own `--help` and README don't mention `-M`. Grilled in [map ticket 14](../../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md) on 2027-01-01.

Blocked by: [the ground work of the docs](23-pr-45-docs-ground-work.md), so that the new section is written in the style of ADR 0009. It comes after [the look site, first round](18-pr-40-look-site-first-round.md), whose stale-page findings may join it, and after [the two folders](21-pr-43-two-folders.md) and [the myst-parser floor](22-pr-44-myst-parser-5-2-floor.md), which change the same files (`Makefile.jinja`, `quickstart/write.md`, the CH-QSTART snapshots).

In the stack it follows PR 45, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-46-sphinx-autobuild-docs`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Modules and their specs:** [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md) and its templates `Makefile.jinja`, `make.bat.jinja` and `BUILDING_DOCS.md.jinja`.

## The split of the two jobs

sphinx-autobuild is for authoring pages, not for changing which API pages there are (the maintainer: "page authoring, not topology authoring"). When a file, folder or namespace is added, removed or renamed, the user runs `make apidoc` (`scmd apidoc`) first, then `make livehtml`. So nothing here runs `scmd apidoc` as sphinx-autobuild's `--pre-build`. The maintainer did not take the autoapi design, where the work of `scmd apidoc` happens inside the build, because of race conditions; this keeps the two apart. A run on 2027-01-01 (in map ticket 14) found that `--pre-build` does not loop, but adding or removing a file costs a second build, started by the API page that `scmd apidoc` has just written.

## What changes

- **The quickstart's `livehtml`,** in `Makefile.jinja` and `make.bat.jinja`: `-M html "$(SOURCEDIR)" "$(BUILDDIR)"` first, then `--watch` of the project root and the two `--ignore`s as today, then `$(SPHINXOPTS) $(O)`. The `-d` goes, and so does `--pre-build`. With the `uv` answers the `APIDOC` variable stays for the `apidoc` targets.
- **`quickstart/write.md`,** the `Makefile` row: `livehtml` runs `sphinx-autobuild -M html`, which writes the HTML to `$(BUILDDIR)/html` and the doctrees to `$(BUILDDIR)/doctrees`, watches `root` and ignores `.venv` and `.git`; it runs no `scmd apidoc`.
- **`BUILDING_DOCS.md.jinja`:** the `make livehtml` row says it does not write the API pages: after adding, removing or renaming a file, run `make apidoc` first.
- **`docs/user-guide/building.rst`:** its `sphinx-build` line becomes `sphinx-build -M html . _build`. A new section, "Rebuilding as you edit", gives:
  - the `-M` form first, for a project whose docs folder is `docs`: `sphinx-autobuild -M html docs docs/_build --watch <project root> --ignore "*/.venv/*" --ignore "*/.git/*"`. It writes the HTML to `docs/_build/html`, which it serves, and the doctrees to `docs/_build/doctrees`. Without `--watch`, an edited `.m` file rebuilds nothing.
  - beside it, one short warning: sphinx-autobuild's own options may come before `-M`, Sphinx's may not; when `-M` is not the first Sphinx argument, the server still starts and shows an empty page or a 404 at `http://127.0.0.1:8000`. The cause is not explained.
  - the `--builder html` form second, with `--doctree-dir docs/_build/doctrees` and the output directory `docs/_build/html`: without `--doctree-dir` the doctrees go into `.doctrees` in the output directory, which a tool that publishes the folder publishes too.
  - that it does not write the API pages: run `scmd apidoc` (or `make apidoc`) first when a file, folder or namespace is added, removed or renamed.
  - the words **output directory** and **doctree directory**, Sphinx's, with **Sphinx source directory**.
- **`docs/user-guide/publishing.rst`** keeps its paragraph on the doctrees and links to the new section.
- **`docs/user-guide/quickstart.rst`** names only `make livehtml`, and says to run `make apidoc` first when the API pages must change.
- **`tests/test_build_commands.py`:** a row in the table of failing commands for `-M` that is not the first Sphinx argument (`sphinx-autobuild -a -M html docs docs/_build`, `sphinx-autobuild docs out -M html`), so the rule checks the trap too. A row where sphinx-autobuild's own option comes first (`sphinx-autobuild --port 8001 -M html docs docs/_build`) passes.
- **`tests/test_quickstart_write.py`:** the make-file tests assert `-M` and no `--pre-build`, in place of `-d` and the pre-build's `--conf-dir . --quiet`.
- **`docs/CHANGES.rst`:** `make livehtml` of a project set up by `scmd quickstart` uses `-M` and no longer runs `scmd apidoc`; run `make apidoc` when the API pages must change.

Command lines in the docs and templates in their long forms, as `AGENTS.md` asks: `--builder`, `--doctree-dir`. `-M` has no long form.

**Characterization snapshots that change:** CH-QSTART-01 (`Makefile`, `make.bat`, `BUILDING_DOCS.md`, `stdout.txt`), and the `stdout.txt` of CH-QSTART-02, 03 (`force`), 04 and 06 where they print the `livehtml` line.

## What is known

Checked with sphinx-autobuild 2025.8.25 and Sphinx 9.2.0 on Linux, 2026-12-30:

- `sphinx-autobuild -M html docs docs/_build` writes `docs/_build/html` and `docs/_build/doctrees`, and serves `docs/_build/html`.
- `sphinx-autobuild docs docs/_build/html` (`-b html` by default) puts the doctrees into `docs/_build/html/.doctrees`, unless `-d` names another folder: `-d docs/_build/doctrees`.
- `-M` works only as the first Sphinx argument. sphinx-autobuild's own options (`--port`, `--watch` and others) may come before it, because it removes them before it calls Sphinx. `-a -M html …` and `docs out -M html` fail with `unrecognized arguments: -M`. The server still starts and serves an empty folder, so the failure is easy to miss.
- The docs write the long forms, as `AGENTS.md` asks ("Command lines in text for others"): `--builder html` and `--doctree-dir`, not `-b` and `-d`. `-M` has no long form and stays. sphinx-autobuild takes both long forms, since it parses its arguments with Sphinx's parser. This ticket says `-b` and `-d` only as the short names of the two forms.
- sphinx-autobuild ignores its output folder, the `-d` folder and the `-w` file, so neither form loops on its own output.
- `pyproject.toml` requires `sphinx-autobuild>=2025.8.25`, because `make livehtml` in `docs/` gives it `-M`. Upstream added `-M` in 2024.09.18, and in 2025.08.25 made it serve `<build>/<builder>`.

Where the docs and files stand:

- The package's `docs/Makefile` and `docs/make.bat`: `livehtml` runs `sphinx-autobuild -M html …`.
- The quickstart's `Makefile.jinja` and `make.bat.jinja`: `livehtml` runs `sphinx-autobuild "$(SOURCEDIR)" "$(BUILDDIR)/html" -d "$(BUILDDIR)/doctrees" …`, the `-b` way, with `--watch`, `--ignore` and `--pre-build`. `quickstart/write.md` describes it.
- `building.rst` gives `sphinx-build -b html -d _build/doctrees . _build/html` and nothing on sphinx-autobuild. `publishing.rst` explains `-M` and `-b` for the doctrees and lists `sphinx-autobuild` only as a requirement. `quickstart.rst` and `BUILDING_DOCS.md.jinja` name `make livehtml`.

## Notes for an upstream issue

The maintainer may file the `-M` trap on sphinx-doc/sphinx-autobuild. It is not a step to 1.0.0, and he writes and posts the issue himself, as sphinx-doc's AI policy requires. The facts, with sphinx-autobuild 2025.8.25 and Sphinx 9.2.0:

- `-M` is taken (since 2024.09.18), but neither `--help` nor the README names it.
- `sphinx-autobuild -a -M html docs out` and `sphinx-autobuild docs out -M html` fail with `unrecognized arguments: -M`, yet the server starts and serves an empty folder.
- With `--pre-build`, a file that the command writes in a watched folder starts a second build after the first one ends.

## Acceptance criteria

- [ ] The quickstart's `livehtml` runs `sphinx-autobuild -M html` with `--watch` and the two `--ignore`s, and no `-d` or `--pre-build`, in `Makefile` and `make.bat`; `write.md` and the CH-QSTART snapshots say the same.
- [ ] `building.rst` has "Rebuilding as you edit" with both forms, the warning on `-M`, and the note to run `scmd apidoc` first; its `sphinx-build` line uses `-M`.
- [ ] `publishing.rst` links to it; `quickstart.rst` and `BUILDING_DOCS.md` say to run `make apidoc` first when the API pages must change.
- [ ] `test_build_commands.py` fails a `-M` that is not the first Sphinx argument.
- [ ] No text for others writes `-b` or `-d` outside an option reference table.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-31: from the maintainer: document the `-M` and `-b` usage of sphinx-autobuild; grilled, then ordered.
- 2027-01-01: grilled in map ticket 14. The maintainer: sphinx-autobuild is "page authoring, not topology authoring"; run `make apidoc` first when the API pages must change, so no `--pre-build`. 7th in the draft order, a PR of its own.
- 2027-01-02: built on the branch `1.0-pr-46-sphinx-autobuild-docs`, from PR 45 (#449), whose first round waits for the reviewer. PR 43 (#447) merged, so ticket 21 is done. The lesson of the user pass of PR 44 is added to `lessons.md`. Draft PR [#450](https://github.com/sphinx-contrib/matlabdomain/pull/450).
- 2027-01-02: two facts above differ from what the PR found. **The floor:** sphinx-autobuild 2024.9.19 is the first release that serves `<build>/html` for `-M html`, not 2025.8.25; 2024.9.17 and 2024.9.18 take `-M` and show a 404 (tried with Sphinx 9.2.0 on Linux). So the quickstart's requirement is `sphinx-autobuild>=2024.9.19`, in place of `>=2024.2.4`, the first that took `--doctree-dir`; the `dev` group of `pyproject.toml` keeps `>=2025.8.25`. **The snapshots:** no `stdout.txt` of CH-QSTART prints the `livehtml` line; those of 01, 02, 03 (`force`), 04 and 06 change for the `pip install` line, with the new floor. New beside the ticket: the terms **output directory** (in `GLOSSARY.md` and on the glossary page) and **doctree directory** (on the glossary page), the snippet `docs/snippets/api-pages-before-autobuild.rst` that `building.rst` and `quickstart.rst` include, and the same advice in the skill `setting-up-a-project`.
