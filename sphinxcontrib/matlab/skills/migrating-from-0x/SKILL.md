---
name: migrating-from-0x
description: Move the Sphinx docs of a MATLAB project from sphinxcontrib-matlabdomain 0.x (0.22 and earlier) to 1.0 - the removed settings and their replacements, the renamed directives and roles, dotted names that become path references, help text above the declaration, scmd apidoc pages, warnings, the matlab-api-check builder and CI. Use when a conf.py sets matlab_src_dir, matlab_keep_package_prefix or matlab_short_links, pages use module, automodule or mat:mod, or a 1.0 build stops with an error about a removed setting (to start docs from scratch, use setting-up-a-project).
---

# Moving a project's docs from matlabdomain 0.x to 1.0

Work in small steps and build after each one. Write down what you found and
what you changed. Where a step changes the code's comments, the build
scripts or CI, ask the project's maintainer first. The reference is the
release notes of 1.0.0 in the sphinxcontrib-matlabdomain docs ("Release
notes", `docs/CHANGES.rst` in its repository): its breaking changes are the
list of what this skill moves. The settings are in "Configuration values"
(`docs/reference/configuration.rst`) and the warnings in "Warnings"
(`docs/reference/warnings.rst`).

`<docs>` below is the Sphinx source folder, the folder of `conf.py`.
`<root>` is the MATLAB project root, the folder that `matlab_src_dir`
named. `<skills>` is the folder this skill was installed in,
`.github/skills` by default. Every command runs in the repository's root
folder. The commands are POSIX; on Windows PowerShell use `Select-String`
for `grep` (`Get-ChildItem -Recurse <docs> -Include *.rst,*.md |
Select-String -Pattern '...'`), and `$env:NAME = "value"` where a line sets
a variable. The scripts need only Python 3.11 or newer.

## 1. Learn the project

Find out, and write down:

- where `conf.py` is, what runs the build (a Makefile, a CI step, a script
  in another language), and the versions of Sphinx and matlabdomain;
- the code root (`matlab_src_dir`), and whether the build first copies or
  links the code into another folder;
- whether the pages are written by hand or by a script, before each build
  or once, and whether generated pages are committed;
- the directives and options the pages use (`grep -rn "^ *\.\. " <docs>`),
  and anything that reads the build's output (XML, doctrees, HTML ids),
  such as a script that checks the help;
- the warnings the build has today.

## 2. Keep a baseline of 0.x

Build once as the project does today, unchanged, in a copy if the build
writes into the repository. Use the Sphinx version the project pins; with
no pin, Sphinx 7 works with 0.22. Add `-n`, so that the warnings compare
with step 9:

```console
sphinx-build -M html <docs> old/_build -n -w old/warnings.txt
```

Keep `old/_build/html/objects.inv`, `old/warnings.txt`, the list of pages
and the build time. If pages are generated before the build, keep them too:
they tell what the extension changes from what the generator changes
(step 10). Count the objects:

```console
python <skills>/migrating-from-0x/scripts/compare_inventories.py old/_build/html/objects.inv
```

## 3. Environment

- 1.0 needs Python 3.11 or newer and Sphinx 8.0 or newer.
- Replace a pin of `sphinxcontrib-matlabdomain==0.*` with `>=1,<2`. Before
  1.0.0 is released, pin a commit of the repository:
  `"sphinxcontrib-matlabdomain @ git+https://github.com/sphinx-contrib/matlabdomain@<commit>"`.
- Make a new environment. One that is reused (a CI cache, a script that
  makes it only when it is missing) keeps 0.x.
  - A uv project (a `uv.lock`, or `[tool.uv]` in `pyproject.toml`): change
    the pin in the `docs` group, then `uv lock` and `uv sync --group docs`.
    Put `uv run` before each command below.
  - Elsewhere: a requirements file with the new pin, and a new
    `python -m venv`.
- Remove each `sys.path` entry of `conf.py` that points into a checkout of
  sphinxcontrib-matlabdomain, as projects copied from its test docs have.
- Check which copy runs, from outside any checkout of the extension:
  `scmd --version` exists only in 1.0, and
  `python -c "import sphinxcontrib.matlab as m; print(m.__file__)"` shows
  the installed copy.
- Installing from a checkout of the extension: an install that is not
  editable may take files from the checkout's ignored `build/` folder,
  left from an older build. Delete that folder first, or install it
  editable.

## 4. `conf.py`

The build stops at the first of two errors: one that lists each `matlab_*`
name that is no setting, with the closest setting as a hint, and then one
that lists each removed setting that `conf.py` sets, with what to use
instead. Fix the first and build again to see the second. Each removed
setting and its replacement:

| 0.x                                       | 1.0                                                                                                                                                                |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `matlab_src_dir = os.path.abspath("..")`  | `matlab_src_code_project_root = ".."`: a relative path is relative to `<docs>`. Select files with `matlab_src_include_patterns` and `matlab_src_exclude_patterns`. |
| `matlab_keep_package_prefix`              | remove it: objects are referenced by path, which keeps `+` (`+pkg/f.m`), and signatures show MATLAB names, without `+` (`pkg.f`)                                   |
| `matlab_short_links`                      | remove it: signatures show MATLAB names by default                                                                                                                 |
| `add_module_names = False`                | `matlab_add_namespace_names = False`                                                                                                                               |
| `nitpick_ignore_regex` for MATLAB's names | `matlab_external_names`, whose default covers MATLAB's own classes                                                                                                 |

Also:

- Rename a helper variable that starts with `matlab_` (`_matlab_root`).
- Every value is checked when the build starts: a `True` or `False`
  setting takes nothing else (`0` and `"yes"` are errors).
- `matlab_show_property_default_value` and `matlab_show_property_specs`
  are `True` by default now: set them to `False` to keep the 0.x look.
- Set `matlab_version` to the release the code targets (`"R2024a"` or
  newer; the default is `"R2026a"`): it sets the naming rules.
- `matlab_src_encoding`: leave it unset, unless every file without a
  byte-order mark uses one codec. A file that is not UTF-8 is then read as
  MATLAB reads it, with a `mat.encoding` warning (step 9).
- `matlab_src_exclude_patterns` replaces its default (`"README.*"`,
  `"CHANGES.*"`, `"CHANGELOG.*"`, `"LICENSE.*"`, `"CONTRIBUTING.*"`,
  `"CODE_OF_CONDUCT.*"`, `"SECURITY.*"`): copy those into your list. The
  patterns use `/`, also on Windows, and match path references from the
  root: a folder (`"tests"`) or a glob (`"**/private"`). An excluded folder
  is not searched, so `X/*` also leaves out the folders in `X`, where a
  MATLAB `dir('X/*')` lists only its files; `*.json` matches only at the
  root. 1.0 reads every file below the root and warns about the broken
  ones on each build: exclude what is not the project's (other projects,
  vendored copies, generated files), or name the folders to document in
  `matlab_src_include_patterns`. Port an existing list of exclusions one to
  one first, then review it: 1.0 parses files that 0.x could not.
