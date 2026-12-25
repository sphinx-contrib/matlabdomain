# MATLAB checks 10: what depends on the release (ticket 19)

Run on 2026-12-23 for ticket 19 of the 1.0 open issues, on Linux, with `matlab -batch` in R2024a Update 9, R2024b Update 10, R2025b Update 5, R2026a Update 5 and R2026b Update 4. The scripts are [release_claims.m](release_claims.m), run in all five, and [mlapp_naming_rules.m](mlapp_naming_rules.m), run in all but R2025b. To run the first on a new release, then compare with the sections below:

```bash
matlab -batch "cd('<this folder>'); release_claims('<a new folder>')"
```

It takes about ten seconds. "In code" is a call in a function file of its own. Output is trimmed: paths are relative to the example's folder.

## Result

| Claim of ticket 19 | R2024a                                   | R2026a                            |
| ------------------ | ---------------------------------------- | --------------------------------- |
| 1                  | holds: the class folder wins             | holds: the path order decides     |
| 2                  | holds: callable, with `sub/` on the path | holds: not callable               |
| 3                  | holds: a script                          | the same                          |
| 4                  | holds: 63                                | holds: 2048                       |
| 5                  | holds, as R2024b                         | holds, as R2026b                  |
| 6                  | (not asked) the `function` line          | the `function` line, as in R2025b |
| 7                  | holds                                    | holds                             |

One thing differs from `sphinxcontrib/matlab/naming.md`, and no claim of the ticket covers it: before R2026a a private folder below a subfolder of a class folder works (section 2).

## 1. A class folder against a file of the same name

The path is `a`, `b`; the current folder is `cur`. `b/` holds the class folders `@zqfc`, `@zqsc`, `@zqcw`, `@zqone` and `@zqcc`. The other files: the functions `a/zqfc.m`, `cur/zqcw.m` and `b/zqone.m`, the script `a/zqsc.m`, the class file `a/zqcc.m`.

```
                      R2024a, R2024b, R2025b                 R2026a, R2026b
zqfc() in code        object of the class in b               function in a
which -all zqfc       b/@zqfc/zqfc.m ; a/zqfc.m              a/zqfc.m ; b/@zqfc/zqfc.m
zqcw() in code        object of the class in b               function in cur
which -all zqcw       b/@zqcw/zqcw.m ; cur/zqcw.m            cur/zqcw.m ; b/@zqcw/zqcw.m
zqsc in code          object of the class in b               script in a
which -all zqsc       b/@zqsc/zqsc.m ; a/zqsc.m              a/zqsc.m ; b/@zqsc/zqsc.m
zqone() in code       object of the class in b               function in b
which -all zqone      b/@zqone/zqone.m ; b/zqone.m           b/zqone.m ; b/@zqone/zqone.m
zqcc() in code        object of the class file in a          the same
which -all zqcc       a/zqcc.m ; b/@zqcc/zqcc.m              the same
```

In the three older releases each call but `zqcc()` gives the warning `MATLAB:class:AtFolderPrecedence`: "Class 'zqfc' is defined in a class folder and takes precedence over a function with the same name that is earlier on the MATLAB path. In a future release, class 'zqfc' will no longer be given precedence."

Result: R2026a is the release of the change, as MathWorks' page says. A class file that is earlier on the path wins over a class folder in all five.

## 2. A file in a plain subfolder of a class folder

`p/@ZqC/ZqC.m` has the methods `callFun`, which calls `zqsubf()`, and `callScript`, which runs `zqsubs`. `p/@ZqC/sub/` holds the function `zqsubf.m`, the script `zqsubs.m`, the class `ZqSubC.m` and the function `zqviapriv.m`, which calls `zqpriv()` of `p/@ZqC/sub/private/`.

Only `p` on the path: nothing in `sub/` is found, in any release (`MATLAB:UndefinedFunction`, from the methods too).

`@ZqC/sub` on the path as well, or as the current folder; both give the same:

```
                       R2024a, R2024b, R2025b                 R2026a, R2026b
zqsubf() in code       function in sub                        MATLAB:UndefinedFunction
zqsubs in code         script in sub                          MATLAB:UndefinedFunction
callFun(ZqC)           function in sub                        MATLAB:UndefinedFunction
callScript(ZqC)        script in sub                          MATLAB:UndefinedFunction
which zqsubf           p/@ZqC/sub/zqsubf.m                    (nothing)
zqviapriv() in code    private function below sub             MATLAB:UndefinedFunction
ZqSubC() in code       MATLAB:m_class_filename                the same
```

