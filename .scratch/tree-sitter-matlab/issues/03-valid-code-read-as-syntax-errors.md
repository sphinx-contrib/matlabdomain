# 03: Valid code that is read as a syntax error, and files that parse slowly

Status: ready-for-human

Defects of the parser tree-sitter-matlab 1.3.5, found while building PR 25 ([#413](https://github.com/sphinx-contrib/matlabdomain/pull/413)). We have reported none upstream, and none of the 30 newest issues there names one in its title (2026-12-24).

## Valid code read as a syntax error

MATLAB R2026b Update 4 and R2024b Update 10 run a script with each of these (run by hand on Linux on 2026-12-24, not recorded in `tests/matlab_runs/`):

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

The time grows with the square of the number of lines:

| File                       | 4,000 lines | 8,000 lines | 16,000 lines |
| -------------------------- | ----------- | ----------- | ------------ |
| lines of three spaces only | 0.17 s      | 0.69 s      | 2.77 s       |
| lines of an unclosed `%{`  | 0.08 s      | 0.31 s      | 1.23 s       |

Empty lines take no measurable time.

## How often

A search of the 23,589 `.m` files in the checkouts of the gauntlet found none of the three forms: no `(end')`, no assignment after an `end` on its line, and no Ctrl-Z outside a comment. The search was by regular expressions, so a rarer spelling, such as `x(1, end')` or a call after the `end`, is not ruled out.

## What to do, after 1.0.0

- [ ] The maintainer posts the reports upstream, or gives their word for it, one for each defect. They are linked here.
- [ ] When someone meets one of them in a real project: an entry in `docs/reference/known-issues.rst`, with the mark `Known issue: yes` below the `Status:` line of this file in the same commit, as for [02](02-tab-after-a-command-name.md).
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab that reads the three forms right, and takes linear time for the two kinds of file, is pinned.

## Source

The maintainer asked for this ticket on 2026-12-24, after the agent review of PR 25.
