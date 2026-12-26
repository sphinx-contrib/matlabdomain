# MATLAB checks 26 (R2024b and R2026b): overridden members, the outputs of a function line

Run on 2026-12-26 on Linux (`glnxa64`) with [overridden_members.m](overridden_members.m), which writes the classes:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both gave the same results. Every class has one member named `level`; it is public where nothing else is said.

## 1. a method that one superclass overrides

`Base` has the method `level`. `Changed` and `Again` derive from it and override `level`; `Plain` derives from it and does not; `Longer` derives from `Plain`.

```
First  < Changed & Plain   -> the method of Changed
Second < Plain & Changed   -> the method of Changed
Deep   < Longer & Changed  -> the method of Changed
Twice  < Changed & Again   -> ERROR Method 'level' defined in class 'Twice' has 2 or more conflicting definitions.
```

## 2. a property and a method that meet

`Prop` has the property `level`, and `Early` derives from `Prop` and `Base`:

```
Early                      -> the property of Prop and the method of Base
Late   < Early & Changed   -> the property of Prop and the method of Changed
Redone < Early, own method -> the property of Prop and the method of Redone
```

## 3. superclasses that have no common one

```
TwoProps   < Prop & PropToo               -> ERROR Property 'level' cannot be defined in both class 'PropToo' and 'Prop'.
TwoMethods < Base & Other                 -> ERROR Method 'level' defined in class 'TwoMethods' has 2 or more conflicting definitions.
OwnProp    < Base & Other, own property   -> ERROR Method 'level' defined in class 'OwnProp' has 2 or more conflicting definitions.
EventProp  < Event & Prop                 -> ERROR The name 'level' is used as both a property and an event within the same class definition. Such names must be unique.
PastHidden < Hidden & Base                -> the method of Base
```

The method of `Hidden` is private. `Asks` declares the method as abstract, and `AsksProp` the property:

```
AskedFirst < Asks & Base     -> the method of Base
AskedLast  < Base & Asks     -> the method of Base
AskedProp  < AsksProp & Prop -> the property of Prop
```

## 4. the outputs of a function line

| Accepted                            | Refused                                 |
| ----------------------------------- | --------------------------------------- |
| `r`, `[r]`, `[a, b]`, `[a b]`, `[]` | `~`, `[~]`, `[~, b]`, `...`, `[a, ...]` |

`[]` declares no outputs.

## 5. the outputs of a call

```
~      = size(1) -> ERROR
[~]    = size(1) -> runs
[~, n] = size(1) -> runs
```

## Results

- A class has the member of the superclass that overrides it, wherever that superclass stands after the `<`. Where neither class derives from the other, it has the member that is not abstract, and MATLAB refuses the class when neither is. The order of the superclasses decides nothing.
- `~` is an output only between brackets, and only in a call.
