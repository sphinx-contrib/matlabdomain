# MATLAB checks (R2026b)

`version` -> `'26.2.0.3476561 (R2026b) Update 3'`. Files in
`/tmp/claude-1000/s/291969294072/scratchpad/matlab-checks/` (written `$D` below; output paths shortened to it).
Errors are caught as `[identifier]: message`. `help` output carries `<strong>`/`<a>` tags because hotlinks are on (`feature('hotlinks')` = 1).

## 1. Invalid file names (`$D/c1`, cwd)

Scripts `run-analysis.m`, `2fast.m`, `Odd.m.m` hold `disp('ran')`. `my-func.m` holds `function my-func / disp('ran') / end`.
Each was tried with `exist`, `which`, `run('n')`, `run('n.m')`, `run('./n.m')`, `run(<abs path>)`, `feval('n')` and `evalin('base','n')`.

```
run-analysis: exist=2 (also 'run-analysis.m'), which -> $D/c1/run-analysis.m
  run(any form) / evalin -> [MATLAB:TooManyOutputs]: Too many output arguments.   (stack top: R2026b/toolbox/matlab/lang/run.m line 100)
  feval -> [MATLAB:feval:invalidFunctionName]: Invalid function name 'run-analysis'.
2fast: exist=2, which -> $D/c1/2fast.m
  run(any form) / evalin -> [MATLAB:m_missing_operator]: Error: Unexpected 'fast'. Check for missing multiplication operator.
  feval -> [MATLAB:feval:invalidFunctionName]: Invalid function name '2fast'.
Odd.m(.m): exist('Odd.m')=0, which('Odd.m')=""; exist('Odd.m.m')=2, which('Odd.m.m') -> $D/c1/Odd.m.m
  run('Odd.m')    -> [MATLAB:run:FileNotFound]: Odd.m not found.
  run('Odd.m.m')  -> [MATLAB:run:FileNotFound]: Odd.m.m not found.
  run('./Odd.m.m') / run(abs) -> [MATLAB:run:CannotExecute]: RUN cannot execute the file './Odd.m.m'. RUN requires a valid MATLAB script
  feval('Odd.m')  -> [MATLAB:UndefinedFunction]: Unrecognized function or variable 'Odd.m'.
  evalin Odd.m    -> [MATLAB:undefinedVarOrClass]: Unable to resolve the name 'Odd.m'.
my-func: exist=2, which -> $D/c1/my-func.m
  run(any form) / evalin -> [MATLAB:UndefinedFunction]: Unrecognized function or variable 'my'.
  feval -> [MATLAB:feval:invalidFunctionName]: Invalid function name 'my-func'.
checkcode my-func.m L0 BDFIL: Invalid MATLAB file name. MATLAB file names must start with a letter, contain only letters, numbers, or underscores, and have no more than 2048 characters.
checkcode my-func.m L1 SEPEXR: Use a newline, semicolon, or comma before this statement.
From the parent folder: exist('run-analysis')=0. After addpath($D/c1): exist('run-analysis')=2 and exist('2fast')=2, which finds both.
```

Result: none of them run. `exist` and `which` find `run-analysis`, `2fast` and `my-func` (type 2, on the path or in the cwd), but `run` evaluates the base name as code: `run-analysis` becomes `run - analysis`, `2fast` is a parse error and `my-func` becomes `my - func`. `Odd.m.m` can't be found by the name `Odd.m`, and `run` with a path rejects it as not a valid script. `feval` rejects every invalid name.

## 2. Subfolder of a class folder (`$D/c2`)

`@Cls/Cls.m` defines method `callHelper` with `r = helper();`. `@Cls/sub/helper.m` holds `function r = helper(), r = 'helper ran'; end`.

```
o.callHelper -> ERROR [MATLAB:UndefinedFunction]: Unrecognized function or variable 'helper'.
helper() from cwd -> ERROR [MATLAB:UndefinedFunction]: Unrecognized function or variable 'helper'.
exist('helper')=0 which=""
which('@Cls/sub/helper')=""
which('Cls/sub/helper')=""
methods('Cls'): {'Cls'} {'callHelper'}
what('@Cls').m: {'Cls.m'}
run(@Cls/sub/helper.m) -> ERROR [MATLAB:run:CannotExecute]: RUN cannot execute the file '@Cls/sub/helper.m'. RUN requires a valid MATLAB script
```

Result: `@Cls/sub/helper.m` can't be seen from anywhere. It isn't a method, it isn't callable from a method, and `which`/`exist` can't find it.

## 3. Member order (`$D/c3/@Mix`)

Declaration order: properties `beta, Alpha, gamma, Delta`; methods `zed, Apple, banana, Cherry`, then the signature `extFile(obj)` with its body in `@Mix/extFile.m`.

