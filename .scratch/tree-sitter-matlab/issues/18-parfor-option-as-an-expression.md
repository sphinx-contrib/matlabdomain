# 18: The second argument of `parfor` can be any expression

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
parfor (i = 1:3, 2 * p)
    f(i);
end
```

MATLAB accepts every expression there: `2 * p`, `p + 1`, `(p)`, `p{1}`, `[2]`. The parser takes a number, a string, a name, a member or a call, and gives an error for the rest. A file that a page documents gets `mat.invalid_matlab` for it.

## Where it is

The rule `parfor_options` in `grammar.js` is a list of five kinds of nodes. It should be `$._expression`. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found no such code in the 64,415 `.m` files of MATLAB R2026b Update 4.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `parfor-option-is-an-expression` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `parfor-option-is-an-expression` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
