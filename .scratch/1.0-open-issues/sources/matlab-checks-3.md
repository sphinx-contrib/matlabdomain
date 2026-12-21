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
