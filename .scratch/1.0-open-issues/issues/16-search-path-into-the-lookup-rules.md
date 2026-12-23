# 16: Bring the lookup rules in line with the search path

Type: task
Status: open
Blocked by: 15

## Question

Rewrite the parts of [the lookup rules](../lookup-rules.md) that [the search path](../search-path.md) replaces, so that one set of rules is left before the ADR and the stack are written. Nothing is to decide: a conflict the search path does not settle goes back to the maintainer.

- Section 1: **Precedence**, now modelled.
- Section 2: what is in the index. A file is in it when a listed folder brings it and no exclude pattern matches.
- Section 5.4: `mat.not_callable` and the settings that take patterns.
- Section 6: the hints of rule 8 (a file in no list, an off-path file, a stem), and the folder arguments of rule 14.
- Section 7: the lookup order (steps 2.3 and 3), what a class folder and a namespace folder see, and the superclasses.
- Section 9: which names have a stable address, and what `objects.inv` says about the chosen file.
- Section 12: the deviations.

Say in [ticket 05](05-rows-c.md) which of its decisions are replaced; its C3, C4, C5, C6 and C7 stand, with a second hint for C3 (a file in no list).

## Sources

- [the search path](../search-path.md)
- [the review of it](../sources/search-path-review.md), above all sections 2 and 5