```
--- properties(obj)          beta, Alpha, gamma, Delta
--- methods('Mix') display
Methods for class Mix:
Apple    Cherry   Mix      banana   extFile  zed
--- methods('Mix') return    Apple, Cherry, Mix, banana, extFile, zed
--- methods('Mix','-full')
Apple(obj)
Cherry(obj)
obj Mix
banana(obj)
extFile(obj)
zed(obj)
--- metaclass PropertyList   beta, Alpha, gamma, Delta
--- metaclass MethodList (Name / DefiningClass)
extFile Mix | Cherry Mix | banana Mix | Apple Mix | zed Mix | Mix Mix | empty Mix
--- help Mix
 <strong>Mix</strong> Mixed-case member order test.

    <a href="matlab:doc Mix">Documentation for Mix</a>
```

Result:

- Properties (`properties` and `PropertyList`) come in declaration order.
- `methods` (display, return value and `-full`) sorts case-sensitively in ASCII order, so uppercase names come before lowercase ones. It is not case-insensitive.
- `MethodList` is the exact reverse of declaration order. The `extFile` signature, declared last, comes first. The implicit `Mix` constructor and `empty` come after the declared methods.
- `help Mix` lists no members.
- `doc Mix` output can't be captured as text. `help2html` is undefined in R2026b, and I didn't dig into the internal doc API.

## 4. Property and method with the same name

(a) `$D/c4a/Both.m` declares property `m = 1` and method `function r = m(obj)` in the same classdef.

```
b = Both; | methods('Both') | properties('Both') | ?Both -> all ERROR [MATLAB:class:PropertyInUse]:
  Error: <a href="matlab: opentoline('$D/c4a/Both.m',6,9)">File: Both.m Line: 6 Column: 9</a>
  'm' is already defined as a property in the 'Both' class.
help Both.m -> OK (treated as file Both.m):  <strong>Both</strong> is a class. / obj = <strong>Both</strong> / Documentation link
help Both/m -> --- <strong>Both/m</strong> not found. Showing help for <strong>Both</strong> instead. ---
checkcode Both.m L6 REDEF: The current use of 'm' is inconsistent with its previous use or definition (line 3).
```

(b) `$D/c4b/@Odd/Odd.m` declares property `m = 1 % the m property`. `@Odd/m.m` holds `function r = m(obj) %M method in file; r = 2`.

```
o = Odd;              -> OK
v = o.m, w = m(o)     -> v = 1, w = 2
x = o.m()             -> x = 1          (dot syntax always gets the property)
methods('Odd')        -> Methods for class Odd:  Odd  m
properties('Odd')     -> Properties for class Odd:  m
help Odd.m            ->  <strong>m</strong> method in file
help Odd/m            ->  <strong>m</strong> method in file
?Odd MethodList       -> {'Odd'} {'m'} {'empty'};  PropertyList -> {'m'}
help Odd              ->  <strong>Odd</strong> class with property m and method file m.m (+ doc link)
```

Result: case (a) is a hard class-definition error (`MATLAB:class:PropertyInUse`) that every class-loading call hits. Case (b) gives no error at all. `m` shows up as both a method and a property, dot access `o.m` and `o.m()` returns the property, function syntax `m(o)` calls the method, and `help Odd.m` returns the method file's help, not the property comment.

## 5. "See also" in help (`$D/c5`)

```
% seeA.m                                   % seeB.m                 % seeC.m                 % seeD.m
%SEEA Help with see also mid-line.         %SEEB ...                %SEEC ...                %SEED ...
%   This relates to things, see also foo and bar.   %   See also disp, sum   %   see also disp, sum   %   See also: disp, sum,
%   More text here. See also: disp, sum                                                       %   max, min
```

`help` output (hotlinks on):

```
seeA:    This relates to things, see also foo and bar.
         More text here. See also: disp, sum                      <- no links
seeB:    See also <a href="matlab:help disp -displayBanner">disp</a>, <a href="matlab:help double.sum -displayBanner">sum</a>
seeC:    see also <a href="matlab:help disp -displayBanner">disp</a>, <a href="matlab:help double.sum -displayBanner">sum</a>
seeD:    See also: <a href="matlab:help disp -displayBanner">disp</a>, <a href="matlab:help double.sum -displayBanner">sum</a>,
         <a href="matlab:help double.max -displayBanner">max</a>, <a href="matlab:help double.min -displayBanner">min</a>
```

Result: you can see this in the text output, because hotlinks are on. `help` links the names only when "See also" begins the line (after `%` and spaces). The match ignores case (`see also` works), allows a colon after it (`See also:`), and links the continuation lines that follow. "See also" in the middle of a line is left as plain text, even when names follow it.

## 6. App in a class folder

Skipped. Creating a `.mlapp` isn't trivial without App Designer.
