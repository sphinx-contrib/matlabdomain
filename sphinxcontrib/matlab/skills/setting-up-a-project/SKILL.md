---
name: setting-up-a-project
description: Set up Sphinx documentation for a MATLAB project with sphinxcontrib-matlabdomain 1.0 from scratch - the decisions to ask for, the scmd quickstart command (dry run, report, answers file), exclusions, help-text fixes, warnings, the matlab-api-check builder, preview, guide and CI. Use when a MATLAB repository has no Sphinx docs yet, or when old docs are to be replaced rather than migrated (to keep a 0.x setup, use migrating-from-0x).
---

# Setting up documentation for a MATLAB project

Work one step at a time, and write down the input you used, the decision,
and who made it. Many steps need a decision of the project's maintainer:
ask, and do not guess. `scmd quickstart` does the mechanical part (steps 2
and 3): it reads the project, asks one question per choice, writes the
Sphinx source directory and prints a report. Its guide is "Setting up
documentation: scmd quickstart" in the sphinxcontrib-matlabdomain docs
(`docs/user-guide/quickstart.rst` in its repository); the settings are in
"Configuration values" (`docs/reference/configuration.rst`) and the
warnings in "Warnings" (`docs/reference/warnings.rst`).

`<docs>` below is the Sphinx source directory, `docs` in the project root
unless step 0 says otherwise. `<skills>` is the folder this skill was
installed in, `.github/skills` by default. The commands are POSIX and run
in the project root unless a step says otherwise; on Windows PowerShell use
`Select-String` for `grep`, and on Windows write `.\make.bat` for `make`, in
`cmd.exe` too: PowerShell runs no file of the current folder by its bare
name.

## 0. Decisions to ask for first

- Where the Sphinx source goes (`<docs>`), and what happens to existing docs
  and docs sites (delete, keep, migrate, link). The command does not use a
  folder that has files but no `conf.py`.
- Whether the API pages are committed (CI then runs `make apidoc-check`)
  or written before each build (answer `api_pages`).
- Pages per namespace (the default) or per folder (answer `group`).
- Which folders are not documented: tests, data, scripts, vendored code,
  old copies of code. Git submodules are left out by the command.
- MATLAB's search path: the folders on it and their order, printed by MATLAB
  after the project's start-up code has run (step 2), and which folders off it
  are documented (examples, tests).
- Whether the help comments in the code may be edited (comment-only
  changes, step 4), and by whom.
- Superclasses of other projects or toolboxes: plain text
  (`matlab_external_names`) or links to their docs (intersphinx).
- The MATLAB release the code targets (R2024a to R2026b; it sets the naming
  rules), and where it is written down.
- Markdown pages and Markdown notes next to the code as pages (sidecar
  docs), the HTML theme, and when the help-text audit may fail a build
  (the command sets every rule to `"warning"`).
- The Python environment (the command takes uv in a project that uses it), how
  sphinxcontrib-matlabdomain is pinned, whether a build guide for
  contributors is wanted, and what CI runs.

## 1. Environment

The command writes how sphinxcontrib-matlabdomain itself is installed into
the docs dependencies (a version, a git address and commit, or a folder),
so install the release the project is to use first, and run the command
from that install. A project uses uv when it has a `uv.lock` or a
`[tool.uv]` table; there, in a git work tree, the command runs
`uv add --frozen --group docs`. It never locks or installs.

- Pin the Python version: `uv python pin 3.12` writes `.python-version`;
  commit it. Without it, machines with other Pythons fork the lock.
- `uv lock` keeps the versions an existing `uv.lock` pins: run
  `uv lock --upgrade-package sphinx` when the lock holds an old Sphinx
  (1.0 needs Sphinx 8.0 or newer).
- Check which copy runs, from outside any checkout of
  sphinxcontrib-matlabdomain: `uv run scmd --version` and
  `uv run python -c "import sphinxcontrib.matlab as m; print(m.__file__)"`.
- While changing sphinxcontrib-matlabdomain at the same time, use an
  editable install and pin a release or a commit at the end. The guide that
  the command writes names an editable install by the distribution's name
  only: fix that line before it is committed.

## 2. Dry run and report

```console
scmd quickstart -n
```

It asks its questions, writes nothing and prints what it would write, the
lines it would add to `<docs>/.gitignore` and `<docs>/.gitattributes`, and
the report. Give `-o <docs>` for another folder than `docs`, and the project
root as an argument when you run it from elsewhere. In a uv project whose
`pyproject.toml` has uncommitted changes, it prints `Would stop:`: the real
run stops there, so that `git restore pyproject.toml` undoes exactly what
`uv add` changed. A `pyproject.toml` that git does not track yet does not
stop it; the run prints the `uv add` commands instead.
The root's `.gitignore` and `.gitattributes` may have uncommitted changes:
the command does not touch them.

