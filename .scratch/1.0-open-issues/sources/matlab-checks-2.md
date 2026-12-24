# MATLAB checks 2 (R2026b)

`version` -> `26.2.0.3476561 (R2026b) Update 3`. Files in <scratchpad>/matlab-checks-2/.
`evalc('help ...')` already emits `<a href=...>` (`feature('hotlinks')` is 1).

## 1. "See also" with file names

c1/: `scale.m`, `tools/scale.m`, `Cls.m` (method `method`), and `caller.m`:

```
%CALLER Calls scale.
%   This prose line mentions scale.m and scale and Cls.m outside See also.
%
%   See also scale.m, scale, tools/scale.m, Cls.m, Cls.method
```

`help caller` (cwd = c1):

```
    This prose line mentions scale.m and scale and Cls.m outside See also.
    See also <a href="matlab:help scale.m -displayBanner">scale.m</a>, <a href="matlab:help scale -displayBanner">scale</a>, <a href="matlab:help tools/scale.m -displayBanner">tools/scale.m</a>, <a href="matlab:help Cls -displayBanner">Cls</a>, <a href="matlab:help Cls/method -displayBanner">Cls/method</a>
```

- All five link. The visible text is rewritten for two of them: `Cls.m` -> `Cls`, `Cls.method` -> `Cls/method`. `scale.m` and `tools/scale.m` keep their `.m`.
- The prose line is not linked.
- Links appear only when the name resolves. caller2 had `See also nosuch.m, nosuch, nodir/nosuch.m, scale.p, Cls.nomethod, Cls.method, tools/scale`, and only `Cls/method` was linked.
- `tools/scale.m` resolves only from the current folder. With c1 added to the path and cwd = parent folder, it showed as plain `tools/scale.m` while the others still linked. `tools/scale` without `.m` never links.
- Link targets: `help scale.m` gives scale's help plus an "Other uses of scale" link (polyshape/scale). `help tools/scale.m` gives the same help. `help Cls.m` gives the same output as `help Cls`. `help Cls/method` gives "method A method."

## 2. `+pkg/f.m` vs class `pkg` with static `f`

`+pkg/f.m` contains `disp('ns')` with help "namespace f help.". `pkg.m` has `methods (Static) f` with `disp('class')` and help "class static f help.".

| layout                        | `pkg.f` prints | `help pkg.f`         | `which pkg.f`                                                                  |
| ----------------------------- | -------------- | -------------------- | ------------------------------------------------------------------------------ |
| A: both in c2a                | `ns`           | namespace f help.    | `c2a/+pkg/f.m  % static method or namespace function` (`-all` lists only this) |
| B: class folder first on path | `ns`           | namespace f help.    | `c2b/+pkg/f.m`                                                                 |
| C: namespace folder first     | `ns`           | namespace f help.    | `c2b/+pkg/f.m`                                                                 |
| D: class only                 | `class`        | class static f help. | `c2cls/pkg.m  % static method or namespace function`                           |

The namespace function always wins, whatever the path order, and the class method disappears from `which -all`.
In case A, `help pkg` shows the namespace listing ("Contents of pkg namespace: f - namespace f help.") plus a "Documentation for pkg" link, not the class help. `meta.class.fromName('pkg').MethodList` is still `f,pkg,empty`.

## 3. Namespace member order

`+ns/`: zed.m, Apple.m, banana.m, Cherry.m (functions), Mix.m (classdef), and `+inner/g.m`.

```
what('ns').m        : Apple.m Cherry.m Mix.m banana.m zed.m      (ASCII, classes mixed in; .classes empty)
what('ns').packages : inner
what ns (display)   : "MATLAB Code files..." Apple Cherry Mix banana zed / "Namespaces..." inner
meta.package FunctionList: Apple, banana, Cherry, zed   (case-insensitive order, names unqualified)
meta.package ClassList   : ns.Mix                        (qualified)
meta.package PackageList : ns.inner                      (qualified)
dir(+ns)            : +inner . .. Apple.m Cherry.m Mix.m banana.m zed.m
```

`help ns` (no Contents.m) lists the members in ASCII order with names right-aligned and the sub-namespace last. Each link targets the full file path:

```
Contents of <strong>ns</strong> namespace:
 <a href="matlab:help /…/c3/+ns/Apple.m -displayBanner">Apple</a> - help line.
<a …Cherry.m…>Cherry</a> - help line.
   <a …Mix.m…>Mix</a> - a class.
<a …banana.m…>banana</a> - help line.
   <a …zed.m…>zed</a> - help line.
 <a href="matlab:help /…/c3/+ns/+inner -displayBanner">inner</a> - ns.inner is a namespace.
```

(The H1 text loses its leading word: `%APPLE help line.` shows as "help line.")

## 4. Keyword-named files and long names

Function files `for.m`, `end.m`, `if.m` (`function for()` …):

```
what(pwd).m : end.m for.m if.m (plus the long names): all listed
exist('for')=5 exist('for.m','file')=2   which for: built-in (.../lang/for)   which for.m: .../c4_for/for.m
exist('if') =5 exist('if.m','file') =2   which if : built-in (.../lang/if)    which if.m : .../c4_if/if.m
exist('end')=5 exist('end.m','file')=2   which end: .../c4_end/end.m  (user file shadows!)
feval('for'|'if'|'end') -> Error: File: for.m Line: 1 Column: 10  Illegal use of reserved keyword "for".
str2func('for')()       -> same parse error
run('for.m') / run(fullpath) -> "MATLAB cannot run this file because built-in (.../lang/for) shadows it."
help for.m / help for (cwd has for.m) -> "<strong>for</strong> keyword-named."  (user help, not keyword help)
```

- A function file named after a keyword can never be called: its `function` line does not parse.

> **Corrected on 2026-12-22** by [MATLAB checks 3](../../../tests/matlab_runs/matlab-checks-3.md), runs four and five, in R2026b:
>
> - `run(<full path>)` on a keyword-named file gives `MATLAB:run:FileNotFound`, not the shadowing error above; the shadowing error comes from `run('for.m')`.
> - A function named `end` does run, at the top level through `feval` and in a namespace (`a.end`); every other keyword-named function does not.

- `end.m` in the current folder prints "Warning: Function end has the same name as a MATLAB built-in" and breaks unrelated code. `fullfile('a','b')` fails with "All inputs must be strings, character vectors, or cell arrays of character vectors." (fullfile.m does `theInputs(end) = ''`). Because of this, `help for.m` failed when end.m sat in the same folder. `for.m` and `if.m` alone do not break fullfile.
- Script files `for.m` / `if.m` (no function line): `feval('for')` prints `ran for script`, `feval('if')` prints `ran if script`, `run('for.m')` fails with the shadowing error, `help for.m` shows "for script.", and `what` lists them.

Long names: `namelengthmax` = **2048** in R2026b.

```
-- len 64: isvarname=1 exist=2  feval -> ran64  direct call -> ran64  struct field len 64
-- len 70: isvarname=1 exist=2  feval -> ran70  direct call -> ran70  struct field len 70
```

`what` lists both. Names of 64 and 70 characters are fully valid; the 63-character limit no longer applies.
