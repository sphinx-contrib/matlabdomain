# 27: PR 49: `scmd argument-sections`, which writes what `arguments` blocks declare into the help text

**What to build:** a command, `scmd argument-sections`, that writes what each `arguments` block declares into the **argument sections** of the **help text**, under the headings the help text already has. The page keeps showing the help text as written: it takes nothing from a block. GitHub issue [#265](https://github.com/sphinx-contrib/matlabdomain/issues/265) asks for what a block declares on the page; this command puts it there, through the help text, so that MATLAB's `help` shows it too.

Blocked by: [the ticket of the argument sections](26-pr-48-argument-sections.md), matlabdomain's own parser of `Inputs`, `Name-Value Arguments` and `Outputs`. The command writes argument entries in that form and reads them back with that parser.

In the stack it follows PR 48, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-49-arguments-blocks`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Upstream issues it closes:** #265, when `1.0-rc` merges into `master`; it joins the milestone 1.0.0 and the `Closes` lines of [the release steps](../../release-1.0.0/issues/01-release-steps.md) (map ticket 11, 2027-01-01).

**Entries of the inventory:** none. Decided by the maintainer on 2026-12-31, in the grilling of [map ticket 06](../../1.0-after-39/issues/06-what-the-arguments-blocks-ticket-builds.md); every decision below is the maintainer's.

## What

matlabdomain reads every `arguments` block (sizes, classes, validation functions, defaults, comments, name-value fields such as `opts.Name`) into its model, but no page shows it. MATLAB's `help` does not show it either, in any release ([MATLAB checks 4](../../../tests/matlab_runs/matlab-checks-4.md), section 3). Writing it into the help text, where both read it, keeps the page and MATLAB's `help` the same.

## The page

- The page shows the help text as written: its argument sections, and an **empty argument section** (a heading with nothing under it) as its heading alone. It makes no argument section up from a block, and does not compare the help text with the block. A function with a block and no argument sections has none on its page until the command has written them.
- The **signature** stays as the function definition line writes it: `smooth(x, opts)`. A name-value argument is shown in the `Name-Value Arguments` section, never in the signature.
- R2026b's syntax lines for a function with a block and no help text (`r = argsonly`, `r = argsonly(x)`, `r = argsonly(___, Name, Value)`; [checks 4](../../../tests/matlab_runs/matlab-checks-4.md), section 3, and [10](../../../tests/matlab_runs/matlab-checks-10.md), section 5) are not shown: the page shows the `function` line with its outputs, as R2024a to R2026a do, and "Where matlabdomain differs from MATLAB" keeps listing it as a **deviation**.

## The block is read like a property

An argument of a block is declared as a property is: its declaration (name, size, class, validation functions, default) and its description, the comment above its line or to the right of it, by the member rule. The parser does this already (`_Comments.help`, through `_member_help`); `model.md` says "the comment of its line" and gets the member rule's words, and `tests/test_m_parser.py` (or the table of the parser that holds block lines) gets a row for a comment above a block line, and one for a comment above and one to the right, if it has none.

The block owns what it says. Of an argument entry, the block gives the name, the size, the class, the validation functions and the default, always; and the description, when the block has a comment for the argument. The help text owns the description only when the block has none.

## The command

```text
scmd argument-sections SPHINX_SOURCE_DIRECTORY [--conf-dir DIR] [PATH ...] [--check] [--dry-run] [--quiet] [--force]
```

- It reads `conf.py` and builds the project index as `scmd apidoc` does, with the same `SPHINX_SOURCE_DIRECTORY` and `--conf-dir` ([map ticket 04](../../1.0-after-39/issues/04-two-folders-before-or-after.md)). It imports no page code, as `scmd apidoc` does not.
- `PATH ...`, files or folders, limit it to the files below them; without them it takes every file of the project.
- It goes one way, from the block into the help text. It never changes code.
- It is a command, not a builder (decided 2026-12-23): a build writes only to its output and doctree folders, and a builder could not run under `sphinx-autobuild`.
- `cli.COMMANDS` gets `argument-sections`, with the help line "Write what arguments blocks declare into the help text."

### What it writes

For each function and method with an `arguments` block, and for each kind of argument the block declares (inputs, name-value arguments, outputs: `arguments (Output)`):

- **Only under a heading the help text has.** The heading is where the author wants the section; the command never writes a heading or a help text. A kind of argument whose heading the help text lacks is reported, `No <heading> heading: <file>:<line>: <MATLAB name>`, and nothing is written for it. A function or method without help text is reported, `No help text: <file>:<line>: <MATLAB name>`.
- **Under the heading**, the section ends up holding one argument entry for each argument of that kind the block declares, in the block's order:
  - the declared parts are written from the block, as the argument-sections form writes them;
  - the description is the block's comment when it has one, in place of any description the help text had; else the help text's description stays;
  - an argument entry for an argument the block does not declare is deleted: a renamed or removed argument, and an input of the function line that the block leaves out;
  - a name-value argument is written by the name a caller types, `Window`, not `opts.Window`.
- **A malformed section** (one that gets `mat.argument_entry`) is not touched; it is reported, `Malformed: <file>:<line>: <MATLAB name>`.
- **A method**, a constructor too, is written in its own help text, never in the class's.

### The layout: a template

An argument entry is rendered from a Jinja template, as `scmd apidoc` renders its pages.

- The default template, `argument_entry.m.jinja` or a name chosen when the work starts, ships with the package as data, beside the command. `matlab_argument_sections_templatedir`, a folder relative to the configuration directory, replaces it, by the rules of `matlab_apidoc_templatedir`.
- The template gets one argument entry's parts (name, size, class, validation functions, default), its description as lines, and the indentation of the argument entry. Its layout settings are variables of the template with defaults, so a project changes them by its own template:
  - the indentation of a continuation line: 2 spaces deeper than the argument entry;
  - the width: 75 columns, counted from column 1, `%` and indentation included, MATLAB's default for code and for comments ([MATLAB checks 29](../../../tests/matlab_runs/matlab-checks-29.md)).
- The default template writes the description on the argument entry's line when that line fits the width. When it does not, the line ends with ` -` and the description starts on the next line, at the indentation of a continuation line:

  ```matlab
  % Name-Value Arguments:
  %   Window (1,1) double {mustBePositive, mustBeInteger} = 5 -
  %     Width of the window, in samples.
  ```

- No text is re-wrapped: the description keeps the comment's line breaks, blank lines and relative indentation, and is reST, as the description of any argument entry is. So a list in the comment arrives as a list.
- A new argument entry takes the indentation of the section's first argument entry; in an empty argument section, 2 spaces deeper than its heading.
- Each rendered argument entry is parsed back with `help_text`'s parser; when it does not give the same argument entry, that file gets an error line and is not written. A user's template that writes what the parser cannot read is caught this way.

A help text in the form the command keeps:

```matlab
function y = smooth(x, opts)
% Smooth a signal with a moving average.
% ::
%
%   y = smooth(x)
%   y = smooth(x, Window=w)
%
% Inputs:
%   x (1,:) double {mustBeFinite} - The signal, a row vector.
%
% Name-Value Arguments:
%   Window (1,1) double {mustBePositive, mustBeInteger} = 5 -
%     Width of the window, in samples.
%
% Outputs:
%   y (1,:) double - The smoothed signal, as long as x.
%
% Examples::
%
%   y = smooth(rand(1, 100), Window=9);
%
% See also movmean
```

### Writing a file safely

A file is written only when:

- it is in a git work tree, git tracks it, and it has no uncommitted change, so `git restore` undoes what the command wrote (the rule of `scmd quickstart` for `pyproject.toml`);
- the change is to the lines of argument sections only, with the file's encoding and line endings kept;
- the file, parsed again after the edit, gives the same objects as before but for their help texts.

A file that fails one of these is reported, `Not written: <file>: <reason>`, and left as it was. `--force` skips all of these checks: it is at the user's own risk. A file whose text would not change is not written, so its time stamp stays.

### `--check`, `--dry-run`, `--quiet`

- `--dry-run` writes nothing and prints what a run would write, with the numbers of the run without it.
- `--check` is a dry run that exits with 1 when a file would change, for CI. The reported lines (no heading, no help text, malformed, not written, excluded) are printed and do not change the exit code.
- Exit codes and the form of the printed lines follow `scmd apidoc`'s: 0 when the run completed; 1 for `--check` that finds a file to change, or a file that could not be written; 2 for an error of `conf.py`, a value or a template, before anything is written.
- `--quiet` prints only the warnings, the errors and the reported lines.

### Leaving files out

`matlab_argument_sections_exclude_patterns`, a `list` of patterns relative to the project root, as `matlab_src_exclude_patterns`, default `[]`. A file it matches is not written or reported by the command; the page and the API check treat it as any other. It lets a project keep some help texts written its own way. A `conf.py` setting, not an option, so that a run on a laptop and a `--check` in CI agree.

## Modules and their specs

- A new module for the command, beside `apidoc` and `unlisted_folders` in the layers of the commands; its spec. Its name, and whether the comparison of the argument entries with the block lives in it or in `help_text`, are settled when the work starts. `api_check.rules` already reads both and is not changed.
- `help_text`: renders nothing; the command uses its parser to find the sections and to parse a rendered argument entry back.
- `cli`: the row of `argument-sections`.
- `config`: the rows of `matlab_argument_sections_templatedir` and `matlab_argument_sections_exclude_patterns`, with the commands they are for.
- `model.md`: the member rule for an argument's `help_text` and `help_line`.
- The default template, as package data.

## Tests and docs

- Unit tests of the command on small projects in `tmp_path`, as `scmd apidoc`'s: each case of "What it writes", "Writing a file safely" and the exit codes; a table of argument entries rendered and parsed back, among them a description that moves to the next line, a description over several lines with a list, a name-value argument, an output, and an argument with no comment. A user template that writes what the parser cannot read. 100% line and branch coverage stays.
- A characterization scenario of the command on a fixture project, run twice: the first run writes, the second changes nothing and its `--check` exits with 0.
- Docs: a page for the command, or a section of `docs/user-guide/help-text.rst`, with the example above and the workflow (write the headings, run the command, `--check` in CI); `docs/reference/configuration.rst` the two settings; the command reference the command. "Where matlabdomain differs from MATLAB" keeps the R2026b syntax lines, and says that the page shows the help text, not the block.

**Characterization snapshots that change:** none of the existing ones, since the page does not change; the new scenario is added. A snapshot that changes is a finding.

**Acceptance criteria:**

- [ ] On a project whose help texts have the three headings, `scmd argument-sections` writes an argument entry for each argument of the blocks, in their order, by the default template, and a second run changes nothing.
- [ ] A missing heading, a function without help text and a malformed section are reported and not written; an argument entry the block does not declare is deleted.
- [ ] A description from the block replaces the help text's; without a block comment the help text's stays.
- [ ] A file outside git, untracked or with uncommitted changes is not written without `--force`; with `--force` it is.
- [ ] Encoding and line endings are kept, and a file whose code would change is not written.
- [ ] `--check` exits with 1 exactly when a file would change; `--dry-run` writes nothing.
- [ ] `matlab_argument_sections_templatedir` replaces the template, and a template whose output does not parse back is an error for that file.
- [ ] `matlab_argument_sections_exclude_patterns` leaves files out of the command only.
- [ ] The pages of every existing snapshot are unchanged.
- [ ] The docs pages above describe the command and the settings; `docs/CHANGES.rst` has the release notes.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Source

Decided "after" in the grilling of [ticket 04 of 1.0-open-issues](../../1.0-open-issues/issues/04-rows-a-and-b.md) on 2026-12-22 (triage row A1, CHF-10). "A command, not a builder" decided by the maintainer on 2026-12-23. The rest decided in the grilling of [map ticket 06](../../1.0-after-39/issues/06-what-the-arguments-blocks-ticket-builds.md) on 2026-12-31.

## Comments

- 2026-12-30: moved from `.scratch/arguments-blocks/issues/01-document-arguments-blocks.md` into the stack by the maintainer. It comes after the ticket of the argument sections, and may need a grilling session (`/grill-with-docs`) to get its detail.
- 2026-12-31: grilled with the maintainer ([map ticket 06](../../1.0-after-39/issues/06-what-the-arguments-blocks-ticket-builds.md)) and `ready-for-agent`. The three open points are settled: the page shows the help text, not the block; the command is `scmd argument-sections`; R2026b's syntax lines stay a deviation. The grilling added two lines to [the argument sections](26-pr-48-argument-sections.md): an empty argument section, and a ` -` at the end of a line.
- 2027-01-01: [map ticket 11](../../1.0-after-39/issues/11-pr-22-and-the-release-steps.md): this command fixes #265, which is closed by the merge into `master` rather than left open with a comment.
