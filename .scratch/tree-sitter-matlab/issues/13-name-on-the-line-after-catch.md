# 13: A name alone on the line after `catch` is read as the caught exception

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.2.3 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
try
    first
catch
    second
end
```

MATLAB runs `second` as a statement: the name of the exception must be on the line of `catch`. The parser gives `(catch_clause (identifier))` and no block. The same happens when lines with comments stand between `catch` and the name. The tree has no error, so matlabdomain gives no warning.

## Where it is

The token `CATCH_IDENTIFIER` in `scan_command` in `src/scanner.c`, and the rule `catch_clause` in `grammar.js`. The scanner gives the token also when it has skipped a line end before the name. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 3 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 3 places, in 6 of the 172,626 on Windows, and in 96 of the 22,799 `.m` files of the 15 open source projects in `test_slow/repos`. 85 of these are in Psychtoolbox-3, where `catch` is often followed by a comment and `sca;`.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `name-on-line-after-catch` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `name-on-line-after-catch` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
