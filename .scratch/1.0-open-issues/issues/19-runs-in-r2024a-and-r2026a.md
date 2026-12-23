# 19: Run the release-dependent claims in R2024a and R2026a

Type: task
Status: open

## Question

Do R2024a, the oldest supported release, and R2026a do what [the lookup rules](../lookup-rules.md) and [the search path](../search-path.md) say? Neither was installed when the rules were settled, so what is said of them comes from MathWorks' documentation or from the releases around them. The maintainer installs both (said on 2026-12-23).

**Before you claim it:** check that both releases are installed. If one is missing, leave this ticket open and take the next one.

Run in both, unless a row names one:

| No. | The claim                                                                                                                                                             | What it rests on now                                                                                                                         |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Before R2026a a class folder wins over a function or script of the same name, whatever the path order, in the current folder too; from R2026a the path order decides. | R2024b, R2025b and R2026b were run; "R2026a" is from MathWorks' page ([the review](../sources/search-path-review.md), F3, runs 1 and 2)      |
| 2   | A script or function in a plain subfolder of a class folder (`@C/sub/x.m`) is callable before R2026a, and not from R2026a (`class_subfolders_callable`).              | A function was run in R2026b only ([checks 1](../sources/matlab-checks.md), check 2). Run a function and a script, in R2024b and R2025b too. |
| 3   | R2024a: a file with local functions first and code at the top level after them is a script.                                                                           | R2024a's release notes ([checks 3](../sources/matlab-checks-3.md), seventh run)                                                              |
| 4   | `namelengthmax` is 63 in R2024a and 2048 in R2026a, for files and for `+` folders.                                                                                    | R2024b gives 63, R2026b 2048 ([checks 9](../sources/matlab-checks-9.md), section 1)                                                          |
| 5   | An app is named as a `.m` class file is.                                                                                                                              | R2024b and R2026b, with [mlapp_naming_rules.m](../sources/mlapp_naming_rules.m): run it again and compare the files                          |
| 6   | R2026a: whether `help` makes syntax lines from an `arguments` block when there is no help text.                                                                       | R2026b does, R2025b does not ([checks 4](../sources/matlab-checks-4.md), check 3). It says from which release the deviation counts.          |
| 7   | Which help block `help` takes, and the encoding a file that is not UTF-8 is read in.                                                                                  | The same in R2024b, R2025b and R2026b ([checks 4](../sources/matlab-checks-4.md), checks 1 and 4)                                            |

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
