# 05: Rows C: resolution and lookup

Type: grilling
Status: resolved

## Question

Decide C1, C3, C4, C5, C6 and C7.

C1 so far: `big-update` and 1.0 both find no base when a base class name is shared by two folders and is looked up from a class or namespace folder, without a warning. Under P1 its one exception applies (no search path), and inheritance has no chooser page. The recommendation is to keep the lookup and add a `mat.ambiguous` warning when a base cannot be decided.

## Sources

- [triage C](../triage.md#c-resolution-and-lookup)
- [the review feedback](../sources/pr-feedback-audit.md), #384, #386, #387

## Answer

**Replaced in part on 2026-12-23** by [the search path](../search-path.md) ([ticket 15](15-model-the-matlab-path.md)): both C1 decisions, the section "An ambiguous superclass" included. [Ticket 16](16-search-path-into-the-lookup-rules.md) brought the lookup rules in line. Decision by decision:

- **C1, lookup:** replaced for a file on the search path, which has no current folder for names. What is left of it: a `+` or `@` folder that a page sets, or that holds an off-path file, has what the plain folder above has, without that folder's private files. A superclass is still looked up without the current namespace and never in a private folder.
- **C1, warning:** dropped, with `mat.ambiguous_superclass`, the link to the chooser page and the sentence about members that are not listed.
- **C3** stands, with a second hint: a path that no list brings gets the hint to list its folder.
- **C5** stands. A folder above a listed one is a folder of the project (Q65).
- **C4, C6 and C7** stand unchanged.

Grilled on 2026-12-22 and 2026-12-23. The rows C1 and C3 to C7 of [the triage](../triage.md) have their decisions; C2 was decided before. The MATLAB runs and today's behaviour are in [MATLAB checks 5](../../../tests/matlab_runs/matlab-checks-5.md) (R2026b).

| Row         | Decision                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C1, lookup  | **before**, in the paths PR: a class folder or namespace folder as the current folder sees what the plain folder above its run of `@` and `+` folders sees, but not that folder's private files; it still sees its own private folder. This covers superclasses, help text, a directive's content and `mat:currentfolder`. A superclass is looked up without the current namespace and never in a private folder, as MATLAB does. |
| C1, warning | **before**: `mat.ambiguous_superclass`, a warning type of its own, as below.                                                                                                                                                                                                                                                                                                                                                      |
| C3          | **before**, in the paths PR: `excluded_target` reads the text as the lookup does (`/` from the root, `./` and `../` from the current folder), without quotes. A bare MATLAB name gets no hint: that would mean searching the disk.                                                                                                                                                                                                |
| C4          | **before**: `source_file` reads a relative docutils source from the working directory, which docutils made it relative to.                                                                                                                                                                                                                                                                                                        |
| C5          | **before**, in the paths PR: `mat:currentfolder` of a folder the project does not have gives `mat.not_found` and changes nothing, as `mat:folder` (Q45 of the lookup rules). This answers E2E-13.                                                                                                                                                                                                                                 |
| C6          | **after**: [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md), with a "be careful" in the file-type contract for whoever adds a file type.                                                                                                                                                                                                                                              |
| C7          | **before**, against the recommendation: `pages_to_write` also compares shown names. Reproduced on 2026-12-23: after a second `+geom/` is added, an incremental build keeps the link's hover title `geom` where a full build gives `one/+geom/`. It needs a link on a page that no toctree change writes again.                                                                                                                    |

**An ambiguous superclass** (the rules are in [the lookup rules](../lookup-rules.md), section 7):

- **Why a type of its own.** An ambiguous name on a page is fixed by writing a path. A `classdef` line cannot hold one, so the only fix is to exclude a copy, and people need to suppress this without losing `mat.ambiguous`.
- **One warning.** `mat.ambiguous_superclass` is the only warning for it, once for each class and superclass name, at the `classdef` line, when a page uses `:show-inheritance:` or `:inherited-members:`. The "Bases:" line no longer gives `mat.ambiguous`. "See also Near" in help text still does: the author can fix that.
- **The chooser page** is linked from the "Bases:" line only when `matlab_link_shadowed_files_to_chooser_pages` is on. The maintainer declined linking it with the setting off.
- **Its members are not listed**, and the page says so in one sentence: with the warning suppressed, a reader would otherwise take the class to inherit nothing.

`objects.bases` was right to be silent about a name that finds nothing (`handle`); that stays.

**The words:** **Superclass** is in `GLOSSARY.md`; the specs and docs still say "base" and "base class", which the PR that touches them changes.
