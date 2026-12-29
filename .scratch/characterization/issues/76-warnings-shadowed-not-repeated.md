# A second build does not repeat `mat.shadowed`

Status: wontfix

Found by the agent review of PR 423 (contract pass, round 1, under "Not from this PR"). It is older than that PR.

## What happens

`/a/f.m` and `/b/f.m` are both on the search path, `matlab_warn_shadowed = True`, and a page has `.. mat:autofunction:: f`. Reproduced on Linux with `sphinx-build -W --keep-going`, twice into one folder and without an edit between:

| Build  | Warning                                       | Exit code |
| ------ | --------------------------------------------- | --------- |
| first  | `'f' is /a/f.m here, which shadows /b/f.m; …` | 1         |
| second | none                                          | 0         |

Since PR 31 an API page can have this warning too, as its directives have MATLAB names.

## What is decided

Two decisions pull apart here:

- E6 of the triage (PR 32): a page that is not read again does not repeat its warnings, and `-E` is what shows them all again. `docs/user-guide/building.rst` says so, and Sphinx does the same with its own warnings.
- PR 31: `mat.shadowed` is not silenced on API pages. It warns until one of the two files is excluded or the clash is fixed.

## To decide

Whether `mat.shadowed` stays with the other warnings of a page, or is given in every build until the clash is gone.

- **As it is.** Nothing to build. CI that keeps the doctrees needs `-E`, as the docs say.
- **In every build.** `mat.duplicate` and the warnings of the MATLAB files already are. Each page's shadowed names, with their places, would have to be kept in the environment and given again for the pages that were not read, and `building.rst` changes. To settle then: whether `mat.off_path`, which comes from the same lookups, goes with it.

## Comments

- 2026-12-28: the maintainer leaves it as it is for now. That `docs/user-guide/building.rst` says it is enough: a page that is not read again does not repeat its warnings, and `-E` shows them all.
