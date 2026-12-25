# 19: Run the release-dependent claims in R2024a and R2026a

Type: task
Status: resolved

## Question

Do R2024a, the oldest supported release, and R2026a do what [the lookup rules](../lookup-rules.md) and [the search path](../search-path.md) say? Neither was installed when the rules were settled, so what is said of them comes from MathWorks' documentation or from the releases around them. The maintainer installs both (said on 2026-12-23).

**Before you claim it:** check that both releases are installed. If one is missing, leave this ticket open and take the next one.

Run in both, unless a row names one:

| No. | The claim                                                                                                                                                             | What it rests on now                                                                                                                                         |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | Before R2026a a class folder wins over a function or script of the same name, whatever the path order, in the current folder too; from R2026a the path order decides. | R2024b, R2025b and R2026b were run; "R2026a" is from MathWorks' page ([the review](../sources/search-path-review.md), F3, runs 1 and 2)                      |
| 2   | A script or function in a plain subfolder of a class folder (`@C/sub/x.m`) is callable before R2026a, and not from R2026a (`class_subfolders_callable`).              | A function was run in R2026b only ([checks 1](../../../tests/matlab_runs/matlab-checks.md), check 2). Run a function and a script, in R2024b and R2025b too. |
| 3   | R2024a: a file with local functions first and code at the top level after them is a script.                                                                           | R2024a's release notes ([checks 3](../../../tests/matlab_runs/matlab-checks-3.md), seventh run)                                                              |
| 4   | `namelengthmax` is 63 in R2024a and 2048 in R2026a, for files and for `+` folders.                                                                                    | R2024b gives 63, R2026b 2048 ([checks 9](../../../tests/matlab_runs/matlab-checks-9.md), section 1)                                                          |
| 5   | An app is named as a `.m` class file is.                                                                                                                              | R2024b and R2026b, with [mlapp_naming_rules.m](../../../tests/matlab_runs/mlapp_naming_rules.m): run it again and compare the files                          |
| 6   | R2026a: whether `help` makes syntax lines from an `arguments` block when there is no help text.                                                                       | R2026b does, R2025b does not ([checks 4](../../../tests/matlab_runs/matlab-checks-4.md), check 3). It says from which release the deviation counts.          |
| 7   | Which help block `help` takes, and the encoding a file that is not UTF-8 is read in.                                                                                  | The same in R2024b, R2025b and R2026b ([checks 4](../../../tests/matlab_runs/matlab-checks-4.md), checks 1 and 4)                                            |

The layout for claim 1, since the scripts of its first runs were in a scratch folder. The search path is `a`, then `b`; `cur` is the current folder for `zqcw`:

```
a/zqfc.m            function    b/@zqfc/zqfc.m    class
a/zqsc.m            script      b/@zqsc/zqsc.m    class
cur/zqcw.m          function    b/@zqcw/zqcw.m    class
```

`which -all` and `class(zqfc())` give the class in `b` in R2024b and R2025b, and the file in `a` in R2026b. The same for `zqcw`, and for `which -all zqsc`.

Record the runs in `sources/matlab-checks-10.md`: the example, the release and what MATLAB printed. Where a run agrees, the text that says "not run" or names MathWorks' page now names the run ([the search path](../search-path.md), section 8; checks 3, seventh run). Where a run differs, the rule is not changed here: the difference goes to the maintainer, since it may change a rule, a deviation or `matlab_version`.

It blocks [ticket 12](12-draw-the-stack.md), so that a difference is known before the stack is drawn.

## Sources

- [ADR 0006](../../../.agents/adr/0006-follow-matlab.md), "How a claim about MATLAB is settled"
- `sphinxcontrib/matlab/naming.md`, the table of what depends on the release

## Answer

Done on 2026-12-23: [MATLAB checks 10](../../../tests/matlab_runs/matlab-checks-10.md), with a script for a later release, [release_claims.m](../../../tests/matlab_runs/release_claims.m). R2024b, R2025b and R2026b were run again beside the two.

**All seven claims hold.** No rule, deviation or value of `matlab_version` in [the lookup rules](../lookup-rules.md) or [the search path](../search-path.md) changes.

- Claim 1: R2026a is the release in which the path order decides, as MathWorks' page says.
- Claim 2: before R2026a the file in `@C/sub/` is found when `sub/` itself is on the path or is the current folder, by a function and by a script. The class's own methods don't find it otherwise.
- Claim 6: R2026a shows the `function` line. The syntax lines from an `arguments` block, and so the deviation, are R2026b's only.

**One difference, outside the claims:** before R2026a a function in `@C/sub/` calls a function in `@C/sub/private/`, and `naming.md` gives that file no name at any version. It is [ticket 20](20-private-folder-below-a-class-subfolder.md).

The texts that said "not run" name the run now: the search path (sections 6 and 8), the lookup rules (section 3), checks 3 and 4, the review of the search path (F3), and [arguments-blocks 01](../../arguments-blocks/issues/01-document-arguments-blocks.md).
