# 26: PR 48: Argument sections, matlabdomain's own parser

**What to build:** matlabdomain reads the **argument sections** of a **help text** itself: `Inputs`, `Name-Value Arguments` and `Outputs`, each a list of **argument entries** written as an `arguments` block declares an argument, then `-` and a description. The page shows an argument entry as it shows a property's declaration. The parser is on by default, the API check counts argument entries, and napoleon becomes discouraged: the quickstart and the skill `setting-up-a-project` stop setting it up. Why matlabdomain has its own parser, and why `-`: [ADR 0008](../../../.agents/adr/0008-own-argument-section-parser.md).

Blocks: [the skill `writing-help-text`](28-pr-50-writing-help-text.md), whose style guide and examples are written for this parser.

In the stack it follows PR 47, as every PR is stacked on the one before; no ticket gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-48-argument-sections`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Entries of the inventory:** none. Decided by the maintainer on 2026-12-30, in a grilling session; every decision below is the maintainer's.

## The form

```matlab
function y = smooth(x, opts)
% Smooth a signal with a moving average.
%
% Inputs
%   x (1,:) double {mustBeFinite} - The signal, a row vector. A
%       description goes on over lines indented deeper than its name.
%
% Name-Value Arguments
%   Window (1,1) double {mustBePositive, mustBeInteger} = 5 - Width of
%       the window, in samples.
%   Shape string = "flat" - "flat" or "gauss".
%
% Outputs
%   y (1,:) double - The smoothed signal, as long as x.
```

### Headings

- The three headings are `Inputs`, `Name-Value Arguments` and `Outputs`, alone on their line, with or without a colon at the end, in any letter case.
- The other spellings a project uses come from the list the API check reads, `matlab_api_check_section_labels`, so `Name Value Pairs` works for both. One list of labels, shared.
- The sections come in any order. A second section of one kind gets the warning below and is shown as written.
- A section ends at the first line that is not blank and is not indented deeper than its heading. Blank lines may follow the heading and stand between argument entries.
- A heading with only blank lines after it, up to that line, is an **empty argument section**: valid, with no warning, and the page shows its heading alone. It marks where `scmd argument-sections` writes ([the `arguments` blocks](27-pr-49-arguments-blocks.md)).

### An argument entry

`name (size) class {validation functions} = default - Description`

- The parts are those of an `arguments` block, in its order, and each is written as there. Only the name is required; any other part may be left out (`x double - Text`, `x - Text`), and so may the description (`x double`). No part is repeated or moved. A colon is fine in the size: `(1,:)`.
- **The separator** is the first `-` that has white space on both sides, or white space before it and the end of the line after it, and is outside `()`, `{}`, `[]` and quotes. So `= -1`, `= 1e-6`, `{mustBeInRange(x, -1, 1)}` and `= "a - b"` never split, and `double-Text` is no separator. A default that holds a hyphen with white space on both sides goes in parentheses: `= (n - 1) - Text`, which is valid MATLAB.
- An argument entry starts at the indentation of the section's first argument entry; a line indented deeper goes on with the description. A separator at the end of the line starts the description on the next line: `Window (1,1) double = 5 -`, then the description indented deeper. The description is reST: inline markup, links, a nested list.
- A **name-value argument** is written by the name a caller types, `Window`. `opts.Window`, the form of the `arguments` block, is accepted too and shown as `Window`.
- `varargin` and `varargout` are names like any other; an argument of a `Repeating` block is written by its name; `~` is not documented.
- Under `Outputs` an argument entry has no default: MATLAB declares none for an output.

### A malformed argument entry

An argument entry with no separator, with a bracket or a quote that does not close, with a name MATLAB cannot use, a divider line (`% -------`), or a bullet (`* x - Text`, `- x - Text`) is malformed. It gets the warning `mat.argument_entry`, at its file and line, and its message says what to write instead (for a bullet: remove it). The whole section is then shown as written, as reST, so that no text is lost and a page never mixes the two forms.

### Where it is read

The help text of a function, a method (a constructor too), a script and a class, whose help often documents its constructor; and that of a **help-only file** beside a MEX file or a P-file, which is the function's help. Not that of a property, an event or an **enumeration member**, nor `Contents.m`.

The parser reads the help text only. It takes no part from the `arguments` block and does not compare the two: a check that they agree belongs to [the ticket of the `arguments` blocks](27-pr-49-arguments-blocks.md), which comes after this one.

## The page

- Each section has its heading's MATLAB words: Inputs, Name-Value Arguments, Outputs.
- An argument entry is written by the same rules as a property's declaration (`class_documenters`, `annotation()`): the name, then the size as `(1,:)` with its parts joined by `,`, the class, the validation functions as `{a,b}`, and `=` and the default. So an argument and a property look alike. The class links to its class, as a property's does.
- An argument entry shows every part its help text writes. `matlab_show_property_specs` and `matlab_show_property_default_value` are for properties only: whoever wrote the argument entry chose its parts.
- A property keeps its declaration from the code, as now; its help text, before it or after it on its line, is its description only.
- The look is MATLAB's, not Sphinx's "Parameters" and "Returns" field lists. Which docutils nodes make it is settled when the work starts.

## The setting and napoleon

- `matlab_help_argument_sections`, a `bool`, on by default. Off, a help text is reST as written, as before.
- On, napoleon does not rewrite MATLAB help text, so a project that documents Python too keeps napoleon for its Python docstrings. How the documenters keep it off MATLAB help text while other listeners of `autodoc-process-docstring` still get the lines is settled when the work starts.
- Napoleon is discouraged for MATLAB help text. The package neither refuses it nor warns about it: with the setting off it works as before, through `help_text.follow`, for a project on its way to the parser.
- The quickstart writes no `napoleon_custom_sections` any more, and its code for them goes (`detect.napoleon_headings`, the report's napoleon lines, the key in `command`). Its report lists the help headings it found, and how many argument entries are malformed, most of them written with a bullet or in napoleon's form; the skill `writing-help-text` rewrites them.
- The skill `setting-up-a-project` loses its napoleon steps and points to the parser.

## The API check

With the setting on, an argument counts as documented when its help text has an argument entry for it under the right heading, or the argument has an `arguments`-block comment; the finding names the arguments that have neither. This replaces "the section's heading is there". With the setting off the rule is as now.

## Modules and their specs

- `help_text` (layer 8, pure, no Sphinx): finds the argument sections, parses the argument entries, and gives the malformed ones as data with their file lines. The documenters and `api_check.rules` share it; `api_check` imports `help_text` already. Its spec gets the form above.
- `documenters` and `class_documenters`: write the sections, by the rules of a property's declaration, and warn `mat.argument_entry`.
- `config`: the row of `matlab_help_argument_sections`.
- `api_check.rules`: the rule above, with the labels shared with `help_text`.
- `quickstart.detect`, `quickstart.report`, `quickstart.write`, `quickstart.command`: the napoleon parts go, the count of malformed argument entries comes in.
- `skills/setting-up-a-project/SKILL.md`.

## Tests and docs

- A table of argument entries in `tests/test_help_text.py`: every part present and absent, the separator inside brackets, quotes and a default, `-1` and `1e-6`, the separator at the end of a line, `opts.Name`, continuation lines, blank lines, a colon on the heading, an empty argument section, each kind of malformed argument entry, an output with a default. 100% line and branch coverage stays.
- `tests/characterization/projects/apidoc-example/src/utils/clamp.m` is rewritten to the form, since the docs show it. The other fixtures keep their help text, and their snapshots show what the parser does with it.
- `help-napoleon` stays: its `napoleon` case sets `matlab_help_argument_sections = False`, so the way out through napoleon stays tested. In its `plain` case the parser is on, and `Returns:`, a label of `Outputs`, holds a line in no argument form: one `mat.argument_entry`, and the section as written.
- Docs: `docs/user-guide/help-text.rst` gets the form, with the example above; `docs/reference/configuration.rst` the setting; `docs/reference/warnings.rst` `mat.argument_entry`; `docs/user-guide/auto-directives.rst` and the `napoleon` entry of `docs/reference/glossary.rst` say that napoleon is discouraged; `docs/user-guide/quickstart.rst` drops `napoleon_custom_sections`; `docs/user-guide/api-check.rst` the rule. `docs/reference/glossary.rst` gets **argument section** and **argument entry**, and the list of words in both glossaries in `tests/test_documentation.py` gets them, in one commit with any change to them in `GLOSSARY.md`.

**Characterization snapshots that change:** CH-HELP-09 (`plain`: the warning above; `napoleon`: unchanged, with the setting off), CH-APIDOC-06 and CH-APICHECK-01 (clamp.m), CH-APICHECK-02 and CH-APICHECK-03 (the rule), CH-QSTART-01, -02, -03 and -05 (no napoleon), CH-CLASS-02 only if the look of a property changes. The PR lists each with what changed; a snapshot not listed here that changes is a finding.

**Acceptance criteria:**

- [ ] A help text in the form builds with `-n -W`, and its page shows the three sections with each argument entry in the look of a property's declaration.
- [ ] Each malformed argument entry of the table gets `mat.argument_entry` at its line, and its section is shown as written.
- [ ] `matlab_help_argument_sections = False` gives the pages of today, and napoleon works with it, as CH-HELP-09 shows.
- [ ] With the setting on, napoleon in `extensions` does not rewrite MATLAB help text.
- [ ] The API check counts argument entries, and with the setting off it is as now.
- [ ] `scmd quickstart` writes no napoleon settings, and reports the malformed argument entries it found.
- [ ] `setting-up-a-project` and the docs pages above say napoleon is discouraged and describe the parser; `docs/CHANGES.rst` has the release notes.
- [ ] Both glossaries define **argument section** and **argument entry**, and `tests/test_documentation.py` lists them.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The gauntlet is run, since this changes the parser and the output (help text with `Inputs`, `Name-Value Arguments` or `Outputs`), and each difference from the baseline is explained in the PR.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: drafted after a grilling session with the maintainer. Its number, branch and place in the stack are set when the tickets of this planning PR are put in order; it comes before the ticket of `writing-help-text`.
- 2026-12-30: `ready-for-agent`, decided by the maintainer while charting [the map after PR 39](../../1.0-after-39/map.md). The grilling of the `arguments` blocks reopens it only for a conflict.
- 2026-12-31: two lines added by the grilling of [map ticket 06](../../1.0-after-39/issues/06-what-the-arguments-blocks-ticket-builds.md), for `scmd argument-sections`: an empty argument section is valid, and a `-` at the end of a line is the separator. Still `ready-for-agent`.