The report has four parts:

- `Project:` the MATLAB releases named in CI files, `matlab.toml` or a
  README; uv; how sphinxcontrib-matlabdomain is installed; the submodules
  it leaves out; the search path and where it was read, or that it is a
  guess; the folders of the project file that it left out.
- `Inventory:` the files by object type, the namespaces, files left out or
  unreadable, the names whose file depends on the order of the search path
  (with the file each finds and the files it shadows), files that are not
  callable, files that are not UTF-8, and advice on the theme for many API
  pages.
- `Help headings:` the headings of the help texts, for
  `napoleon_custom_sections`, and the copyright blocks that run into help.
- `Next steps:` what to run after the files are written.

At the end it offers to save the answers, by default to
`scmd-quickstart.toml` in the project root, or to the file of `--answers`.
It asks `<file> exists; write it over? [y/N]` before it writes over a file
with other content. Edit that file with the
decisions of step 0. Its keys: `project`, `author`, `matlab_version`,
`group`, `theme`, `exclude`, `markdown`, `sidecars`, `make`, `guide`,
`api_pages`, `napoleon_custom_sections`, and, both optional, `search_path`
and `off_path_folders`. The docs folder is no key: give
`-o` again.

Also check what the command cannot know:

- The search path. A build needs it in `matlab_src_search_path`, in MATLAB's
  order, because where two files share a name the first folder decides which one
  a link shows. The command reads it from the MATLAB project file, or guesses the
  order of `genpath` and says so in `conf.py`. Neither knows what a `startup.m`
  or a start-up script adds. Where MATLAB is at hand, print the real list: open
  the project in MATLAB, run its start-up code, then run the code that is in a
  comment above the setting, and in "The search path"
  (`docs/user-guide/search-path.rst`). Without MATLAB, ask for the list.
- The folders off the path. Those to document (examples, tests) go into
  `matlab_src_off_path_folders`. A folder in neither list is not documented.
  `scmd unlisted-folders <docs>` prints the folders of MATLAB code that are in
  neither, as lines to paste, and exits with 1 while there are any.
- Referenced MATLAB projects and toolboxes (superclasses).
- The help style. A copyright block that the report lists runs into the
  comment above it: check that this comment is help.
- The existing docs, build scripts and CI steps.

Napoleon: a heading in 10 or more files becomes an entry of
`napoleon_custom_sections` (`Inputs`, `Outputs` and the like as
`params_style`), and its plural or singular an alias. Napoleon matches only
headings of letters, digits, `_` and spaces, in any case: the report lists
the others under "Napoleon cannot match them"; rename them in the code. A
long or messy list is a sign to rename the headings in the code instead.

## 3. Write the files

```console
scmd quickstart -q -a scmd-quickstart.toml
```

