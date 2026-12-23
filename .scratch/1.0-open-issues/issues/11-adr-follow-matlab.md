# 11: Write the ADR "Follow MATLAB"

Type: task
Status: resolved
Blocked by: 01, 02, 03, 15, 16

## Question

Write `.agents/adr/0006-follow-matlab.md` from triage P1 to P9 and the answers of tickets 01 to 03: the rule, the search path the user exports, so that a name finds the file MATLAB finds ([the search path](../search-path.md)), the supported MATLAB releases and how a new one is taken on, how a claim about MATLAB is settled, the page of deviations, a MATLAB name first, paths written with a leading `/`, `./` or `../` in directives and roles, and help text as MATLAB writes it, all as [the lookup rules](../lookup-rules.md) say. `GLOSSARY.md` was updated with the lookup rules (their section 13); check **MATLAB version** and any term the ADR adds.

## Sources

- [triage P](../triage.md#p-following-matlab)
- [the lookup rules](../lookup-rules.md)
- [the search path](../search-path.md)
- `.agents/adr/0005-exact-names-in-stable-addresses.md` for the form

## Answer

Done on 2026-12-23: [ADR 0006, "Follow MATLAB"](../../../.agents/adr/0006-follow-matlab.md). It records P1, P2, P3, P4, P5, P6, P8 and P9 of [the triage](../triage.md#p-following-matlab) as they stand after tickets 01 to 04, 15 and 16. P7 was a check of other rows, not a rule, so it is not in it.

- **What it holds:** the decisions and their reasons, with the options that were rejected. The rules in full stay in [the lookup rules](../lookup-rules.md) and [the search path](../search-path.md) until the stack writes them into the specs of the modules.
- **ADR 0004** has a note at its top: ADR 0006 replaces its form of the path reference, its lookup order and `matlab_src_include_patterns`. Its decision, that `matlab_src_dir` is removed, stands.
- **`GLOSSARY.md`:** **MATLAB version** said "naming and calling rules" only; it is now the one supported release whose behaviour the tool follows. **Supported release** and **Deviation** are new.
- **Two sentences no ticket had said**, accepted by the maintainer on 2026-12-23:
  - A difference from MATLAB that the page of deviations does not list is a defect until it is decided and listed. It follows from P1 and P6 together.
  - Where only MathWorks' documentation was read, the text says so. This loosens P5 for a release that is not installed. [Ticket 19](19-runs-in-r2024a-and-r2026a.md) runs the claims about R2024a and R2026a.

**For the stack:**

- The PR that writes the rules into the specs removes the ADR's sentence that names the two files of `.scratch/1.0-open-issues/`.
- `resolution.py`, `resolution.md`, `naming.md` and `objects.md` name "the lookup order of ADR 0004"; it is ADR 0006's from that PR on.
- `naming.DEFAULT_VERSION` is still R2026a, and a release after the newest supported one is not refused yet (P4).
