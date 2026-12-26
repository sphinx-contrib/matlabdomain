# MATLAB checks 24 (R2024b and R2026b): a property and a method file of one name

Sections 1 to 6 and 8 were run on 2026-12-25 on Linux (`glnxa64`) with [property_and_method.m](property_and_method.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same, but for the words of two messages, given below. Section 7 is an earlier run, of 2026-12-23, for ticket 21 of the 1.0 open issues, where it was checks 12.

In sections 1 to 5 the property holds the text "property" or "constant", and the method and the function of the namespace return "method file" and "namespace function". Each has a help text that names it. An error is given by its identifier.

## 1. one class

`@Zq1/Zq1.m` has the property `area`, and `@Zq1/area.m` is a method:

```
Zq1().area                 -> property
area(Zq1())                -> method file
Zq1.area                   -> ERROR MATLAB:class:InvalidStaticProperty
Zq1().viaDot()             -> property
Zq1().viaCall()            -> method file
isprop(Zq1(), 'area')      -> true
ismethod(Zq1(), 'area')    -> true
help('Zq1.area')           -> AREA help of the method file.
help('Zq1/area')           -> AREA help of the method file.
which('Zq1/area')          -> one/@Zq1/area.m
```

`viaDot(o)` is a method that returns `o.area`, and `viaCall(o)` one that returns `area(o)`. `checkcode` gives a message for `area(o)`. In R2026b: "'area' is also the name of a property, which may be confusing. Use obj.PropertyName syntax to reference the property, or rename the property to improve readability." In R2024b: "Confusing function call. Did you mean to reference property 'area'?"

The same with a constant property (script section 3):

```
Zq3().area                 -> constant
area(Zq3())                -> method file
Zq3.area                   -> constant
help('Zq3.area')           -> AREA help of the method file.
help('Zq3/area')           -> AREA help of the method file.
```

The same with a private property (script section 7), where `viaDot` still returns the property:

```
Zq7().area                 -> method file
area(Zq7())                -> method file
Zq7.area                   -> ERROR MATLAB:subscripting:classHasNoPropertyOrMethod
Zq7().viaDot()             -> property
help('Zq7.area')           -> AREA help of the method file.
help('Zq7/area')           -> AREA help of the method file.
```

The same with a protected property (script section 14):

```
Zq13().area                -> ERROR MATLAB:class:GetProhibited
area(Zq13())               -> method file
Zq13.area                  -> ERROR MATLAB:class:InvalidStaticProperty
Zq13().viaDot()            -> property
help('Zq13.area')          -> AREA help of the method file.
help('Zq13/area')          -> AREA help of the method file.
```

Result: the class has both, and neither wins. A dot after an object gives the property, a call gives the method, and `help` gives the method. `Zq3.area` in code gives a constant, and there `help` differs from the code. From outside, a private property leaves its name to the method, and a protected one does not.

## 2. the same beside a function of the namespace

`+Zq2/area.m` as well:

```
Zq2().area                 -> property
area(Zq2())                -> method file
Zq2.area                   -> namespace function
help('Zq2.area')           -> AREA help of the namespace function.
help('Zq2/area')           -> AREA help of the namespace function.
```

With a constant property (script section 4) it prints the same.

Result: `Zq2.area` is the function of the namespace, in code and in `help`, as in [checks 20](matlab-checks-20.md). Neither the property nor the method is reached by that name.

## 3. the method is declared in the class file too

`@Zq5/Zq5.m` has the property `area` and a `methods` block with the line `r = area(o)`; `@Zq5/area.m` is the method:

```
Zq5().area                 -> ERROR MATLAB:class:PropertyInUse
area(Zq5())                -> ERROR MATLAB:class:PropertyInUse
Zq5.area                   -> ERROR MATLAB:class:PropertyInUse
help('Zq5.area')           -> AREA help of the method file.
help('Zq5/area')           -> AREA help of the method file.
```

The message: "'area' is already defined as a property in the 'Zq5' class." (R2024b leaves out the class). A `methods (Static)` block (script section 6) prints the same.

Result: MATLAB refuses the class. A property and a method of one name are allowed only while the class file does not declare the method.

## 4. a class that inherits both

`Zq8s < Zq8`, and `Zq8` has the property and the method file:

```
Zq8s().area                -> property
area(Zq8s())               -> method file
Zq8s.area                  -> ERROR MATLAB:subscripting:classHasNoPropertyOrMethod
help('Zq8s.area')          -> AREA help of the method file.
help('Zq8s/area')          -> AREA help of the method file.
```

Result: the class inherits both.

## 5. the property and the method come from two classes

The class has the property, its superclass the method file (script section 9):

```
Zq9s().area                -> property
area(Zq9s())               -> method file
Zq9s.area                  -> ERROR MATLAB:class:InvalidStaticProperty
help('Zq9s.area')          -> AREA help of the method file.
help('Zq9s/area')          -> AREA help of the method file.
```

The class has the method file, its superclass the property (script section 10):

```
Zq10s().area               -> property
area(Zq10s())              -> method file
Zq10s.area                 -> ERROR MATLAB:subscripting:classHasNoPropertyOrMethod
help('Zq10s.area')         -> AREA help of the method file.
help('Zq10s/area')         -> AREA help of the method file.
```

One superclass has the property, another the method file (script section 11):

```
Zq11s().area               -> property
area(Zq11s())              -> method file
Zq11s.area                 -> ERROR MATLAB:subscripting:classHasNoPropertyOrMethod
help('Zq11s.area')         -> AREA help of the method file.
help('Zq11s/area')         -> AREA help of the method file.
```

The superclass has both, and the class a method file of its own (script section 12):

```
Zq12s().area               -> property
area(Zq12s())              -> method file
Zq12s.area                 -> ERROR MATLAB:subscripting:classHasNoPropertyOrMethod
help('Zq12s.area')         -> AREA help of its own method file.
help('Zq12s/area')         -> AREA help of its own method file.
```

The method may also stand in a `methods` block. The superclass has it there, and the class the property (script section 15):

```
Zq15s().area               -> property
area(Zq15s())              -> method file
isprop(Zq15s(), 'area')    -> true
ismethod(Zq15s(), 'area')  -> true
help('Zq15s.area')         -> AREA help of the method file.
```

It prints the same when the superclass has the property and the class the `methods` block (script section 16), and when one superclass has the property and another the `methods` block (script section 17).

Result: the class has both in each case, whichever class each comes from, and wherever the method is written. MATLAB refuses only one `classdef` file that declares both (section 3).

## 6. the function line that help shows

A file without help text, and the line that `help` gives for it:

```
function zqs0(x)                          -> zqs0(x)
function r = zqs1(x)                      -> r = zqs1(x)
function [r] = zqs2(x)                    -> [r] = zqs2(x)
function [total, count] = zqs3(x, y)      -> [total, count] = zqs3(x, y)
function [total count] = zqs4(x)          -> [total, count] = zqs4(x)
function [total,count]=zqs5(x,y)          -> [total, count] = zqs5(x, y)
function [total, ...  count] = zqs6(x)    -> [total, count] = zqs6(x)
function [] = zqs7(x)                     -> zqs7(x)
function varargout = zqs8(varargin)       -> varargout = zqs8(varargin)
function [r, varargout] = zqs9            -> [r, varargout] = zqs9
function r = zqs10                        -> r = zqs10
function r = zqs12(~, y)                  -> r = zqs12(~, y)
function obj = Zqc(r)                     -> obj = Zqc(r)
function [a, b] = two(obj, k)             -> [a, b] = two(obj, k)
function [r] = st(x), static              -> [r] = Zqc.st(x)
```

Result: `help` shows the outputs before the name. The brackets stay as the `function` line has them for one output, and empty brackets are left out. Commas are put between the names, also where the line has only spaces. This adds to [checks 4](matlab-checks-4.md), section 3.

## 7. the run of 2026-12-23

Run on Linux, in R2026b Update 4 and R2024b Update 10. It repeats section 4 (b) of [checks 1](matlab-checks.md) and adds code inside the class and the code checker.

`@Zqc/Zqc.m` has the property `area = 1`, with a comment above it, and two methods: `viaDot(o)` returns `o.area`, `viaCall(o)` returns `area(o)`. `@Zqc/area.m` is `function r = area(o)` with the help "AREA help of the method file" and returns "method".

| Code                                  | R2024b           | R2026b            |
| ------------------------------------- | ---------------- | ----------------- |
| `o.area`, `o.viaDot()`                | 1 (the property) | 1 (the property)  |
| `area(o)`, `o.viaCall()`              | "method"         | "method"          |
| `isprop(o,'area')`, `ismethod(o,...)` | 1, 1             | 1, 1              |
| `help('Zqc.area')`                    | the method's     | the method's      |
| `help('Zqc/area')`                    | not run          | the method's      |
| `which('Zqc/area')`                   | not run          | `@Zqc/area.m`     |
| warning or error from MATLAB          | none             | none              |
| `checkcode` on `Zqc.m`, at `area(o)`  | not run          | the message below |

> 'area' is also the name of a property, which may be confusing. Use obj.PropertyName syntax to reference the property, or rename the property to improve readability.

Result: neither wins. The class has both; the way it is written chooses: a dot gives the property, a call gives the method, and `help` gives the method. A property and a method of one name in the same `classdef` file are an error (checks 1, section 4 (a)).

## 8. private members and the superclass's method

The superclass has a private property and the method file (script section 18), and then the superclass has the method file and the class a private property (script section 19):

```
Zq18s().area               -> method file
area(Zq18s())              -> method file
isprop(Zq18s(), 'area')    -> false
help('Zq18s.area')         -> AREA help of the method file.

Zq19s().area               -> method file
area(Zq19s())              -> method file
isprop(Zq19s(), 'area')    -> true
help('Zq19s.area')         -> AREA help of the method file.
```

`Zq20` has the property and the method file, and its subclass `Zq20s` a method file `area` that calls `area@Zq20(o)` (script section 20):

```
Zq20s().area               -> property
area(Zq20s())              -> method file
```

The superclass has the property, and the class a method `area` in a `methods (Access = private)` block (script section 21):

```
Zq21s().area               -> property
area(Zq21s())              -> ERROR MATLAB:class:MethodRestricted
Zq21s().viaCall()          -> method file
isprop(Zq21s(), 'area')    -> true
ismethod(Zq21s(), 'area')  -> false
help('Zq21s.area')         -> AREA help of the method file.
```

Result: a private property is not inherited, and it leaves its name to an inherited method outside the class. A private method leaves its name to an inherited property in the same way. `area@Zq20(o)` calls the method of the superclass: `name@Class` is how MATLAB writes it.
