# 04: `&` and `|` bind tighter than comparisons and `:`

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
r = a < 1 & b == 0;
r = 1:n & b;
```

| Code             | The parser           | MATLAB               |
| ---------------- | -------------------- | -------------------- |
| `a < 1 & b == 0` | `(a < (1 & b)) == 0` | `(a < 1) & (b == 0)` |
| `1:n & b`        | `1:(n & b)`          | `(1:n) & b`          |

The tree now, for the first line:

```
(comparison_operator
  (comparison_operator
    (identifier)
    (binary_operator left: (number) right: (identifier)))
  (number))
```

The tree has no error, so matlabdomain gives no warning.

## Where it is

`PREC` at the top of `grammar.js`: `bitwise_or` is 14 and `bitwise_and` 15, above `compare` (13). In MATLAB both are below the comparisons, and those below `:`. `range` has its own rules, `range` and `_index_range`, and the operators exist twice: `binary_operator` and `_index_binary_operator`. Both need the change. The names are the ones of 1.3.6 (`057bdcc`).

Changing the three numbers in `PREC` alone has no effect: a comparison takes every `_expression` as an operand, and `_binary_expression` is preferred to it before an `&`. [04-trial.patch](04-trial.patch) also gives the comparisons the operands of `_binary_expression`, a `range`, a `metaclass_operator` and a `handle_operator`. With it, `a < 1 & b == 0` is right, also in an argument and in a matrix, all 200 corpus tests pass and `node-types.json` stays the same. `parser.c` grows by 3 %. It is not finished:

- A range beside a comparison, such as `1:n < k`, is an error with it. In 1.3.6 it is right. This is the most important test for a fix.
- `1:n & b` is still wrong. The operands of a range must not include `&` and `|`.

Without the `metaclass_operator`, 39 files of MATLAB gave a new error, for `?name == x`. No corpus test shows either of these errors, so a fix needs tests for them.

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 1,221 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 2,852 places, in 2,255 of the 172,626 on Windows, and in 1,196 of the 22,799 `.m` files of the 15 open source projects in `test_slow/repos`. It is the most frequent of all.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `and-or-before-comparison` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `and-or-before-comparison` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
