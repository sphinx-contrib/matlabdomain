# MATLAB checks 20 (R2024b and R2026b): a class and a namespace of one name

Run on 2026-12-24 on Linux (`glnxa64`) with [class_namespace_twins.m](class_namespace_twins.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same. Each call stands in the code of a file of its own. An error is given by its identifier. What `help` adds about the documentation page of a class is left out.

That a namespace function wins over a static method is in [checks 2](matlab-checks-2.md), section 2. This run has the other pairs, and where the call stands.

## The files

The class `ZqT` stands beside the namespace folder `+ZqT/`:

| Name             | In the class                                  | In `+ZqT/`                                                                  |
| ---------------- | --------------------------------------------- | --------------------------------------------------------------------------- |
| on one side only | static method `m`, constant `P`, method `run` | function `f`, class `K`, namespace `+sub/` with a function `g`, a class `K` |
| `fs`, `Ks`       | static methods                                | a function, a class                                                         |
| `fc`, `Kc`       | constants                                     | a function, a class                                                         |
| `fq`             | an ordinary method                            | a function                                                                  |
| `nests`, `nestc` | a static method, a constant                   | namespaces, each with a function `x`                                        |

Five layouts:

1. `ZqT.m` beside `+ZqT/` in one folder.
2. `@ZqT/ZqT.m` beside `+ZqT/`, with a method file `@ZqT/mf.m`. `+ZqT/` has a function `mf` in every layout.
3. `ZqT.m` and `+ZqT/` in two folders of the path, the class first.
4. The same, the namespace first.
5. `+zqa/ZqT.m` beside `+zqa/+ZqT/`.

## 1. what each call reaches

Each call was made from a function outside, from a method of `ZqT`, from a function of `+ZqT/` and from one of `+ZqT/+sub/`. All four gave the same, and so did all five layouts (with `zqa.` before each name in the last).

```
ZqT()                -> object of ZqT
ZqT.f()              -> namespace function f
ZqT.K()              -> object of ZqT.K
ZqT.sub.g()          -> namespace function +sub/g
ZqT.sub.K()          -> object of ZqT.sub.K
ZqT.m()              -> static m
ZqT.P                -> constant P
ZqT.fs()             -> namespace function fs
ZqT.Ks()             -> object of ZqT.Ks
ZqT.nests()          -> static nests
ZqT.nests.x()        -> namespace function +nests/x
ZqT.fc               -> namespace function fc
ZqT.Kc               -> object of ZqT.Kc
ZqT.nestc            -> constant nestc
ZqT.nestc.x()        -> namespace function +nestc/x
ZqT.run(ZqT())       -> MATLAB:subscripting:classHasNoPropertyOrMethod
ZqT.fq(ZqT())        -> namespace function fq
run(ZqT())           -> method run
fq(ZqT())            -> method fq
o = ZqT(); o.m()     -> static m
o = ZqT(); o.fs()    -> namespace function fs
o = ZqT(); o.Ks()    -> object of ZqT.Ks
o = ZqT(); o.nests() -> static nests
o = ZqT(); o.fc      -> constant fc
o = ZqT(); o.Kc      -> constant Kc
o = ZqT(); o.nestc   -> constant nestc
o = ZqT(); o.fq()    -> method fq
o = ZqT(); o.f()     -> MATLAB:noSuchMethodOrField
f()                  -> MATLAB:UndefinedFunction
K()                  -> MATLAB:UndefinedFunction
sub.g()              -> MATLAB:undefinedVarOrClass
g()                  -> MATLAB:UndefinedFunction
m()                  -> MATLAB:UndefinedFunction
```

- **The class is `ZqT`,** also in the code of its namespace.
- **A function or a class of the namespace wins** over a static method, a constant and an ordinary method of its name. An object reaches its own constant and its ordinary method (`o.fc`, `o.fq()`), but not its static method: `o.fs()` runs the namespace function.
- **A static method and a constant win over a nested namespace** of their name. What is in that namespace is still reached: `ZqT.nests.x()`.
- **A bare name reaches nothing** in the namespace or the class, from inside either too.
- `ZqT.run(ZqT())` is no call: an ordinary method is called on an object.

In layout 2:

```
ZqT.mf()        -> namespace function mf
ZqT.mf(ZqT())   -> namespace function mf
mf(ZqT())       -> method file mf
```

## 2. an enumeration class

`ZqE` has the members `Only`, `Fe`, `Ke` and `Se`. `+ZqE/` has the functions `f` and `Fe`, the class `Ke` and the namespace `+Se/`.

```
ZqE.Only                           -> object of ZqE
ZqE.Fe                             -> namespace function Fe
ZqE.Ke                             -> object of ZqE.Ke
ZqE.Se                             -> object of ZqE
ZqE.Se.x()                         -> namespace function +Se/x
ZqE.f()                            -> namespace function f
```

An enumeration member loses against a function and a class, and wins over a nested namespace, as a constant does.

## 3. a function and a namespace of one name

`zqg.m` beside `+zqg/h.m`. The function `zqg.m` prints `namespace function none: zqg.m`: it is in no namespace.

```
zqg()                              -> namespace function none: zqg.m
zqg.h()                            -> namespace function h
zqg.nothere()                      -> MATLAB:lang:DotIndexingFunctionRequiresParentheses
which -all zqg -> fun/zqg.m
help zqg -> ZQG help of the namespace function.
which -all zqg.h -> fun/+zqg/h.m  % static method or namespace function
help zqg.h -> H help of the namespace function.
```

## 4. import

```
import ZqT.*; r = f();             -> namespace function f
import ZqT.*; r = K();             -> object of ZqT.K
import ZqT.*; r = sub.g();         -> namespace function +sub/g
import ZqT.*; r = m();             -> static m
import ZqT.*; r = P;               -> MATLAB:UndefinedFunction
import ZqT.*; r = fs();            -> namespace function fs
import ZqT.f; r = f();             -> namespace function f
import ZqT.m; r = m();             -> static m
import ZqT.fs; r = fs();           -> namespace function fs
import ZqT.sub.*; r = g();         -> namespace function +sub/g
import ZqT.sub.g; r = g();         -> namespace function +sub/g
import ZqT.K; r = K();             -> object of ZqT.K
```

`import ZqT.*` brings the functions, classes and namespaces of `+ZqT/` and the static methods of the class, and not its constants. `fs`, which both have, is then the function of the namespace.

## 5. which, help and the metadata

Layout 1:

```
which -all ZqT        -> one/ZqT.m  % ZqT constructor
which -all ZqT.f      -> one/+ZqT/f.m  % static method or namespace function
which -all ZqT.fs     -> one/+ZqT/fs.m  % static method or namespace function
which -all ZqT.fc     -> one/+ZqT/fc.m  % static method or namespace function
which -all ZqT.fq     -> one/+ZqT/fq.m  % static method or namespace function
which -all ZqT.m      -> one/ZqT.m  % static method or namespace function
which -all ZqT.P      -> one/ZqT.m  % ZqT constructor
which -all ZqT.K      -> one/+ZqT/K.m  % ZqT.K constructor
which -all ZqT.Ks     -> one/+ZqT/Ks.m  % ZqT.Ks constructor
which -all ZqT.sub    -> 'ZqT.sub' not found.
which -all ZqT.nests  -> one/ZqT.m  % static method or namespace function
which -all ZqT.sub.g  -> one/+ZqT/+sub/g.m  % static method or namespace function
```

```
help ZqT          -> ZQT help of the class.
help ZqT.f        -> F help of the namespace function.
help ZqT.fs       -> FS help of the namespace function.
help ZqT/fs       -> FS help of the namespace function.
help ZqT.fc       -> FC help of the namespace function.
help ZqT/fc       -> FC help of the namespace function.
help ZqT.fq       -> FQ help of the namespace function.
help ZqT/fq       -> FQ help of the namespace function.
help ZqT.m        -> M help of the static method.
help ZqT/m        -> M help of the static method.
help ZqT.P        -> P -  P help of the constant.
help ZqT.K        -> K help of the class in the namespace.
help ZqT.Ks       -> KS help of the class in the namespace.
help ZqT.sub      -> Contents of ZqT.sub namespace: / K - help of the class in the namespace. / g - help of the namespace function.
help ZqT.nests    -> ZqT.nests is a function. / r = ZqT.nests
help ZqT.sub.g    -> G help of the namespace function.
```

```
methods('ZqT') -> Ks ZqT fq fs m nests run
metaclass: methods fq run nests Ks fs m ZqT empty; properties P fc Kc nestc
metadata of the namespace: functions fq fc fs f mf; classes ZqT.K ZqT.Ks ZqT.Kc; namespaces ZqT.nestc ZqT.nests ZqT.sub
```

`which -all ZqT.fs` does not list the static method. `help` agrees with the call in layouts 1 to 4. In layout 5 it does not: `help zqa.ZqT.fs`, `fc` and `fq` give the help of the static method, the constant and the method, and `help zqa.ZqT.Ks` calls it a function, while the call reaches the function or class of the namespace. There, `which` does not find `zqa.ZqT.m` and `zqa.ZqT.P`, which run.

## Not run

- Windows and macOS.
- A MEX file, a P-file or an app in the namespace.
