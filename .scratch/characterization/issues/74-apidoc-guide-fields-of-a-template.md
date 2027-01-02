# The guide does not say what `directive`, `options` and `display` hold, nor where the default templates are

Status: done

Found by the agent review of PR 423 (user pass, round 1, under "Not from this PR"). It is older than that PR.

## What happens

"Templates" in `docs/user-guide/apidoc.rst` lists the fields of a listed file and explains only some of them. A user who writes a template from the guide alone writes `.. mat:{{ item.directive }}:: {{ item.ref }}` and gets `.. mat:mat:autofunction:: geom.area`, since `directive` already holds `mat:auto` and the object type.

Each default template says "Copy this file to a folder", and the guide does not say where the files are.

## What to do

- Say what each field of a listed file holds. The words are in the docstring of `ListedFile` in `sphinxcontrib/matlab/apidoc/pages.py`:
  - `directive`: the whole name of the directive, such as `mat:autofunction`.
  - `options`: the options of the directive, a mapping from the name to the value, which is `""` for each.
  - `title` and `display`: the MATLAB name, or the path without one. Of files of one name on a page in namespace grouping, what `ref` holds.
  - `object_type`, `matlab_name` (`None` without one) and `private` (whether a folder above the file is a private folder).
- Show the lines that write one listed file, as `object.rst.jinja` has them.
- Say where the default templates are: `apidoc/templates/` in the installed package `sphinxcontrib.matlab`.

No variable changes. The guide promises that none is renamed or removed, so this is best done before 1.0.0: what it says of a field then holds too.

## Comments

- 2026-12-30: pulled into the stack by the maintainer: [the ticket of the loose ends of `scmd apidoc`](../../1.0-stack/issues/20-pr-42-apidoc-loose-ends.md).
- 2027-01-01: fixed in PR 42, [#446](https://github.com/sphinx-contrib/matlabdomain/pull/446): "Templates" in `apidoc.rst` has a table of the fields of a listed file, the lines of `object.rst.jinja` that write one, and where the default templates are, with a line that prints that folder. No variable changes.
