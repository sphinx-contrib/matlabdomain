# `package_version`

## Purpose

`package_version` gives the version of the installed distribution, in one place. Every part of the package that shows a version asks it, so all of them show the same one. It hides the distribution's name, and it hides what happens when the package runs without being installed: the version is then `"0.0.0"`, and nothing fails.

## Layer and imports

Layer 1.

- Imports: none.
- Also: the standard library only (`importlib.metadata`). No Sphinx and no docutils.
- Called by:
  - the package root, for `__version__`;
  - `extension`, for the `version` in what `setup()` returns;
  - `command`, for `-V` and `--version`: `command.add_version_flag` gives them to `scmd` and to every command, so `cli` does not call it;
  - `html_output`, for the state file of the chooser pages, which records the version that wrote them.
- Calls at run time: nothing it does not import.

## Public interface

`version()` returns the version of the installed distribution as a string, and always returns one. A caller needs no `try` and no fallback of its own.

```python
DISTRIBUTION = "sphinxcontrib-matlabdomain"


def version() -> str: ...
```

- `DISTRIBUTION`: the name of the distribution, as in `pyproject.toml`.
- `version`: the version of the installed distribution, as its metadata gives it (`1.0.0`, or a development version from `setuptools_scm`). It is `"0.0.0"` when:
  - the metadata cannot be read, as when the package is imported from a source tree that is not installed; or
  - the metadata gives an empty version.

For example:

| How the package is there                          | `version()`             |
| ------------------------------------------------- | ----------------------- |
| The `1.0.0` wheel, installed                      | `"1.0.0"`               |
| A checkout three commits after `1.0.0`, installed | `"1.0.1.dev3+g1a2b3c4"` |
| A source tree on `sys.path`, not installed        | `"0.0.0"`               |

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

The snapshots hold `<version>` in place of the number. No scenario covers `"0.0.0"`, the value `setup()` returns or the state file of the chooser pages. Unit tests cover the first two:

- `tests/test_package_version.py` makes the metadata lookup fail, or give an empty version, and expects `"0.0.0"`.
- `tests/test_extension.py` compares `setup()`'s `version` with `version()`. The tests of `command` compare `scmd -V` with it.
