# MATLAB runs for inherited members

Run on 2026-12-26 on Linux (`glnxa64`) in R2026b (26.2.0.3491903, Update 4), on small classes written for each question. PR 30 repeats them in R2024b too and records them in `tests/matlab_runs/`, beside the tests that name them. They add to [checks 26](../../tests/matlab_runs/matlab-checks-26.md).

## 1. `Sealed` decides between superclasses

`N` and `M` have an ordinary method `run`, `S` and `T` a sealed one, `Ab` an abstract one, `P` the property `run`. All derive from `handle`.

```
N & S, S & N          -> the method of S
Ab & S, S & Ab        -> the method of S
N & M & S, S & N & M  -> the method of S
P & S, P & N & S      -> the property of P and the method of S
a subclass of S & N   -> the method of S
a subclass of N & S   -> the method of S
Q & R, R & Q          -> the method of R   (both override run of one superclass, R's is sealed)
N & M                 -> ERROR 2 or more conflicting definitions
S & T                 -> ERROR Overriding a sealed method is not supported
N & hidden run        -> ERROR 2 or more conflicting definitions
N & protected run     -> ERROR 2 or more conflicting definitions
N & sealed protected  -> the sealed one
sealed protected & N  -> ERROR conflicting access permissions
N & sealed static     -> the sealed one
```

The same for a method `eq`, and for value classes. In every class that MATLAB accepted, the sealed method won, in either order. A real case is mtex: `crystalSymmetry < symmetry & phaseItem` has the `eq` of `phaseItem`, which is sealed. PR 30 at `d767ff34` gives that of `symmetry`.

## 2. `delete` in two superclasses

MATLAB accepts it, since it calls every destructor. The class has the `delete` of the first after the `<`, and `help` shows that one; one that overrides another comes before it (`A & SubA` has that of `SubA`). The rule of PR 30 gives the same. `delete` cannot be sealed. A real case is NANSEN (github.com/VervaekeLab/NANSEN), which has four such classes.

## 3. What a reader gets for an inherited member

- `help Sub.run` shows the help of `Base` and the line "Help for Sub/run is inherited from superclass Base".
- `methods('Sub')` lists the methods inherited from `Base` with the class's own, and only names `handle`.
- `See also run` in the help of `Sub`, or of one of its methods, links `Sub/run`, the inherited method, also when a function `run` is on the path.

## 4. A property and a method of one name from two superclasses

`P & N` and `N & P` are both accepted: `o.run` is the property and `run(o)` the method, and `help` shows the method. With a property `level` in the class and a method `level` in its superclass, it is the same. MATLAB gives no warning for either.
