# 05: `1./x` is read as the number `1.` and the operator `/`

Status: ready-for-agent

A defect of the parser tree-sitter-matlab, 1.0.0 to 1.3.6, found on 2026-12-25 by comparing the parser with MATLAB's own parsers (`mtree` and `pcode`).

## What happens

```matlab
r = 1./x;
r = 2.*x;
```

The point of `./`, `.*`, `.^`, `.\` and `.'` goes to the whole number before it. The parser gives a number `1.` and the operator `/`. MATLAB reads the number `1` and the operator `./`. With a blank, `1 ./x`, or with `1.0./x`, the parser is right.

The nodes have the right names, only the text of the number and of the operator is wrong. The tree has no error, so matlabdomain gives no warning.

## Where it is

The rule `number` in `grammar.js`: `\d+\.\d*` takes the point. The scanner is not needed. When the point at the end of a number is a token of its own, `./` is the longer match and wins:

- `number` gets `seq(/\d+/, optional($._point))`, where `_point` is `token.immediate(/\./)`. The rule for `_point` stands before the rules that use `.`.
- `1.+2` is `1.` and `+` for MATLAB, but the grammar also has the operators `.+` and `.-`. They and the `.` of a field get the lexical precedence -1, so that the point of the number wins. Do not remove them: queries name `.+`, also the `highlights.scm` of the repository.

[05-trial.patch](05-trial.patch) is a trial of this, on 1.3.6. All 200 corpus tests pass, `node-types.json` stays the same, the parser gets 14 more states and `parser.c` grows by 2 %. It has no tests yet. A higher precedence for `./` and the others does not work: `.5` at the start of a line is then an error.

One form stays wrong: `1....`, a point and a continuation, gives the number `1`.

## How often

The [folder check](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/README.md) found it in 680 of the 64,415 `.m` files of MATLAB R2026b Update 4, at 1,475 places, in 1,252 of the 172,626 on Windows, and in 796 of the 22,799 `.m` files of the 15 open source projects in `test_slow/repos`.

With the trial patch it is gone from all 680. No other tree changes there, and each of the 680 is nearer to MATLAB. In the projects, 811 files change, each as expected but one. That one is a file for Octave that MATLAB rejects too.

## Upstream

[acristoffers/tree-sitter-matlab#143](https://github.com/acristoffers/tree-sitter-matlab/issues/143) reports the same. It was closed on 2026-01-31 with a note under "Known issues" in the README. The commit says that the maintainer does not know how to fix it without moving the numbers into the scanner. So the reason was the cost of a fix, and not the tree. The pull request should say in its first lines that the scanner does not change, and take the note out of the README.

The Emacs mode of MathWorks inserts a blank to get around it. It looks for a `number` at the point, so with the fix it does nothing.

## What to do

- [ ] A fix with tests, on a branch of the fork `jasonnicholson/tree-sitter-matlab`, checked as below.
- [ ] A draft of an issue and of a pull request for upstream. The maintainer posts them or gives their word for it. Search the issues upstream first: on 2026-12-25 there was no open one for this.
- [ ] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab with the fix is pinned.

## How to check a fix

1. Make the fix on a branch of the fork, with a corpus test for the example above. Commit it together with the generated `src/parser.c`, on a branch that is not proposed upstream: the folder check builds the parsers from commits, and upstream does not want generated files in a pull request.
2. On the branch `matlab-folder-check`, run `uv run tools/matlab-folder-check/matlab_folder_check.py <MATLAB folder> --commits 057bdcc339 <commit>`. The first commit is 1.3.6.
3. The reason `number-takes-the-point` must be gone from "DISCREPANCIES BY REASON", with the example in `reasons.toml` reported as not as expected. "NEW, UNEXPLAINED", "new error" and "farther from MATLAB" must not appear, and the counts of the other reasons must not grow.
4. The trees of the gauntlet's projects in `test_slow/repos` differ only where the code has this form.

## Source

The reason `number-takes-the-point` in [`reasons.toml`](https://github.com/jasonnicholson/tree-sitter-matlab/blob/matlab-folder-check/tools/matlab-folder-check/reasons.toml) of the folder check. The user asked for one ticket per defect on 2026-12-25.

## Comments
