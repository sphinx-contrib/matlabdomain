# MATLAB checks 27 (R2024b and R2026b): sealed methods, `delete`, and what a reader gets for an inherited member

Run on 2026-12-26 on Linux (`glnxa64`) with [sealed_members.m](sealed_members.m), which writes the classes:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same, apart from the version. This adds to [checks 26](matlab-checks-26.md).

## 1. a sealed method of one superclass

`N` and `M` have an ordinary method `run`, `S` and `T` a sealed one, `Ab` an abstract one, and `P` has the property `run`. `Q` and `R` derive from `N` and override `run`; that of `R` is sealed. The method of `Hid` is hidden, that of `Prot` protected, that of `SProt` sealed and protected, and that of `SStat` sealed and static. The other classes derive from `handle`.

```
Sub    < N & S     -> the method of S
Sub    < S & N     -> the method of S
Sub    < Ab & S    -> the method of S
Sub    < S & Ab    -> the method of S
Sub    < N & M & S -> the method of S
Sub    < S & N & M -> the method of S
Sub    < P & S     -> the property of P and the method of S
Sub    < P & N & S -> the property of P and the method of S
Sub    < Q & R     -> the method of R
Sub    < R & Q     -> the method of R
Sub    < N & M     -> ERROR Method 'run' defined in class 'Sub_N_M' has 2 or more conflicting definitions.
Sub    < S & T     -> ERROR Method 'run' in class 'T' conflicts with the sealed method in superclass 'S'. Overriding a sealed method is not supported.
Sub    < N & Hid   -> ERROR Method 'run' defined in class 'Sub_N_Hid' has 2 or more conflicting definitions.
Sub    < N & Prot  -> ERROR Method 'run' defined in class 'Sub_N_Prot' has 2 or more conflicting definitions.
Sub    < N & SProt -> the method of SProt
Sub    < SProt & N -> ERROR Method 'run' in superclasses 'SProt' and 'N' uses conflicting access permissions. Set 'run' access to match in all superclasses.
Sub    < N & SStat -> the method of SStat
Sub    < SStat & N -> the method of SStat
Below1 < Sub_S_N   -> the method of S
Below2 < Sub_N_S   -> the method of S
```

`Sub_S_N` is the class `Sub < S & N`, and so on. Value classes, without `handle`, give the same 20 lines. So does a method `eq` instead of `run`, except in the three lines with `Prot` or `SProt`: `handle` has a public `eq`, so MATLAB refuses `Prot` and `SProt` themselves.

A real case is mtex: `crystalSymmetry < symmetry & phaseItem`, where both have the method `eq` and that of `phaseItem` is sealed.

## 2. `delete` in two superclasses

`A` and `B` have the method `delete`, and `SubA` derives from `A` and overrides it:

```
AB      < A & B    -> the method of A
BA      < B & A    -> the method of B
ASubA   < A & SubA -> the method of SubA
SealedA < handle   -> ERROR Illegal value for attribute 'Sealed' in class 'SealedA'. The delete method may not be Sealed.
```

`help` shows the same one, and deleting an object runs all of them:

```
help AB.delete     -> DELETE of A.
help BA.delete     -> DELETE of B.
help ASubA.delete  -> DELETE of SubA.
delete(AB())       -> delete of A, delete of B
delete(BA())       -> delete of B, delete of A
delete(ASubA())    -> delete of A, delete of SubA
```

## 3. what a reader gets for an inherited member

`Base` has the property `size` and the method `run`, and `Sub < Base` the method `walk`. MATLAB has a function `run` of its own on the path.

```
help Sub.run   -> RUN of Base.
                  Help for Sub/run is inherited from superclass Base
help Sub/run   -> the same
help Sub.size  -> SIZE of Base.
                  Help for Sub/size is inherited from superclass Base
```

`methods('Sub')`:

```
Methods for class Sub:

Sub   run   walk

Methods of Sub inherited from handle.
```

The last line is a link to the methods of `handle`. The help of `Sub` and that of `Sub.walk` both have the line `See also run`. With links on, `help` shows for each:

```
See also <a href="matlab:help Sub/run -displayBanner">run</a>
```

## 4. a property and a method of one name

`Prop` has the property `level` and `Meth` the method `level`:

| Class                          | `o.level`    | `level(o)` | `help` shows | Warning |
| ------------------------------ | ------------ | ---------- | ------------ | ------- |
| `PM < Prop & Meth`             | the property | the method | the method   | none    |
| `MP < Meth & Prop`             | the property | the method | the method   | none    |
| `Own < Meth`, its own property | the property | the method | the method   | none    |

## 5. the package compared with MATLAB on random classes

Each class has from none to five direct superclasses, in random graphs of ten classes, and at most one member named `level`. For each class that MATLAB accepts, the class that the metaclass names (`DefiningClass`) was compared with the one that `ObjectStore.inherited` gives for the same files. The classes are not kept.

| Members named `level`                                                                                                       | Classes | Accepted | Several superclasses declare it | One of them sealed | Differences |
| --------------------------------------------------------------------------------------------------------------------------- | ------- | -------- | ------------------------------- | ------------------ | ----------- |
| methods: ordinary, sealed, abstract, hidden, private, static; properties                                                    | 5,000   | 3,747    | 1,405                           | 1,058              | 0           |
| the same, and protected methods; sealed ones that are static, hidden, private or protected; abstract and private properties | 5,000   | 3,544    | 1,092                           | 862                | 0           |
| ordinary, sealed and abstract methods, and properties, in longer chains of classes                                          | 5,000   | 4,635    | 1,535                           | 1,387              | 0           |
| all                                                                                                                         | 15,000  | 11,926   | 4,032                           | 3,307              | 0           |

R2024b and R2026b accept the same classes and give each the same members from the same classes. The columns "Several" and "One of them sealed" count accepted classes without a `level` of their own, and leave out private members. Without its rule for sealed methods the package differs from MATLAB on 644 of the 11,926, and without the one for abstract members on 187, so the classes do test both.

The same with `delete` instead of `level`, as an ordinary, hidden, private or abstract method: 3,000 classes, 1,750 accepted, no difference in either release. MATLAB refuses every class that declares `delete` as abstract.

## Results

- Of two superclasses that do not derive from each other, a class has the sealed method, wherever its class stands after the `<`. MATLAB refuses the class when both are sealed. Where the sealed one is protected and the other public, it accepts the class only when the sealed one stands last.
- MATLAB accepts several superclasses with a `delete`. The class has that of the first after the `<`, unless another one overrides it.
- An inherited member has the help of the class that declares it, under the name `Sub.run`. "See also" finds the inherited method before a function of its name.
- A property and a method of one name from two superclasses are both there, without a warning, and `help` shows the method.
