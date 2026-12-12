# `.m` is one file type among many, passed in by setup()

Every file type, `.m` included, implements one file-type contract that lives in a low layer. The code that indexes and documents a project never names a file type: `setup()` builds the list of file types and passes it in, and that code calls a file type only through the contract. File types sit below the code that calls them and never call back up, so the run-time calls stay acyclic. A file type is one object that holds everything the core needs from it, so it cannot be half-registered. Because the list is an argument, a test builds with exactly the file types it passes. Adding a file type (`.slx`) is a new module and one line in `setup()`; no other module changes. On `master` and `big-update`, `.m` handling is spread through the core, so `.mlapp` was named in 7 modules and cutting Simulink touched 16.

## Considered Options

- **A registry that each file type fills as a side effect of being imported** (the `big-update` design). There, the last lines of `mat_filetypes/mlapp.py` call `mat_handlers.register(...)` and `mat_types.register_model(...)`, which add `.mlapp` to two module-level dictionaries. `matlab.py` and `matlab_apidoc` import `mat_filetypes` only to make that happen (`# noqa: F401`). Rejected, because:
  - Whether a file type exists depends on whether something has imported its module yet. A test file run on its own failed with `KeyError: '.mlapp'`, and the full suite passed or failed depending on the random test order.
  - Each file type is entered in two registries, and a type in one but not the other stopped the build.
  - A registry keeps the function it was given at import, so a later change to that function, such as a test's patch, never reaches the build.
  - Nothing a reader looks at lists the file types: the list is an import that linters flag as unused.
