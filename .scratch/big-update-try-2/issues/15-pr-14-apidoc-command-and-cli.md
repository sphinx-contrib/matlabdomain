# 15: PR 14: `scmd apidoc`

**What to build:** `scmd apidoc` reads `conf.py`, writes the API pages of the project from templates, removes the pages it wrote earlier for folders that are gone, and leaves every other file alone. `--dry-run` prints what it would do. `scmd` itself exists, with `-h` and `-V`.

Blocked by: 14 (PR 13).

Status: ready-for-agent

**Modules and their specs:** [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md), [`cli`](../../../sphinxcontrib/matlab/cli.md).

**Estimated package lines:** 390.

**Characterization scenarios it brings over and makes pass:** CH-APIDOC-01 to 10.

**Wiring:** `cli` knows `apidoc`; the other commands are added by their PRs.

**Upstream issues it closes:**

- #149: Does not recursively document folder/module. `scmd apidoc` writes a page for every folder and namespace below the project root.

**Leaves red:** Nothing.

**Ready issues of other PRs that it has a part in, or first shows:**

- [CHF-22](../../characterization/issues/22-warnings-without-location.md): Several warnings name no file or line
- [CHF-41](../../characterization/issues/41-apidoc-dupnames-path-titles.md): apidoc sections titled by path get dupnames
- [CHF-45](../../characterization/issues/45-qstart-bad-mlapp-counted-as-app.md): quickstart counts a malformed or unreadable .mlapp as an app, without a warning

**Open issues it touches** (the spec keeps the pinned behaviour or states its choice, and gives a recommendation):

- [CHF-66](../../characterization/issues/66-apidoc-flat-root-toctree.md): The root page of scmd apidoc is one flat toctree of every page. The direction is decided (nested toctrees); the pattern is settled before PR 13.

**Acceptance criteria:**

- [ ] The scenarios named above pass against their snapshots, amended by the ready issues of each scenario.
- [ ] The command writes only below the folder it is pointed at, and writes over or removes only a file that carries its marker.
- [ ] A page whose content did not change is not written, so its time stamp stays.
- [ ] Running the command twice changes nothing the second time.
- [ ] Each upstream issue named above has its regression test, brought over from `big-update`'s table of upstream issues, and the PR's text closes it.
- [ ] Each module does what its spec says: the interface, the invariants, the errors and the warnings. Where the code shows a spec to be wrong, the spec is corrected in this PR and the PR says so.
- [ ] The spec of each module this PR builds is rewritten for readers, as [spec-rewrite.md](../spec-rewrite.md) says, with nothing lost.
- [ ] The PR description opens with the 20-minute path, and the agent review is done and its findings answered, as [review.md](../review.md) says.
- [ ] The unit tests the specs name are there, and the fast suite keeps 100% line and branch coverage on Linux and Windows.
- [ ] The import contract and the architecture test pass; the test compares the imports of each new module with its spec's list.
- [ ] Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The user docs of what this PR adds are in the PR, the docs build strictly, and `CHANGES.rst` lists each breaking change it makes.

## Comments

- 2026-12-20: PR 13 found that a warning Sphinx logs while `conf.py` is read (`language = None`) is printed bare and not counted when `command.read_conf` runs before the `count_warnings` block, as step 1 of `apidoc.command.md` has it. `command.md` now says a command reads `conf.py` inside a block without `suppress` and adds its count; this PR changes steps 1 and 6 to do so, with a test.
- 2026-12-20: work is on the branch `1.0-pr-14-apidoc-command-and-cli`, stacked on `1.0-pr-13-command-and-apidoc-pages` (PR 13, #396, a draft whose agent review is not asked for yet). [lessons.md](../loop/lessons.md) gets the lessons of PR 12 (#395).
- 2026-12-20: built on the branch. `apidoc.command` and `cli` are in, with the five templates as package data (the wheel test checks them), the console scripts `scmd` and `sphinxcontrib-matlabdomain`, the contract "apidoc: the command over the page model" and `cli` in the layers contract and the commands contract. CH-APIDOC-01 to 10 pass. CH-APIDOC-06 runs on a fixture, `apidoc-example` (the example of `big-update` without its generated pages), since `examples/` is not part of the series. The CH-QSTART scenarios that need only `generate` are not brought over: they call `quickstart.command`, which PR 19 builds.
- 2026-12-20: spec corrections made by the code. `apidoc.command.md`: step 1 reads `conf.py` inside `count_warnings()` and step 7 counts `early.count + counter.count` (as the first comment asks); the imports line names `sphinx.config` and the standard library modules the code uses; CH-APIDOC-09 is not "as pinned": the one warning is the index stage's `mat.parse_error` with its location, not a `mat.apidoc` warning; the CH-APIDOC-08 build changes with CHF-41 (no `dupnames`). `cli.md`: PR 14 has `apidoc` alone, so the usage line and the invalid-choice text name only that; `cli` cuts `argv` after the command's name, because argparse's `REMAINDER` cannot hold an option as its first argument. `module-map-notes.md`: the apidoc contract and `cli` moved into `pyproject.toml`.