`-q` asks nothing: what the answers file leaves open takes the default.
The command writes `<docs>/conf.py`, `index.rst`, `_static/`, `Makefile`,
`make.bat`, `BUILDING_DOCS.md` (unless `guide = false`) and the API pages in
`<docs>/API`, and `<docs>/.gitignore` (`/_build/`, and `/API/` with
`api_pages = "generate"`; with `-f` and committed pages it takes `/API/`
out) and `<docs>/.gitattributes`
(`/make.bat text eol=crlf`). Outside `<docs>` it changes only
`pyproject.toml`, through `uv add` in a uv project, and the answers file;
`git status` then shows those alone. It stops with exit code 2 and writes
nothing when `<docs>/conf.py` exists (`-f` writes its own files again) or,
in a uv project, `pyproject.toml` has uncommitted changes. It and the `make.bat` it writes need uv as a
program (`uv.exe` on Windows, as uv's installers give): when the `uv` found
first is a `.bat` or `.cmd` file, it does not run it, says so and prints the
commands.
Then, in a uv project:

```console
uv lock
uv sync --group docs
```

Elsewhere, install the docs dependencies the command printed.

Review `conf.py`: check `matlab_src_search_path` and its order against MATLAB,
add the folders of step 0 to `matlab_src_off_path_folders`, and uncomment `smartquotes = False` if the help
quotes code (`'name'`) in prose and the straight quotes should stay. After
a change to these lists or the exclusions, `make apidoc` in `<docs>` writes the API pages
again.

## 4. Help text

Help text is the comment block that MATLAB's `help` shows, read as
reStructuredText after napoleon's rewrite. Fix the comments in the code if
step 0 allows it (comment-only changes):

| Problem                                                                                | Fix                                                                                 |
| -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| A licence or copyright block runs into the help (the report lists them)                | a blank line (not `%`) before it ends the help there                                |
| "Unexpected indentation" after `Label:` and an indented table                          | `Label::` and a blank comment line: a literal block                                 |
| "Block quote ends without a blank line" or "Definition list ends without a blank line" | a blank comment line after the indented lines, or indent the lines after them alike |
| A list right after a paragraph                                                         | a blank comment line before the list; continuation lines under the item's text      |
| "Literal block expected; none found"                                                   | a `::` with nothing indented after it: add the block, or remove `::`                |
| "Undefined substitution referenced" (`\|x\|`, an absolute value or norm)               | double backquotes around the expression                                             |
| "Unknown target name" (`word_`, a name that ends in `_`)                               | double backquotes, or `\_`                                                          |
| "Unexpected section title" or "Title underline too short" (`----` lines)               | a blank comment line around the rule, or remove it                                  |
| "Inline emphasis start-string without end-string" (a lone `*`)                         | double backquotes around the expression, or `\*`                                    |
| "Anonymous hyperlink mismatch" (`text__`)                                              | double backquotes                                                                   |
| A property gets commented-out code as its help                                         | a blank line between that comment and the property                                  |
| An unedited template help (a wrong name, `TBD`)                                        | rewrite it in the project's style                                                   |

A warning about help text names the MATLAB file and the line in it: for
docutils, `<file>:docstring of <file>:<n>`, where `<n>` is the line of the
file.

Code the project may not edit (third-party, vendored): exclude it, list its
warnings for its owners only, or turn off all docutils warnings with
`suppress_warnings = ["docutils"]` (this covers the project's own pages
too).

## 5. Home page and API pages

- `<docs>/index.rst`: write a short introduction under the title; keep the
  text of old docs that still holds.
- A name whose files lie in two folders of the search path is in the report,
  with the file it finds and the files that one shadows, and in a warning of
  `scmd apidoc` (`is defined by several files`); on the page the one that the
  name finds is titled by name, the others by path. Keep them all: the name
  links the one that MATLAB runs, by the order of `matlab_src_search_path`,
  and the path links the others. Check that the list has those folders in
  MATLAB's order. Files of one name in one folder are not in that list of the
  report: there the kind of file decides. `matlab_warn_shadowed = True` lists
  each use of such a name.
- A new folder of MATLAB code is documented once it is in one of the two lists.
  A build and `scmd apidoc` say nothing about a folder in neither list, unless a
  page names a file in it.
- With `api_pages = "commit"`, commit `<docs>/API`. `make apidoc-check`
  then exits with 1 when a page is out of date: after files are added,
  moved, renamed or deleted, run `make apidoc` and commit.

## 6. Build and warnings

Count the warnings of a clean build: a build that reads no page again
reports only the warnings of the project, not those of the pages. In
`<docs>`:

```console
make clean html SPHINXOPTS="-n -w _build/warnings.txt"
```

On Windows, `make.bat` takes one target and reads `SPHINXOPTS` from the
environment: in `cmd.exe`, `set SPHINXOPTS=-n -w _build/warnings.txt`, then
`call .\make.bat clean` and `call .\make.bat html`, then `set SPHINXOPTS=`; in
PowerShell, `$env:SPHINXOPTS = "-n -w _build/warnings.txt"`, then
`.\make.bat clean` and `.\make.bat html`, then
`Remove-Item Env:SPHINXOPTS`. Clear it, so that no `-W` of a later build
applies to the help-text audit of step 7.

Then group the warnings, from the project root, where `<skills>` is:

```console
python <skills>/setting-up-a-project/scripts/group_warnings.py <docs>/_build/warnings.txt --show 10
```

`group_warnings.py` groups by type and level, so the docutils warnings are
one group for each level: read them in the file.
"Warnings" in the sphinxcontrib-matlabdomain docs says when each `mat.*`
warning comes.

| Warning                                                                                                   | Usual fix                                                                                                                                                                                                                                                                                                 |
| --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| "reference target not found" for a superclass of another project (submodule, referenced project, toolbox) | find the project with the namespace folder (`+name`), then its names in `matlab_external_names` (commented out in `conf.py`); later `sphinx.ext.intersphinx` to its published docs                                                                                                                        |
| "reference target not found" for a class of the project                                                   | its folder is in neither list, its file is excluded, or the name is wrong in the help                                                                                                                                                                                                                     |
| a docutils warning in help                                                                                | step 4                                                                                                                                                                                                                                                                                                    |
| `mat.encoding`                                                                                            | save the file as UTF-8, or set `matlab_src_fallback_encoding` to its encoding, `"windows-1252"` when curly quotes or dashes are missing                                                                                                                                                                   |
| `mat.not_callable`                                                                                        | the message says why; rename or move the file, exclude it, or document it by path: no listing and no API page has it                                                                                                                                                                                      |
| `mat.parse_error`, `mat.invalid_matlab`                                                                   | a file that cannot be read or is no MATLAB code: fix it, or exclude it                                                                                                                                                                                                                                    |
| `mat.property_and_method`                                                                                 | a class has a property and a method of one name, which MATLAB allows; when the two come from two classes it is likely a mistake in the code, so tell the user; to keep both: write the paths the warning gives, and add `"mat.property_and_method"` to `suppress_warnings`, or ask the user to rename one |
| `mat.undescribed`                                                                                         | the file that MATLAB finds by the name is on no page: document it (`make apidoc`), or write the path of the other file                                                                                                                                                                                    |
| `mat.off_path`                                                                                            | the code adds a folder to the path itself: add the entry that the warning gives to `matlab_src_search_path_changes`                                                                                                                                                                                       |
| `mat.shadowed`                                                                                            | only with `matlab_warn_shadowed = True`: the name is that of several files; write the path of the other one if it is meant                                                                                                                                                                                |
| `mat.config` about a folder                                                                               | correct the folder in `matlab_src_search_path` or `matlab_src_off_path_folders`                                                                                                                                                                                                                           |
| `mat.not_found`                                                                                           | write what the warning says; where it names nothing to write, the object is in no listed folder, excluded or misspelled                                                                                                                                                                                   |
| `toc.not_included`                                                                                        | add the page to a toctree                                                                                                                                                                                                                                                                                 |

The goal: `-n -W` with no warning, or each type of warning left explained.
Then `make clean html SPHINXOPTS="-n -W"` is the CI build.

## 7. Help-text audit

`conf.py` sets every rule of `matlab_api_check_rules` to `"warning"`. In
`<docs>`:

```console
make matlab-api-check
```

The reports are `<docs>/_build/matlab-api-check/api-check.txt` and
`api-check.json`. Record the counts by rule; which findings to fix first is
the project's choice. Raise a rule to `"error"` once the help passes it.
"Checking the help text: matlab-api-check" in the docs has the rules.

## 8. Preview, guide and CI

- `make livehtml` serves the site on http://127.0.0.1:8000 and builds again
  when a page or a MATLAB file changes. It does not write the API pages:
  after a file, a folder or a namespace is added, removed or renamed, run
  `make apidoc` first (with generated pages, also before its first run).
- `<docs>/BUILDING_DOCS.md` is the build guide for contributors: fill in
  the project's own parts (external names, the CI build).
- CI needs no MATLAB. It installs the docs dependencies: in a uv project
  `uv sync --locked --group docs`; elsewhere the install lines that the
  command printed in step 3 (`pip install` of the requirements), which
  `<docs>/BUILDING_DOCS.md` also gives. Then, in `<docs>`,
  `make apidoc-check` (with committed pages) and
  `make clean html SPHINXOPTS="-n -W"`; the help-text audit with its
  reports kept, if wanted; publishing from the default branch, which
  "Publishing the site" in the docs describes for GitHub Pages and Read the
  Docs.
- On Windows, git's `core.autocrlf` checks the pages out with CRLF;
  `scmd apidoc --check` ignores line ends, so it still passes.

## Checklist

- [ ] the decisions of step 0 recorded, with who made them
- [ ] `matlab_src_search_path` checked against the list that MATLAB prints
- [ ] the report read: namespaces, the names whose file depends on the path order, search path, submodules, help headings, copyright blocks
- [ ] in a uv project, `.python-version` committed and `uv sync --locked --group docs` works in a fresh clone; elsewhere, the printed install lines work in a fresh environment
- [ ] sphinxcontrib-matlabdomain pinned to a release or a commit
- [ ] `scmd quickstart` run with the answers file; `conf.py` reviewed
- [ ] `scmd apidoc <docs> --check` exits with 0
- [ ] a clean `-n -W` build passes, or each type of warning left is explained
- [ ] `make matlab-api-check` runs; its counts recorded
- [ ] the build guide and the CI written
