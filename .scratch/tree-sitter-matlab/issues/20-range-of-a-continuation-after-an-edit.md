# 20: After an edit, a `...` in a matrix can have another range than in a fresh parse

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.2.3 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

An editor gives the parser its old tree and the place of an edit. The new tree should be the one of a fresh parse. Take this code and replace the `a` by `b`:

```matlab
x = [1 ...
  + a];
```

| Tree           | Range of the `line_continuation` in bytes      |
| -------------- | ---------------------------------------------- |
| fresh          | 7 to 13, with the indentation of the next line |
| after the edit | 7 to 11, up to the line end                    |

All other nodes are the same. matlabdomain always makes a fresh parse, so it does not meet this. It is a matter for editors.

A second case gives other nodes, but needs a lone `\r` as the line end after the `...`, and it came with 1.3.6. In `x = [1 ...\r%{\nb\n%}\n 2`, insert `\n]` at byte 19. A fresh parse has one block comment. The tree after the edit has two comments, and `b` is a row of the matrix. With `\n` after the `...` it is right. The fix of the tree after an edit (branch `fix/block-comment-after-an-edit` of the fork) does not cover it.

## Where it is

`scan_comment` in `src/scanner.c`. A continuation takes the indentation of the next line only when the state of the parser also allows an `ENTRY_DELIMITER`. After an edit the parser takes whole nodes from the old tree, and seems to scan the token in another state. The cause is not proved. The names are the ones of 1.3.6 (`057bdcc`).

## How often

The folder check edits each file and compares the tree with a fresh one. It found 16 such edits in about 130,000 on the `.m` files of MATLAB R2026b Update 4, the same with 1.3.5 and 1.3.6.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a test in `bindings/python/tests/test_binding.py`: corpus tests cannot edit. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. In "IS THE TREE AFTER AN EDIT THE ONE OF A FRESH PARSE?" the column for other ranges must be 0. No tree of a fresh parse may differ between the two commits.

## Source

The test of edits in the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
