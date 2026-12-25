# 16: Bring the lookup rules in line with the search path

Type: task
Status: resolved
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

## Answer

Done on 2026-12-23. [The lookup rules](../lookup-rules.md) hold one set of rules: sections 1, 2, 5.2, 5.4, 6 (rules 8, 10, 11 and 14), 7, 9, 12 and 13 are rewritten, section 7 as a whole. [The search path](../search-path.md) keeps the settings, the export and the warnings. `GLOSSARY.md`: **Current folder**, **Lookup order**, **Folder object** and **Stable address**.

**Four conflicts went back to the maintainer**, numbered on from the lookup rules:

- **Q62, a type against the path.** The path chooses the file, then the type of the role or directive is checked. `` :mat:func:`thing` `` links the class that MATLAB calls `thing`, not a shadowed function. This reverses a part of FT1-R8, already on `1.0-rc`: with `thing.m` beside `thing.mlapp`, `mat:autofunction:: thing` now warns, since the app is chosen (CH-FTYPE-03).
- **Q63, `mat.undescribed`.** Only when a shadowed file of the name is described. A name that no page describes stays silent.
- **Q64, names of no file.** A namespace object is found by its name wherever its folders are, and it and an object without a file keep their `mat/name/` address.
- **Q65, a folder above a listed one** is a folder of the project, without files of its own.

**Settled by MATLAB** ([MATLAB checks 6](../../../tests/matlab_runs/matlab-checks-6.md), R2026b), under P1:

- An off-path file in a `+` or `@` folder has the plain folder above as its current folder: MATLAB runs a test there from it.
- A superclass whose chosen file is no class is not found; the next file of that name is not tried.
- The file is chosen first, then its member.
- A name in help text without its exact case goes by the path order too. This replaces "exactly one object" of Q56, except for two such files in one folder.
- A namespace function wins over a class's static method in the current folder too (Q51).
- A file that is not callable shadows nothing.

**Read out of the two files, with no run and no question:** on a page a private file comes before the files of the current folder, since the page stands where the folder's code stands (Q31); an off-path file in a private folder has the plain folder above as its current folder; `:members:` items are not looked up, so a namespace listing shows a shadowed file too (Q26).

[Ticket 05](05-rows-c.md) says which of its decisions are replaced.
