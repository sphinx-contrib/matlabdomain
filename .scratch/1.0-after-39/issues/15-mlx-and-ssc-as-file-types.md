# 15: What `.mlx` and `.ssc` files are, as file types

Type: research
Status: resolved
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

Facts only, no design. For a live script or live function (`.mlx`, both the zip form and, from R2025a, the plain-text live code form in a `.m` file) and for a Simscape file (`.ssc`):

1. **What MATLAB does with it**, settled by MATLAB runs at R2026b (ADR 0006): the precedence within one folder against `.m`, `.p`, `.mlapp`, `.slx`, `.mdl` and MEX; whether it can be a function, a script, a class, a method file in an `@` folder, a file in a `+` or private folder; how its name is formed and when it is not callable; where its help text is (`help`, `doc`) and what that text looks like.
2. **What is in the file:** the layout (zip parts, XML, text), where the code, the help text and the outputs are; for `.ssc`, the kinds of file (component, domain, function, and others), what they declare (nodes, parameters, variables, inputs, outputs), and how a Simscape library is built from a `+` folder (`ssc_build`, `lib.m`).
3. **Against the file-type contract of `1.0-rc`** (`filetype`, `model`, `container`, `naming`, `resolution`, the `.m` and `.mlapp` file types as examples): what each could be built on today, and what it would need that the contract does not carry. What the `.m` file type's own rules say about such files today.

## Sources

- `sphinxcontrib/matlab/filetype.md`, `architecture.md` (the contract), `filetypes/m/`, `filetypes/mlapp.py`, `container.py`.
- The deviation of PR 29: "a `.p`, `.mlx`, MEX or Simulink file can win in MATLAB, and the tool finds the next file."
- The MathWorks documentation of R2026b; the `matlab` MCP server (R2026b, Simscape installed).

## Answer

Resolved 2026-12-31 by a research subagent. The findings, with every MATLAB run's code and output (R2026b Update 4, with Simscape), are on the branch `research/mlx-and-ssc-as-file-types` (`c077cad0`, never merged), in `.scratch/1.0-after-39/research/15-mlx-and-ssc-as-file-types.md`. Facts only.

- **Precedence in one folder:** MEX > `.slx` > `.mdl` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`, every pair run and `which -all` on all eight agreeing. Across folders the search path decides, whatever the file type. The deviations page does not name `.ssc`.
- **`.mlx`:** a zip; code in `matlab/document.xml`, outputs in `matlab/output.xml`, help in `documentation/doc.xml`, which the Live Editor writes for a live function only, so a live script or class shows just "is a live function/script". A function, script or class, named by the `.m` rules in every case tried; a help-only `.m` beside it is ignored. The plain-text live code form is a `.m` file with a `%[appendix]` line: the `.m` file type classifies it, but its help text keeps the `[text] ` and `# ` markers.
- **`.ssc`:** a component, domain or Simscape function, callable by name; `+` and private folders as for `.m`; in a class folder neither a method nor callable. Help text is the comment block after the first line, whose first comment line is the title and names the library block. `ssc_build` makes `<namespace>_lib.slx`, one block per component; `lib.m` names a sub-library.
- **The contract lacks, for `.mlx`:** a precedence between `.m` (0) and `.mlapp` (1), as `precedence` is an `int`; nested XML in `container.xml_texts`; a MATLAB parser, which a file type may not import from `.m` (`architecture.md:285`); line numbers. It has the object types, `class_member` and the naming rules it needs.
- **For `.ssc`:** object types of its own with members (nodes, parameters, variables, inputs, outputs); a value of `naming.Definition` (without one, `@ZqK/zqkm.ssc` is named `ZqK.zqkm`, which MATLAB does not); a precedence below `.m`, which a negative number gives but the contract does not state; `.ssc` and `.sscp` in one file type tie and are broken by path, which puts `.ssc` first where MATLAB runs `.sscp`.
- Not established: other releases; when the Live Editor writes `doc.xml`; the keyword-name rule; composite and hidden components.
