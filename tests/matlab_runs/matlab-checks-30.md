# MATLAB checks 30: the code below a subfolder of a class folder (CHF-72)

Run on 2027-01-01 for ticket 19 of `.scratch/1.0-stack/` (PR 41, [CHF-72](../../.scratch/characterization/issues/72-code-below-a-class-subfolder.md)), on Linux, with `matlab -batch` in R2024a Update 9, R2024b Update 10, R2025b Update 5, R2026a Update 5 and R2026b Update 4. The script is [class_sub_code.m](class_sub_code.m):

```bash
matlab -batch "cd <this folder>; class_sub_code('<a new folder>')"
```

Each folder of the table is on the path with `p`, one at a time, and the calls are made in code from the current folder `cur/`. Below each folder are:

- a namespace folder `+zqn/` with a function `zqf` that calls `private/zqp.m`, a script `zqs`, a function `+zqr/zqg.m`, a class folder `@ZqL/` and a class file `ZqW.m`;
- a class folder `@ZqK/` with its `classdef` and a method file `zqm.m`;
- a function `zqh.m`, directly in the folder.

The names end in the folder's number, so that no class of one folder stays loaded for the next; the table leaves the number out. No two names of one folder differ only by case: the class file was first `ZqF.m`, beside `zqf.m`, and on Windows, which folds case, one overwrote the other. The five releases were run again with `ZqW.m` and gave this table. R2024a, R2024b and R2025b gave the same results, and so did R2026a and R2026b.

## 1. What runs

| Folder on the path    | `zqn.zqf`, `zqn.zqs`, `zqn.zqr.zqg`, `zqn.ZqL`, `ZqK`, `zqm` | `zqn.ZqW` (a class file)  | `zqh`, R2024a to R2025b | `zqh`, R2026a and R2026b   |
| --------------------- | ------------------------------------------------------------ | ------------------------- | ----------------------- | -------------------------- |
| `p/@ZqC/sub/`         | run                                                          | `MATLAB:m_class_filename` | runs                    | `MATLAB:UndefinedFunction` |
| `p/@ZqC/sub/deeper/`  | run                                                          | `MATLAB:m_class_filename` | runs                    | `MATLAB:UndefinedFunction` |
| `p/@ZqC/private/sub/` | run                                                          | `MATLAB:m_class_filename` | runs                    | `MATLAB:UndefinedFunction` |
| `p/@ZqC/@ZqI/x/`      | run                                                          | `MATLAB:m_class_filename` | runs                    | `MATLAB:UndefinedFunction` |
| `p/+n/@ZqD/sub/`      | run                                                          | `MATLAB:m_class_filename` | runs                    | `MATLAB:UndefinedFunction` |
| `p/@ZqC/+q/x/`        | run                                                          | `MATLAB:m_class_filename` | runs                    | runs                       |
| `p/plain/`            | run                                                          | runs                      | runs                    | runs                       |

`zqn.zqf` returned the text of the private function in every row: a private folder of such a namespace folder works too.

## 2. What follows

- A namespace folder or a class folder that stands directly in a plain folder gives names at every release, whatever class folders are above that plain folder. A plain folder ends the row of `+` and `@` folders, as on the search path.
- A class file that is not in a class folder of its own is never callable below a class folder, also in a namespace folder: `MATLAB:m_class_filename`. The class folder `@ZqL/` in the same namespace folder is callable.
- The files directly in a plain folder below a class folder follow `class_subfolders_callable`, as [matlab-checks-18.md](matlab-checks-18.md) found; `p/@ZqC/+q/x/` is the deviation that section 2 of that record names.

This matches the run of CHF-72 on `/tools/@Shape/helpers/`, in R2025b and R2026b: `ns.x10()` and `K2()` run at both, `h()` only in R2025b.

## Not run

- R2025a: not installed on this system. R2024b and R2025b, on each side of it, give the same results.
- Windows and macOS. The review of PR 41 ran R2026b on Windows with the class file renamed, and got the rows of `p/@ZqC/sub/` and `p/plain/` of this table.
