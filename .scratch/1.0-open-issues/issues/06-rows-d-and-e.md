# 06: Rows D and E: names declined, incremental builds

Type: grilling
Status: resolved

## Question

Decide the rows of sections D (names and behaviour users meet, declined without the maintainer) and E (incremental builds whose limits are documented as "use `-E`"), checking each against P1.

## Sources

- [triage D](../triage.md#d-names-and-behaviour-users-meet-declined-without-the-maintainer)
- [triage E](../triage.md#e-incremental-builds-limits-documented-as-use--e)
- [the review feedback](../sources/pr-feedback-audit.md)

## Answer

Grilled on 2026-12-23. All rows of sections D and E of [the triage](../triage.md) have their decisions. The runs, in MATLAB R2026b and Sphinx 9.2, are in [checks 7](../sources/matlab-checks-7.md). Five decisions differ from the triage's recommendation: D3, E2, E3, E4, and D1 in what its ticket asks.

| Row | Decision                                                                                                                                                                                                                                                     |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| D1  | **after**: [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md), widened. The question is which page a link to a sidecar doc goes to; the proposal is that a page a person wrote wins over an API page, and `:no-index:` is the alternative. |
| D2  | **drop**. MATLAB's `help` reads no signature from help text, so there is no behaviour to follow. The likely cause is a renamed namespace, where the arguments are still right. The guide says the names before the last one are not checked.                 |
| D3  | **before** (recommended after), in the PR that shows outputs in signatures (A1): the page shows other code than was written. The rule is below.                                                                                                              |
| D4  | **drop**. No list of MATLAB follows the order of declaration (check 1).                                                                                                                                                                                      |
| D5  | **drop**. The file is right; the line is where the paragraph or entry starts, as Sphinx reports every missing reference. The row named NumPy, which is incidental.                                                                                           |
| E1  | **drop**: a cost only, classifying the changed files again.                                                                                                                                                                                                  |
| E2  | **drop** (recommended after): Sphinx does the same with its own directives. The guide says so.                                                                                                                                                               |
| E3  | **before** (recommended after), in the paths PR. Q52 and Q59 of [the lookup rules](../lookup-rules.md) refuse a hand-written member that its file does not have, so the page now depends on the file.                                                        |
| E4  | **before** (recommended after): when the list of API pages of an output changes, `html_output`'s `updated` also returns the root document, so Sphinx saves the environment. Tried on a scratch copy.                                                         |
| E5  | **drop**: both are documented, and are what the user asked for.                                                                                                                                                                                              |
| E6  | **before**, text only, as below.                                                                                                                                                                                                                             |

**The commas and brackets of an argument list (D3).** A comma separates arguments only outside MATLAB texts, `()`, `{}` and `[]` that hold a value. A `[` marks an optional argument, as in `f(x[, y])`, unless it is in a text or starts a value (`x=[1,2]`). `f(delimiter=",", x={1,2}, y='a[1]')` is shown as three arguments, each as written.

**What is read again (E3).** A page that describes a member by hand is read again when the file of that member changes. A page that describes only the file itself is not: it shows nothing of the file's content.

**One place for `-E` (E6).** "What is read again" moves from `directives-and-roles.rst` to `building.rst`. It says that no edit needs `-E` for the pages to be right, and that `-E` is only for seeing every warning again: a page that is not read again does not repeat its warnings. That includes the API check and the HTML build on shared doctrees, and `-W` in CI on kept doctrees. The sidecar and API check pages link to it. The paragraph about a first full build goes from `matlab_apidoc_output_dir` in `configuration.rst`, and from `CHANGES.rst`, with E4. The promise about edits holds only with C7, E3 and E4 done, so the text comes with or after them.
