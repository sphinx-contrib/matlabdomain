# A refused hand-written directive still shows its signature

Status: needs-triage
Found: the build of the look site (PR 40), 2027-01-01, Sphinx 9.2.0 on Linux.
Spec: `sphinxcontrib/matlab/domain.md`, "The object type of what is found"; `docs/CHANGES.rst` 1.0.0, "A hand-written directive describes nothing, and warns mat.directive, for an object of another object type".

## What happens

`test_slow/look-site/features/hand-written.rst`, "The wrong object type":

```rst
.. mat:class:: scale
```

warns `mat:class cannot document /tools/scale.m, whose object type is function, not class [mat.directive]`, and the page still shows the name `scale` as a description without an anchor:

```html
<dl class="mat class"><dt class="sig sig-object mat"><span class="sig-name descname"><span class="pre">scale</span></span></dt><dd></dd></dl>
```

An auto directive that is refused in the same way, `.. mat:autofunction:: setup_path` on `auto/function.rst`, writes nothing.

## Why it may be wrong

"Describes nothing" reads as "writes nothing" to a user. The page shows an empty description of a class `scale`, which does not exist. If the signature is kept on purpose, so that the page keeps its text, the docs could say so.

## Comments
