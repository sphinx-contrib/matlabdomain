# MATLAB checks 12: a property and a method file of one name (ticket 21)

Run on 2026-12-23 for [ticket 21](../issues/21-what-the-recheck-found.md), on Linux, in R2026b Update 4 and R2024b Update 10 (the MCP servers `matlab` and `matlab-r2024b`). It repeats section 4 (b) of [checks 1](../../../tests/matlab_runs/matlab-checks.md) and adds code inside the class and the code checker.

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
