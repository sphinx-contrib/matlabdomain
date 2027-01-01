# 17: Which core features go into 1.0.0, so that a new file type is a 1.x release

Type: grilling
Status: open
Blocked by: 15, 16

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

The maintainer, 2026-12-31: "We want the addition of Simulink to be 1.0 to 1.1 and not 1.0 to 2.0." From the facts of [ticket 15](15-mlx-and-ssc-as-file-types.md) and [ticket 16](16-what-a-new-file-type-changes-after-1-0.md): which core features that Simulink (`.slx`, `.mdl`), `.ssc` and `.mlx` need must be in 1.0.0, because adding them later would change what a 1.0.0 project sees or writes; which can wait for 1.x because they are internal; and whether removing a documented deviation (a file that wins in MATLAB and that the tool did not see) counts as a change of 1.x. Each feature that goes into 1.0.0 gets a ticket in the stack and a place in the draft order; the rest go to a topic folder.

## Sources

- [Ticket 07](07-simulink-in-1-0-0.md): the design of Simulink, and why it left 1.0.0.
