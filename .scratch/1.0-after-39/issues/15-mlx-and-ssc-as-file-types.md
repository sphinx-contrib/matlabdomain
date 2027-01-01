# 15: What `.mlx` and `.ssc` files are, as file types

Type: research
Status: claimed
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
