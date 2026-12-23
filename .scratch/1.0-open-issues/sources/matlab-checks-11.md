# MATLAB checks 11: below a subfolder of a class folder (ticket 20)

Run on 2026-12-23 for [ticket 20](../issues/20-private-folder-below-a-class-subfolder.md), on Linux, with `matlab -batch` in R2024a, R2025b, R2026a and R2026b. The scripts are [priv_below_sub.m](priv_below_sub.m) (section 1) and [class_sub_edges.m](class_sub_edges.m) (section 2). To run them on a new release:

```bash
matlab -batch "cd <this folder>; priv_below_sub('<a new folder>'); class_sub_edges('<another new folder>')"
```

In both, `p` and the folder itself are on the path. R2024a and R2025b gave the same results, and so did R2026a and R2026b.

## 1. Private folders

Each folder has a function that calls a private function, a function that runs a private script and a function that makes an object of a private class. A public function with the private function's name is earlier on the path.

| Folder with a `private/` | R2024a, R2025b: function, script | R2026a, R2026b: function, script           |
| ------------------------ | -------------------------------- | ------------------------------------------ |
| `p/plain/`               | the private ones run             | the private ones run                       |
| `p/@ZqC/sub/`            | the private ones run             | the callers are `MATLAB:UndefinedFunction` |
| `p/@ZqC/sub/deeper/`     | the private ones run             | the callers are `MATLAB:UndefinedFunction` |
| `p/@ZqC/private/sub/`    | the private ones run             | the callers are `MATLAB:UndefinedFunction` |
| `p/+n/@ZqD/sub/`         | the private ones run             | the callers are `MATLAB:UndefinedFunction` |
| `p/@ZqC/+q/x/`           | the private ones run             | the private ones run (section 2)           |

The private class never works: `MATLAB:m_mcos_private` below `p/plain/`, and `MATLAB:m_class_filename` below a class folder wherever its caller runs.

Result: a private function or script below a subfolder of a class folder follows the version as the subfolder's own files do. The private one wins over the public one.

## 2. Which subfolders R2026a closes

Each folder has the function `zqf.m`, which calls a function in its own `private/`, the script `zqs.m` and the class `ZqK.m`. Each is called in code from the current folder.

| Folder                 | R2024a, R2025b: function, script | R2026a, R2026b: function, script |
| ---------------------- | -------------------------------- | -------------------------------- |
| `p/@ZqC/sub/`          | run                              | `MATLAB:UndefinedFunction`       |
| `p/@ZqC/private/sub/`  | run                              | `MATLAB:UndefinedFunction`       |
| `p/@ZqC/@ZqI/x/`       | run                              | `MATLAB:UndefinedFunction`       |
| `p/@ZqC/+q/@ZqI/x/`    | run                              | `MATLAB:UndefinedFunction`       |
| `p/+n/@ZqD/+q/x/`      | run                              | `MATLAB:UndefinedFunction`       |
| `p/@ZqC/+q/x/`         | run                              | run                              |
| `p/@ZqC/+q/x/y/`       | run                              | run                              |
| `p/@ZqC/+q/+r/x/`      | run                              | run                              |
| `p/@ZqC/+q/private/x/` | run                              | run                              |
| `p/@ZqC/x/+q/y/`       | run                              | run                              |

The class is `MATLAB:m_class_filename` in every row and every release.

Result: R2026a leaves some subfolders of a class folder open: in these rows, those below a namespace folder inside the class folder, when no class folder comes after the first namespace folder of the path. That pattern is read from the rows; no MathWorks text was looked for. `naming.md` calls a function or script in any subfolder of a class folder not callable from R2026a, and ticket 20 keeps that as a deviation.

## In real projects

None of the 15 projects in `test_slow/repos/` has a private folder below a subfolder of a class folder, or a namespace folder inside a class folder. One has a plain subfolder of a class folder: `file/@dirstruct/notyetconverted/` of vhlab-toolbox-matlab, with six files.

## Not run

- Windows and macOS.
- R2024b.
