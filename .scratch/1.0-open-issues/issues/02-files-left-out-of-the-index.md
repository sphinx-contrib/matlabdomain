# 02: Which files leave the index

Type: grilling
Status: open

## Question

Triage P2 is accepted: a file whose own name is not a valid MATLAB name leaves the index, with one warning each. What exactly is that set, and what goes with it?

- Keyword names (`for.m`, `end.m`): `what` lists them; a keyword function cannot be called; MATLAB's own keyword files are empty, help-only files. In the index or not?
- Names longer than `namelengthmax` before R2025a (63), which depends on `matlab_version`.
- A badly named `.mlapp` (`My App.mlapp`), and the other file types.
- Files in a badly named `+` or `@` folder (`+1bad/f.m`, `@9x/`): placement quirk ("not callable", documented by path) or out?
- Can a page still document a file that is out, by hand (`.. mat:script:: "run-analysis.m"`)?
- The warning: its code (`mat.not_callable` or a new one), its text, one per file or one per folder for projects such as Psychtoolbox-3 (about 294 files).
- What "not callable" means after this: only the placement quirks of valid names. The glossary's **Callable** is rewritten.

## Sources

- [triage P2](../triage.md#p-following-matlab)
- [the history of "not callable" on big-update](../sources/not-callable-history.md)
- [MATLAB checks 1](../sources/matlab-checks.md), check 1 and 2
- [MATLAB checks 2](../sources/matlab-checks-2.md), check 4
