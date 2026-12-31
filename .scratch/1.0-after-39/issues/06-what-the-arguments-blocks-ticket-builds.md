# 06: What the `arguments` blocks ticket builds

Type: grilling
Status: open

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the `arguments` blocks ticket](../../1.0-stack/issues/xx-arguments-blocks.md) (#265) build, in enough detail to be `ready-for-agent`? Its three open points: what a page shows from an `arguments` block, and how that sits beside the argument sections of the help text when both describe one argument; the `scmd` command that keeps blocks and help text in step (its name, what it writes and what it only reports, its `--check`, how it edits a help text safely); and R2026b's syntax lines for a function without help text, shown in 1.0.0 or left as a deviation. A conflict with [the argument sections](../../1.0-stack/issues/xx-argument-sections.md), which are built first, reopens that ticket.

## Sources

- The ticket's "A command, not a builder" (decided 2026-12-23) and the MATLAB runs it names.
- `api_check.rules`, which already compares the sections of a help text with the blocks.
