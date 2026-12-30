# 14: PR 36: macOS in the checks of a PR again

**What to build:** The checks of a pull request test macOS itself again, on one Python, and every supported Python on Linux and Windows. (Changed on 2026-12-28: it was every supported Python on macOS too, as before #407. The reason is under Comments.)

Blocked by: none. It comes this late on purpose: macOS runners are scarce and held PRs up for hours, so the PRs before it are checked without them.

In the stack it follows PR 35, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-36-test-systems`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** none; it is R7 of [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md).

**Modules and their specs:** none.

**Facts:**

- `.github/workflows/tests.yml` holds the matrix. `pr-1.0.0-rc.yml` and `pr-master.yml` call it. The key `os` leaves `macos-latest` out unless the workflow that runs is "Tests" itself, by hand or once a month on the default branch. Windows is in the checks of a PR today, so only macOS is missing.
- sphinx-contrib/matlabdomain#407 (merge commit `f9aeef22`, 2026-12-21) took it out. It added the row "macOS's file system on Linux" (`folder: -casefold`) and its step, which stand in for macOS, and the `folder` part of the job and artifact names. It also changed `tests/characterization/test_ch_apidoc.py` and `tests/test_apidoc_command.py` to rename by case in two steps; both work on every system.
- Decision 29 in `.scratch/big-update-try-2/decisions.md` has a clause "for now" on this.

**Characterization snapshots that change:** none.

**Decisions it rests on:** [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md), R7.

**Acceptance criteria:**

- [ ] The checks of a PR to `1.0-rc` and to `master` run every supported Python on Ubuntu and Windows, and Python 3.15 on macOS. This PR's own checks show it. The monthly run and "Tests" by hand run every supported Python on all three.
- [ ] The `casefold` row, its step and the `folder` parts of the names go, since the row only stood in for macOS. The two changed tests stay as they are.
- [ ] The combined coverage of all jobs is still 100%, and "PR checks" still waits for every job.
- [ ] The suite is green on macOS. What the PRs of the stack broke there is fixed here, or in a PR of its own when it changes behaviour.
- [ ] The comments of the workflow and decision 29 no longer say "for now".
- [ ] The PR says how long the checks take, before and after.

For every PR of the stack:

- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-28: branch `1.0-pr-36-test-systems`, from PR 35 (#429), which waits for its agent review. PR 33 (#427) is merged, and its ticket is set to `done`. PRs 34 and 35 had no review thread, so no lesson is added to `lessons.md`.
- 2026-12-28: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/430, from `1.0-pr-36-test-systems` into `1.0-pr-35-docs-for-projects`.
- 2026-12-28, built. What came out differently than the ticket says, for the maintainer to check:
  - **"PR checks" did not wait for every job.** A job that never gets a runner ends as `cancelled`. The combined coverage was then skipped, and the callers saw `tests.yml` as passed, also once the coverage job failed (runs 52343190845 and 52347016475; 50863698518, before #407, did the same). The coverage job now runs unless the run was cancelled, fails when a test job was cancelled, and sets an output `passed` that "PR checks" reads (`626b7a45`, `a7912778`; run 52350263489 shows it failing).
  - **macOS runners were not to be had.** In three runs in a row, 1, 3 and 3 of the 5 macOS jobs were never acquired ("The job was not acquired by Runner of type hosted even after multiple attempts") and ended after 15 minutes. Every macOS Python passed in at least one of them, none failed a test, but no run had all five. Asked of the maintainer on the PR.
- 2026-12-28, decided by the maintainer: the checks of a PR run one or two macOS jobs, the ones that are easy to get and fast. It is one, Python 3.15 with the newest Sphinx on `macos-latest`. This changes R7 of ticket 21. What it rests on, the 1,321 macOS jobs since 2026-11-20, all on `macos-latest`:
  - **No Python gets a runner more easily.** In the 187 complete runs of five jobs since 2026-12-19, each Python got one in 178 to 182. In 12 of the runs at least one job got none.
  - **3.15 is the fastest**, 2.8 minutes from the request to the end (median since 2026-12-21), then 3.14 with 3.0, 3.13 with 3.7, 3.11 with 4.3 and 3.12 with 4.9.
  - **One job, not two**, because each job has to get a runner. A job that gets none still fails the checks, and is run again by hand. The shortages came in spells on 2026-12-14, 17, 21 and 28, and in one of them a single job got no runner either.
- 2026-12-29, decided by the maintainer on question 1 of the contract pass of round 1: `passed` is set only when `needs.test.result` is `success`. Before, a run with one test job failed and another cancelled could set it once the report reached 100% without them, and "PR checks" then rested on what the caller sees of `tests.yml`, which counted a run with a cancelled job as passed. If a failed experimental job made the result `failure`, the gate would block PRs and not let one through. Question 2, an experimental job that is cancelled now fails "PR checks", is accepted: those jobs run on Ubuntu, so only a hang reaches it.
- 2026-12-30: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/430.