In R2026a and R2026b `addpath` takes the folder without a warning, and `path` lists it.

Results:

- `class_subfolders_callable` is right: `True` before R2026a, for a function and for a script; a class in a subfolder is not callable in any release. Before R2026a the file is found as any file is: when its own folder is on the path or is the current folder. Being in the class folder gives it nothing, not even for the class's methods.
- **Differs from `naming.md`.** Before R2026a a function in `@C/sub/` calls a function in `@C/sub/private/`. `naming.md` gives that private file no name ("Here a plain folder below a class folder never gives names, whatever the version").

## 3. Local functions first, code after them

`zqlfirst.m` is `function r = zqhelper()`, `r = 7;`, `end`, a blank line, `disp(zqhelper())`. The same in all five releases:

```
zqlfirst            -> 7
nargin('zqlfirst')  -> MATLAB:nargin:isScript: zqlfirst is a script.
r = zqlfirst()      -> MATLAB:scriptNotAFunction
```

## 4. Long names, and the keywords

A function file and a namespace folder of 63, 64 and 200 characters, called in code:

```
                    R2024a, R2024b                                      R2025b, R2026a, R2026b
namelengthmax       63                                                  2048
63 characters       both run                                            both run
64, 200             file:     MATLAB:UndefinedFunction                  both run
                    + folder: MATLAB:undefinedVarOrClass
                    both with the warning MATLAB:namelengthmaxexceeded
```

MATLAB cuts a longer name in code to 63 characters and looks for the cut name. So with a file of that cut name on the path, the call runs that file: a first version of the script had one, and "ran" was the wrong file.

`iskeyword` lists the same 20 words in all five releases, those of `naming.md`: `break case catch classdef continue else elseif end for function global if otherwise parfor persistent return spmd switch try while`.

## 5. The signature `help` shows

`zqnohelp.m` is `function [total, count] = zqnohelp(x, y)` without help. `zqargs.m` is `function r = zqargs(x, opts)` with an `arguments` block (`x` with a default, `opts.Name` with a default) and no help; `zqargshelp.m` is the same with help.

```
help zqnohelp     all five:              [total, count] = zqnohelp(x, y)
help zqargs       R2024a to R2026a:      r = zqargs(x, opts)
                  R2026b:                r = zqargs
                                         r = zqargs(x)
                                         r = zqargs(___, Name, Value)
help zqargshelp   all five:              ZQARGSHELP Has help.
```

Result: the syntax lines from an `arguments` block are new in R2026b, so the deviation counts for R2026b only.

## 6. Which block is the help, and the encoding

The files of [checks 4](matlab-checks-4.md), checks 1 and 4, under other names. The same in all five releases, and the same as there: a method file and a function file take the block before `function`, and the block after when it is the only one; a method in a `classdef` takes only the block after its `function` line. A help line with the byte `0xE9`, which is not valid UTF-8, is read as ISO-8859-1 (`é`), and `0xC3 0xA9` as UTF-8 (`é`), with `DefaultCharacterSet` `UTF-8`. This byte is `é` in windows-1252 too: [checks 4](matlab-checks-4.md), section 4, has the correction.

## 7. Apps

`mlapp_naming_rules.m` again. Every row that R2026b gives is in [checks 9](matlab-checks-9.md) already. Apart from the line with the version, the output differs in one case of its table, a private `while` file beside the caller:

- R2024a against R2024b: the text of `help while` ("WHILE Repeat statements an indefinite number of times." against "--- help for MATLAB keyword while ---").
- R2026a against R2026b: `feval('while')` gives no error in R2026a and `MATLAB:UndefinedFunction` in R2026b.

Both are the same for `.mlapp` and `.m`. Result: an app is named as a class file is in R2024a and R2026a too, and the order of files of one name is the same.

## Not run

- Windows and macOS.
- R2025a, where `namelengthmax` became 2048 by MathWorks' documentation: R2024b has 63 and R2025b 2048.
- The apps in R2025b.
