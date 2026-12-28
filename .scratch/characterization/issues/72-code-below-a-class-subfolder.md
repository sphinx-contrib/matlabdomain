# The code of a namespace or class folder below a class folder's subfolder has no name

Status: needs-triage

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

So R2026b calls the code of the namespace folder and the class folder, and none of the files directly in the folder, as `class_subfolders_callable` says. No release before R2026a was run.

## To decide

Whether 1.0 gives such code its MATLAB name (`ns.x10`, `K2`), and from which release. A name is what users type in roles, so this is the maintainer's. If it does:

- `naming`'s rule and table change, with a MATLAB run before R2026a;
- `walk.unlisted_folders` prints such a folder when it brings code of a namespace or class folder, and the page `unlisted-folders.rst` says so.

## Comments