- `matlab_external_names`: to add another toolbox's names, copy the five
  defaults from "Configuration values" into the list and add yours
  (`r"sltest\..+"`). Then drop a `nitpick_ignore_regex` that covered only
  MATLAB's names.
- `extensions`: `"sphinxcontrib.matlab"`; keep `myst_parser`,
  `sphinx.ext.napoleon` and the others as they are.

## 5. Layout

- Drop a build step that copies or links the code into the source folder:
  the root may be outside `<docs>`, and the patterns leave files out. Move
  the old Sphinx source (`conf.py`, static files, pages) into `<docs>` if
  it lived in the copied tree. Search the pages for the copied tree's
  folder name: an `include` path or a `:doc:` link into it now points at
  the code (`../<code path>`) or at a sidecar doc.
- A MATLAB project (`.prj`, `resources/project`) lists the files it holds;
  update it from MATLAB (`addFile`, `removeFile`) after files move, or let
  its owner do it.
- Notes next to the code (`README.md`, guides) can be pages of their own,
  sidecar docs: `matlab_src_sidecar_suffixes = [".md"]` (Markdown needs
  `myst_parser`, the `markdown` extra). Do not add their names to the
  exclusion patterns.

## 6. Pages: directives, roles and names

Read the diff first, then write. `--summary` lists only the pages and the
notes, for many pages:

```console
python <skills>/migrating-from-0x/scripts/rewrite_pages.py --root <root> <docs>
python <skills>/migrating-from-0x/scripts/rewrite_pages.py --root <root> --write <docs>
```

