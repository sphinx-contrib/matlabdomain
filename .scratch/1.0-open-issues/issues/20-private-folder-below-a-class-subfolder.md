# 20: A private folder below a subfolder of a class folder, before R2026a

Type: grilling
Status: open

## Question

Does `@C/sub/private/y.m` get its MATLAB name when `matlab_version` is before R2026a?

MATLAB: in R2024a, R2024b and R2025b a function in `@C/sub/` calls it, as in any other folder; from R2026a nothing in `@C/sub/` is callable ([MATLAB checks 10](../sources/matlab-checks-10.md), section 2). `sphinxcontrib/matlab/naming.md` gives the file no name at any version ("Here a plain folder below a class folder never gives names, whatever the version"), while it does give `@C/sub/x.m` its name before R2026a.

What the user meets, with `matlab_version` R2024a to R2025b: a page whose current folder is `/@C/sub/` does not find the private function by its MATLAB name, only by its path reference.

1. **Follow MATLAB** (recommended): the exception goes from `naming.md`, so `private/` below `sub/` follows the version as `sub/` does. The rule gets shorter, and rule 6 of `not_callable_reason` loses its third case.
2. **Keep it**, as one more deviation (section 12 of [the lookup rules](../lookup-rules.md)).

## Sources

- [MATLAB checks 10](../sources/matlab-checks-10.md), section 2
- `sphinxcontrib/matlab/naming.md`, "Names" and the table of reasons
- [ADR 0006](../../../.agents/adr/0006-follow-matlab.md)
