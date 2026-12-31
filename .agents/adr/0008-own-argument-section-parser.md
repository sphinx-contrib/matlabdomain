# Our own parser for argument sections

MATLAB help text should read like MATLAB, so matlabdomain reads its **argument sections** (`Inputs`, `Name-Value Arguments`, `Outputs`) itself, and an **argument entry** is written as an `arguments` block declares the argument: `x (1,:) double {mustBeFinite} = 0 - Description`. Napoleon is discouraged for MATLAB help text. Once projects write their help text in this form, a change to it would be a rewrite of their comments, so the form is hard to change.

## Why not napoleon

Napoleon's Google style is meant for Python, and it clashes with MATLAB:

- It splits an entry at its first colon, so a size such as `(1,:)` breaks the entry.
- `x - text`, the most common way MATLAB help text is written, loses its text without a warning: napoleon finds no colon, takes the name and the type from the start of the line and drops the rest.
- In a `returns_style` section it does not separate a name from its type.
- `Name-Value Arguments:` cannot be one of its headings.

## Why `-`

The separator between the declaration and the description is the first `-` that has white space on both sides and is outside brackets and quotes. That is how much MATLAB help text is written already, and it reads as plain text in MATLAB's `help`. The white space keeps `-1` and `1e-6` whole. The one cost is a default that holds a hyphen with white space on both sides, which goes in parentheses: `= (n - 1) - Description`, still valid MATLAB.

## Considered Options

- **Keep napoleon as the default.** Rejected, for the clashes above.
- **A colon as the separator.** Rejected: a size holds colons.
- **`--`.** Considered: it would be safe in more defaults. Rejected: `-` with white space is safe enough and is how help text is already written.
- **An em dash.** Rejected: it is not ASCII and is hard to type in MATLAB's editor.
- **Refuse napoleon, or warn when it is loaded.** Rejected: with the parser off, napoleon still works for a project on its way to the parser, and a project that also documents Python keeps it for its docstrings.