It reads `.rst` and `.md` pages, also directives in Markdown block quotes
(`> .. module::`) and at the start of a list item (`* .. module::`), and
leaves `_build` out. It reads names of directives, roles, options and
domains in any case (`.. Default-Domain:: PY`), and a directive with more
than one space after its `..` or one before its `::` (`..  note ::`), as
docutils does; a tab before the `::` goes to the next 8 columns, as there.
In an `eval-rst` fence of a Markdown page, the columns start where MyST
starts the fence's body, after its block quotes (`> `), its list item and
its indent, and so does each indent, also when one line has blanks before
its `>` and the next none; a line with a tab among those is listed under
"Check by hand".
A name on the line after a directive's `::`, indented below it, is its
argument, also of `default-domain`, as docutils reads it; a tab there goes
to the next 8 columns. A code block is an example and stays as it is: the body of `code-block`, `code` and
`sourcecode`, a literal block after a paragraph that ends in `::`, and a
Markdown code fence, also in a list item. It turns:

- `module` and `automodule` of a `+` folder into `mat:namespace` and
  `mat:autonamespace` with the namespace's MATLAB name (`pkg.sub`); of any
  other folder into `mat:folder` and `mat:autofolder` with its path
  reference (`target/`); `currentmodule` into `mat:currentfolder`;
- `:mat:mod:` into `:mat:namespace:` (a `+` folder) or `:mat:folder:`,
  and of a class folder into `:mat:class:` of its class
  (`target/@Cls/Cls.m`), since 1.0 describes a class folder by its class;
- a dotted name in an auto directive or a role that names a file below the
  root into its path reference (`target/+pkg/Cls.m`,
  `target/+pkg/Cls.m.area`), looked for in the folder of the module above
  it first. A class folder is its class: `target.@Cls` and
  `target.@Cls.Cls` are `target/@Cls/Cls.m`, and a method in a method file
  `@Cls/open.m` is `target/@Cls/Cls.m.open`, also after
  `.. currentmodule:: target.@Cls`. A name that is a folder stays as it is
  in a role of an object, and so does a path reference (`ping.m`, and
  `demo.mlapp` beside a `demo.m`), so a second run changes nothing. As in
  1.0, a path reference is found from the root first, also below a module
  directive;
- `exception`, `autoexception` and `:mat:exc:` into `class`, `autoclass`
  and `:mat:class:`;
- `:ref:` links to `modindex` or `mat-modindex`, and links to
  `mat-modindex.html`, into links to the folder index, `mat-folderindex`;
  and `:friend-members:` into `:access-list-members:`;

and it removes `:special-members:` from a MATLAB directive.
`:inherited-members:` stays: it works in 1.0 once `conf.py` sets
`matlab_inherited_members = True`, and until then a page with it builds
without the inherited members. A directive or a role without `mat:` is
read as one of the MATLAB domain, as with `primary_domain = "mat"`, until a
`.. default-domain::` of the page names another domain: from there only
what says `mat:` is rewritten. In a project whose primary domain is
another, check those lines of the diff. A role of another domain, such as
`:py:class:`, and the options of another domain's directive, such as
`:special-members:` of Python's `autoclass`, are left alone.

It lists what it cannot do under "Check by hand":

- an `automodule` of a class folder or of the root: it becomes
  `mat:currentfolder`, which documents nothing; document the class or the
  files;
- a module directive that names no folder, and a module role of a class
  folder without its class file;
- a 0.x directive or role in a code block, which stays as it is;
- a name not found below the root, and a bare name it keeps as a MATLAB
  name (after `.. module:: .`, say): a MATLAB name must name one object,
  else use its path reference;
- `decorator`, `decoratormethod` and `classmethod`, which 1.0 does not
  have (`mat:staticmethod` for a static method);
- a page that is not UTF-8, and one that cannot be read or written (the
  exit status is then 1).

Pages that a generator writes are replaced in step 8 instead. A directive
that 1.0 does not have, or an option it refuses, is an error that drops the
object, yet the build exits with 0 without `-W`. After the rewrite, nothing
should match:

```console
grep -rnE --exclude-dir=_build '(\.\. |\{)(mat:)?((auto|current)?module|(auto)?exception|decorator(method)?|classmethod)(::|\})|(^|[^[:alnum:]_:.-]):(mat:)?(mod|exc):|\{(mat:)?(mod|exc)\}|:special-members:|mat-modindex' <docs>
```

## 7. Help text

1.0 finds help where MATLAB's `help` does: a comment block above the
`function` or `classdef` line comes before the one below it. A licence
header, a `%#ok` pragma, a `%%` section title, a `%{ ... %}` block comment
or a signature commented out there becomes the help. List the files:

