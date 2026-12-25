# 11: An assignment to `name {index}` with a blank is read as a command

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
c {2} = 5;
c {end+1} = 5;
s .a = 5;
```

The parser reads a command `c` with the arguments `{2}`, `=` and `5`. MATLAB reads an assignment. `c (2) = 5;` is right.

The tree now, for the first line:

```
(command (command_name) (command_argument) (command_argument) (command_argument))
```

What MATLAB takes as a command, and what not:

| Code                                                     | MATLAB        |
| -------------------------------------------------------- | ------------- |
| `c {2}`, `c {2};`                                        | a command     |
| `c {2} = 5;`, `c {2} == 5;`, `c {2}.a = 5;`, `s .a = 5;` | not a command |

With a `...` after the `=`, the command also takes the next line:

```matlab
c {2} = ...
    d;
```

The parser reads a command `c` with the arguments `{2}`, `=` and `d`, and a `line_continuation` between them. MATLAB reads the assignment of `d` to `c{2}`. A fix has to look for the `=` in the same way here, and needs a corpus test for this form too.

The tree has no error, so matlabdomain gives no warning.

## Where it is

`scan_command` in `src/scanner.c`, the part "Let's now consider punctuation marks". It looks at two characters after the blank and does not look for a `=` after the brace. `(` is handled before, so it is right. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 5 of the 64,415 `.m` files of MATLAB R2026b Update 4 on Linux, at 12 places, and in 13 of the 172,626 on Windows, at 57 places. Three of the files on Windows also have the form with `...`.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `brace-index-after-blank` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `brace-index-after-blank` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
