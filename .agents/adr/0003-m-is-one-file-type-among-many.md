# `.m` is one file type among many, passed in by setup()

Every file type, `.m` included, implements one file-type contract that lives in a low layer. The code that indexes and documents a project never names a file type: `setup()` builds the list of file types and passes it in, and that code calls a file type only through the contract. File types sit below the code that calls them and never call back up, so the run-time calls stay acyclic. Adding a file type (`.slx`) is a new module and one line in `setup()`; no other module changes. On `master` and `big-update`, `.m` handling is spread through the core, so `.mlapp` was named in 7 modules and cutting Simulink touched 16.

## Considered Options

- **A global registry that each file type fills when it is imported** (the `big-update` design). Rejected: tests depended on import order, two registries could be half-filled, and nothing in the code showed where a file type was wired in.
