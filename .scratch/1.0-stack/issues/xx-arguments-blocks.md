# xx: PR xx: Document what `arguments` blocks declare

**What to build:** see below; it is not settled yet. The ticket needs a grilling session of its own (`/grill-with-docs`) before it is ready.

Blocked by: [the ticket of the argument sections](xx-argument-sections.md), matlabdomain's own parser of `Inputs`, `Name-Value Arguments` and `Outputs`. The command that keeps `arguments` blocks and the help text in step writes and reads those sections.

Status: needs-triage

**Branch:** open; set with the number, when the tickets of the planning PR are put in order. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## What

matlabdomain reads every `arguments` block (sizes, classes, validators, defaults, comments, name-value fields such as `opts.Name`) into its model, but no page shows it: the parameter of a name-value argument is just `opts`. GitHub issue [#265](https://github.com/sphinx-contrib/matlabdomain/issues/265) asks for it.

The maintainer's intent: an `scmd` command that keeps `arguments` blocks and the sections of the help text in step: the inputs, the name-value arguments and the outputs. It needs grilling when the work starts.

Also in scope: from R2026b, MATLAB's `help` of a function with an `arguments` block and no help text shows syntax lines made from the block (`r = argsonly`, `r = argsonly(x)`, `r = argsonly(___, Name, Value)`); R2024a to R2026a show the `function` line ([MATLAB checks 4](../../../tests/matlab_runs/matlab-checks-4.md), check 3, and [10](../../../tests/matlab_runs/matlab-checks-10.md), section 5). matlabdomain shows the `function` line with its outputs. Until this ticket is done, the page "Where matlabdomain differs from MATLAB" lists that as a deviation.

## A command, not a builder

Decided by the maintainer on 2026-12-23. A builder would be an exception to "a build writes only to its output and doctree folders" (decision 20), and could not run under `sphinx-autobuild`.

What the code says (2026-12-23): a command needs no second parser. `scmd apidoc` already reads `conf.py` and the project index without a build, and the index gives the parsed objects with their `arguments` blocks. `api_check.rules`, which finds the sections of a help text and compares them with the blocks, imports nothing of Sphinx and works on those objects; the command would share that part. A builder reads every page of the docs first, which this work does not use.

To settle when the work starts: a `--check` that writes nothing, as `scmd apidoc` has, and how the help text is edited safely.

## Open for the grilling

- [ ] What the page shows from an `arguments` block, and how that sits beside the argument sections of the help text when both describe one argument.
- [ ] The command: its name, what it writes into the help text and what it only reports, its `--check`, and how it edits a help text safely.
- [ ] R2026b's syntax lines for a function without help text: shown in 1.0.0, or left as a deviation.

## Source

Decided "after" in the grilling of [ticket 04 of 1.0-open-issues](../../1.0-open-issues/issues/04-rows-a-and-b.md) on 2026-12-22 (triage row A1, CHF-10).

## Comments

- 2026-12-30: moved from `.scratch/arguments-blocks/issues/01-document-arguments-blocks.md` into the stack by the maintainer. It comes after the ticket of the argument sections, and may need a grilling session (`/grill-with-docs`) to get its detail.
