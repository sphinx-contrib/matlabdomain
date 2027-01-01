# 06: What the `arguments` blocks ticket builds

Type: grilling
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the `arguments` blocks ticket](../../1.0-stack/issues/27-pr-49-arguments-blocks.md) (#265) build, in enough detail to be `ready-for-agent`? Its three open points: what a page shows from an `arguments` block, and how that sits beside the argument sections of the help text when both describe one argument; the `scmd` command that keeps blocks and help text in step (its name, what it writes and what it only reports, its `--check`, how it edits a help text safely); and R2026b's syntax lines for a function without help text, shown in 1.0.0 or left as a deviation. A conflict with [the argument sections](../../1.0-stack/issues/26-pr-48-argument-sections.md), which are built first, reopens that ticket.

## Sources

- The ticket's "A command, not a builder" (decided 2026-12-23) and the MATLAB runs it names.
- `api_check.rules`, which already compares the sections of a help text with the blocks.

## Answer

Grilled with the maintainer on 2026-12-31. The decisions are written into [the `arguments` blocks ticket](../../1.0-stack/issues/27-pr-49-arguments-blocks.md), now `ready-for-agent`; this is their gist.

- **The page** shows the help text as written, an **empty argument section** as its heading alone. It makes no argument section up from a block and does not compare the two. The signature stays as the function line writes it. R2026b's syntax lines stay a **deviation**.
- **A block argument is read like a property:** its description is the comment above its line or to the right of it, by the member rule, which the parser does already; `model.md` gets the words. The block owns the declared parts, and the description when it has a comment; the help text owns the description otherwise.
- **The command** is `scmd argument-sections SPHINX_SOURCE_DIRECTORY [--conf-dir DIR] [PATH ...] [--check] [--dry-run] [--quiet] [--force]`, reading the project as `scmd apidoc` does, one way, from block to help text. It writes only under a heading the help text has, which is the author's mark of where a section goes; a missing heading, no help text and a malformed section are reported. Under a heading it writes one argument entry per argument of the block, in block order, and deletes those the block does not declare.
- **The layout** comes from a Jinja template, replaceable by `matlab_argument_sections_templatedir`: continuation lines 2 spaces deeper, a width of 75 from column 1 ([MATLAB checks 29](../../../tests/matlab_runs/matlab-checks-29.md)), the description on the next line after a trailing ` -` only when the line is too long, no re-wrapping, and every rendered argument entry parsed back before a file is written.
- **Safety:** only a file git tracks with no uncommitted change; only the lines of argument sections, with encoding and line endings kept; re-parsed to check only help text changed. `--force` skips all of it, at the user's own risk. `--check` exits with 1 only when a file would change.
- **`matlab_argument_sections_exclude_patterns`** leaves files out of the command only.
- **The argument sections** gain two lines, no conflict beyond them: an empty argument section is valid, and a `-` at the end of a line is the separator.
- **Glossary:** **empty argument section** added. No ADR: nothing here departs from following MATLAB.
