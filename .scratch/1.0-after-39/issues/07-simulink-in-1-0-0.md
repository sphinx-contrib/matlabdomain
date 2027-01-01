# 07: Simulink in 1.0.0

Type: grilling
Status: resolved
Blocked by: 01

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the Simulink ticket](../../simulink/issues/01-simulink-file-type.md) build, starting from the facts of [ticket 01](01-what-the-simulink-branch-did.md)? Its open points: what a page shows of a model, a library and a subsystem file, and what the API check counts; whether reading a model needs MATLAB; what the file-type contract gains, and whether [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md) joins; how the quickstart, `scmd apidoc` and the skills change for a project with models; one PR or several, each with its ticket in the stack.

## Sources

- [Ticket 01](01-what-the-simulink-branch-did.md); GitHub #409.

## Answer

Grilled with the maintainer on 2026-12-31. **Simulink is not part of 1.0.0.** After four rounds the maintainer took it out again: "There are too many unknowns with high uncertainty." The design settled here is kept for after 1.0.0 in [the Simulink ticket](../../simulink/issues/01-simulink-file-type.md), which replaces the stack's `xx-simulink.md`; the Help button is [its own ticket](../../simulink/issues/02-help-button-linker.md). GitHub #409 stays on the milestone "Parked, Wishlist".

Decided, for when it is built:

- **Objects.** One file type for `.slx` and `.mdl`, four object types: model, library, subsystem file, and **library block** as a member of its library. Blocks inside models and subsystem files are not objects.
- **Which blocks of a library are library blocks** (the maintainer's point from the feedback of 2026-11-24, that the branch's search was wrong): at each level, a masked block is one, and so is a subsystem without a mask that has ports; the search stops at both. A subsystem with neither is a group: the search goes in. A block linked from another library is listed under "Links to other blocks". Other blocks are not documented. The setting `matlab_simulink_library_blocks = {"include": [...], "exclude": [...]}` adds or removes blocks by path reference, for pages, `:members:` and apidoc; an entry that names no block is a `mat.simulink` warning. Model and subsystem references need no such setting.
- **Valid block names.** Each block name in a member key is made a valid MATLAB name by `matlab.lang.makeValidName` (`Floating (3DOF)` → `Floating_3DOF_`), in roles, arguments, `:members:`, `:exclude-members:` and `objects.inv`; a clash at one level is settled by `makeUniqueStrings` in library order, with a warning. The page shows the block's own name, a line break as a space (Simulink treats them as equal, checked in R2026b). The core needs no change. It is a limit, documented on the Simulink page: the maintainer knows no better way while block names may hold every character.
- **Reading.** In Python, without MATLAB, all four layouts since R2006a; the file type brings its own zip and XML reader and `container` is unchanged.
- **The page.** Description (else the mask's), mask type, mask Help (a link when a URL), mask parameters (hidden ones under `:hidden-mask-parameters:`), metadata, the port table, `:references:`. Metadata stays: `matlab_simulink_metadata` in the project part's `FileType.settings`, default `["release", "model_version"]`, overridden by `:metadata:`.
- **Simulink sidecar doc** (new glossary term): `plant.md` beside `plant.slx` is the file's own documentation, for prose longer than a mask's Help. It uses the sidecar suffixes; the page shows it after the description; a library's is split by headings that name library blocks, with a `mat.simulink` warning for a heading that names none and a library block no heading names. apidoc places it only through its file. That needs Simulink's sidecar docs to go with their file, [a ticket of its own](../../simulink/issues/03-simulink-sidecar-docs-go-with-their-file.md); only Simulink needs it, and `f.md` beside `f.m` stays an ordinary sidecar doc. apidoc places every kind of file a build supports: `.m`, `.mlapp`, and the sidecar docs of the configured suffixes.
- **Naming and precedence follow MATLAB.** The branch's naming rule, probed again into `tests/matlab_runs/`; a file that is not callable is handled as today's contract handles one. In one folder a model beats an `.m` file and `.slx` beats `.mdl` (R2026b: `which foo -all`, and calling `foo` opens the model), so the file type gets a precedence above `.m`, checked against `.mlapp`, `.p` and `.mlx` by a run first. Code directives do not skip models.
- **apidoc, quickstart, API check.** `.slx` is one more file type: sections by object type, a library with `:members:`, the quickstart's nouns, counted as not checked. API-check rules for models can wait: what to check is not known.
- **A hook for GoTo and Data Store blocks** (asked for by Eric; the maintainer does not want to promote it): one method of the project part, called once with the diagram already read, returning reST that the documenter writes after the port table. Eric subclasses the file type and passes it to `extension.setup_with`. No user docs (no public Python interface).
- **The Help button** (`simulinkDocumentationLinker.m`, quickstart steps, `matlab_simulink_autobuild_server`): a ticket of its own, later than the file type.
- **file-types 01** joins the Simulink work, as its first step.
- **PRs:** the core first (file-types 01, simulink 03, and a way to show one section of a sidecar doc), then the file type as an add that edits no core module.
- **Real projects:** WEC-Sim (9 libraries, 42 masked blocks, 8 needing a valid block name) and WEC-Sim_Applications (60 models) are the only ones with models.

Open, with high uncertainty: how Simulink sidecar docs go with their file; how one section of a sidecar doc is shown; whether the branch's reader is ported or written again; the hook's detail.
