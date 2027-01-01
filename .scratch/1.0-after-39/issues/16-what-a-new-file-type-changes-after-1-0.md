# 16: What a new file type changes for a project on 1.0.0

Type: research
Status: claimed
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

Facts only, no design. When a file type is added in a 1.x release (Simulink's `.slx` and `.mdl`, `.ssc`, `.mlx`), what changes for a project that built its docs with 1.0.0 and has such files? Go through everything a user sees or writes, as `1.0-rc` defines it, and say for each whether a new file type can change it and how:

- **lookup:** a name that found one file in 1.0.0 now finds another, by precedence (the deviations page already names `.p`, `.mlx`, MEX and Simulink files that win in MATLAB); "See also" and auto-links;
- **pages and addresses:** the pages apidoc writes and their names, the stable addresses (`html_output`, `output_names`), `objects.inv`, anchors; a sidecar doc beside such a file (`plant.md` beside `plant.slx`) that had its own page in 1.0.0;
- **the index:** folder objects and folder listings, namespace objects, files left out, warnings that appear or go (`mat.folder_name`, `mat.duplicate`, and others);
- **settings, directives, roles, options, warnings' names, `scmd` options and their output, the API check's report keys** (`scmd api-check`).

Then list what the file-type contract of `1.0-rc` still lacks for these file types, as [ticket 01](01-what-the-simulink-branch-did.md) found for Simulink (member names, settings of the page part, a file type's quickstart steps, files it ships, sidecar docs that go with their file, parts of `container`), and say for each whether it is internal (no public Python interface, so it can change in 1.x) or reaches something a user sees.

## Sources

- [Ticket 01](01-what-the-simulink-branch-did.md) and its research; [ticket 07](07-simulink-in-1-0-0.md) and [simulink 03](../../simulink/issues/03-simulink-sidecar-docs-go-with-their-file.md).
- The specs beside the modules of `sphinxcontrib/matlab/`; `docs/reference/`; `.agents/adr/0003-*` and `0006-follow-matlab.md`.
