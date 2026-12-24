# 01: PR 23: Ground work: the gauntlet, the test options, the old specs, pre-releases

**What to build:** The maintainer can run the real-project gauntlet from `1.0-rc` and compare a run with a baseline taken before anything else in the stack changes. `pytest <path>` runs only that path. The four specs and plans that only the branch `big-update` holds are safe in `.scratch/`. A release candidate becomes a GitHub pre-release.

Blocked by: none. It needs the planning files on `1.0-rc`, which a pull request without a number brings before it (E01).

Status: done

**Branch:** `1.0-pr-23-ground-work`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E02 (J7), E03 (J4), E04 (M3), E05 (M7).

**Modules and their specs:** none; no file of the package changes.

**Facts:**

- **The gauntlet** runs `scmd apidoc` and `sphinx-build` on 15 real MATLAB projects (about 24,000 `.m` files) and reports crashes, warnings by type, times, and differences between a serial and a `-j` build. It is in `big-update:test_slow/gauntlet/`. Port `gauntlet.py`, `compare.py`, `fetch.py`, `projects.py`, `projects.toml`, `projects.lock.toml` and `README.md`. Leave out `scenarios.py`, whose ground the characterization scenarios cover, and `combine_coverage.py`; the README then does not name them.
- `gauntlet.py` runs `sphinxcontrib.matlab_cli` in two places. The module is `sphinxcontrib.matlab.cli` now. With that change alone it reported 0 problems on the 15 projects on 2026-12-23, in 11 minutes.
- `test_slow/` is not on `1.0-rc`. Its checkouts (`test_slow/repos/`) and its output (`test_slow/gauntlet/runs/`) were ignored by git on `big-update`; `.gitignore` here has neither line. Pyright leaves `test_slow` out already.
- **`--cov`** stands at the end of `addopts` in `pyproject.toml`, so it takes the first path on the command line as its value: `pytest tests/test_naming.py` collects the whole suite (4,752 tests; 655 with `--cov` at the front).
- **The four files** are `matlab-help-spec.rst`, `matlab-help-plan.rst`, `matlab-markup-spec.rst` and `matlab-markup-plan.rst` in `big-update:docs/developer-guide/`. `big-update` is deleted after the release.
- **The release workflow** is `.github/workflows/push-master.yml`, job `github-release`. It calls `gh release create` without `--prerelease`, so `1.0.0rc1` would be published as a normal release. It has never published anything.

**Characterization snapshots that change:** none.

**Decisions it rests on:** [ticket 08](../../1.0-open-issues/issues/08-rows-h-i-and-j.md) (J4, J7), [ticket 10](../../1.0-open-issues/issues/10-rows-l-m-and-n.md) (M3, M7).

**Acceptance criteria:**

- [ ] `test_slow/gauntlet/` holds the seven files and a Linux baseline of its own, `summaries/linux.json`, made on this PR's head with `--jobs`. The run reports 0 problems. The baseline names its date and commit.
- [ ] The README says that the gauntlet is run by hand and never in CI, after each PR that changes the lookup, the parser or the output, and that it passes with 0 problems and every difference from the baseline explained.
- [ ] A run leaves `git status` clean.
- [ ] `uv run pytest tests/test_naming.py` runs that file only, and `uv run pytest` still measures coverage and holds the 100% gate.
- [ ] `.scratch/matlab-help/` and `.scratch/matlab-markup/` hold the four files as they are on `big-update`: copies, with no edit.
- [ ] A tag with a pre-release version, such as `1.0.0rc1`, makes a GitHub pre-release; `1.0.0` makes a normal release. How the version is told apart is shown in the PR, since no tag can be pushed to try it.

For every PR of the stack:

- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-23: work is on the branch `1.0-pr-23-ground-work`, from `1.0-rc`. [lessons.md](../../big-update-try-2/loop/lessons.md) gets the lessons of PR 19 (#402) and PR 20 (#403) as the closed PR 21 (#404) wrote them, since that branch is not on `1.0-rc`.
- 2026-12-23: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/411, from `1.0-pr-23-ground-work` into `1.0-rc`.
- 2026-12-23: a fresh agent reviewed the diff. Fixed, all in the gauntlet's scripts as they were on `big-update`: `compare.py` did not compare the number and size of the HTML files, and passed over a variant that only one run has; it ended in a traceback on a character that the encoding of a pipe lacks; it took the name and the line out of a warning that says "in the docstring of"; and a name that no project has gave "0 problems".
- 2026-12-23: `doc8` leaves out the four copied files, since one has a line that is too long and they stay as they are.
- 2026-12-23: the baseline was made at `d2f15e35`, and again at `1b484339` when the review of the PR asked for the exit codes of the `-j` builds in it; the two runs have the same numbers. The commits after `d2f15e35` change no file of the package, and of the gauntlet only what the review found.
- 2026-12-23: a CI job failed on a test that this PR did not touch: two tests replaced `importlib.util.find_spec` for the whole process, and coverage calls it when `sys.path` has changed, which depends on the random order of the tests. They now replace it for the module under test only.
- 2026-12-23: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/411.
