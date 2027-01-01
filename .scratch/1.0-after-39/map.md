# Map: the way to 1.0.0 after PR 39

Label: wayfinder:map

## Destination

The way to 1.0.0 is clear: every item in scope has a decision. It is in the stack (a `ready-` ticket in `.scratch/1.0-stack/issues/` with its number, branch and row in [spec.md](../1.0-stack/spec.md)), a release step (a box of [the release steps](../release-1.0.0/issues/01-release-steps.md)), or after 1.0.0 (a ticket in a topic folder, or a GitHub milestone). Draft PR #441 leaves draft on the way. Building the PRs and the release itself are past the destination.

## Notes

- **Repository:** `matlabdomain/`, branch `1.0-planning-new-tickets` (draft PR #441, into `1.0-rc`). The map, its decision tickets and the implementation tickets they change go on this branch together.
- **Decisions, not code:** when a ticket here resolves, the same session writes the decision into the implementation ticket it changes in `.scratch/1.0-stack/issues/` and into `spec.md` ("After PR 39: the draft order"). It writes no package code and no docs page.
- **Skills:** each grilling ticket calls the Skill tool twice, for "grilling" and "domain-modeling". Research tickets are run by a subagent that calls "research"; its findings go on a branch `research/<name>`, which is never merged, and the ticket points to them. `GLOSSARY.md` is updated as terms settle; ADRs go in `.agents/adr/`.
- **The records:** the draft order and the stack's rules are in [spec.md](../1.0-stack/spec.md); the implementation tickets in [1.0-stack/issues/](../1.0-stack/issues/). The triage of what 1.0 left open is in [1.0-open-issues/](../1.0-open-issues/map.md).
- **Following MATLAB** ([ADR 0006](../../.agents/adr/0006-follow-matlab.md)): a claim about MATLAB is settled by a MATLAB run on a small example, never from memory.
- **Decided while charting (2026-12-30):** [the CHF-72 ticket](../1.0-stack/issues/xx-code-below-a-class-subfolder.md) and [the loose ends of `scmd apidoc`](../1.0-stack/issues/xx-apidoc-loose-ends.md) are `ready-for-agent` and need no ticket here. [The argument sections](../1.0-stack/issues/xx-argument-sections.md) are `ready-for-agent` as drafted; the grilling of the `arguments` blocks reopens them only for a conflict. [`writing-help-text`](../1.0-stack/issues/xx-writing-help-text.md) stays `needs-triage` until the skills are grilled. `file-types/01` was a question of the Simulink grilling, which left it after 1.0.0. The six old PRs into `master` are a question of the last grilling.

## Decisions so far

<!-- one line per resolved ticket: [title](issues/NN-slug.md): gist -->

- [What the `simulink` branch did, and what the file-type contract lacks](issues/01-what-the-simulink-branch-did.md): read without MATLAB, 4 auto directives, 3 settings, 16 core modules reached; today's contract carries most of it, but not block names with a line break or `(`, HTML-only settings, split documentation files, parts of `container`, or file-type steps in the quickstart.
- [The docs of `big-update` and `1.0-rc`, page by page](issues/02-docs-of-big-update-and-1-0-rc.md): `big-update` has 13 pages with no match (tutorial quickstart, migration, command and directive references, contributing), live examples beside their source, and a front page that leads to a first page; `1.0-rc` has 8 of its own (search path, stable addresses, publishing and others) and a README still mostly about 0.x.
- [Which wishlist issues join 1.0.0](issues/03-wishlist-issues-for-1-0-0.md): none; #367 (P-code) is already fixed and joins the `Closes` lines; #363 and #370 dropped and #364 closed into #374 on GitHub; the rest stay in "Parked, Wishlist".
- [The two folders of `scmd apidoc` and `scmd unlisted-folders`](issues/04-two-folders-before-or-after.md): before 1.0.0, 4th in the draft order; `SPHINX_SOURCE_DIRECTORY` required and `--conf-dir`, as `sphinx-build`; a Sphinx thing has Sphinx's word, so **Sphinx source directory** and **configuration directory**; long option forms in text for others (`AGENTS.md`).
- [Sidecars 01 and 02: before or after 1.0.0](issues/05-sidecars-before-or-after.md): both stay after; the unfollowable `mat.duplicate` advice of a sidecar doc rendered twice becomes `known-issue-sidecars-02`, written by the docs ticket; the first round on real projects is the only way back in.
- [What the `arguments` blocks ticket builds](issues/06-what-the-arguments-blocks-ticket-builds.md): `scmd argument-sections` writes each block into the help text under the headings the author wrote, by a Jinja template (2-space continuation, width 75), git-safe unless `--force`; the page shows the help text, nothing made up from the block; R2026b's syntax lines stay a deviation; the argument sections gain an empty section and a trailing ` -`.
- [Simulink in 1.0.0](issues/07-simulink-in-1-0-0.md): taken out of 1.0.0 again, too uncertain; the design (library-block search and its setting, valid block names, Simulink sidecar docs, metadata, precedence as MATLAB, a hook for GoTo and Data Store blocks) is kept in [simulink 01](../simulink/issues/01-simulink-file-type.md), with the Help button and a file type claiming its sidecar docs as tickets of their own.
- [What `.mlx` and `.ssc` files are, as file types](issues/15-mlx-and-ssc-as-file-types.md): in one folder MEX > `.slx` > `.mdl` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`; `.mlx` is a function, script or class named as `.m`, with help only for live functions; `.ssc` needs object types with members and a naming value of its own; both need precedence values the `int` scale and the contract do not give.
- [What a new file type changes for a project on 1.0.0](issues/16-what-a-new-file-type-changes-after-1-0.md): a new file type can change lookup (shadowing), hand-written descriptions, folders named like its extension, sidecar docs beside its files, folder and namespace objects, CI exits and the API-check keys frozen at 1.0.0; settings, directives, roles and options are only added; most contract gaps are internal, seven reach a user.
- [The README and the docs site for four readers](issues/08-docs-for-four-readers.md): `big-update`'s shape with `1.0-rc`'s facts; four readers (new, migrating, returning, contributor), one way in each, by [ADR 0009](../../.agents/adr/0009-docs-for-four-readers.md): minimize context switching (hover tips, live examples, a fact once as a snippet); a new ground-work ticket is 6th and the docs 10th; the roadmap reads as what could be.
- [The three skills together](issues/09-the-three-skills-together.md): two PRs, `writing-help-text` (9th, now `ready-for-agent`, with `setting-up-a-project` handing over to it) then `migrating-from-0x` (10th, #404 rebuilt on `1.0-rc`); a headings pass so the maintainer commits once, at most twice, and no agent runs `--force`; migration keeps napoleon's look until `writing-help-text`; one copy of `group_warnings.py`; trial on `bids-matlab`'s `main`.
- [Testing on real projects, first round](issues/13-testing-on-real-projects-first-round.md): it became [a site to look at](../1.0-stack/issues/xx-look-site-first-round.md), still first after PR 39, because real projects were too much for a look. It is a small project and about 30 live-example pages in `test_slow/look-site/`, served with `sphinx-autobuild` from the working tree. The pages cover the auto directives, the new features and the visible bug fixes, with the roles on one page. What the maintainer says goes into `.scratch/look-site/`, and each problem becomes a `needs-triage` ticket. Real projects all move to the second round.

## Not yet specified

- **Further tickets the maintainer adds to #441.** So far, three on 2026-12-31. [myst-parser 5.2 as the oldest supported release](../1.0-stack/issues/xx-myst-parser-5-2-floor.md) is `ready-for-agent` and 5th in the draft order, with no ticket here. One is still a grilling ticket: [documenting sphinx-autobuild with `-M` and with `-b`](issues/14-sphinx-autobuild-with-m-and-b.md), which is grilled before it gets a place in the draft order. The other, the first round on real projects, is now decided.

## Out of scope

- **The upstream fixes of tree-sitter-matlab** (acristoffers/tree-sitter-matlab#190): left out by the maintainer on 2026-12-30. If they merge soon, he takes up what 1.0.0 does about them.
- **Building the PRs, and the release itself:** past the destination.
