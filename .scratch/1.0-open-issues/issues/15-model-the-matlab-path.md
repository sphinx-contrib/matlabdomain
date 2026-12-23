# 15: Whether to model the MATLAB path

Type: grilling
Status: open

## Question

Should matlabdomain model the MATLAB path? The user would give the project path as an array in `conf.py`: the project's folders in MATLAB's order. Where two files share a MATLAB name, the tool could then pick the one MATLAB picks.

The maintainer raised this on 2026-12-23, after [ticket 05](05-rows-c.md): with the project path, many of the issues met so far would need no workaround, and the tool would match MATLAB better. Nothing is decided. It questions P1's one exception, "the docs have no search path", and so parts of what is already settled.

Points to grill, none answered:

- **The setting.** Its name, whether order counts, how a folder is written (a path with a leading `/`?), and whether folders below a listed one count, as with `genpath`.
- **Without it.** Whether it is optional, and whether today's rules (chooser page, `mat.ambiguous`, `mat.ambiguous_superclass`) then stay as they are. If they do, two sets of rules live side by side.
- **Where it comes from.** The quickstart already reads the MATLAB project path from `matlab.toml` or `resources/project`, to suggest what to exclude (`quickstart/detect.md`, `project_path`). Whether it writes the setting into `conf.py`, and whether that source keeps the order.
- **Files not on the path.** Whether they are callable, listed by apidoc and found by MATLAB name.
- **The hidden file.** When the path picks `/v1/Near.m`, how a page reaches `/v2/Near.m`, and whether the shared name still has a chooser page.
- **The current folder.** Lookup step 2.3 stands in for the path today. MATLAB tries its current folder before the path; what the step does when there is a path.
- **When.** Before 1.0.0 or after. What a name links to is hard to change after 1.0.0; an optional setting may be easy to add later.

## What it could change

- P1 and P6 of [the triage](../triage.md#p-following-matlab), and the ADR of [ticket 11](11-adr-follow-matlab.md).
- [The lookup rules](../lookup-rules.md): sections 5 (callable), 7 (the lookup order, superclasses) and 12 (deviations).
- C1 of [ticket 05](05-rows-c.md): what a class folder sees, and the ambiguous superclass.
- The stack of [ticket 12](12-draw-the-stack.md).

## Sources

- [MATLAB checks 5](../sources/matlab-checks-5.md), check 1: a superclass is found by MATLAB's current folder, then by path order
- `sphinxcontrib/matlab/quickstart/detect.md`, "`project_path`"
- **Precedence** in `GLOSSARY.md`: "The tool does not model it"
