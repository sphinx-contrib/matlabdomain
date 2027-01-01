# 14: Documenting sphinx-autobuild with `-M` and with `-b`

Type: grilling
Status: resolved
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the sphinx-autobuild ticket](../../1.0-stack/issues/24-pr-46-sphinx-autobuild-docs.md) build, and where does it go in the draft order? Settle these:

- Which page or pages explain running `sphinx-autobuild` with `-M` and with `-b`. Candidates are `building.rst`, `publishing.rst`, `quickstart.rst` and the quickstart's `BUILDING_DOCS.md`.
- Whether the quickstart's `livehtml` changes to `-M`. It uses `-b` (the default) with `-d` today, while the package's own `docs/Makefile` uses `-M`.
- How much of the sphinx-autobuild trap the docs explain: `-M` works only as the first Sphinx argument, and when it doesn't, the server still starts.
- Whether it is a PR of its own, or part of [the docs for four readers](08-docs-for-four-readers.md).

## Sources

- [The stack ticket](../../1.0-stack/issues/24-pr-46-sphinx-autobuild-docs.md) and what it lists as known.
- `.scratch/big-update-try-2/notes/build-commands-and-publishing.md`: the doctree folders of `-M` and `-b`, and what sphinx-autobuild 2025.8.25 does.
- `AGENTS.md`, "Command lines in text for others": the docs write `--builder` and `--doctree-dir`, not `-b` and `-d`; `-M` has no long form.

## Answer

Resolved with the maintainer on 2027-01-01. [The sphinx-autobuild ticket](../../1.0-stack/issues/24-pr-46-sphinx-autobuild-docs.md) is `ready-for-agent`, a PR of its own, 7th in the draft order.

- **sphinx-autobuild is for authoring pages, not for changing which API pages there are** (the maintainer's words: "page authoring, not topology authoring"). When a file, folder or namespace is added, removed or renamed, run `make apidoc` (`scmd apidoc`) first, then `make livehtml`. So neither the quickstart's `livehtml` nor the docs' command runs `scmd apidoc` as `--pre-build`. The maintainer chose not to use the autoapi design, where the work of `scmd apidoc` happens inside the build, because of race conditions, and this keeps the two apart.
- **The quickstart's `livehtml` moves to `-M`**, as the package's own `docs/Makefile`, every other target and the look site have it: `sphinx-autobuild -M html "$(SOURCEDIR)" "$(BUILDDIR)" --watch <root> --ignore "*/.venv/*" --ignore "*/.git/*" $(SPHINXOPTS) $(O)`, and the same in `make.bat`. The `-d` goes with the `-b` form, which also ends the short form that `AGENTS.md` forbids in files `scmd quickstart` writes.
- **The pages.** `building.rst` gets a section, "Rebuilding as you edit", with the `-M` form first and the `--builder html` form with `--doctree-dir` second: where each writes the HTML and the doctrees and which folder is served. The same PR fixes its `sphinx-build` line to `-M html . _build`. `publishing.rst` keeps its doctree paragraph and links to the section. `quickstart.rst` and `BUILDING_DOCS.md` name only `make livehtml`; `BUILDING_DOCS.md` also says to run `make apidoc` first when the API pages must change.
- **The command for a MATLAB project** has `--watch <project root>` and the two `--ignore`s: without `--watch`, an edited `.m` file rebuilds nothing. No `--pre-build`.
- **The `-M` trap:** one short warning beside the `-M` command, naming the rule (sphinx-autobuild's own options may come before `-M`, Sphinx's may not) and the symptom (an empty page or a 404 at `127.0.0.1:8000`), not the cause.
- **Words:** the section says **output directory** and **doctree directory**, Sphinx's words, as ticket 04 decided for the Sphinx source directory. **Doctree directory** is in `GLOSSARY.md`. "Output folder" in the existing entries stays.
- **Upstream:** the trap may be filed on sphinx-doc/sphinx-autobuild, outside this map. The ticket holds notes for it; the maintainer writes and posts the issue himself (sphinx-doc's AI policy).
- **The later tickets:** `migrating-from-0x` (its step 12) and the docs for four readers (`big-update`'s `builds.rst`) take their `sphinx-autobuild` command from `building.rst`: the `-M` form, with `--watch` and the `--ignore`s, no `-d`, no `--pre-build`.

**Whether `--pre-build` loops**, checked on 2027-01-01 with sphinx-autobuild 2025.8.25, Sphinx 9.2.0, `-j auto`, on Linux, on a two-file project made by `scmd quickstart`, watching the project root (so `src/` too) with inotify: it does not loop. sphinx-autobuild runs the pre-build command to its end before it starts Sphinx, so the two never run at once, and `scmd apidoc` leaves an unchanged page unwritten. But it does not ignore what the pre-build wrote: adding or removing a file gave two builds, the second started by the API page `scmd apidoc` had just written. An edit of a file's help text gave one; an idle server, none. The decided form, `-M html . _build --watch ..` with the two `--ignore`s and no `--pre-build`, gave one build for each of the three changes, none when idle, and wrote `_build/html` and `_build/doctrees`; the added file has no API page until `scmd apidoc` runs. So the reason for leaving it out is the maintainer's split of the two jobs, with a wasted build as a second; a loop was not seen.

No ADR: this is easy to change back. "Topology" is not a glossary word; this ticket says "which API pages there are".
