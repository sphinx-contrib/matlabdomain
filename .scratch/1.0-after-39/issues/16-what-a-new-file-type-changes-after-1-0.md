# 16: What a new file type changes for a project on 1.0.0

Type: research
Status: resolved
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

## Answer

Resolved 2026-12-31 by a research subagent. The findings are on the branch `research/what-a-new-file-type-changes` (`b9ed14e6`, never merged), in `.scratch/1.0-after-39/research/16-what-a-new-file-type-changes-after-1-0.md`, checked by small Sphinx builds on `1.0-rc` with a `.mlapp` standing in for a new file type. Facts only.

- In 1.0.0 a `.slx`, `.mdl`, `.mlx` or `.ssc` file is no project file. Adding its file type changes what a 1.0.0 project sees, with the same `conf.py` and pages:
  - **lookup:** a new file that MATLAB runs first shadows the documented `.m` file: roles and "See also" to it become text (`mat.undescribed`), `mat:autofunction` documents the other file or is refused (`mat.directive`), `mat/name/<name>.html` goes, the `.m` file's inventory name becomes `-`;
  - **objects without a file:** a hand-written `.. mat:function:: plant` becomes a description of the new `plant` file, or is refused when the object types differ;
  - **folders named like the new extension** (`x.slx/`): documented in 1.0.0, then a `mat.folder_name` error that `suppress_warnings` cannot hide, their contents leaving the pages, the inventory and the stable addresses;
  - **`plant.md` beside `plant.slx`:** an ordinary sidecar doc in 1.0.0, with its section or page (`api/lib/plant-md`); it goes once simulink 03 is built;
  - **new objects:** a folder or `+pkg/` holding only models becomes a folder or namespace object, with listings, API pages, inventory and addresses;
  - **CI:** `scmd apidoc --check` and `scmd unlisted-folders` exit 1 until rerun; an unreadable model (an LFS pointer) is `mat.parse_error` and fails the API check; `-W` builds can fail on `mat.shadowed`, `mat.off_path`, `mat.duplicate`, `mat.not_callable`;
  - **API-check JSON:** `summary.not_checked` gains a key per new object type, though the spec freezes those keys at 1.0.0.
- Only added, nothing changed: settings, directives, roles, options, warning subtypes, `scmd` options, the anchors of described files.
- **Contract gaps**, user-visible: sidecar docs that go with their file; one section of a sidecar doc; quickstart steps and files a file type ships; new keys of the API-check report; plain-text live code `.m` as a second reading of `.m`; a Simscape object type that cannot be named `function`; the near-miss words for a MATLAB name with `/`. Internal: precedence numbers (though they decide lookup); settings that rebuild nothing or only HTML, and settings of the page part; `container` listing or optional parts; a page module reaching `html_output`; reusing the `.m` parser; file-types 01.
- Not established: precedence and naming of `.mlx` and `.ssc` (ticket 15); whether a page part can write a live script's figures; the first incremental build after an upgrade; why a hand-written `.. mat:function:: pkg` beside `/+pkg/` is not found by `:mat:obj:` in 1.0.0 already.
