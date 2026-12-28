# 10: PR 32: Incremental builds that miss nothing

**What to build:** After any edit, an incremental build gives the pages of a full build, so no page of the docs has to say "run with `-E`" for the pages to be right. A build with no change to a large project takes about half the time.

Blocked by: 06 (PR 28): the page read again for a member described by hand. The text on `-E` is true only with it and with this PR's two fixes.

In the stack it follows PR 31, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-32-incremental-builds`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E47 (C7), E49 (E4), E50 (E6), E68 (G1).

**Modules and their specs:** [`page_records`](../../../sphinxcontrib/matlab/page_records.md), [`html_output`](../../../sphinxcontrib/matlab/html_output.md), [`owned_files`](../../../sphinxcontrib/matlab/owned_files.md).

**Facts:**

- **Stale link titles (C7).** After a namespace gets a second folder, a page that links to the first keeps the hover title `geom`, where a full build gives `/one/+geom/`. `page_records.pages_to_write` does not compare shown names. It needs a link on a page that no toctree change writes again.
- **API cleanup turned on (E4).** Turned on in a build that reads nothing, it leaves the pages of deleted API pages online, since Sphinx does not save the environment. When the list of API pages of an output changes, `html_output`'s `updated` also returns the root document, and Sphinx saves it. This was tried on a scratch copy.
- **`remove_owned` (G1)** takes 1.7 s of a 3.4 s build with no change for fieldtrip (8,365 files below `mat/`). Almost all of it is `_through_link`, which looks at every folder up to the root for each file, twice. A sketch that looks at each folder once a call, and compares a file with `keep` before it reads it, took 0.2 s, and the build 1.8 s. `html_output` keeps its two calls, since the second is its last guard.
- **One place for `-E` (E6).** "What is read again" moves from `directives-and-roles.rst` to `building.rst`. It says that no edit needs `-E` for the pages to be right, and that `-E` is only for seeing every warning again, since a page that is not read again does not repeat its warnings. That includes the API check and the HTML build on shared doctrees, and `-W` in CI on kept doctrees.

**Characterization snapshots that change:** none of the recorded ones is known to. A new CH-INCR scenario for the shown names, likely.

**Decisions it rests on:** [ticket 05](../../1.0-open-issues/issues/05-rows-c.md) (C7), [ticket 06](../../1.0-open-issues/issues/06-rows-d-and-e.md) (E4, E6), [ticket 07](../../1.0-open-issues/issues/07-rows-f-and-g.md) (G1), with [the checks of rows F and G](../../1.0-open-issues/sources/rows-f-g-checks.md), section 5.

**Acceptance criteria:**

- [ ] After a second folder of a namespace is added, and after it is removed, an incremental build gives the link titles of a full build on every page.
- [ ] `matlab_apidoc_output_dir` set for the first time in a build that reads nothing: the next build removes the pages of an API page that is gone. The paragraph on a first full build goes from `docs/reference/configuration.rst` and from `docs/CHANGES.rst`.
- [ ] `remove_owned` removes and keeps exactly what it did, links in a folder above and case-insensitive disks included. The tests of `owned_files` pass unchanged but for new rows.
- [ ] The PR gives the time of a build with no change of the largest project of the gauntlet, before and after.
- [ ] "What is read again" is in `building.rst` only. `sidecars.rst` and `api-check.rst` link to it, and no page of the docs asks for `-E` for another reason. The specs say the same.
- [ ] The stored data that grows is covered by `tests/test_stored_data.py`, and an environment of an earlier version is read again, not misread.

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-26: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/425.
- 2026-12-25: branch `1.0-pr-32-incremental-builds`, from PR 31. PRs 30 and 31 are not built and wait for the maintainer. This ticket needs neither: ticket 06 (PR 28), the one that gates it, is merged. Its code came in by merging `1.0-rc` into this branch, since the branch of PR 31 was cut before it. The lessons of the review of PR 29 are added to `lessons.md`; PRs 30 and 31 had no review.
- 2026-12-25, built. What came out differently than the ticket says, for the maintainer to check:
  - **C7 was fixed before this PR.** `domain.links_moved` compares the namespaces that have one folder only (`0d3492da`), so the pages that link are written again when a namespace gets or loses its second folder. This PR adds the test, which fails without that rule. `page_records.pages_to_write` is not changed, and no stored data grows, so the data version stays.
  - **E4:** the root document is returned when the list of API pages differs from the stored one; no list and an empty one count as the same. An API page deleted before the first build that has the setting keeps its HTML, since no build knew it. The configuration reference says so.
  - **G1:** a file of `keep` is not read any more, so one that cannot be read is no error now. One call does not see a folder that becomes a link while it runs. On 1500 random trees with links, `..` parts and relative paths, the old and the new code removed the same files.
  - **The promise on `-E`** (E6) was tried with 1200 random series of six edits each (files, classes, namespaces, private and off-path files, sidecar docs, pages), each build compared with a clean one. One series differed: when no folder and no namespace is described any more, Sphinx leaves the old `mat-folderindex.html`, as it does with any page that is gone.
  - **The promise is narrower than E6 words it.** A fresh review showed that Sphinx itself, in any project, leaves an old page title, section title or removed page in the navigation and in the `:doc:` and `:ref:` links of pages that it does not write again. So `building.rst` promises what pages show of the MATLAB code, and names `sphinx-build -a` for the titles, which writes every page and reads none again. It says nothing of a function in `conf.py`, such as a handler of an autodoc event: Sphinx does not see that it changed.
  - **Left as it is:** when an API page is gone, its HTML is removed, and the navigation of pages that are not written again can still link to it. Writing every page then would end that, at the cost of a slower build.
  - **Added, not in the ticket:** a file that could not be read when its page was read, and whose stamp did not change since (locked for a while), stayed without help text until `-E`. `domain.load` now has such a page read again, as `sidecars` does. The promise was false without it.
- 2026-12-26: this PR merges before PR 30, decided by the maintainer: PR 30 needs its faster `remove_owned`. The list "What is read again" leaves out the superclasses of a class; PR 30 adds them with [the design of inherited members](../../inherited-members/spec.md).
