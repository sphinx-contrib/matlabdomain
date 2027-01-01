# The look site

A small MATLAB project in `src/` and 23 pages that document it, to browse what the extension renders: the auto directives, the roles, the new features of 1.0.0 and the bug fixes. Each example shows its MATLAB file and its reST first, then the result in a blue frame. It is not part of the package, and no test builds it.

Serve it from `matlabdomain/`:

```bash
uv run sphinx-autobuild -M html test_slow/look-site test_slow/look-site/_build --nitpicky --keep-going
```

Then open <http://127.0.0.1:8000>. The site serves the working tree: an example edited during the look is rebuilt at once, its `.m` file too. `_build` is ignored by git.

The build is not run with `--fail-on-warning`. Each warning is an example that warns on purpose, which its page says, or a finding, which is a ticket in `.scratch/look-site/issues/`. The notes of the look are in `.scratch/look-site/notes.md`.

## How the pages are written

- `conf.py` sets the search path of `src/`, `matlab_auto_link = "all"` and the sidecar suffixes `.rst` and `.md`.
- `_ext/look_example.py` is the directive `look-example` of the site. Its arguments are the files to show, separated by commas; its content is the reST, shown first and then rendered. The reST is written once.
- An object has its anchor on one page. Where a page shows it again, its directive has `:no-index:`, so the build has no `mat.duplicate` warning but the one that `fixes.rst` gives on purpose.

## What the site leaves out

For the maintainer's first look, as the ticket says; more pages wait for it:

- the pages of `scmd apidoc`, which describe every object again, so they need a site of their own;
- links into other projects through intersphinx, which need a second project;
- the builder `matlab-api-check` and the other commands, which write no page.
