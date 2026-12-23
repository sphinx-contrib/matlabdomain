# 07: Rows F and G: quickstart, skills, apidoc, performance

Type: grilling
Status: resolved

## Question

Decide the rows of sections F and G. F1 (Windows commands the quickstart prints) and F3 (`matlab_apidoc_tocfile`) are recommended "before"; G1 (`remove_owned`, about 2.3 s a build) "after".

## Sources

- [triage F](../triage.md#f-quickstart-skills-and-apidoc)
- [triage G](../triage.md#g-performance)
- [the review feedback](../sources/pr-feedback-audit.md)
- [the planning audit](../sources/planning-docs-audit.md)

## Answer

Grilled on 2026-12-23. All rows of sections F and G of [the triage](../triage.md) have their decisions. The runs are in [the checks of rows F and G](../sources/rows-f-g-checks.md). No row is "after". These decisions differ from the triage's recommendation: F4, F6 and F8 are before, F5, F7 and F12 are dropped, and F3 is stricter. G1 is before, where the question above says after and the triage left it open.

| Row | Decision                                                                                                                                                                                         |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| F1  | **before**, as below.                                                                                                                                                                            |
| F2  | **before**, as below.                                                                                                                                                                            |
| F3  | **before**, as below.                                                                                                                                                                            |
| F4  | **before** (recommended: correct the spec, in PR 22). ADR 0002 says that code does not recurse, and the values of `_toml` are one level deep, so it is written without the call. The spec stays. |
| F5  | **drop**: looked at (check 4). `shibuya` stays the suggestion above 1,000 files. The names of the split pages in the sidebar come from `scmd apidoc`, not from the theme, and go to A5.          |
| F6  | **before** (recommended after), as below.                                                                                                                                                        |
| F7  | **drop** (recommended after): it is only for people who install matlabdomain as editable, and the generated guide names no folder of the machine.                                                |
| F8  | **before** (recommended after): one test runs the rendered `Makefile`, skipped where `make` is missing. GNU Make on Windows is left out: Windows has `make.bat`, with a test of its own.         |
| F9  | **drop**.                                                                                                                                                                                        |
| F10 | **drop**.                                                                                                                                                                                        |
| F11 | **drop**.                                                                                                                                                                                        |
| F12 | **drop** (recommended after): the text of `NOT_INDEXED` names "another letter case" already.                                                                                                     |
| G1  | **before**, as below.                                                                                                                                                                            |

**Windows commands (F1).** The report and `BUILDING_DOCS.md` say what the docs page says after PR 22's `80f77254`: `.\make.bat` in place of `make`, `set SPHINXOPTS=...` for `cmd.exe` and `$env:SPHINXOPTS = "..."` for PowerShell, then `clean` and `html` as two commands.

**Saving the answers (F2).** When the file exists and holds something else than what would be written, the command asks `<file> exists; write it over? [y/N]`. That includes the file given with `--answers`. "No" saves nothing.

**The name of the root page (F3).** `matlab_apidoc_tocfile` takes only a name that the rules of `output_names` for one segment leave unchanged: ASCII letters, digits and `_ . + @ -`, no name of a Windows device, no `.` at the end, at most 180 characters. A name that ends in `.rst` or `.md`, in any case, is refused too. So `übersicht` and `a b`, which work today, are refused; allowing them later breaks nothing. A refused value stops a run that uses it with a `ConfigError`, and is one `mat.config` warning in any other run, as today.

**A batch-file `uv` (F6).** When the `uv` found first on `PATH` is a `.bat` or `.cmd`, the quickstart does not run it and prints the commands, as when `uv` is not found. That `cmd.exe` mangles `sphinx>=8.0` is read from the code, not run: the test on the Windows job must show it.

**`remove_owned` (G1).** Within one call each folder is checked for links once, and a file is compared with `keep` before it is read. What is removed and what stays does not change. `html_output` keeps both calls, since the second one is its last guard.

**For [ticket 12](12-draw-the-stack.md).** F1, F2, F4, F6 and F8 are one small PR on the quickstart. F3 and G1 touch other modules and depend on nothing.
