# MATLAB checks 3 (R2026b): badly named folders, invalid names in class and private folders

Run on 2026-12-21 for ticket 02, with the `matlab` MCP server (R2026b). Files in a scratch folder `$D`, the current folder:

- `+1bad/f.m` and `+for/g.m`: functions returning text.
- `@9x/9x.m`: `classdef 9x`.
- `@Cls/Cls.m` (method `callBad`) and `@Cls/bad-name.m` (`function r = bad-name(o)`).
- `usePriv.m` calls `private/priv_ok.m`; `private/bad-name.m` is a script.
- `+ok/h.m`: a control.

```
what($D).packages : for, ok          (no 1bad)
what($D).classes  : Cls              (no 9x)
feval('1bad.f')   -> [MATLAB:feval:invalidFunctionName] Invalid function name '1bad.f'.
feval('for.g')    -> for g ran
str2func('for.g') -> for g ran
feval('9x')       -> [MATLAB:feval:invalidFunctionName] Invalid function name '9x'.
feval('bad-name', Cls()) -> [MATLAB:feval:invalidFunctionName] Invalid function name 'bad-name'.
which 1bad.f      -> ""
which for.g       -> $D/+for/g.m
exist('for.g')    -> 0
methods('Cls')    -> Cls, callBad    (no bad-name)
what($D/@Cls).m   -> Cls.m           (no bad-name.m)
what($D/+for).m   -> g.m
meta.package.fromName('for') -> 1 function
meta.package.fromName('1bad') -> empty
help for.g        -> "for.g is a function." with its signature
```

Results:

- A `+` or `@` folder whose name is not a valid name (`+1bad`, `@9x`) is invisible to MATLAB: `what` does not list it, `which` and `feval` cannot reach anything in it.
- `+for/` is listed by `what` and reached by `which`, `help`, `meta.package` and `feval('for.g')`, but the second run below shows that the call `for.g()` written in code does not parse.
- An invalid name in a class folder (`@Cls/bad-name.m`) is no method: `methods` and `what` leave it out.

## Keywords in namespaces (second run, same day)

Raised by the maintainer: "namespaces that begin with keywords don't work but intermediate keywords do". `feval` succeeding is no proof of calling; the test is the call written in code. Each call below sits in its own function file `tN.m`, run from the current folder.

```
t1  r = for.g();                    -> [MATLAB:m_illegal_reserved_keyword_usage] (parse error; checkcode SYNER "Parse error at FOR")
t2  r = a.for.g();                  -> a.for.g ran
t3  r = a.end.g();                  -> a.end.g ran
t4  r = a.for();   (+a/for.m is a function) -> [MATLAB:m_illegal_reserved_keyword_usage] in for.m line 1 (its function line)
t5  a.end          (+a/end.m is a script)   -> the script ran
t6  import a.for.*; r = g();        -> a.for.g ran
t7  import for.*;   r = g();        -> for.g ran
eval('for.g()')                     -> Illegal use of reserved keyword "for".
what($D/+a): m = end.m, for.m; packages = end, for
which a.for.g / a.end.g / a.for     -> each file
```

Results:

- A namespace whose first name is a keyword (`+for/`) cannot be called in code: `for.g()` does not parse. Only `feval`, `str2func` and `import for.*` reach it.
- A keyword later in the name works, in the middle or as the last namespace: `a.for.g`, `a.end.g`.
- A keyword as a file's own name in a namespace: a function (`+a/for.m`) never runs, its `function` line does not parse; a script (`+a/end.m`) runs as `a.end`.

## Keyword-named scripts and help-only files (third run, 2026-12-22)

Raised by the maintainer: a keyword-named file can only be a help-only file, since no file with code runs. Scripts `+k/for.m`, `+k/if.m`, `+k/while.m`, `+k/end.m`, `+k/function.m`, `+k/classdef.m` each hold `disp('k.<word> ran')`; each is called in code from its own function file (`function u_for() / k.for / end`). On the path, in `top/`: a help-only `for.m` (`% FOR  my empty keyword script help`) and a script `while.m` with code.

```
k.for, k.if, k.while, k.end, k.function, k.classdef in code -> each prints "k.<word> ran"
feval('while')  (top/while.m, code)   -> top while ran
feval('for')    (top/for.m, help-only) -> nothing printed, no error
which for / which while              -> built-in (.../lang/for), built-in (.../lang/while)
help for                             -> "for  my empty keyword script help"   (the project's file, not the keyword's help)
help while                           -> "while is a script."                  (the project's file)
```

Results:

- A keyword-named script with code runs: in a namespace when called in code (`k.for`), at the top level only through `feval('while')`, since `while` written in code is the keyword.
- A keyword-named function never runs (second run: its `function` line does not parse).
- A keyword-named file on the path takes over `help <keyword>`, help-only or not; `which` still names the built-in.

## Keyword-named files by object type (fourth run, 2026-12-22)

