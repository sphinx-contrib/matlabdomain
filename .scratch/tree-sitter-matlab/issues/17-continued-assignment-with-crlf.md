# 17: `[a, b] ...` with the `=` on the next line is an error with CRLF

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
[a, b] ...
    = f(1);
```

With LF the parser is right. With CRLF it gives an error, and MATLAB accepts both. A file that a page documents gets `mat.invalid_matlab` for it.

The tree now, with CRLF:

```
(source_file
  (ERROR (matrix (row (identifier) (identifier))) (line_continuation))
  (function_call name: (identifier) (arguments argument: (number))))
```

## Where it is

`scan_multioutput_var_start` in `src/scanner.c`, the second loop, between the `]` and the `=`. After `...` it calls `consume_comment_line`, which stops at the `\r`, and one `advance`, which takes only the `\r`. The `\n` is no white space for `iswspace_matlab`, so the loop ends before the `=`. The first loop, inside of the brackets, has the same lines but takes every character. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found none in the 64,415 `.m` files of MATLAB R2026b Update 4 as they are, because nearly all have LF. In a copy of them with CRLF, 205 files had this error. So a project whose files have CRLF, as on Windows, can meet it.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `continued-assignment-with-crlf` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `continued-assignment-with-crlf` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
