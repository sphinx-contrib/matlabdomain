# 24: `~~a` in a matrix is read as two elements

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`), this time on open source projects.

## What happens

```matlab
r = [1 ~~a];
```

The parser reads three elements: `1`, an ignored argument `~`, and `~a`. MATLAB reads two: `1` and `~~a`.

The tree now:

```
(matrix (row (number) (ignored_argument) (not_operator (identifier))))
```

It is the same in a cell. Outside of a matrix the parser is right.

The tree has no error, so matlabdomain gives no warning.

## Where it is

The rules `row` and `_index_row` in `grammar.js` take an `ignored_argument` as an element, for `[~, i] = max(x)`. Between `~` and `~a` the parser then sees a delimiter without a blank. That this is the cause is not proved. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 1 of the 22,799 `.m` files of the 15 open source projects in `test_slow/repos`, at 1 place. It found none in the 64,415 `.m` files of MATLAB R2026b Update 4 on Linux.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6. Run it with `--show` on the files of the projects that have the form too.
3. The example of the reason `not-at-start-of-element` must be reported as not as expected, because the difference is gone. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `not-at-start-of-element` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
