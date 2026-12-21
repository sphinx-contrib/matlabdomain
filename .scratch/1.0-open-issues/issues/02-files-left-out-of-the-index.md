# 02: Which files leave the index

Type: grilling
Status: resolved

## Question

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
- [MATLAB checks 1](../sources/matlab-checks.md), check 1 and 2
- [MATLAB checks 2](../sources/matlab-checks-2.md), check 4
- [MATLAB checks 3](../sources/matlab-checks-3.md): badly named folders, keywords in namespaces

## Answer

Grilled with the maintainer on 2026-12-21. Decides the details of triage row **P2**. New MATLAB runs: [MATLAB checks 3](../sources/matlab-checks-3.md).

**The set that is left out.**

- A file whose own name is not a valid name for its **file type**. Each file type decides that through the file-type contract and says why; the core asks, leaves the file out and warns, and never names a file type. `.m` and `.mlapp` use the MATLAB identifier rule:
  - characters or a first character no MATLAB name has (`run-analysis.m`, `2fast.m`, `Odd.m.m`, `café.m`, `_glFoo.m`, `My App.mlapp`);
  - a name longer than `namelengthmax` at `matlab_version`: 63 before R2025a, 2048 from R2025a, so a 64-character name is left out at R2024a and kept at R2025a;
  - a keyword, anywhere but in a class folder: `for.m`, and also `+a/end.m` and `+a/for.m` in a namespace. `@C/end.m` stays (it overloads `end`).
  - The same set applies in a class folder (`@Cls/bad-name.m`, which MATLAB's `methods` does not list) and below `private/` (today silent and documented by path).
- `.slx`/`.mdl` bring their own rule with Simulink; `.mlx` and `.ssc` are no file types yet, and whoever adds one decides its rule. The `.mlapp` rule has no MATLAB run yet (it needs App Designer): the PR that implements this records one.
- A `+` or `@` folder whose name is not valid, with everything below it: bad characters (`+1bad/`, `@9x/`), too long at `matlab_version`, a keyword class folder (`@for/`), and a keyword namespace folder first in its run (`+for/`, since `for.g()` does not parse). MATLAB's `what` does not list the first kinds. A keyword namespace later in the run is a normal namespace: `+a/+for/g.m` is `a.for.g`, `+a/+end/g.m` is `a.end.g`.

**Deviations** for the page "Where matlabdomain differs from MATLAB" (P6): a keyword-named script is left out though MATLAB runs it, `for.m` through `feval('for')` and `+a/end.m` as `a.end`; and `what` lists invalid names in a plain folder. Reason for both: no project does this, and one rule by name is simpler.

**Documenting by hand.** A plain directive (`.. mat:script:: "run-analysis.m"`) still works: it describes the object and registers its own anchor (collisions are ticket 03). An auto directive on a left-out file is refused with a warning that says it is left out and why, not a plain "not found".

**The warning.** A new subtype `mat.invalid_name`, so that hiding Psychtoolbox-3's ~294 `_gl*.m` warnings does not hide placement quirks. One warning per file, and one per folder for a left-out folder, at line 1:

    _glFoo.m is left out: its name '_glFoo' is not a valid MATLAB identifier. [mat.invalid_name]

The too-long case names the release ("is longer than 63 characters, the limit before R2025a").

**Counts and reports.** A left-out file is not counted as indexed ("27 files indexed" becomes 26 in `scmd apidoc` and quickstart). api-check does not check it; the build warning is the finding. The quickstart report splits "Not callable (N; documented by path)" into "Left out (N; invalid names)" and "Not callable (N; documented by path)".

**"Not callable" after this** is the placement quirks of valid names in valid folders only (`@C/sub/x.m` from R2026a, `@Bad/Other.m`, `@C/+p/f.m`), documented by path with `mat.not_callable`. `GLOSSARY.md`: **Callable** rewritten, **Left out** added.
