# 02: Which files leave the index

Type: grilling
Status: resolved

## Question

Asked on 2026-12-21, when "leave the index" meant invalid names. The answer below changed that: such files stay in the index as not callable.

Triage P2 is accepted: a file whose own name is not a valid MATLAB name leaves the index, with one warning each. What exactly is that set, and what goes with it?

- Keyword names (`for.m`, `end.m`): decided on 2026-12-21, they follow the calling rules and leave the index, a deviation from `what` for the deviations page.
- Names longer than `namelengthmax` before R2025a (63), which depends on `matlab_version`.
- A badly named `.mlapp` (`My App.mlapp`), and the other file types.
- Files in a badly named `+` or `@` folder (`+1bad/f.m`, `@9x/`): placement quirk ("not callable", documented by path) or out?
- Can a page still document a file that is out, by hand (`.. mat:script:: "run-analysis.m"`)?
- The warning: its code (`mat.not_callable` or a new one), its text, one per file or one per folder for projects such as Psychtoolbox-3 (about 294 files).
- What "not callable" means after this: only the placement quirks of valid names. The glossary's **Callable** is rewritten.

## Sources

- [triage P2](../triage.md#p-following-matlab)
- [the history of "not callable" on big-update](../sources/not-callable-history.md)
- [MATLAB checks 1](../../../tests/matlab_runs/matlab-checks.md), check 1 and 2
- [MATLAB checks 2](../../../tests/matlab_runs/matlab-checks-2.md), check 4
- [MATLAB checks 3](../../../tests/matlab_runs/matlab-checks-3.md): badly named folders, keywords in namespaces

## Answer

Grilled with the maintainer on 2026-12-21, then reopened and settled on 2026-12-22 together with ticket 03. The decision is [the lookup rules](../lookup-rules.md), which replace the first answer of 2026-12-21 (in git history, commit 29a2e2d). Decides the details of triage rows **P2** and **P3**.

In short, for this ticket's question (sections 2, 3 and 5 of the rules):

- **Left out** of the index are only files matching `matlab_src_exclude_patterns`, names with a control character, and the contents of a folder named like a code file (`tools.m/`). A file whose name MATLAB cannot call stays in the index.
- Such a file is **not callable**: bad characters, too long at `matlab_version`, a keyword (callable only as a script in a namespace, or a function named `end` in a namespace or class folder), or below a bad `+`/`@` folder or a keyword first namespace (`+for/`), or one of the placement rules. Each file type decides this through the file-type contract.
- `mat.invalid_name` is dropped. A not-callable file gets one `mat.not_callable` per file, in every build, can be documented by its path reference, is not listed by apidoc, nor by `:members:` unless the page names it, is not checked by api-check, and is counted on one quickstart line. `matlab_src_exclude_patterns` silences it.
- Deviations for P6 are in section 12 of the rules.

Its fact-finding: [MATLAB checks 3](../../../tests/matlab_runs/matlab-checks-3.md). Its reviews: [path-marker review](../sources/path-marker-review.md), [lookup rules review](../sources/lookup-rules-review.md), [3](../sources/lookup-rules-review-3.md), [4](../sources/lookup-rules-review-4.md).
