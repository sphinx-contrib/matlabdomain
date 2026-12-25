# 15: Whether to model the MATLAB path

Type: grilling
Status: resolved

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

- [MATLAB checks 5](../../../tests/matlab_runs/matlab-checks-5.md), check 1: a superclass is found by MATLAB's current folder, then by path order
- `sphinxcontrib/matlab/quickstart/detect.md`, "`project_path`"
- **Precedence** in `GLOSSARY.md`: "The tool does not model it"
- [The review of the design](../sources/search-path-review.md), with runs in R2024b, R2025b and R2026b

## Answer

Grilled on 2026-12-23. **Yes, before 1.0.0, and required.** The rules are in [the search path](../search-path.md).

An optional path was rejected first: it lets no rule go, and a project often cannot say its order. Requiring it, exported from MATLAB, answers both. In 18 real repositories 420 names collide, leaving out links to the same file. The project's own path settles 80; the other 340 have no file on the path, so they are not in the docs unless the user lists their folders.

The points of the question:

- **The setting:** `matlab_src_search_path`, an ordered list of folders written `/tools/`. A folder below a listed one does not count.
- **Without it:** a config error, so one set of rules.
- **Where it comes from:** an export from MATLAB; the quickstart writes it from `matlab.toml`, from the `.prj` project, or as `genpath` would. An `scmd` command lists the folders in no list, which is also the CI check.
- **Files not on the path:** `matlab_src_off_path_folders`, in place of the include patterns. They are documented and listed, and found by name only from their own folder.
- **The shadowed file:** documented, and reached by its path reference. The shared name's address is the chosen file's; it has no chooser page.
- **The current folder:** before the search path, on a page as in MATLAB. `matlab_src_search_path_changes` gives a file its own `top`, `bottom` and `current_folder`.
- **Warnings:** `mat.shadowed` (off by default), `mat.off_path` and `mat.undescribed` are new; `mat.ambiguous_superclass` is dropped.

It replaces P1's standing exception and C1 of [ticket 05](05-rows-c.md). [Ticket 16](16-search-path-into-the-lookup-rules.md) brings the lookup rules in line, before tickets 11 and 12.
