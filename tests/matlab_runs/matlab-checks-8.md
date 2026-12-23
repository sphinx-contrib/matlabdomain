# Checks 8: `Access` values, an app in a class folder, the gauntlet's runner (ticket 08)

Run on 2026-12-23 for ticket 08 of the 1.0 open issues, on Linux. MATLAB: the `matlab` MCP server, R2026b Update 4, and `matlab-r2024b`, R2024b Update 10. Output is trimmed.

## 1. `Access` values (J8)

One class file for each value, read with `meta.class.fromName`. A property is `P`, a method `foo`, an event `P`.

| Block                                               | R2026b                                          | R2024b   |
| --------------------------------------------------- | ----------------------------------------------- | -------- |
| `properties (Access = private)`                     | private                                         | the same |
| `properties (Access = 'private')`                   | private                                         | the same |
| `properties (Access = {})`                          | **private**                                     | the same |
| `properties (Access = ?handle)`                     | a list of one class                             | the same |
| `properties (Access = {?handle, ?nosuchclass})`     | a list of one class                             | not run  |
| `properties (SetAccess = immutable)`                | get public, set immutable                       | not run  |
| `events (ListenAccess = private)`                   | private                                         | not run  |
| `properties (Access = Private)`, and in quotes      | error `MATLAB:class:InvalidAccessValue`         | the same |
| `properties (Access = "private")`                   | error `MATLAB:class:DoubleQuotesNotSupported`   | the same |
| `properties (Access = nosuch)`, `= 5`               | error `MATLAB:class:InvalidAccessValue`         | the same |
| `properties (Access = {'handle'})`, `(Access)`      | error `MATLAB:class:InvalidAccessValue`         | the same |
| `properties (Access = ['pri' 'vate'])`              | error `MATLAB:class:InvalidAccessValue`         | not run  |
| `properties (Access = private, GetAccess = public)` | error `MATLAB:class:ConflictingAccessAttribute` | the same |
| `properties (Access = immutable)`                   | error `MATLAB:class:BadAttributeValue`          | the same |
| `properties (GetAccess = immutable)`                | error `MATLAB:class:BadAttributeValue`          | not run  |
| `methods (GetAccess = private)`                     | error `MATLAB:UndefinedFunction`                | the same |
| `events (Access = private)`                         | error `MATLAB:UndefinedFunction`                | the same |

The errors are as `sphinxcontrib/matlab/model.md` says. `Access = {}` is not: `model.access` gives the level `list` without classes, and the row `empty-cell` of `tests/test_model.py` pins it. (Both follow MATLAB since PR 24.)

An empty list is private for each kind of member and each attribute. Run on 2026-12-23 for PR 24, the same in R2026b Update 4 and R2024b Update 10. The class `ZqAcc` has one block for each attribute, with the value `{}`; the levels are those of `meta.class.fromName('ZqAcc')`:

```
properties (Access = {})      get private     set private
properties (GetAccess = {})   get private     set public
properties (SetAccess = {})   get public      set private
methods (Access = {})         private
events (ListenAccess = {})    listen private  notify public
events (NotifyAccess = {})    listen public   notify private
```

## 2. "See also" (J8)

Only at the start of a line: the first MATLAB checks, of 2026-12-21, section 5. Not run again.

## 3. An app in a class folder (J8), not settled

`reference/GUI.mlapp` was copied to `@Host2/Other.mlapp`, beside `@Host2/Host2.m`. The class inside a copy is still named `GUI`, so an error may come from the copy and not from the folder. Ticket 14 of the 1.0 open issues needs apps whose class has the name of the file.

|                  | R2026b                           | R2024b                          |
| ---------------- | -------------------------------- | ------------------------------- |
| `exist('Other')` | 0                                | 0                               |
| `which('Other')` | `@Host2/Other.mlapp`             | `@Host2/Other.mlapp`            |
| `Other(Host2)`   | error `MATLAB:UndefinedFunction` | error `MATLAB:m_class_filename` |

## 4. `pytest` with one path (J4)

`pytest tests/test_naming.py --collect-only` collects 4,752 tests: the bare `--cov` at the end of `addopts` takes the path. With `--cov` at the front of `addopts` it collects 655.

## 5. The gauntlet on 1.0 (J7)

The runner is `test_slow/gauntlet/` of `big-update`. It was copied to a scratch folder with two changes: `sphinxcontrib.matlab_cli` is `sphinxcontrib.matlab.cli` now, and the folder it reads its commit from was set. Run with `--trials 2 --jobs` on this branch at `9747851c`, on the 15 checkouts of `test_slow/repos/`, at the commits of the old baseline. It took 11 minutes.

**0 problems on 15 projects**: no traceback, no duplicate object, no page that a second `scmd apidoc` changes. Serial and `-j` builds give the same files, but for matpower, whose list entry allows it.

Against the Linux baseline of `big-update` (2026-11-24), the plain builds differ in three `docutils` warnings of mtex, one of eeglab, and 13 new `mat.invalid_matlab` warnings: 6 in fieldtrip, 6 in Psychtoolbox-3, 1 in spatialmath-matlab. The findings of the API check differ by a few in most projects; they were not looked into.

## 6. The 13 new `mat.invalid_matlab` warnings

12 are right. MATLAB's `mtree` gives an error for 7 of the files. The other 5, all in `MOGL/wrap/` of Psychtoolbox-3, have an argument named `end`; `mtree` takes them, but a call of such a function fails: `Invalid use of operator`.

**One is wrong:** `fieldtrip/test/test_convert_event.m`, line 17, `edit<tab>artifact2boolvec.m`. A tab after the name of a command is valid: a script with `format<tab>long` runs in R2026b. tree-sitter-matlab 1.3.4 and 1.3.5 both read it as an error; with a space, or a space and a tab, they read it right.