`while.m` as a script (`disp`), a function (`function while()`) and a class (`classdef while` with a constructor), each alone on the path; then the same three as `+ks/while.m`, `+kf/while.m`, `+kc/while.m`, called in code (`ks.while`) and with `feval('ks.while')`.

```
top-level script   feval('while') -> script while ran      str2func('while')() -> script while ran
top-level function feval / str2func -> [MATLAB:m_illegal_reserved_keyword_usage] File: while.m Line: 1 Column: 10
top-level class    feval / str2func -> [MATLAB:m_illegal_reserved_keyword_usage] File: while.m Line: 1 Column: 10
run(<full path>) on any of the three -> [MATLAB:run:FileNotFound] ... while.m not found.
+ks/while.m script   ks.while in code -> script while ran   feval('ks.while') -> script while ran
+kf/while.m function ks.while in code / feval -> [MATLAB:m_illegal_reserved_keyword_usage] File: while.m Line: 1 Column: 10
+kc/while.m class    in code / feval -> [MATLAB:m_illegal_reserved_keyword_usage] File: while.m Line: 1 Column: 10
```

Result: of keyword-named files, only scripts run: at the top level through `feval` or `str2func`, in a namespace also when called in code. A keyword-named function or class never runs, called in code or through `feval`: its declaration line does not parse. `run` with a path finds none of them.

## `end` as a function or class name (fifth run, 2026-12-22)

Asked by the maintainer: is a keyword-named function or class in a namespace callable, as `nm1.nm2.end`? `+nm1/+nm2/end.m` as `function r = end()`, then as `classdef end` with a constructor, each on the path alone, called in code (`x = nm1.nm2.end;`) and with `feval`; then `end.m` as a function at the top level.

```
+nm1/+nm2/end.m function  in code -> fn nm1.nm2.end ran      feval -> runs     checkcode: nothing
+nm1/+nm2/end.m class     in code / feval -> [MATLAB:m_illegal_reserved_keyword_usage] File: end.m Line: 1 Column: 10
                          checkcode L1 SYNER "Parse error at END"
top-level end.m function  feval('end') -> top fn end ran     str2func('end')() -> top fn end ran
                          addpath warns "Function end has the same name as a MATLAB built-in"
                          x(end) still works; after rmpath fullfile('a','b') -> a/b
```

Result: `end` differs from the other keywords. A function may be named `end` (MATLAB lets a class overload `end`, and the function line parses), so `end.m` as a function runs, in a namespace when called in code and at the top level through `feval`. A class named `end` never parses. The fourth run showed that a function or class named `while` never runs.

## Members MATLAB sees that are not in the class's file (sixth run, 2026-12-22)

For Q52. `@C/C.m` (`classdef C < handle`, method `a`), `@C/b.m` (a method file), `@C/pm.p` (a method file P-coded, its `.m` deleted), `@C/mx.mexa64` (a shipped MEX file copied in, no `.m`); `@D/D.m` (`classdef D < dynamicprops`).

```
methods(C)          -> C, a, addlistener, b, delete, eq, findobj, findprop, ge, gt, isvalid, le, listener, lt, mx, ne, notify, pm
?C MethodList, defined in C -> a, C, b, mx, pm, empty
what(@C)            -> m = C.m, b.m   p = pm.p   mex = mx.mexa64
o = C(); o.pm()     -> 3
help C.pm           -> "C/pm is a function."
help C.mx           -> "mx is a MEX-file."
help C.addlistener  -> "C/addlistener - Create event listener bound to event source"   (inherited from handle)
x = D(); addprop(x,'extra'); properties(x) -> extra      properties('D') -> (none)
```

Result: a class has members that no `.m` file of the project declares: methods in P-files or MEX files of its class folder (`methods` and the metaclass list them as the class's own), members inherited from MATLAB's classes (`handle`), and dynamic properties, which exist on an instance only.

## A script whose local functions come first (seventh run, 2026-12-22)

For Q53. `lfirst.m`: `function r = helper() / r = 7; / end`, a blank line, then `disp(helper())`. Run with `matlab-r2025b -batch` (the shell command; the version-named MCP servers were off).

```
25.2.0.3177638 (R2025b) Update 5
lfirst          -> 7
nargin('lfirst') -> [MATLAB:nargin:isScript] lfirst is a script.
r = lfirst()    -> [MATLAB:scriptNotAFunction] Execution of script lfirst as a function is not supported
checkcode       -> nothing
```

After the maintainer repaired R2024b, the same probe with `matlab-r2024b -batch`:

```
24.2.0.3361896 (R2024b) Update 10
lfirst          -> 7
nargin('lfirst') -> [MATLAB:nargin:isScript] lfirst is a script.
r = lfirst()    -> [MATLAB:scriptNotAFunction] Execution of script lfirst as a function is not supported
```

Result: in R2024b, R2025b and R2026b (third review, E1), a file whose local functions come first and whose top level has code after them is a script. The same in R2024a and R2026a, run on 2026-12-23 ([checks 10](../../../tests/matlab_runs/matlab-checks-10.md), section 3). (Two earlier attempts with R2024b, before the repair, did not finish starting.)
