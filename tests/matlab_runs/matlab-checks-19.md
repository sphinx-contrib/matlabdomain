# MATLAB checks 19 (R2024b and R2026b): which names MATLAB can call

Run on 2026-12-24 on Linux (`glnxa64`) with [callable_names.m](callable_names.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed what is below, with the license line and the line of the version left out. Each call stands in the code of a function file of its own, unless the line says otherwise. An error is given by its identifier.

Sections 1 and 3 repeat, with one script, runs made by hand in R2026b on 2026-12-22, with the same results: `@C/end.m`, `@C/for.m`, and who sees a private file. More of the naming rules is in [checks 1](matlab-checks.md), [2](matlab-checks-2.md), [3](matlab-checks-3.md), [9](matlab-checks-9.md) and [18](matlab-checks-18.md).

## 1. method files named like a keyword

```
  e(end), @ZqE/end.m: 13
  for(obj), @ZqF/for.m: MATLAB:m_illegal_reserved_keyword_usage
  feval('for', obj): MATLAB:m_illegal_reserved_keyword_usage
  while(obj), @ZqS/while.m, a script: MATLAB:invalidConversion
  feval('while', obj): MATLAB:scriptNotAFunction
  methods(ZqE): ZqE, end, subsref
  methods(ZqF): ZqF, for
  methods(ZqS): ZqS, while
```

A method file named `end` overloads `end` in an index. A method file with another keyword name is among the methods of its class. The one here cannot be called: `for(obj)` is read as the keyword, and `feval` fails too, since the file declares `function r = for(obj)`, which does not parse. A function file that declares another name is called with a dot (section 2b).

## 2. files named like a keyword in a namespace

```
  zqn.for, a script: ran
  zqn.while, a script whose local function comes first: ran
  zqn.end, a function: ans = / 'end ran'
  zqn.if, a function: MATLAB:m_illegal_reserved_keyword_usage
  zqn.try, a class: MATLAB:m_illegal_reserved_keyword_usage
  zqm.end, a class: MATLAB:m_illegal_reserved_keyword_usage
```

A script named like a keyword runs as `zqn.for`, also when its local functions come first. Of the functions here, which declare the name of their file, only `end` runs: `function if` does not parse. A function that declares another name runs (section 2b). A class runs under no keyword name, `end` included.

## 2b. functions in files named like a keyword, declared with another name

Added later on 2026-12-24, in the same two releases, with the same result in both. Each function file declares `function r = zqother(varargin)`, and the class file `classdef ZqOther`.

```
  zqo.switch(): switch ran
  zqo.end(): end ran
  zqo.case(), a class: MATLAB:m_class_filename
  p.switch(), @ZqP/switch.m: switch ran
  p.while, @ZqP/while.m, a script: MATLAB:scriptNotAFunction
  p.zqplain, @ZqP/zqplain.m, a script: MATLAB:scriptNotAFunction
  switch(p), @ZqP/switch.m: MATLAB:m_illegal_reserved_keyword_usage
  methods(ZqP): ZqP, switch, while, zqplain
  if(), at the top level: MATLAB:m_illegal_reserved_keyword_usage
  try(), private/try.m: MATLAB:m_illegal_reserved_keyword_usage
```

MATLAB names a function by its file, and allows a keyword after a dot. So a function in `+zqo/switch.m` or `@ZqP/switch.m` can be called with a dot when its declaration parses. At the top level and in a private folder no dot comes before the name, so it cannot. MATLAB lists a script in a class folder among the methods and refuses to run it, whatever its name.

## 3. who sees the files of a private folder

```
  a function of the parent folder: zqp ran
  the same, a private script: zqs ran
  a private function: zqp ran
  a private function, for private/private/: MATLAB:UndefinedFunction
  a function of a subfolder: MATLAB:UndefinedFunction
  a function of a namespace folder: MATLAB:UndefinedFunction
  a method, for the folder above @ZqC: MATLAB:UndefinedFunction
  a method, for @ZqC/private/: zqcp ran
  the parent folder, for a private class: MATLAB:m_mcos_private
  the same, for private/@ZqL/: MATLAB:UndefinedFunction
  the same, for private/@ZqM/ without classdef: MATLAB:UndefinedFunction
  the same, for private/+zqr/zqg.m: MATLAB:undefinedVarOrClass
  a private function, for private/@ZqL/: MATLAB:UndefinedFunction
  the same, for private/@ZqM/ without classdef: MATLAB:UndefinedFunction
  the same, for private/+zqr/zqg.m: MATLAB:undefinedVarOrClass
  the parent folder, for private/while.m, a script: MATLAB:m_unexpected_sep
  the same, for private/end.m, a function: MATLAB:m_improper_grouping
  command line, the parent as current folder: MATLAB:UndefinedFunction
  command line, private/ as current folder: zqp ran
```

A private function or script is seen by the functions of the parent folder and by those of the private folder itself, and by no other: not by a subfolder, a namespace folder or a class folder below the parent, and not by the command line in the parent folder. The command line sees it only with `private/` itself as the current folder. A private folder inside a private folder is seen by nobody, and neither is a class folder or a namespace folder in a private folder, not even by a private function. A private class is refused, and a private file named like a keyword cannot be called, a function named `end` included.

## 3b. below a namespace or class folder in a private folder

Added later on 2026-12-24, in the same two releases. The folders `private/+zqu/x/`, `private/@ZqR/x/` and `private/y/` are on the path. The results differ in one line, which gives both.

```
  a private function, for private/+zqu/+zqv/zqa.m: MATLAB:undefinedVarOrClass
  the same, for private/+zqu/@ZqN/: MATLAB:undefinedVarOrClass
  the same, for private/+zqu/private/zqi.m: MATLAB:UndefinedFunction
  the parent folder, for private/private/zqj.m: MATLAB:UndefinedFunction
  private/+zqu/x/ on the path, zqb.m: zqb ran
  private/@ZqR/x/ on the path, zqc.m: R2024b: zqc ran; R2026b: MATLAB:UndefinedFunction
  private/y/ on the path, zqe.m: zqe ran
  the same, y/+zqw/zqh.m: zqh ran
  the same, y/@ZqT/: ZqT
```

What section 3 shows for a class folder and a namespace folder directly in a private folder holds for one inside such a folder too, and for a private folder there. The code of the parent folder does not find `private/private/` either. An ordinary folder starts afresh: its files, and the namespace folders and class folders in it, are found once it is on the path, wherever it is. Only a subfolder of a class folder is closed from R2026a, as everywhere ([checks 18](matlab-checks-18.md)).

## 3c. in the private folder of a namespace, a class and a plain folder

Added later on 2026-12-24, in the same two releases, with the same result in both. The project folder and `private/x/` are on the path. Each line names the caller first, then the file it calls.

```
  +zqn3/zqc1.m, for +zqn3/private/zqn31.m: zqn31 ran
  the same, for +zqn3/private/+zqq3/zqn32.m: MATLAB:undefinedVarOrClass
  the same, for +zqn3/private/@ZqN3/: MATLAB:UndefinedFunction
  the same, for +zqn3/private/private/zqn34.m: MATLAB:UndefinedFunction
  a method, for @ZqD3/private/+zqq4/zqd32.m: MATLAB:undefinedVarOrClass
  the same, for @ZqD3/private/@ZqI3/: MATLAB:UndefinedFunction
  the same, for @ZqD3/private/private/zqd34.m: MATLAB:UndefinedFunction
  private/x/ on the path, for private/x/private/zqa3.m: zqa3 ran
  the same, for private/zqa1.m: MATLAB:UndefinedFunction
  for.zqe1(), +for/zqe1.m: MATLAB:m_illegal_reserved_keyword_usage
  feval('for.zqe1'), which calls +for/private/zqe2.m: zqe2 ran
  feval('for.zqe3'), private/x/+for/zqe3.m: zqe3 ran
```

What section 3 shows holds for the private folder of a namespace folder and of a class folder too: a namespace folder, a class folder or a private folder in it is found by nobody. `private/x/`, once it is on the path, has a private folder of its own and does not see the files of `private/`. Code cannot write a name that starts with `for.`, so it calls no function of `+for/`. `feval` reaches one by its name as text, and that function calls the files of `+for/private/`.

## 4. a class without classdef, a converter, and how a method is called

```
  class(ZqOld): ZqOld
  zqshow(ZqOld): zqshow of ZqOld ran
  methods(ZqOld): ZqOld, zqshow
  methods(ZqV): ZqV, zqk.Conv, zqrun
  zqrun(ZqV): zqrun ran
  ZqV.zqrun(ZqV): MATLAB:subscripting:classHasNoPropertyOrMethod
```

An `@` folder without a `classdef` makes a class, whose methods are its files. A method whose name holds a dot is in the list of methods. MATLAB calls a method in a method file by its own name, dispatched on its argument; `ZqV.zqrun`, the name matlabdomain shows, is no call.

## Not run

- Windows and macOS.
