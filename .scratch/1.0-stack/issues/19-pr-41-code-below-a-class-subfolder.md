# 19: PR 41: The code of a namespace or class folder below a class folder's subfolder gets its MATLAB name

**What to build:** in `/tools/@Shape/helpers/+ns/x10.m` and `/tools/@Shape/helpers/@K2/K2.m`, matlabdomain gives the code its MATLAB name (`ns.x10`, `K2`) at each release where MATLAB calls it. Today `naming` gives no name to a namespace folder or a class folder with a class folder above it, so a build that lists `/tools/@Shape/helpers/` gives `mat.not_callable` for both files. The maintainer decided on 2026-12-28 that this is a fix: match MATLAB.

Blocked by: nothing. It is pulled in from the characterization tickets, which no PR had taken.

In the stack it follows PR 40, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: done

**Branch:** `1.0-pr-41-code-below-a-class-subfolder`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Ready issues it resolves:**

- [CHF-72](../../characterization/issues/72-code-below-a-class-subfolder.md): the code of a namespace or class folder below a class folder's subfolder has no name.

**Modules and their specs:** [`naming`](../../../sphinxcontrib/matlab/naming.md) ("A folder gives names", its table), [`walk`](../../../sphinxcontrib/matlab/walk.md) (`unlisted_folders`), [`unlisted_folders`](../../../sphinxcontrib/matlab/unlisted_folders.md).

## What MATLAB does

From CHF-72, with `/tools/@Shape/helpers/` on the path:

- R2026b Update 4, Linux: `ns.x10()` and `K2()` run; `h()` of `helpers/h.m` is `MATLAB:UndefinedFunction`.
- R2025b Update 5, Linux: all three run, `h` too.
- R2024a to R2025a: not run yet. Run them before the rule is written, and keep the runs in `tests/matlab_runs/`, named by the tests.

## What changes

- `naming` gives such a namespace folder and class folder names where MATLAB calls their code, at every release; the files directly in the subfolder keep following `class_subfolders_callable`.
- `walk.unlisted_folders` prints a folder below a class folder's subfolder when it brings code of a namespace or class folder, from R2026a too; the sentence of `walk.md` that names CHF-72 as the reason to leave it out goes.
- `docs/user-guide/unlisted-folders.rst`, `differences-from-matlab.rst` ("Files in a subfolder of a class folder") and `reference/warnings.rst` (`mat.not_callable`) say the same.

## Acceptance criteria

- [ ] The runs of R2024a, R2024b and R2025a are in `tests/matlab_runs/`, and the rule follows all five releases.
- [ ] A table of `naming`'s tests has rows for `ns.x10`, `K2` and `h`, at a release before R2026a and one from it.
- [ ] `scmd unlisted-folders` prints `/tools/@Shape/helpers/` when it brings such code, at both releases; a row of its table shows it.
- [ ] CHF-72 is `done`, with a line under its comments naming this PR.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The gauntlet is run, since this changes the lookup, and each difference from the baseline is explained in the PR.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: pulled into the stack by the maintainer, with the other open characterization tickets.
- 2027-01-01: built on the branch `1.0-pr-41-code-below-a-class-subfolder`, draft PR [#445](https://github.com/sphinx-contrib/matlabdomain/pull/445). The runs are `tests/matlab_runs/matlab-checks-30.md`: R2024a, R2024b, R2025b, R2026a and R2026b. R2025a is not installed on the author's system and was not run; R2024b and R2025b, on each side of it, agree. The run also found that a class file directly in such a namespace folder (`/@C/sub/+ns/F.m`) is `MATLAB:m_class_filename` at every release, while a class folder there (`/@C/sub/+ns/@L/L.m`) is callable; `naming` follows both.
- 2027-01-01: done. PR 41 merged as [#445](https://github.com/sphinx-contrib/matlabdomain/pull/445).
