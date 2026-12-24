# MATLAB checks 6: the search path in the lookup rules (ticket 16)

Run on 2026-12-23 for [ticket 16](../issues/16-search-path-into-the-lookup-rules.md), with the `matlab` MCP server (R2026b Update 4) on Linux. Small files in a scratch folder; each function returns the path of its own file. The path and the current folder were restored after each run. Output is trimmed to the text.

## 1. A class, namespace or private folder as the current folder

`ex/zqplain.m`, `ex/+zqp/zqin.m`, `ex/@zqK/`, `ex/private/zqpriv.m`; nothing is on the path. Each name is called from the base workspace.

| Current folder | `zqplain()`         | `zqin()`            | `zqpriv()`            |
| -------------- | ------------------- | ------------------- | --------------------- |
| `ex/`          | found               | `UndefinedFunction` | `UndefinedFunction`   |
| `ex/+zqp/`     | `UndefinedFunction` | `UndefinedFunction` | `UndefinedFunction`   |
| `ex/@zqK/`     | `UndefinedFunction` | `UndefinedFunction` | `UndefinedFunction`   |
| `ex/private/`  | `UndefinedFunction` | `UndefinedFunction` | `ex/private/zqpriv.m` |

`run` and `runtests` on files in those folders:

```
run ex/+zqp/zqscr.m         -> MATLAB:run:CannotExecute
run ex/@zqK/zqscrk.m        -> MATLAB:run:CannotExecute
run ex/private/zqscrp.m     -> the current folder is ex/private; zqplain() is MATLAB:UndefinedFunction
runtests ex/+zqp/zqNsTest.m -> the current folder in the test is ex; zqplain() is found
runtests ex/@zqFT/zqFT.m    -> the current folder in the test is ex; zqplain() is found
```

Result: a `+` or `@` folder as the current folder finds nothing, not even its own files. MATLAB runs a test in one from the plain folder above it.

## 2. A superclass whose first file is a function

`v1/zqNear.m` is a function, `v2/zqNear.m` a class, `v3/zqSub.m` is `classdef zqSub < zqNear`; the path is `v1`, `v2`, `v3`.

```
zqSub -> MATLAB:class:InvalidSuperClass "... cannot be found on MATLAB's search path, or is shadowed by another file with the same name."
```

Result: the path chooses the file first, whatever it defines. MATLAB does not go on to the next file that is a class.

## 3. A member that only the shadowed class has

`v1/zqSt.m` and `v2/zqSt.m` are classes; only the second has the static method `extra`. The path is `v1`, `v2`.

```
zqSt.extra() -> MATLAB:subscripting:classHasNoPropertyOrMethod
```

Result: the file is chosen first, then its member.

## 4. "See also" in another letter case

`v1/zqscale.m`, `v2/zqScale.m`; the help says `See also ZQSCALE, zqscale, zqScale`.

| Path           | `ZQSCALE` links | `zqscale` links | `zqScale` links |
| -------------- | --------------- | --------------- | --------------- |
| `v1` then `v2` | `zqscale`       | `zqscale`       | `zqScale`       |
| `v2` then `v1` | `zqScale`       | `zqscale`       | `zqScale`       |

With `zqtwin.m` and `zqTwin.m` in one folder, `ZQTWIN` links `zqtwin`. One run; what decides there is not known.

Result: a name in its exact case is found first, in any folder. Without one, the path order chooses among the names that differ in case only.

## 5. A class in the current folder against a namespace function on the path

`cur/zqpk.m` is a class with the static method `f`, `path/+zqpk/f.m` a function; `cur` is the current folder, `path` is on the path.

```
zqpk.f()          -> path/+zqpk/f.m
which zqpk.f -all -> path/+zqpk/f.m only
```

Result: the namespace function wins over the current folder too, not only over the path order ([MATLAB checks 2](../../../tests/matlab_runs/matlab-checks-2.md), check 2).

## 6. A file that is not callable, first on the path

`v1/@zqF/sub/zqx.m` and `v2/zqx.m`; the path is `v1/@zqF/sub`, `v2`.

```
zqx()          -> v2/zqx.m
which zqx -all -> v2/zqx.m only
```

Result: a file that MATLAB cannot call for its place shadows nothing.

## Not run

Other releases than R2026b; Windows and macOS.
