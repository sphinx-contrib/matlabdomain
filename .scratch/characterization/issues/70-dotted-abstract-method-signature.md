# A method signature without a body whose name has a dot is a syntax error

Status: done
Known issue: yes
Scenarios: none

A defect of the parser `tree-sitter-matlab` 1.3.4, found while building `filetypes.m.parser` in PR 1. No scenario snapshots it. Upstream: https://github.com/acristoffers/tree-sitter-matlab/issues/178

## What happens

tree-sitter-matlab 1.3.4 does not read a method signature without a body whose name has a dot. Such a signature is valid in a `methods (Abstract)` block, for a converter to a class in a namespace:

```matlab
classdef Base
    % A base class.
    methods (Abstract)
        r = pkg.Conv(o)
        y = other(o)
    end
end
```

The tree holds an error node at `r = pkg.Conv(o)`. The parser drops that declaration, which is no member anyway (decision 25; `parser.md`, "A class" and "Broken code"), and keeps the rest: `other` is a method. The `.m` file type's `parse` gives one `mat.invalid_matlab` warning: `+pkg/Base.m has a syntax error at line 4; it is documented as far as it could be read.`

## What MATLAB does

MATLAB R2026b reads the file, and lists `pkg.Conv` as an abstract method of `Base`.

## Recommendation

A fix is proposed upstream (https://github.com/acristoffers/tree-sitter-matlab/issues/178). The work for this issue: raise the `tree-sitter-matlab` pin in `pyproject.toml` when a release has the fix; add a row to the table `BROKEN` in `tests/test_m_parser.py` that `r = pkg.Conv(o)` in a `methods (Abstract)` block parses without a syntax error, and move the rows `no-declaration-from-a-dotted-signature` and `no-method-from-a-dotted-abstract-signature` of `BROKEN_OBJECTS` to what `parser.md` then gives (a declaration `pkg.Conv`, still no member); remove the entry `known-issue-chf-70` from `docs/reference/known-issues.rst` and set this issue `done`.

Until then it is a **known issue**: the docs entry says what a user sees and what to do.

## Comments

2026-12-23, PR 24: done. tree-sitter-matlab 1.3.5 (2026-12-17) reads the signature, and the pin is raised to it. The file gives no warning. `pkg.Conv` is a declaration and still no member (decision 25).
