# 17: Classes MATLAB refuses: in a private folder, and an app whose class has another name

Type: grilling
Status: resolved

## Question

[Ticket 14](14-naming-rules-of-mlapp.md) found two places where MATLAB refuses a class and [the lookup rules](../lookup-rules.md) say nothing, or something else:

1. **A class or an app in a `private/` folder.** No code can call it (`MATLAB:m_mcos_private`). Section 5.3 gives every private file its MATLAB name for code in the parent folder, and step 2.3 of section 7 finds it by that name. Is it not callable, so found by path reference only? And does it get `mat.not_callable`, although Q40 says a private file with a valid name is never warned about for being private? HEAD (`filetypes/mlapp.md`) gives such an app no MATLAB name and no warning.
2. **A file whose class has another name**, such as a copied app that was not renamed. MATLAB refuses it (`MATLAB:m_class_filename`), but it still shadows a callable file after it on the path. A `.m` file gets `mat.invalid_matlab` and is documented under its file name. An app gets nothing, since the `.mlapp` file type does not read the code. Should it read the name of the class and warn too?

## Sources

- [MATLAB checks 9](../../../tests/matlab_runs/matlab-checks-9.md), sections 1 and 3
- [the lookup rules](../lookup-rules.md), sections 5.3, 5.4 and 7
- `sphinxcontrib/matlab/filetypes/mlapp.md` (`name`), `sphinxcontrib/matlab/filetypes/m/parser.md` (the warnings)

## Answer

Decided with the maintainer on 2026-12-23, after a run in R2026b and R2024b ([MATLAB checks 9](../../../tests/matlab_runs/matlab-checks-9.md), section 5).

1. **A class or an app in a `private/` folder is not callable.** It is documented by its path reference, apidoc does not list it (with `matlab_apidoc_private` either), and it gets one `mat.not_callable`, whose reason says that MATLAB allows no class in a private folder. Q40 still holds for private functions and scripts with a valid name: they get no warning.
2. **It shadows nothing**, as every file that is not callable (section 5.4, rule 9). MATLAB stops at a class directly in the private folder, so this is a deviation. An exception to the rule was rejected: no project looked at has such a class, and the warning names the file to fix.
3. **Callable depends on a file's name, place and classification, never on whether its code is valid.** So a file whose class has another name stays callable under its file name and shadows, as in MATLAB. A `.m` file keeps its `mat.invalid_matlab`.
4. **The `.mlapp` file type does not read an app's code**, so an app whose class has another name gets no warning. This is a deviation. Its page is right all the same, since its help text comes from the metadata. Reading `matlab/document.xml` for the class's name was rejected.

**For the stack** (before): only the warning of decision 1 changes what HEAD does, since `naming` gives a private class no MATLAB name already. It goes with the PR that changes `mat.not_callable`: a reason of its own in `naming.md` in place of "MATLAB cannot form a name for it", and the rule "no warning below a private folder" in `filetypes/m/file_type.md` and `filetypes/mlapp.md`. The two deviations go on the page of P6.

Changed: the lookup rules, sections 5, 5.3, 5.4 and 12; **Callable** in `GLOSSARY.md`; MATLAB checks 9, section 5.
