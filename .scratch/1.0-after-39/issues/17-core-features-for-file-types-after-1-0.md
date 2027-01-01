# 17: Which core features go into 1.0.0, so that a new file type is a 1.x release

Type: grilling
Status: open
Blocked by: 15, 16

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

The maintainer, 2026-12-31: "We want the addition of Simulink to be 1.0 to 1.1 and not 1.0 to 2.0." From the facts of [ticket 15](15-mlx-and-ssc-as-file-types.md) and [ticket 16](16-what-a-new-file-type-changes-after-1-0.md): which core features that Simulink (`.slx`, `.mdl`), `.ssc` and `.mlx` need must be in 1.0.0, because adding them later would change what a 1.0.0 project sees or writes; which can wait for 1.x because they are internal; and whether removing a documented deviation (a file that wins in MATLAB and that the tool did not see) counts as a change of 1.x. Each feature that goes into 1.0.0 gets a ticket in the stack and a place in the draft order; the rest go to a topic folder.

## Sources

- [Ticket 07](07-simulink-in-1-0-0.md): the design of Simulink, and why it left 1.0.0.

## The maintainer's first take, 2027-01-01

Given before the grilling, on the six points of ticket 16 that change what a 1.0.0 project sees. The grilling starts from these and confirms them; it does not ask them again from scratch.

1. **Lookup.** A new file type that MATLAB runs before `.m` is a breaking change when it lands, even though the deviations page already says such a file can win: "A breaking change tells a user to look for breakage." Still to add: `.ssc` is missing from the deviations page.
2. **Folders named like a file.** Wanted in 1.0.0: reserve `.slx`, `.mdl`, `.mlx`, `.ssc` and `.sscp` as folder names now, "I don't want users to ever name folders like files."
3. **`plant.md` beside `plant.slx`.** Its page goes away when [Simulink sidecar docs go with their file](../../simulink/issues/03-simulink-sidecar-docs-go-with-their-file.md), so Simulink is a breaking change.
4. **The API-check JSON.** Wanted: the spec says now that a new object type adds keys to `summary.not_checked`.
5. **CI after an upgrade.** A policy, as proposed: `scmd apidoc --check`, `scmd unlisted-folders` and `-W` builds may fail after an upgrade that adds a file type.
6. **Plain-text live code in `.m` files.** Asked: is it small enough to support in 1.0.0, or documented as not supported? The first answer, to weigh here: removing the `[text] ` mark is small, but what is left is MathWorks's Markdown-like text (`# ` title, `## ` headings, backticks, `**bold**`), which reST reads otherwise. Support means turning it into reST or reading it with MyST, and the whole format is not yet known ([ticket 15](15-mlx-and-ssc-as-file-types.md), "What I could not establish"). Recommended: not in 1.0.0; the deviations page says its help text is shown as written.

A way not yet weighed, which bears on 1, 3 and 6: a change of pages lands in 1.x behind a new `matlab_` setting, off by default, and 2.0 turns it on. A new setting is only added, so it is a 1.x change, and a project sees nothing until it opts in.
