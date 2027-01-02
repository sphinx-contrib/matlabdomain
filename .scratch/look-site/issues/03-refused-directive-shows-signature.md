# A hand-written directive that describes nothing still shows its signature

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

The same holds where the directive finds nothing:

- `features/hand-written.rst`, "A path that names no file": `.. mat:function:: /tools/nothing.m` warns `mat.not_found`, and the page shows the signature `/tools/nothing.m` in a `<dl class="mat function">` without an anchor.
- `fixes.rst`, CHF-36: `.. mat:folder:: shapes`, a namespace name with two folders, warns `mat.not_found` with the two paths to write, and the page shows `shapes` in a `<dl class="mat folder">` without an anchor.

An auto directive that is refused in the same way, `.. mat:autofunction:: setup_path` on `auto/function.rst`, writes nothing.

## Why it may be wrong

"Describes nothing" reads as "writes nothing" to a user. The page shows an empty description of a class `scale`, of a function `/tools/nothing.m` and of a folder `shapes`, none of which exists. If the signature is kept on purpose, so that the page keeps its text, the docs could say so.

## Comments
