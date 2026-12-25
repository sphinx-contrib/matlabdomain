# 21: A NUL byte in the code is an error

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

For MATLAB, a NUL byte (`0x00`) in the code starts a comment that goes to the end of the line, as `%` does. The parser gives an error. Here `<NUL>` stands for the byte:

| Code                                 | MATLAB                             | The parser                     |
| ------------------------------------ | ---------------------------------- | ------------------------------ |
| `x = 1; <NUL> y = 2;`, then `z = 3;` | sets `x` and `z`, not `y`          | an error, then `y = 2` as code |
| `x = 1 <NUL> + 2;`                   | sets `x` to 1                      | an error                       |
| a line that begins with NUL bytes    | nothing on that line runs          | an error                       |
| NUL bytes at the end of the file     | accepts the file                   | an error                       |
| `x = [1 <NUL> 2];`                   | rejects it, the bracket stays open | an error, which is right       |

The code on the next line always runs, so a NUL is not white space and does not end the file. That is the difference to a Ctrl-Z, after which MATLAB reads nothing more ([acristoffers/tree-sitter-matlab#187](https://github.com/acristoffers/tree-sitter-matlab/issues/187)).

R2024b, R2026b and the R2027a prerelease do the same. `mtree` has a comment node from the NUL to the end of the line.

The parser is right already in these places, and must stay so:

- in a comment, the NUL is text of the comment;
- in a string, the NUL is text of the string (`pcode` refuses the file, but MATLAB runs it);
- a `%{` or `%}` with a NUL beside it is not alone on its line, so it is no mark of a block comment;
- after `...`.

The tree now, for the first line of the table and the line after it:

```
(source_file
  (assignment left: (identifier) right: (number))
  (ERROR (UNEXPECTED '\0'))
  (assignment left: (identifier) right: (number))
  (assignment left: (identifier) right: (number)))
```

It should be the one of the same code with a `%` in place of the NUL:

```
(source_file
  (assignment left: (identifier) right: (number))
  (comment)
  (assignment left: (identifier) right: (number)))
```

## Where it is

`src/scanner.c`. In `tree_sitter_matlab_external_scanner_scan`, the lines for a Ctrl-Z (`0x1A`) are the model, but for a NUL the comment ends at the line end. `scan_command` has a second place for a Ctrl-Z, for one right after a name. At the end of the file `lexer->lookahead` is 0 too, so each test needs `!lexer->eof(lexer)`. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 1 of the 172,626 `.m` files of MATLAB R2026b Update 4 on Windows. That file ends with 3,071 NUL bytes. None of the 64,415 on Linux has it.

## In matlabdomain

It matters little. For a file with a NUL character, `filetypes/m/file_type.py` gives one `mat.invalid_matlab` that says it may be a binary file, and leaves out the warning for the syntax error. It still documents the file from the tree. So:

- with NUL bytes at the end of the file, a fix in the parser changes nothing that a reader sees;
- with code after a NUL on the same line, the tree has code that MATLAB does not run;
- the warning stays also after a fix. MATLAB runs such a file, so "it may be a binary file" can be wrong. Whether the warning should change is a question for the maintainer, and not a part of this ticket.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below. A corpus file with NUL bytes counts as binary for git, so the test may fit better in `bindings/python/tests/test_binding.py`.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was none for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with tests for the table above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The example of the reason `nul-starts-a-comment` must be reported as not as expected, because the difference is gone. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. Run the same command with `--show <folder with your own examples>`. For each accepted form in the table it must say that MATLAB and the parser agree.
5. The trees of the gauntlet's projects in `test_slow/repos` do not change.

## Source

The reason `nul-starts-a-comment` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
