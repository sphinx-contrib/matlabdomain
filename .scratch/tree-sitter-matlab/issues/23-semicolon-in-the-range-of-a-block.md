# 23: The `;` after the `end` of a method belongs to the method

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`), this time on open source projects.

## What happens

```matlab
classdef c
    methods
        function f(obj)
        end; % f
        function g(obj)
        end
    end
end
```

The node `function_definition` of `f` ends after the `;`. In MATLAB the function ends at `end`. The same holds for `arguments_statement`, and for a `,`. It happens when more follows on the line, such as a comment. The nodes are the right ones, only the range is one character too long.

The tree has no error, so matlabdomain gives no warning.

## Where it is

The rules `function_definition` and `arguments_statement` in `grammar.js`, where they take the end of the line after `end`. The exact place is not known. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 5 of the 22,799 `.m` files of the 15 open source projects in `test_slow/repos`, at 6 places, all in one project. It found none in the 64,415 `.m` files of MATLAB R2026b Update 4 on Linux.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6. Run it with `--show` on the files of the projects that have the form too.
3. The example of the reason `separator-in-range-of-block` must be reported as not as expected, because the difference is gone. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `separator-in-range-of-block` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
