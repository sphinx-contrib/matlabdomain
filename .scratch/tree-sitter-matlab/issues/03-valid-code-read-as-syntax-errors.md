# 03: Valid code that is read as a syntax error, and files that parse slowly

Status: done

Defects of the parser tree-sitter-matlab 1.3.5, found while building PR 25 ([#413](https://github.com/sphinx-contrib/matlabdomain/pull/413)). Reported upstream on 2026-12-24 (links below).

## Valid code read as a syntax error

MATLAB R2026b Update 4 and R2024b Update 10 run a script with each of these (run by hand on Linux on 2026-12-24, and recorded on 2026-12-25 in [checks 23](../../../tests/matlab_runs/matlab-checks-23.md)):

| Code                                                                                     | Read right when written as                       |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `x(end')`                                                                                | `x(end.')`, `x((end)')`                          |
| `end x = 1`, a statement after the `end` of a function, on the same line                 | `end, x = 1`, `end; x = 1`, or a line of its own |
| a Ctrl-Z (`0x1A`) at the start of the last line; MATLAB ignores it and the text after it | the file without the Ctrl-Z and that text        |

After the `end` of an `if`, `end x = 1` is an error in MATLAB too.

What a user sees:

- A file that a page documents gets `mat.invalid_matlab` for a syntax error, though it is valid.
- A script whose local functions come first stays a function when it has such code: the classification takes the type of the first line when the text has a syntax error.

## Files that parse slowly

With 1.3.5 the time grows with the square of the number of lines:

| File                       | 4,000 lines | 8,000 lines | 16,000 lines |
| -------------------------- | ----------- | ----------- | ------------ |
| lines of three spaces only | 0.17 s      | 0.69 s      | 2.77 s       |
| lines of an unclosed `%{`  | 0.08 s      | 0.31 s      | 1.23 s       |

Empty lines take no measurable time.

## How often

A search of the 23,589 `.m` files in the checkouts of the gauntlet found none of the three forms: no `(end')`, no assignment after an `end` on its line, and no Ctrl-Z outside a comment. The search was by regular expressions, so a rarer spelling, such as `x(1, end')` or a call after the `end`, is not ruled out.

## What to do, after 1.0.0

- [x] The maintainer posts the reports upstream, or gives their word for it, one for each defect. They are linked here: [#185](https://github.com/acristoffers/tree-sitter-matlab/issues/185) (`x(end')`), [#186](https://github.com/acristoffers/tree-sitter-matlab/issues/186) (a statement after the `end` of a function), [#187](https://github.com/acristoffers/tree-sitter-matlab/issues/187) (a Ctrl-Z), [#188](https://github.com/acristoffers/tree-sitter-matlab/issues/188) (lines of only spaces), [#189](https://github.com/acristoffers/tree-sitter-matlab/issues/189) (lines of an unclosed `%{`).
- [x] When someone meets one of them in a real project: an entry in `docs/reference/known-issues.rst`, with the mark `Known issue: yes` below the `Status:` line of this file in the same commit, as for [02](02-tab-after-a-command-name.md). Nobody has, and with 1.3.6 it is not needed.
- [x] No workaround in matlabdomain.
- [x] A release that reads the three forms right is pinned: 1.3.6, with [#183](https://github.com/acristoffers/tree-sitter-matlab/pull/183).
- [x] It takes linear time for lines of an unclosed `%{`: 16,000 lines take less than 1 ms.
- [x] Lines of only spaces: accepted as they are (see the comments). 1.3.6 still takes 0.7 s for 8,000 lines and 2.9 s for 16,000, and [#188](https://github.com/acristoffers/tree-sitter-matlab/issues/188) is closed upstream as not planned.

It is done when a release of tree-sitter-matlab that reads the three forms right, and takes linear time for lines of an unclosed `%{`, is pinned.

## Source

The maintainer asked for this ticket on 2026-12-24, after the agent review of PR 25.

## Comments

2026-12-25, [#424](https://github.com/sphinx-contrib/matlabdomain/pull/424): tree-sitter-matlab 1.3.6 (2026-12-25) is pinned. The three forms give no syntax error, with rows in `tests/test_m_parser.py`, and the lines of an unclosed `%{` are fast.

2026-12-25: the maintainer accepts that many lines of only spaces take quadratic time. Upstream closed [#188](https://github.com/acristoffers/tree-sitter-matlab/issues/188) as not planned. The case came from a stress test in the agent review of PR 25 (20,000 lines of four spaces, 5.6 s), not from a real file: in the 23,589 `.m` files of the gauntlet's projects the longest run of lines with only spaces or tabs is 12. There is no workaround in matlabdomain, and no entry in the known issues. This closes the ticket.
