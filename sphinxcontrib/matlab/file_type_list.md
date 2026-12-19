# `file_type_list`

## Purpose

`file_type_list` holds the one list of the **file types** the package ships. `setup()` and the `scmd` tools take their file types from this list: `setup()` calls `file_types()`, and `cli` calls it once for the tools. So a build and a tool work with the same file types, unless a caller passes its own `FileTypes` (see Public interface). The module needs no Sphinx.

It is the only module that imports a file type, so adding a file type is its own modules and one line here (ADR 0003). The one other module that may import a file type is that file type's page module, `filetype_pages/<file type>.py`, and it imports its own file type and no other. No page module ships in 1.0. The module is outside the **core**.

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

`file_types()` returns a new `filetype.FileTypes` that holds one new instance of each shipped file type: `.m` first, then `.mlapp`. Each call builds a new value, and the module keeps nothing.

Until `.mlapp` arrives (PR 11), the list is `.m` alone. The `filetypes.mlapp` of the Imports line arrives with it, and with an import of `MlappFileType` the change to the list is one line:

```python
return FileTypes([MFileType()])  # PR 1
return FileTypes([MFileType(), MlappFileType()])  # PR 11
```

The order of the list is the order of `FileTypes`: the order in which the object types and the settings are listed. No lookup depends on it. A name that two file types could both answer is ambiguous, whatever the order.

A test, or another extension, that wants other file types does not change this list. It builds its own `FileTypes` and passes it to `extension.setup_with()` or to a tool's `main`.

## Invariants

- No other module of the package imports `filetypes` or anything below it, except a file type's page module, which imports its own. Two checks hold this:
  - the import-linter contract "Only the list of file types names a file type" checks the first part;
  - check 4 of `tests/test_architecture.py` (the Imports line of the page module's spec) keeps a page module to its own file type.
- `filetypes` holds one module or package for each file type, and nothing else. `filetypes/__init__.py` holds a docstring and nothing else.
- The module has one public name and no module-level state.
- Importing the module registers nothing.
- `file_types()` returns equal content on every call.

## Errors and warnings

None of its own. `FileTypes(...)` raises `FileTypeError` for file types that cannot work together. A unit test shows that the shipped list does not raise it.

## Scenarios

| Scenario                               | What it shows of this module                                     | Status                                              |
| -------------------------------------- | ---------------------------------------------------------------- | --------------------------------------------------- |
| CH-FTYPE-01 to 06                      | A build with the shipped list documents `.m` and `.mlapp` files. | As pinned, with the changes named in `filetype.md`. |
| CH-APIDOC-01 to 10, CH-QSTART-01 to 06 | The tools get the same list as a build, through `cli`.           | As pinned.                                          |

No scenario builds with another list. The made-up file type of the test suite does, through `extension.setup_with()` and through the tools' `main` (module-map notes, "The proof").
