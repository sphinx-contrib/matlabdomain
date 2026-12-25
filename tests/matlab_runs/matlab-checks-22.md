# MATLAB checks 22 (R2024b, R2025b and R2026b): the search path

Run on 2026-12-25 on Linux (`glnxa64`) with [search_path.m](search_path.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2025b: 25.2.0.3177638, Update 5.
- R2024b: 24.2.0.3361896, Update 10.

All three printed the same, but for what sections 3 and 5 say. `matlab.toml` was run in R2026b only. Each function returns the folder of its file. An error is given by its identifier. Which superclass a class inherits is in [checks 5](matlab-checks-5.md).

## 1. private folder, current folder, addpath, path, addpath -end

```
current folder cur, path p1, p2: from a file with a private folder -> the private folder of the caller
current folder cur, path p1, p2: from a file without one           -> cur
path p1, p2                                                        -> p1
then addpath(top) and addpath(bottom, "-end")                      -> top
the same, with the current folder cur                              -> cur
only bottom left                                                   -> bottom
path p1, p2, then addpath(p1, "-end")                              -> p2
then addpath(p1)                                                   -> p1
path p1, p2: from a file of p2                                     -> p1
```

Result: the order is the private folder of the caller, the current folder, the folders in the order of the path. `addpath` puts a folder first, also one that is on the path already, and `addpath` with `-end` puts it last. A function's own folder gives nothing: `zqown` in `p2` reaches the file of `p1`.

## 2. a namespace over two folders

```
path a, b: zqpkg.both                                              -> a
path a, b: zqpkg.onlya                                             -> a
path a, b: zqpkg.onlyb                                             -> b
path b, a: zqpkh.both                                              -> b
current folder cur: zqpkg.both                                     -> cur
current folder cur: zqpkg.onlya                                    -> a
```

Result: a namespace is the union of its folders, and the first folder that has the name gives it. A namespace folder in the current folder comes first and hides nothing of the others. The order `b, a` uses a namespace `zqpkh` that no call had reached: after a call of `zqpkg.both`, a change of the path did not change what the same code reached.

## 3. what addpath takes

```
+zqns          -> left out, MATLAB:mpath:packageDirectoriesNotAllowedOnPath
@zqC           -> left out, MATLAB:mpath:methodDirectoriesNotAllowedOnPath
private        -> left out, MATLAB:mpath:privateDirectoriesNotAllowedOnPath
+zqns/private  -> left out, MATLAB:mpath:privateDirectoriesNotAllowedOnPath
resources      -> left out, MATLAB:mpath:resourcesDirectoriesNotAllowedOnPath
missing        -> left out, MATLAB:mpath:nameNonexistentOrNotADirectory
+zqns/plain    -> on the path
private/sub    -> on the path
@zqC/sub       -> on the path
zqinplain()                                                        -> +zqns/plain
zqprivsub()                                                        -> private/sub
zqclssub()                                                         -> ERROR MATLAB:UndefinedFunction
```

In R2024b and R2025b the last line is `zqclssub() -> @zqC/sub`.

Result: MATLAB refuses a namespace, class, private and `resources` folder, and takes a plain folder below one. A function in such a plain folder has a global name. Below a class folder R2026b does not run it, and R2024b and R2025b do ([checks 10](matlab-checks-10.md)).

## 4. a file in a folder off the path

```
run ex/zqdemo.m, which calls zqhelp                          -> ex
runtests tests/zqOffTest.m: the current folder               -> tests
tests on the path afterwards                                 -> 0
```

Result: while MATLAB runs a script or a test file, the folder of the file is the current folder. The folder does not stay on the path.

## 5. the folders of a project, in the order of the path

```
added:       zeta | Alpha | beta | Alpha/sub | _under | Alpha-x | Alpha.d | AlphaZ | Alpha b
matlab.toml: / | /zeta/ | /Alpha/ | /beta/ | /Alpha/sub/ | /_under/ | /Alpha-x/ | /Alpha.d/ | /AlphaZ/ | /Alpha b/
.prj:        / | /Alpha/ | /Alpha/sub/ | /Alpha b/ | /Alpha-x/ | /Alpha.d/ | /AlphaZ/ | /_under/ | /beta/ | /zeta/
```

In R2024b:

```
.prj:        / | /Alpha/ | /Alpha b/ | /Alpha-x/ | /Alpha.d/ | /Alpha/sub/ | /AlphaZ/ | /_under/ | /beta/ | /zeta/
```

Result: the root comes first, whether the project lists it (`.prj`) or not (`matlab.toml`). The folders of a `matlab.toml` keep their order. Those of a `.prj` project are sorted by character code: folder by folder in R2025b and R2026b, and as whole texts in R2024b.

## 6. genpath

```
made:    b | B | a | a/c | a/C | _x | a_b | a1 | a b | a-b | Z | .hidden | +p/plain | @c/sub | private/sub | resources/sub
genpath: / | /.hidden/ | /B/ | /Z/ | /_x/ | /a/ | /a/C/ | /a/c/ | /a b/ | /a-b/ | /a1/ | /a_b/ | /b/
```

Result: folder by folder, by character code. Namespace, class, private and `resources` folders are left out with everything below them. A folder whose name starts with `.` is in. The same on Windows: [the Windows record](windows-R2026b.md), section 2.

## 7. a file of another kind in a, and a .m file in b

```
a/f.p      and b/f.m: which -all -> a/zqkind1.p ; b/zqkind1.m
a/f.mlx    and b/f.m: which -all -> a/zqkind2.mlx ; b/zqkind2.m
a/f.mexa64 and b/f.m: which -all -> a/zqkind3.mexa64 ; b/zqkind3.m
a/f.slx    and b/f.m: which -all -> a/zqkind4.slx ; b/zqkind4.m
```

Result: a file of another kind in an earlier folder is what MATLAB runs. The project index does not know a `.p`, `.mlx`, MEX or `.slx` file, so there a name finds the `.m` file in the later folder. The MEX file and the model are placeholders; nothing was called.

Not run: macOS, R2026a, a project that refers to another project, and on Windows everything but `genpath`.
