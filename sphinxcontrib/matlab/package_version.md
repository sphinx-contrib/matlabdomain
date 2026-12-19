# `package_version`

## Purpose

The version of the installed distribution, found in one place. It hides the distribution's name and what happens when the package runs without being installed.

## Layer and imports

Layer 1.

- Imports: none.
- Also: the standard library only (`importlib.metadata`). No Sphinx and no docutils.
- Called by: the package root (for `__version__`), `extension` (the `version` in what `setup()` returns), `command` and `cli` (`scmd --version` and `-V` of each command), and `html_output` (the state file of the chooser pages, which records the version that wrote them).
- Calls at run time: nothing it does not import.

## Public interface

```python
DISTRIBUTION = "sphinxcontrib-matlabdomain"


def version() -> str: ...
```

- `DISTRIBUTION`: the name of the distribution, as in `pyproject.toml`.
- `version`: the version of the installed distribution, as its metadata gives it (`1.0.0`, or a development version from `setuptools_scm`). It is `"0.0.0"` when the metadata cannot be read, as when the package is imported from a source tree that is not installed.

## Invariants

- `version()` returns a `str` that is not empty, and never raises.
- It reads the metadata on each call and keeps nothing between calls.
- It does not import the package root, so the root can call it for `__version__`.
- The module holds no other name that another module may use.

## Errors and warnings

None. Any `Exception` while the metadata is read gives `"0.0.0"`: a version that cannot be found must not stop a build or a command.

## Scenarios

| Scenario     | What it shows of this module                                                                             | Status     |
| ------------ | -------------------------------------------------------------------------------------------------------- | ---------- |
| CH-SKILLS-05 | `scmd --version` and `scmd skills --version` print the version after the program's name and exit with 0. | As pinned. |

The snapshots hold `<version>` in place of the number, and no scenario covers `"0.0.0"`, the value `setup()` returns or the state file of the chooser pages. Unit tests cover the first two: one with the metadata lookup made to fail, and one that compares `setup()`'s `version` and `scmd -V` with `version()`.
