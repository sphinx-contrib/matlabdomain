# 23: PR 45: Ground work of the docs: hover tips, snippets and live examples

**What to build:** what the pages need to be written by [ADR 0009](../../../.agents/adr/0009-docs-for-four-readers.md), before the PRs that change them: hover tips on glossary terms, a folder of snippets that pages include, and a sample MATLAB project whose examples render beside their source. The PRs after it (the argument sections, the `arguments` blocks, the skills) write their pages in this style, so [the docs for four readers](30-pr-52-docs-for-four-readers.md) does not rewrite them again. Decided by the maintainer on 2027-01-01, in [map ticket 08](../../1.0-after-39/issues/08-docs-for-four-readers.md). ADR 0009 and the "Writing the docs" section of `AGENTS.md` come with the planning PR (#441), not with this one.

Blocked by: nothing. It comes after [myst-parser 5.2 as the oldest supported release](22-pr-44-myst-parser-5-2-floor.md), which also changes `docs/`.

In the stack it follows PR 44, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-45-docs-ground-work`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## What is known

Checked on 2027-01-01 with a trial build of `big-update`'s files (`sphinx-contrib/big-update`, `cddfbbb4`) on this branch's code:

- **Hover tips:** `docs/_ext/glossary_tips` (`.py`, `.css`, `.js`) writes every term of the glossary page into `_static/glossary-tips.js` before the HTML pages are written, and shows a term's definition when a link to it is hovered or focused; `html` and `dirhtml` only. It works on this branch's docs unchanged: `_ext` on `sys.path` and the extension in `extensions` (on `big-update`, imported with bytecode writing off, so no `__pycache__` lands in `docs/_ext`). The build gave no warnings and 34 tips; the maintainer tried the hover and it works.
- **Live examples:** on `big-update` each example is one file in `docs/snippets/`, shown with `.. literalinclude::` (`:language: rst`) and then rendered with `.. include::`; `conf.py` excludes `snippets` from the pages. 14 snippet files, 13 pairs of source and result, 10 of them on "Documenting MATLAB code". The sample project is `docs/src/` (`+shapes/` and others).
- **What the sample needs on 1.0:** `matlab_src_code_project_root`, `matlab_src_sidecar_suffixes` and `matlab_auto_link` keep their names; `matlab_src_search_path` is now required; each path reference starts with `/` (`/+shapes/...`). `matlab_inherited_members = True` now adds inherited members to every `mat:autoclass` ([ADR 0007](../../../.agents/adr/0007-list-inherited-members.md)): set it only if the examples want that. The sidecar doc `+shapes/notes.rst` rendered on no page; a sidecar example needs its `mat:auto…` directive. All the directives and roles the examples use have the same names on 1.0. With the paths fixed, the examples render (41 object descriptions on the trial "Documenting MATLAB code" page).

## What changes

- `docs/_ext/glossary_tips` from `big-update`, loaded by `docs/conf.py`.
- `docs/src/`: a small sample project for the examples, from `big-update`'s, in 1.0's rules; `docs/conf.py` sets the `matlab_*` values it needs. The API pages of the docs are not generated from it.
- `docs/snippets/`, excluded from the pages, and the pattern of a live example: `literalinclude` of a snippet, then `include` of it.
- At least one example of a current page becomes a live example, so the pattern is built and checked by `test_the_docs_build_without_warnings`.
- `docs/developer-guide/architecture.md` or the contributing text of `DEVELOPMENT.rst`: where snippets, the sample and the hover tips live, and how to add an example.
- `docs/CHANGES.rst`: nothing for users, unless a page changes for them.

## Acceptance criteria

- [ ] A link to a glossary term shows its definition on hover, in the built HTML.
- [ ] At least one example renders beside its source, from a snippet and the sample project.
- [ ] `test_the_docs_build_without_warnings` passes, with the sample project indexed.
- [ ] How to add a live example is written where a contributor finds it.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.

## Comments

- 2027-01-02: built on the branch `1.0-pr-45-docs-ground-work`, draft PR [#449](https://github.com/sphinx-contrib/matlabdomain/pull/449). The sample project is `+shapes/Shape.m`, `Circle.m` and `Color.m` of `big-update`'s `docs/src`, run in MATLAB R2026b; `totalArea.m` and its private helper come with the example that documents them. The class example of "Auto directives" is the first live example. `docs/CHANGES.rst` is unchanged: no page changes for users beyond its example.
