# 19: A form feed or a vertical tab does not end a line

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

For MATLAB a form feed (`0x0C`) and a vertical tab (`0x0B`) end a line. Here `<FF>` stands for one of them:

| Code                                                       | MATLAB                                          | The parser                              |
| ---------------------------------------------------------- | ----------------------------------------------- | --------------------------------------- |
| `x = 1; % c <FF> y = 2;`                                   | two assignments and a comment                   | one assignment, the rest is the comment |
| `% c <FF>%{`, then `b = 1;` and `%}` on lines of their own | a line comment, then a block comment            | a comment, an assignment, a comment     |
| `x = 1 <FF> y = 2`                                         | two assignments                                 | a syntax error                          |
| `x = [1 <FF> 2];`                                          | two rows                                        | one row                                 |
| `disp a <FF> y = 2;`                                       | a command with one argument, then an assignment | a command with four arguments           |

Inside of a block comment, our fix for the marks of block comments (branch `fix/block-comment-mark-after-percent` of the fork) already ends a line at both characters. This ticket is about all other places.

## Where it is

`src/scanner.c`: `consume_comment_line`, `is_eol`, `skip_whitespaces` and `consume_whitespaces` know only `\n` and `\r`. `grammar.js`: `_end_of_line` and the line ends in `matrix` and `cell`. The columns of tree-sitter are another point: they start again only after `\n`, so the test for the start of a line in `tree_sitter_matlab_external_scanner_scan` needs more than the column. The names are the ones of 1.3.6 (`057bdcc`).

## How often

No real file that we have has such a character: none of the 64,415 `.m` files of MATLAB R2026b Update 4 and none of the 23,590 of the gauntlet's projects. Only generated files show it. So this one is the least urgent.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `form-feed-in-a-line` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `form-feed-in-a-line` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
