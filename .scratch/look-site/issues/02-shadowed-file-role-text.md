# A role to a shadowed file shows the name of the file that shadows it

Status: needs-triage
Found: the build of the look site (PR 40), 2027-01-01, Sphinx 9.2.0 on Linux.
Spec: `sphinxcontrib/matlab/domain.md`, the table of the text a role shows, and the paragraph of `get_objects()`.

## What happens

`test_slow/look-site/features/search-path.rst`, "A shadowed file": `/tools/scale.m` and `/extra/scale.m` both define `scale`, and `/tools` comes first on the search path.

```rst
``scale`` links :mat:func:`scale`; the other is :mat:func:`/extra/scale.m`.
```

renders "scale links scale(); the other is scale()". The two links look the same; the first leads to `/tools/scale.m`, the second to `/extra/scale.m`. The description of `/extra/scale.m` shows the signature `y = scale(x, k)` too.

## Why it may be wrong

A shadowed file is found by no MATLAB name: `objects.inv` gives it its path reference (`domain.md`, `get_objects()`: "So a shadowed file, an off-path file and a private file show their path reference"). The text of a role gives the path only when the object "has no MATLAB name" (`domain.md`, the table). So the page shows a name that does not find the object it links. Maybe the rule of the inventory should hold for the text of a role too; maybe a reader is expected to hover. For the maintainer to decide.

## Comments
