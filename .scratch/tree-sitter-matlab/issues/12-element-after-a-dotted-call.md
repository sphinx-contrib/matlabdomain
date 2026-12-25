# 12: An element after `a.b.c(1)` in a matrix or cell is read as an index

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.3.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
r = {a.b.c(1)
    {2}};
```

MATLAB reads two rows, `a.b.c(1)` and `{2}`. The parser reads one element, `a.b.c(1){2}`, though a line end is between them. With one point less, `a.b(1)`, it is right.

The tree has no error, so matlabdomain gives no warning.

## Where it is

The rules `field_expression` and `function_call` in `grammar.js`: from the second point on, the call `c(1)` is itself the name of another `function_call`. The tree shows a `function_call` whose name is a `field_expression`. Why the line end does not end the element is not known. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 3 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 5 places.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `element-after-dotted-call` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `element-after-dotted-call` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
