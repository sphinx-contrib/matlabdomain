# 17: Classes MATLAB refuses: in a private folder, and an app whose class has another name

Type: grilling
Status: open

## Question

[Ticket 14](14-naming-rules-of-mlapp.md) found two places where MATLAB refuses a class and [the lookup rules](../lookup-rules.md) say nothing, or something else:

1. **A class or an app in a `private/` folder.** No code can call it (`MATLAB:m_mcos_private`). Section 5.3 gives every private file its MATLAB name for code in the parent folder, and step 2.3 of section 7 finds it by that name. Is it not callable, so found by path reference only? And does it get `mat.not_callable`, although Q40 says a private file with a valid name is never warned about for being private? HEAD (`filetypes/mlapp.md`) gives such an app no MATLAB name and no warning.
2. **A file whose class has another name**, such as a copied app that was not renamed. MATLAB refuses it (`MATLAB:m_class_filename`), but it still shadows a callable file after it on the path. A `.m` file gets `mat.invalid_matlab` and is documented under its file name. An app gets nothing, since the `.mlapp` file type does not read the code. Should it read the name of the class and warn too?

## Sources

- [MATLAB checks 9](../sources/matlab-checks-9.md), sections 1 and 3
- [the lookup rules](../lookup-rules.md), sections 5.3, 5.4 and 7
- `sphinxcontrib/matlab/filetypes/mlapp.md` (`name`), `sphinxcontrib/matlab/filetypes/m/parser.md` (the warnings)
