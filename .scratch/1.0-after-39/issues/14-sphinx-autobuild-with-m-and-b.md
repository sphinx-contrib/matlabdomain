# 14: Documenting sphinx-autobuild with `-M` and with `-b`

Type: grilling
Status: open
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the sphinx-autobuild ticket](../../1.0-stack/issues/xx-sphinx-autobuild-docs.md) build, and where does it go in the draft order? Settle these:

- Which page or pages explain running `sphinx-autobuild` with `-M` and with `-b`. Candidates are `building.rst`, `publishing.rst`, `quickstart.rst` and the quickstart's `BUILDING_DOCS.md`.
- Whether the quickstart's `livehtml` changes to `-M`. It uses `-b` (the default) with `-d` today, while the package's own `docs/Makefile` uses `-M`.
- How much of the sphinx-autobuild trap the docs explain: `-M` works only as the first Sphinx argument, and when it doesn't, the server still starts.
- Whether it is a PR of its own, or part of [the docs for four readers](08-docs-for-four-readers.md).

## Sources

- [The stack ticket](../../1.0-stack/issues/xx-sphinx-autobuild-docs.md) and what it lists as known.
- `.scratch/big-update-try-2/notes/build-commands-and-publishing.md`: the doctree folders of `-M` and `-b`, and what sphinx-autobuild 2025.8.25 does.
- `AGENTS.md`, "Command lines in text for others": the docs write `--builder` and `--doctree-dir`, not `-b` and `-d`; `-M` has no long form.
