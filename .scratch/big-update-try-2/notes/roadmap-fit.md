# The roadmap against the module design

A check of 2026-12-13, by a subagent, for the question: is each feature of the roadmap an add to the design, or does it change a module's interface, the file-type contract or the import contract. The roadmap is `docs/developer-guide/roadmap.rst` on `big-update` and the parked items P6, P7, P14, P16 to P18, P20 and P21 of the plan's open items. What follows from it for the design is in [open-points.md](../open-points.md).

The subagent read the interface sections of `config`, `html_output`, `help_text`, `model`, `documenters`, `naming`, `file_text`, `filetype`, the two file types, the parser and `apidoc.pages`. It did not read `objects`, `external`, `sidecars`, the tickets or the Simulink branch. Nothing was run.

## Each feature

| Feature                                                          | Where it lands                                             | What must change                                                                                                                                           | Size             |
| ---------------------------------------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| Simulink (`.slx`, `.mdl`)                                        | a file type in layer 5, a page module in layer 12          | as the architecture page's "File types" says; quickstart steps and API-check rules (module-map notes, flag F3)                                             | none to small    |
| Simscape (`.ssc`, #371)                                          | a file type and a page module                              | none with a parser of its own                                                                                                                              | none to small    |
| Live scripts (`.mlx`, #372)                                      | a file type that reads a container                         | it needs the MATLAB code parser, which is inside the `.m` file type (A)                                                                                    | small            |
| `Contents.m` as a folder's description (#363)                    | `apidoc.pages`, `folder_documenters`                       | a field of `Page` beside `readme`, a template line; a listing option that shows the help file, which `folder_documenters` pins as not shown (CH-NSPACE-06) | small, an add    |
| Help text as MATLAB markup (#140)                                | a new module beside `sidecars`; a directive `setup()` adds | a branch in step 5 of `documenters`' `generate`; an option; three config rows (D)                                                                          | small to medium  |
| Comments of `arguments` blocks written into the help text (#265) | a new `scmd` command in layer 15                           | it cannot be a builder (below); `file_text.Decoded` needs to say whether the file had a BOM; a git check meets the `subprocess` contract (E)               | small            |
| MATLAB releases before R2024a (#365)                             | `naming`                                                   | `OLDEST_VERSION`, rule rows, the text of CH-CONFIG-06                                                                                                      | small, data only |
| The `matlab-help` builder (#374, #364)                           | a builder in layer 15                                      | stable addresses are on for every HTML builder (B); its builder name and rows go into `config` (C); its index step runs MATLAB (E)                         | small            |
| Source code of an app (#132)                                     | inside `filetypes.mlapp`                                   | it needs the MATLAB code parser (A)                                                                                                                        | small            |
| `properties` blocks as sections (#260)                           | `model`, the parser                                        | `Property` has its block's attributes but not which block it is in, nor the block's comment: one more field                                                | small            |
| A parser that knows the release (#366), P-code (#367)            | inside the `.m` file type, or a file type                  | none seen                                                                                                                                                  | none             |

## What is not a plain add

**A. The MATLAB code parser belongs to the `.m` file type.** The map says a project part imports no other file type, and two contracts check it: "File types do not import each other" and "Only the .m parser imports tree-sitter". A live script, the code of an app and, most likely, a MATLAB Function block of Simulink hold MATLAB code that the same parser should read. With the parser in `filetypes.m` they cannot use it. If the parser were a module of the core in layer 4 (it imports `model`, `naming` and tree-sitter), every file type could. Today that is a rename in the map, the contracts, two specs and the foundation ticket. After PR 1 it is moving one module, its tests and three contracts.

Decided by the maintainer on 2026-12-13: no change. Live scripts and app code may come some day, and the design is adjusted then. MATLAB Function blocks are never read for help text.

**B. Every HTML builder writes stable addresses.** `domain.writes_stable_addresses` is "`matlab_stable_urls` and an `.html` builder". The `matlab-help` builder wants none. A builder could opt out with a class attribute, so that `domain` names no tool. One sentence, as cheap later.

**C. The tools' settings are in `config`.** The `Run` values, `runs_of` and the rows are in one table, by decision (module-map notes, flag F5; ADR 0004). So a new tool edits `config`. No interface breaks.

**D. Help text has one renderer.** `documenters` calls `help_text.render` in step 5 of `generate`. A second format is a branch there that writes a directive, the way a documenter writes `mat:autosidecar`. The `%` and `%%` marks the parser strips can be read again from the file, since line i of the help text is line `help_line + i` of the file. As cheap later.

**E. Only `quickstart.write` may run other programs.** The index step of the `matlab-help` builder and a git check in the `arguments` writer would each need one more line in that contract. As cheap later.

## Against a binding decision

- The roadmap calls the `arguments` writer a builder. A build writes only to its output and doctree folders (decision 20), so it has to be an `scmd` command that writes only the files or the root it is pointed at, offers a dry run, stops on uncommitted changes as the quickstart does, and keeps a file's encoding, BOM and line ends. `owned_files` does not fit: a source file carries no marker.
- The markup specification on `big-update` has a "Security" section (path limits, raw HTML off, a list of allowed links). Project files are trusted (decision 21): the limits can stay as defaults, the reason given for them cannot.

## What the design's documents do not name

`spec.md` ("Out of Scope") and the module-map notes name #132, #37, #140, #265, #260 and #374. They do not name `.ssc` (#371), `.mlx` (#372), `Contents.m` (#363), older releases (#365), #366, #367 or the inventory of MathWorks' own documentation that the `matlab-help` specification mentions. The roadmap page itself says "file-type registry" and "registers"; the design has no registry.
