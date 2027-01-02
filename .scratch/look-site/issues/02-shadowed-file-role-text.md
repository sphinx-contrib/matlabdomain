# A role to a shadowed, off-path or private file shows a name that does not find it

Status: needs-triage
Found: the build of the look site (PR 40), 2027-01-01, Sphinx 9.2.0 on Linux.
Spec: `sphinxcontrib/matlab/domain.md`, the table of the text a role shows, and the paragraph of `get_objects()`.

## What happens

`test_slow/look-site/features/search-path.rst`, "A shadowed file": `/tools/scale.m` and `/extra/scale.m` both define `scale`, and `/tools` comes first on the search path.

```rst
``scale`` links :mat:func:`scale`; the other is :mat:func:`/extra/scale.m`.
```

renders "scale links scale(); the other is scale()". The two links look the same; the first leads to `/tools/scale.m`, the second to `/extra/scale.m`. The description of `/extra/scale.m` shows the signature `y = scale(x, k)` too.

The same page shows it for the other two cases of the rule below. Each time, the same build warns that the name shown finds nothing:

- "A file off the search path": `:mat:data:`/examples/demo_plot.m`` shows `demo_plot`, and `:mat:data:`demo_plot`` warns `'demo_plot' finds nothing: MATLAB does not find such a file by its name from here; write /examples/demo_plot.m [mat.not_found]`.
- "A private file": `:mat:func:`/tools/private/helper.m`` shows `helper()`, and `:mat:func:`helper`` outside `/tools/` warns the same, with `write /tools/private/helper.m`.

## Why it may be wrong

A shadowed file is found by no MATLAB name: `objects.inv` gives it its path reference (`domain.md`, `get_objects()`: "So a shadowed file, an off-path file and a private file show their path reference"). The text of a role gives the path only when the object "has no MATLAB name" (`domain.md`, the table). So the page shows a name that does not find the object it links. Maybe the rule of the inventory should hold for the text of a role too; maybe a reader is expected to hover. For the maintainer to decide.

## Comments