```console
python <skills>/migrating-from-0x/scripts/find_help_before_declaration.py <root> --exclude "tests/*"
```

`--exclude` takes patterns of the path from the root; the script does not
read `conf.py`, so pass the exclusions you set there. A blank line between
that block and the declaration does not help: the first comment block
before the declaration is the help, across blank lines, and then nothing
below the declaration is read. Move the header below the help, after the
first statement of the body (a comment there is never help), or put the
help text first, above the header. That changes code files: ask the code's
owner, and change comments only.

Roles in help text are not rewritten by step 6. A 0.x dotted name there
(``:class:`~pkg.+sub.Cls` ``) is "reference target not found"; write a path
reference or a MATLAB name. Find them:

```console
grep -rnE ':(mat:)?(class|func|meth|attr|mod|obj|exc):`[^`]*[+@]' --include=*.m <root>
```

A relative path in help text (an image, an include) is now taken from the
folder of the file it is written in; 0.x took it from the page's folder.

## 8. Generated pages: `scmd apidoc`

Replace a page generator, or pages that mirror the folders:

- set `matlab_apidoc_output_dir = "api"` (a folder below `<docs>`) and the
  other `matlab_apidoc_*` values in `conf.py`;
- `scmd apidoc --conf-dir <docs>`, and add `api/index` to the root
  toctree;
- either commit the pages and check them in CI
  (`scmd apidoc --check --conf-dir <docs>` exits with 1 when a page would
  change), or write them before each build and do not commit them;
- remove the old generator.

By default there is one page for each namespace, with all its folders, and
one, Global, for the files outside a namespace, listed on the root page,
at most `matlab_apidoc_page_size` (100) entries a page, without the files
of `private` folders (`matlab_apidoc_private = True` lists them) and with
the sidecar docs on their namespace's page: close to a 0.x generator that
wrote one page per namespace. `matlab_apidoc_group = "folder"` gives one
page for each folder. The pages list the public members; to show private
members, as many 0.x pages did, set
`autodoc_default_options = {"private-members": True}`.

## 9. First build and warnings

```console
sphinx-build -M html <docs> <docs>/_build -n -w <docs>/_build/warnings.txt
python <skills>/migrating-from-0x/scripts/group_warnings.py <docs>/_build/warnings.txt --show 10
```

`-M` writes the HTML to `<docs>/_build/html` and keeps the doctrees in
`<docs>/_build/doctrees`, out of the folder that is published. Fix the
largest groups first. `group_warnings.py` groups the docutils warnings by
level: read them in the file. "Warnings" in the docs says when each `mat.*`
warning comes.

| Warning                                                                      | Usual fix                                                                                      |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| a removed setting, or a `matlab_*` name that is no setting (the build stops) | step 4                                                                                         |
| "reference target not found" for another toolbox's classes                   | add them to `matlab_external_names` (step 4); MATLAB's own are in its default                  |
| "reference target not found" for a base class outside the project            | add it to `matlab_external_names`, or link its docs with intersphinx                           |
| "reference target not found" for a class of the project                      | its file is excluded (review the exclusions), or not documented                                |
| "reference target not found" for a dotted name with `+` or `@`               | a 0.x name in help text (step 7)                                                               |
| `mat.duplicate`                                                              | two pages describe one object, such as a page by hand and a generated one: `:no-index:` on one |
| `mat.directive`                                                              | an option or a name that 1.0 refuses (step 6), or an auto directive of another kind of object  |
| `mat.ambiguous`                                                              | write the path reference that the warning lists, or exclude a copy                             |
| `mat.not_found`                                                              | a name the rewrite missed, or a file now excluded or removed                                   |
| `mat.empty_code_file`                                                        | an empty `.m` file: delete it, or exclude it                                                   |
| `mat.not_callable`                                                           | the message says why; rename the file, or suppress it if intended                              |
| `mat.encoding`                                                               | save the file as UTF-8, or leave it: it is read as MATLAB reads it                             |
| `mat.invalid_matlab`, `mat.parse_error`                                      | a file that is no MATLAB code or cannot be read: fix it, or exclude it                         |
| a docutils warning in help ("Unexpected indentation")                        | fix the help text, which is reStructuredText; comment-only changes                             |
| `image.not_readable` from help                                               | the path is now taken from the code file's folder (step 7)                                     |
| `toc.not_readable`, `ref.doc`, an include not found                          | a page still points into the copied tree (step 5)                                              |
| an unknown directive, role or option                                         | step 6                                                                                         |

When only intended warnings are left, build with `-n -W --keep-going` and
make that the CI build. If fixes to the help text wait, CI builds with
`-n` without `-W` meanwhile and keeps the count of warnings
(`group_warnings.py`). `scmd apidoc` skips the warnings named in
`suppress_warnings`, and exits with 0 after warnings.

## 10. Compare with the baseline

```console
python <skills>/migrating-from-0x/scripts/compare_inventories.py old/_build/html/objects.inv <docs>/_build/html/objects.inv --root <root>
```

`--root` maps the 0.x names of the first inventory to path references, as
`rewrite_pages.py` does, and lists those it cannot map. If the old pages
were generated, build them in a copy after step 6 alone, and compare 0.x
with that build (with `--root`), then that build with the one of the
`scmd apidoc` pages (two 1.0 builds, without `--root`). Explain every
object only one side has; group them and give counts. Expected:

- 1.0 adds enumeration members, events, and members that the 0.x parser
  dropped after a line it could not read ("Expected property", "Invalid
  signature" in the 0.x warnings), and files that 0.x could not place.
- `--root` compares a 0.x module of a `+` folder with the namespace of
  1.0 (`mat:namespace +pkg/+sub`), and another module with a folder
  (`mat:folder target/`); a class folder as a module has no object of its
  own in 1.0.
- 0.x alone may have the members of a `classdef` inside a `%{ ... %}`
  block comment, pages of a copied tree, one object under a second short
  name (after `.. module:: .`), and files the move removed (the old
  generator).
- Files kept or left out anew by the review of the exclusions.
- `scmd apidoc` pages: no private members unless set (step 8); a method
  file of a class folder is a method, not also a function; the files of
  `private` folders are left out unless set.
- Anchors are `mat-` and the path reference: deep links into the old
  site, and other projects' links through its old inventory, break once.

## 11. The help-text check: `matlab-api-check`

A script that read the 0.x output to check the help breaks; replace it.
Start with warnings and raise a rule to `"error"` once the help passes it:

```python
matlab_api_check_rules = {
    "description": "warning",
    "method-description": "warning",
    "inputs": "warning",
    "outputs": "warning",
    "name-value": "warning",
    "sidecar-documented": "warning",
    "sidecar-links": "warning",
}  # property-description, event-description, example and method-example are warnings by default
```

```console
sphinx-build -M matlab-api-check <docs> <docs>/_build
```

It shares the doctrees of the HTML build of step 9, so it reads no page
again. The reports are `<docs>/_build/matlab-api-check/api-check.txt` and
`api-check.json`. It checks every file the patterns select, documented or
not. It exits with 1 when a finding has the severity `"error"`, else with
0: do not add `-W` while the rules are warnings. An old check of Example
sections and property descriptions maps to the rules `example`,
`method-example` and `property-description`. Each finding of the JSON
report has `reference`, `name`, `kind`, `rule`, `severity`, `line` and
`message`: a comment on a pull request can list those of the files the
change touches.

## 12. CI and preview

- CI: the environment of step 3; with committed pages,
  `scmd apidoc --check --conf-dir <docs>`; then
  `sphinx-build -M html <docs> <docs>/_build -n -W --keep-going`; the check
  of step 11, without `-W`. Steps that called the old wrapper or a MATLAB
  build script call these commands instead.
- Preview, with `sphinx-autobuild` installed:
  `sphinx-autobuild <docs> <docs>/_build/html -d <docs>/_build/doctrees --watch <root> --pre-build "scmd apidoc --conf-dir <docs> --quiet"`.
  On Windows, write `/` in the paths of `--pre-build`.
- `scmd quickstart` writes a `Makefile` and a `make.bat` with these
  targets for a new docs folder; it does not change one that has a
  `conf.py`.

## Checklist

- [ ] the baseline kept: inventory, warnings, time, generated pages
- [ ] a new environment imports 1.0 (`scmd --version`)
- [ ] `conf.py` builds without an error about a setting
- [ ] the search of step 6 finds no old directive, role or option
- [ ] the files with help above the declaration reviewed with the code's owner
- [ ] `scmd apidoc --check --conf-dir <docs>` exits with 0, if pages are committed
- [ ] a `-n -W` build passes, or each type of warning left is explained
- [ ] every object only one side has is explained
- [ ] `matlab-api-check` runs; its counts recorded
- [ ] the old generator, copied tree and check script removed, or their removal planned
