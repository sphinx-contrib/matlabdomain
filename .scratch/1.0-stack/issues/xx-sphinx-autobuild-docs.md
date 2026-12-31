# xx: PR xx: Documenting sphinx-autobuild with `-M` and with `-b`

**What to build:** the docs say how to run `sphinx-autobuild` directly, the `-M` way and the `-b` way: where each puts the HTML and the doctrees, which folder is served, and the order of the arguments that `-M` needs. Today they describe only `make livehtml`. sphinx-autobuild's own `--help` and README don't mention `-M`. Not settled yet: the ticket needs a grilling session ([ticket 14 of the map](../../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md)) before it is ready.

Blocked by: not set; the grilling decides where it goes in the draft order.

Status: needs-triage

**Branch:** open; set with the number, when the tickets of the planning PR are put in order. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## What is known

Checked with sphinx-autobuild 2025.8.25 and Sphinx 9.2.0 on Linux, 2026-12-30:

- `sphinx-autobuild -M html docs docs/_build` writes `docs/_build/html` and `docs/_build/doctrees`, and serves `docs/_build/html`.
- `sphinx-autobuild docs docs/_build/html` (`-b html` by default) puts the doctrees into `docs/_build/html/.doctrees`, unless `-d` names another folder: `-d docs/_build/doctrees`.
- `-M` works only as the first Sphinx argument. sphinx-autobuild's own options (`--port`, `--watch` and others) may come before it, because it removes them before it calls Sphinx. `-a -M html …` and `docs out -M html` fail with `unrecognized arguments: -M`. The server still starts and serves an empty folder, so the failure is easy to miss.
- The docs write the long forms, as `AGENTS.md` asks ("Command lines in text for others"): `--builder html` and `--doctree-dir`, not `-b` and `-d`. `-M` has no long form and stays. sphinx-autobuild takes both long forms, since it parses its arguments with Sphinx's parser. This ticket says `-b` and `-d` only as the short names of the two forms.
- sphinx-autobuild ignores its output folder, the `-d` folder and the `-w` file, so neither form loops on its own output.
- `pyproject.toml` requires `sphinx-autobuild>=2025.8.25`, because `make livehtml` in `docs/` gives it `-M`. Upstream added `-M` in 2024.09.18, and in 2025.08.25 made it serve `<build>/<builder>`.

Where the docs and files stand:

- The package's `docs/Makefile` and `docs/make.bat`: `livehtml` runs `sphinx-autobuild -M html …`.
- The quickstart's `Makefile.jinja` and `make.bat.jinja`: `livehtml` runs `sphinx-autobuild "$(SOURCEDIR)" "$(BUILDDIR)/html" -d "$(BUILDDIR)/doctrees" …`, the `-b` way, with `--watch`, `--ignore` and `--pre-build`. `quickstart/write.md` describes it.
- `building.rst` gives `sphinx-build -b html -d _build/doctrees . _build/html` and nothing on sphinx-autobuild. `publishing.rst` explains `-M` and `-b` for the doctrees and lists `sphinx-autobuild` only as a requirement. `quickstart.rst` and `BUILDING_DOCS.md.jinja` name `make livehtml`.

## Open

- [ ] Which pages explain the two forms, and whether `BUILDING_DOCS.md` does too.
- [ ] Whether the quickstart's `livehtml` changes to `-M`, so that it matches `docs/Makefile` (this would change a template, `write.md` and their snapshots).
- [ ] Where it goes in the draft order, or whether it joins [the docs for four readers](xx-docs-for-four-readers.md).
- [ ] Whether to file the `-M` trap upstream on sphinx-doc/sphinx-autobuild. If so, the maintainer writes the issue himself, as sphinx-doc's AI policy requires.

## Comments

- 2026-12-31: from the maintainer: document the `-M` and `-b` usage of sphinx-autobuild; grilled, then ordered.
