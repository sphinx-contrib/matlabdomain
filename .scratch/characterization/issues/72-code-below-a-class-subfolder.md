# The code of a namespace or class folder below a class folder's subfolder has no name

Status: done

Found by the agent review of PR 427 (finding 2 of the user pass, round 1). It is not from that PR: `naming` has had the rule since PR 26.

## What happens

`naming` gives no name to a namespace folder or a class folder that has a class folder above it, at every release (the second and third bullets of "A folder gives names" in `naming.md`). So in `/tools/@Shape/helpers/+ns/x10.m` and `/tools/@Shape/helpers/@K2/K2.m` neither file is callable, and a build that lists `/tools/@Shape/helpers/` gives `mat.not_callable` for both. `scmd unlisted-folders` follows the build and does not print the folder from R2026a on.

## What MATLAB does

R2026b Update 4, on Linux, with the folder on the path:

```matlab
addpath(fullfile(pwd, "src", "tools", "@Shape", "helpers"));
ns.x10()          % x10 ran
class(K2())       % K2
h()               % MATLAB:UndefinedFunction, for helpers/h.m
```

So R2026b calls the code of the namespace folder and the class folder, and none of the files directly in the folder, as `class_subfolders_callable` says. R2025b Update 5, on Linux, run the same way on 2026-12-28, calls all three, `h` too, as `class_subfolders_callable` says for a release before R2026a.

## To decide

Whether 1.0 gives such code its MATLAB name (`ns.x10`, `K2`), and from which release. A name is what users type in roles, so this is the maintainer's. If it does:

- `naming`'s rule and table change, with a MATLAB run before R2026a;
- `walk.unlisted_folders` prints such a folder when it brings code of a namespace or class folder, and the page `unlisted-folders.rst` says so.

## Comments

- 2026-12-28, decided by the maintainer: a fix. Match MATLAB: such code gets its MATLAB name (`ns.x10`, `K2`) where MATLAB calls it (run in R2025b and R2026b; R2024a to R2025a not yet), and `scmd unlisted-folders` prints a folder below a class folder's subfolder when it brings such code. Not built in PR 33 (#427).

- 2026-12-30: pulled into the stack by the maintainer: [its own ticket](../../1.0-stack/issues/19-pr-41-code-below-a-class-subfolder.md).

- 2027-01-01: fixed in PR 41, [#445](https://github.com/sphinx-contrib/matlabdomain/pull/445): the code of a namespace or class folder below a class folder's subfolder has its MATLAB name at every release, and `scmd unlisted-folders` prints the subfolder from R2026a too (`tests/matlab_runs/matlab-checks-30.md`).
