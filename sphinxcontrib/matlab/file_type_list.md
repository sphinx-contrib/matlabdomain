# `file_type_list`

## Purpose

The one list of the **file types** the package ships. It is outside the **core**, and the only module that imports a file type, so adding a file type is its own modules and one line here (ADR 0003). The one other module that may is the file type's own page module, `filetype_pages/<file type>.py`, which imports its own file type and no other; none ships in 1.0. Both `setup()` and the `scmd` tools take their file types from this list, and it needs no Sphinx.

## Layer and imports

Layer 6.

- Imports: `filetypes.m.file_type`, `filetypes.mlapp`, `filetype`.
- Imports no Sphinx and no docutils.
- Called by: `extension` (`setup()`), `cli`.
- Calls at run time: nothing but the constructors of the file types and of `FileTypes`.

## Public interface

```python
def file_types() -> FileTypes: ...
```

Returns a new `filetype.FileTypes` of one new instance of each shipped file type: `.m` first, then `.mlapp`. Each call builds a new value; nothing is kept in the module.

Before `.mlapp` (PR 11): the list is `.m` alone, and the Imports line's `filetypes.mlapp` arrives with it.

The order is the order of `FileTypes`: the order in which the object types and the settings are listed. No lookup depends on it: a name that two file types could both answer is ambiguous, whatever the order.

A test, or another extension, that wants other file types does not change this list. It builds its own `FileTypes` and passes it to `extension.setup_with()` or to a tool's `main`.

## Invariants

- No other module of the package imports `filetypes` or anything below it, except a file type's page module, which imports its own. The import-linter contract "Only the list of file types names a file type" checks the first part, and check 4 of `tests/test_architecture.py` (the Imports line of the page module's spec) keeps a page module to its own file type.
- `filetypes` holds one module or package for each file type, and nothing else. `filetypes/__init__.py` holds a docstring and nothing else.
- The module has one public name and no module-level state.
- Importing the module registers nothing.
- `file_types()` returns equal content on every call.

## Errors and warnings

None of its own. `FileTypes(...)` raises `FileTypeError` for file types that cannot work together; for the shipped list a unit test shows it does not.

## Scenarios

| Scenario                               | What it shows of this module                                     | Status                                              |
| -------------------------------------- | ---------------------------------------------------------------- | --------------------------------------------------- |
| CH-FTYPE-01 to 06                      | A build with the shipped list documents `.m` and `.mlapp` files. | As pinned, with the changes named in `filetype.md`. |
| CH-APIDOC-01 to 10, CH-QSTART-01 to 06 | The tools get the same list as a build, through `cli`.           | As pinned.                                          |

No scenario builds with another list. The made-up file type of the test suite does, through `extension.setup_with()` and through the tools' `main` (module-map notes, "The proof").
