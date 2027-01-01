# 17: Which core features go into 1.0.0, so that a new file type is a 1.x release

Type: grilling
Status: resolved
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

## Answer

Grilled with the maintainer on 2027-01-01, starting from the first take above, which he confirmed.

- **How a new file type lands in 1.x** ([ADR 0010](../../../.agents/adr/0010-new-file-types-are-opt-in.md)): a change that alters what an existing project sees, such as a new file type or a deviation taken away, lands in 1.x behind a new `matlab_` **opt-in setting**, off by default, and only a major release turns it on by default. This answers the ticket's last question: removing a deviation is a 1.x change only behind such a setting. It also answers takes 1, 3 and 6: shadowing, the `plant.md` page and plain-text live code change nothing until a project opts in. No setting is added in 1.0.0. **Opt-in setting** joins the glossary.
- **Into 1.0.0**, as one new ticket, [ready for file types after 1.0.0](../../1.0-stack/issues/25-pr-47-ready-for-file-types.md), `ready-for-agent`, 8th in the draft order. Everything from the argument sections on moves down by one. The ticket:
  - refuses every extension MATLAB runs by name as a folder name (take 2), from a constant of the walk's own: `.slx`, `.slxp`, `.mdl`, `.sfx`, `.mlx`, `.ssc`, `.sscp`, `.p` and the eight MEX extensions;
  - records the precedence order as run 30, cited at `filetype.md`'s `precedence`, so Stateflow and the others are understood now: MEX > `.slxp` > `.slx` > `.mdl` > `.sfx` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`;
  - rewords `rules.md` so existing API-check keys and values freeze and keys may be added (take 4);
  - adds "What a 1.x release may change" to `stable-addresses.rst`, CI after an upgrade included (take 5);
  - adds two deviations: `.sfx`, `.slxp`, `.ssc` and `.sscp` can win, and plain-text live code is shown as written (take 6: not supported in 1.0.0);
  - puts the new file types on the roadmap as possible contributions.
- **The MATLAB run behind the order** (R2026b Update 4, this session): `which -all` in one folder gave the order above. `.sfx` and `.slxp` both win over `.m`. Nineteen other extensions are not found by name (`.fig`, `.mat`, `.mltbx`, `.sldd`, `.prj` and others). Stateflow is not installed and protecting a model needs the Coder products, so `.sfx` and `.slxp` were empty files: the run shows how a name finds them, not what a real chart or protected model does. The stack ticket records the run in R2026b and R2024a.
- **Not in 1.0.0:** nothing of the file-type contract. The gaps of ticket 16 are internal, or reach only a project that turns a file type on. `precedence` stays an `int`, and the first file type that needs room respaces it.
- **No tickets after 1.0.0.** The maintainer does not plan to build `.mlx`, `.ssc`/`.sscp`, plain-text live code or Stateflow `.sfx`, but wants them ready for when someone does. They go on the roadmap as possible contributions, each with what is known (tickets 15, 16 and this one), linking ADR 0010 and run 30, because PR 22 removes this folder. [Simulink 01](../../simulink/issues/01-simulink-file-type.md) gains a line: it lands behind the opt-in setting and decides its shape, and `.slxp` is run by name.
