# MATLAB checks 17 (R2024b and R2026b): what a file is, and the files MATLAB reads by name

Run on 2026-12-24 on Linux (`glnxa64`) with [file_kinds.m](file_kinds.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

What R2026b printed is below, with the license line and the warnings that a P-file is older than its `.m` file left out. R2024b printed the same, but for a blank line after `ans =` and "Contents of zqlower" in section 5. The lines of one output are joined with `/`.

Sections 2 to 5 repeat, with one script, runs made by hand in R2026b on 2026-12-21 and 2026-12-22, with the same results. Sections 1, 6 and 7 are new.

## 1. empty files, files of comments, and files with code

```
zqempty: no byte at all
    nargin -> [MATLAB:nargin:isScript]
    as a command -> (nothing printed)
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> zqempty is a script.
zqblank: white space only
    nargin -> [MATLAB:nargin:isScript]
    as a command -> (nothing printed)
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> zqblank is a script.
zqhelp: a comment only
    nargin -> [MATLAB:nargin:isScript]
    as a command -> (nothing printed)
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQHELP Help only.
zqscript: a script
    nargin -> [MATLAB:nargin:isScript]
    as a command -> ran
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQSCRIPT A script.
zqfun: a function
    nargin -> 0
    as a command -> ans = / 1
    r = f() -> 1
    help -> ZQFUN A function.
```

Result: MATLAB takes an empty file, a file of white space and a file with only comments for a script: `nargin` says so, running it does nothing and gives no error, and it cannot be called as a function.

## 2. local functions first, code after them

```
zqtop: a comment block at the top
    nargin -> [MATLAB:nargin:isScript]
    as a command -> 7
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQTOP Help at the top.
zqtouch: a block that touches the function
    nargin -> [MATLAB:nargin:isScript]
    as a command -> 7
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQTOUCH Help that touches the function.
zqnotop: no block at the top
    nargin -> [MATLAB:nargin:isScript]
    as a command -> 7
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQH Help inside the local function.
zqtwo: two functions, then code
    nargin -> [MATLAB:nargin:isScript]
    as a command -> 7
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> ZQH Help inside the local function.
zqcomment: only a comment after the function
    nargin -> 0
    as a command -> ans = / 7
    r = f() -> 7
    help -> ZQH Help inside the local function.
zqextra: one end too many
    nargin -> [MATLAB:m_illegal_reserved_keyword_usage]
    as a command -> [MATLAB:m_illegal_reserved_keyword_usage]
    r = f() -> [MATLAB:m_illegal_reserved_keyword_usage]
    help -> ZQH Help inside the local function.
zqbroken: code after it that does not parse
    nargin -> [MATLAB:m_unbalanced_parens]
    as a command -> [MATLAB:m_unbalanced_parens]
    r = f() -> [MATLAB:m_unbalanced_parens]
    help -> ZQH Help inside the local function.
```

Result:

- A file whose local functions come first and that has code at its top level after them is a script. A comment after the functions is no code: such a file is a function.
- Its `help` is the first comment block. That is the block at its top, also one that touches the function. Without one, `help` shows the help inside the first local function. matlabdomain does not follow the last: such a script has no help text, because the text is about the local function.
- A file with a syntax error, in the code after the functions or as an `end` too many, does not run at all, so MATLAB does not say what it is.

## 3. a P-file or a MEX file of the same name beside the .m file

```
zqphelp
    which -> zqphelp.p
    exist -> 6
    r = f() -> the P-file ran
    help -> ZQPHELP Help only, beside a P-file.
zqpcode
    which -> zqpcode.p
    exist -> 6
    r = f() -> the P-file ran
    help -> ZQPCODE A function beside a P-file.
zqponly
    which -> zqponly.p
    exist -> 6
    r = f() -> the P-file ran
    help -> zqponly is a function.
zqmex
    which -> zqmex.mexa64
    exist -> 3
    help -> ZQMEX Help only, beside a MEX file.
```

Result:

- The P-file or MEX file runs, and `help` shows the text of the `.m` file beside it. So a help-only file there is the documentation of a function.
- A P-file beside a `.m` file with code runs too, and `help` shows the help text of the `.m` file.

## 4. startup.m and finish.m in the folder MATLAB starts in

```
    startup.m, finish.m -> startup ran / body / finish ran
    Startup.m, Finish.m -> body
    +zqs/startup.m -> body / zqs.startup ran
```

Result: MATLAB runs `startup.m` and `finish.m` of the folder it starts in. It does not run `Startup.m` and `Finish.m`, nor `startup.m` in a namespace folder, which is an ordinary function.

## 5. Contents.m, startup.m and finish.m by place and letter case

```
    help zqupper -> Folder help from Contents.m
    help zqlower -> Contents of folder zqlower: /  / contents - Text from contents.m / zqlf - A function.
    help zqns -> Namespace help from Contents.m
    help ZqG -> ZQG A class. /  / Documentation for ZqG / doc ZqG
    zqns.startup() -> zqns.startup ran
    finish(ZqG()) -> finish ran as a method
    Contents(ZqG()) -> Contents ran as a method
    methods('ZqG') -> Contents ZqG finish
```

Result:

- `Contents.m` is the help of a plain folder and of a namespace folder.
- `contents.m` is an ordinary file: `help` lists it among the others.
- In a class folder `finish.m` and `Contents.m` are methods.

## 6. the first line of code and the rest do not agree

```
zqvar: function = 1;
    nargin -> [MATLAB:m_invalid_lhs_of_assignment]
    as a command -> [MATLAB:m_invalid_lhs_of_assignment]
    r = f() -> [MATLAB:m_invalid_lhs_of_assignment]
    help -> zqvar.m is not a valid MATLAB file.
zqclass: classdef = 3;
    nargin -> [MATLAB:m_invalid_lhs_of_assignment]
    as a command -> [MATLAB:m_invalid_lhs_of_assignment]
    r = f() -> [MATLAB:m_invalid_lhs_of_assignment]
    help -> zqclass is a class. / obj = zqclass /  / Documentation for zqclass / doc zqclass
zqword: the word function alone
    nargin -> [MATLAB:m_unexpected_sep]
    as a command -> [MATLAB:m_unexpected_sep]
    r = f() -> [MATLAB:m_unexpected_sep]
    help -> zqword.m is not a valid MATLAB file.
zqnoend: a classdef without its end
    nargin -> [MATLAB:m_missing_end]
    as a command -> [MATLAB:m_missing_end]
    r = f() -> [MATLAB:m_missing_end]
    help -> zqnoend is a class. / obj = zqnoend /  / Documentation for zqnoend / doc zqnoend
zqmixed: a function without its end
    nargin -> 0
    as a command -> ans = / 1
    r = f() -> 1
    help -> zqmixed is a function. / r = zqmixed
```

Result: a file whose first line of code starts with `function` or `classdef` and does not declare one does not run. A `classdef` without its `end` does not run either, but `help` still knows it as a class.

## 7. three dots above the declaration, and a local function with the name of the file

```
zqdots: a line of three dots, then a function
    nargin -> 0
    as a command -> ans = / 7
    r = f() -> 7
    help -> zqdots is a function. / r = zqdots
zqdotc: a line of three dots, then a class
    nargin -> 0
    as a command -> ans = / zqdotc with no properties.
    r = f() -> [MATLAB:invalidConversion]
    help -> zqdotc is a class. / obj = zqdotc /  / Documentation for zqdotc / doc zqdotc
zqdotx: a line of three dots, then other code
    nargin -> [MATLAB:nargin:isScript]
    as a command -> ran
    r = f() -> [MATLAB:scriptNotAFunction]
    help -> zqdotx is a script.
zqsame: the first function has the name of the file, then code
    nargin -> [MATLAB:LocalFunctionNameSameAsFileName]
    as a command -> [MATLAB:LocalFunctionNameSameAsFileName]
    r = f() -> [MATLAB:LocalFunctionNameSameAsFileName]
    help -> ZQSAME Help inside the function.
zqsecond: the second function has the name of the file, then code
    nargin -> [MATLAB:LocalFunctionNameSameAsFileName]
    as a command -> [MATLAB:LocalFunctionNameSameAsFileName]
    r = f() -> [MATLAB:LocalFunctionNameSameAsFileName]
    help -> ZQH Help inside the local function.
zqlast: code, then a function with the name of the file
    nargin -> [MATLAB:LocalFunctionNameSameAsFileName]
    as a command -> [MATLAB:LocalFunctionNameSameAsFileName]
    r = f() -> [MATLAB:LocalFunctionNameSameAsFileName]
    help -> zqlast is a script.
```

Result:

- A line that starts with `...` is a comment above the declaration: the file is a function or a class. `help` finds no text in such a file, not even the comment in the function.
- A file with code at its top level and a function that has the file's own name does not run: MATLAB says `LocalFunctionNameSameAsFileName`, wherever the function stands. When the function is the first statement, `help` still shows its help.
