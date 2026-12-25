# 10: The signature of a method with the name `end` is read as two

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.2.3 to 1.3.6; an error in 1.0.7 to 1.2.2, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
classdef example
    methods
        n = end(obj, k, m)
    end
end
```

A method named `end` can be declared without a body, as when it is in a file of its own. MATLAB reads one signature with the output `n`. The parser reads the signature of a method `n`, and a second one for the rest.

The tree now:

```
(methods
  (function_signature (identifier))
  name: (identifier)
  (function_signature
    arguments: (identifier) arguments: (identifier) arguments: (identifier)))
```

It should be the same as with the name `numel`:

```
(methods
  (function_signature
    (function_output (identifier))
    name: (identifier)
    (function_arguments ...)))
```

The tree has no error, so matlabdomain gives no warning.

## Where it is

The rule `methods` in `grammar.js` has a line for this case: `alias(seq($.function_output, field('name', alias('end', $.identifier)), $.function_arguments), $.function_signature)`. The tree shows that the names of its parts are off: `function_output` and `function_arguments` are gone. The alias on a sequence seems to be the cause. This is not proved. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 10 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 10 places.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `method-named-end` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `method-named-end` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
