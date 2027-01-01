# 01: Simulink models as a file type

**What to build:** matlabdomain documents Simulink models, libraries and subsystem files (`.slx` and `.mdl`) next to MATLAB code, as GitHub [#409](https://github.com/sphinx-contrib/matlabdomain/issues/409) asks. Simulink is added as a file type that changes no core module (ADR 0003).

Status: needs-triage

After 1.0.0. Blocked by: [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md), its first step; [ticket 03](03-simulink-sidecar-docs-go-with-their-file.md), Simulink sidecar docs going with their file; a way to show one section of a sidecar doc (open below).

## History

- 2026-11-24: the maintainer took Simulink out of 1.0.0 and put it on the branch `simulink` (at `b81df51`): its code sat in the core. The branch is a reference for behaviour, not code to bring over.
- 2026-12-30: brought back into the 1.0.0 stack, before the skills.
- 2026-12-31: grilled in [map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md), then taken out of 1.0.0 again: "There are too many unknowns with high uncertainty." The facts of the branch are in [map ticket 01](../../1.0-after-39/issues/01-what-the-simulink-branch-did.md).

## Decided

The full answer, with the MATLAB runs behind it, is in [map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md). In short:

- One file type, four object types: model, library, subsystem file, **library block** (a member of its library). Blocks inside models are not objects.
- The search for library blocks stops at a masked block and at a subsystem without a mask that has ports; it goes into a subsystem with neither. `matlab_simulink_library_blocks = {"include": [...], "exclude": [...]}` adds or removes blocks by hand.
- Member keys hold **valid block names** (`matlab.lang.makeValidName`, clashes by `makeUniqueStrings`); the page shows the block's own name. A documented limit.
- Read in Python without MATLAB, four layouts since R2006a, with its own reader; the branch's 75 fixtures in `tests/simulink/fixtures/`.
- The page: description, mask type, mask Help, mask parameters, metadata (`matlab_simulink_metadata`, `:metadata:`), port table, `:references:`; four auto directives, description directives and roles.
- A **Simulink sidecar doc** (`plant.md` beside `plant.slx`) is shown after the description, a library's split by block heading, placed by apidoc only through its file.
- Naming and precedence follow MATLAB: a model beats an `.m` file in one folder, `.slx` beats `.mdl`.
- It lands in a 1.x release behind an **opt-in setting**, off by default ([ADR 0010](../../../.agents/adr/0010-new-file-types-are-opt-in.md), [map ticket 17](../../1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md)); it is the first file type to need one, so it decides the setting's shape. 1.0.0 already refuses folders named `x.slx/`, `x.slxp/` and `x.mdl/`, and records the precedence order as run 30 (`tests/matlab_runs/matlab-checks-30.md`). A protected model (`.slxp`) is run by name too and wins over `.slx` (R2026b, an empty file, since protecting a model needs the Coder products): whether it is documented is decided here.
- apidoc, the quickstart and the API check treat `.slx` as one more file type; no API-check rules yet.
- A method of the project part, called once with the diagram already read, lets a subclass add reST after the port table (GoTo and Data Store blocks, for Eric); not in the user docs.
- The Help button is [ticket 02](02-help-button-linker.md).
- Two PRs: the core first (file-types 01, the place in the contract for ticket 03, one section of a sidecar doc), then the file type.
- Real projects with models: WEC-Sim and WEC-Sim_Applications.

## Open

- [ ] How one section of a sidecar doc is shown under its library block (a `:section:` option of `mat:autosidecar` was proposed).
- [ ] Whether the branch's reader is ported or written again.
- [ ] The hook's detail: what the diagram value holds, and its name.
- [ ] The precedence of `.slx` against `.mlapp`, `.p` and `.mlx`: a MATLAB run.
