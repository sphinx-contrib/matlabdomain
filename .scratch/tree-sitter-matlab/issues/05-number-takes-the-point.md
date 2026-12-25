# 05: `1./x` is read as the number `1.` and the operator `/`

Status: needs-triage

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
r = 1./x;
r = 2.*x;
```

The point of `./`, `.*`, `.^` and `.\` goes to the whole number before it. The parser gives a number `1.` and the operator `/`. MATLAB reads the number `1` and the operator `./`. With a blank, `1 ./x`, or with `1.0./x`, the parser is right.

The nodes have the right names, only the text of the number and of the operator is wrong. The tree has no error, so matlabdomain gives no warning.

## Where it is

The rule `number` in `grammar.js`: `\d+\.\d*` takes the point. A regular expression of tree-sitter cannot look ahead, so the number (or only a number before a point) would have to move to `src/scanner.c`. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 680 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 1,475 places.

## Upstream

Upstream closed the same report, [acristoffers/tree-sitter-matlab#143](https://github.com/acristoffers/tree-sitter-matlab/issues/143), on 2026-01-31: the maintainer does not want to move more into the scanner. So the first step is the decision whether to propose a small change there again, or to leave it.

## What to do

- [ ] The maintainer decides whether to propose a change upstream.
- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `number-takes-the-point` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `number-takes-the-point` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
