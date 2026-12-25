# 20: A private folder below a subfolder of a class folder, before R2026a

Type: grilling
Status: resolved

## Question

Does `@C/sub/private/y.m` get its MATLAB name when `matlab_version` is before R2026a?

MATLAB: in R2024a, R2024b and R2025b a function in `@C/sub/` calls it, as in any other folder; from R2026a nothing in `@C/sub/` is callable ([MATLAB checks 10](../../../tests/matlab_runs/matlab-checks-10.md), section 2). `sphinxcontrib/matlab/naming.md` gives the file no name at any version ("Here a plain folder below a class folder never gives names, whatever the version"), while it does give `@C/sub/x.m` its name before R2026a.

What the user meets, with `matlab_version` R2024a to R2025b: a page whose current folder is `/@C/sub/` does not find the private function by its MATLAB name, only by its path reference.

1. **Follow MATLAB** (recommended): the exception goes from `naming.md`, so `private/` below `sub/` follows the version as `sub/` does. The rule gets shorter, and rule 6 of `not_callable_reason` loses its third case.
2. **Keep it**, as one more deviation (section 12 of [the lookup rules](../lookup-rules.md)).

## Sources

- [MATLAB checks 10](../../../tests/matlab_runs/matlab-checks-10.md), section 2
- `sphinxcontrib/matlab/naming.md`, "Names" and the table of reasons
- [ADR 0006](../../../.agents/adr/0006-follow-matlab.md)

## Answer

Decided with the maintainer on 2026-12-23, after runs in R2024a, R2025b, R2026a and R2026b ([MATLAB checks 18](../../../tests/matlab_runs/matlab-checks-18.md)).

1. **Yes, follow MATLAB.** A function or script in a private folder below a subfolder of a class folder has its MATLAB name before R2026a, and none from R2026a, as the files of the subfolder itself. The runs agree for `@C/sub/private/`, `@C/sub/deeper/private/`, `@C/private/sub/private/` and `+n/@D/sub/private/`. A class there is never callable. Without the name, a page whose current folder is `/@C/sub/` can link a public file of the same name, where MATLAB takes the private one (read from the lookup steps of `resolution.py`, not built).
2. **From R2026a a function or script in any subfolder of a class folder stays not callable, as a deviation.** MATLAB still runs some: `@C/+q/x/f.m` runs in R2026a and R2026b, while `+n/@D/+q/x/f.m` and `@C/+q/@I/x/f.m` do not. Following it was rejected: it looks like a gap in MATLAB's own change, it would make a simple rule hard to state, and no project looked at has such a folder. The file is documented by its path reference.

**For the stack** (before): only decision 1 changes what HEAD does. It goes with the PR that changes `mat.not_callable`, beside the reason of [ticket 17](17-classes-matlab-refuses.md).

- `naming.py`: `_private_name` loses its check for a plain folder below a class folder. The rest of the rule covers the case already. Tried on a copy of the repository: only the three tests below fail.
- `naming.md`: the last sentence of the private folder's row in "Names" goes, and so does the third case of reason 6.
- `tests/test_naming.py`: `@C/sub/private/y.m` has the name `y` before R2026a, and the rows `6-below-sub` and `6-below-sub-run` go.
- Decision 2 changes no code; the deviation goes on the page of P6.

Changed: the lookup rules, sections 5.2, 5.3 and 12.
