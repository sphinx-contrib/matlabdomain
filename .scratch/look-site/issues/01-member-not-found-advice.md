# An auto directive of a member the class lacks advises what was written

Status: needs-triage
Found: the build of the look site (PR 40), 2027-01-01, Sphinx 9.2.0 on Linux.
Spec: `sphinxcontrib/matlab/documenters.md`, the row "the argument names nothing else, or a member its file does not have".

## What happens

`test_slow/look-site/auto/method.rst`, "A name the class does not have":

```rst
.. mat:automethod:: shapes.Canvas.paint
   :no-index:
```

warns

```text
auto/method.rst:91: WARNING: [sphinxcontrib-matlabdomain] don't know which object to document for 'shapes.Canvas.paint' (use a MATLAB name, a path reference, or a "mat:currentfolder" directive) [mat.not_found]
```

## Why it may be wrong

`shapes.Canvas.paint` is a MATLAB name, and the class is found. The advice sends the reader to what they wrote already. A name in `:members:` that the class does not have gets `missing attribute radius in object /+shapes/Circle.m`, which names the class; a role to a near miss says what to write. This warning does neither. It is what the spec says, so a change is a change of the spec.

## Comments
