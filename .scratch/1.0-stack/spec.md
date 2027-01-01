# Spec: the stack before PR 22, PRs 23 to 53

Written on 2026-12-23 from [the triage](../1.0-open-issues/triage.md) and its decision tickets. Ready for `/to-tickets`.

## Problem

The 1.0 series is built through PR 20. Its audits left rows that have to be in 1.0.0: some because the behaviour freezes at the release (how a page writes a path, the anchors, the stable addresses, a required setting), some because the tool does not do what MATLAB does, some because they are cheap to fix now. PR 21 (the skill `migrating-from-0x`) and PR 22 (the polish) describe the result, so they wait.

## Solution

Thirty-one PRs into `1.0-rc`, numbered 23 to 53 in the order they merge, each stacked on the one before. When the last has merged, PR 22 is rebuilt as a new PR. PRs 23 to 39 were planned on 2026-12-23 and after; PRs 40 to 53 were added by the planning PR #441 (see "After PR 39: the draft order"). PR 21 joined the stack on 2026-12-30 and is rebuilt as PR 51.

The rules are not repeated here. They are in:

- [the lookup rules](../1.0-open-issues/lookup-rules.md) ("LR") and [the search path](../1.0-open-issues/search-path.md) ("SP"): what is in the index, what is callable, how a name finds a file;
- [ADR 0006](../../.agents/adr/0006-follow-matlab.md): why;
- [the triage](../1.0-open-issues/triage.md): each row's decision, with a link to its ticket;
- [the inventory](inventory.md): for each piece of work (E01 to E81) the modules, specs, tests, docs and snapshots it changes.

## What holds for every PR

- **After it merges, `1.0-rc` passes every check and is consistent.** Code, spec, docs, snapshots, the shipped skill, the import contracts, the architecture page and the release notes of what it changes are in the same PR. No text advises a setting that is gone.
- **The cut is a boundary of work, not a number of lines.** The guide of 400 package lines does not hold for this stack.
- **Review:** the review loop, whose reviewer runs on Windows, then the maintainer, who reviews every PR. The description opens with the 20-minute path.
- **The gauntlet** is run by hand after each PR that changes the lookup, the parser or the output (of PRs 23 to 39, all but 23, 35, 36 and 37; of PRs 40 to 53, those whose ticket asks for it), and each difference from the baseline is explained in the PR.
- **MATLAB runs:** a PR that puts a rule into a spec moves the runs behind it from `1.0-open-issues/sources/` to `tests/matlab_runs/`, and its tests name them.
- **Deviations:** from PR 26 on, a PR that adds a deviation adds it to the page "Where matlabdomain differs from MATLAB".
- **Specs:** a changed spec is edited in place. Only a new module's spec is rewritten and measured with `doc-rewrite-eval`.
- **"Open" notes:** a PR that touches a spec removes a note that calls a decided row (A1 to A5) open.
- Merge commits, at most three open PRs, a ticket and a branch for each: `NN-pr-NN-<slug>.md` in `issues/` here, `1.0-pr-NN-<slug>`.

## Before the stack

A PR without a number brings the planning files to `1.0-rc`: this folder with its tickets, `1.0-open-issues/`, the topic folders, `release-1.0.0/`, ADR 0004 and 0006, `AGENTS.md`, `CLAUDE.md` and `GLOSSARY.md`. Its commits are copied onto a branch cut from `1.0-rc`, never merged from `1.0-unaddressed-issues`, which holds PR 21's commits. The loop sees a ticket only once it is on `1.0-rc`.

## The PRs

| Ticket | PR  | Slug                           | Holds                                                                           |
| ------ | --- | ------------------------------ | ------------------------------------------------------------------------------- |
| 01     | 23  | `ground-work`                  | E02, E03, E04, E05                                                              |
| 02     | 24  | `parser-and-releases`          | E10, E11, E12, E13, E54                                                         |
| 03     | 25  | `reading-a-file`               | E51, E27                                                                        |
| 04     | 26  | `callable`                     | E24, E25, E26, E70                                                              |
| 05     | 27  | `paths`                        | E20, E21, E23, E28, E29, E44, E46, E71                                          |
| 06     | 28  | `refusals-and-hints`           | E22, E45, E48                                                                   |
| 07     | 29  | `search-path`                  | E30, E31, E32, E33, E34, E35, E37, E39, E40, E41, E43, part of E38, E73 and E74 |
| 08     | 30  | `members-and-signatures`       | E42, E52, E53, E55                                                              |
| 09     | 31  | `api-pages`                    | E66, E67, E69                                                                   |
| 10     | 32  | `incremental-builds`           | E47, E49, E50, E68                                                              |
| 11     | 33  | `checks`                       | E36, E56, E57, E75                                                              |
| 12     | 34  | `quickstart`                   | the rest of E38 and E73, E60 to E65, the rest of E74                            |
| 13     | 35  | `docs-for-projects`            | E76, E77, E78, E79                                                              |
| 14     | 36  | `test-systems`                 | R7                                                                              |
| 15     | 37  | `docs-for-newcomers`           | R8                                                                              |
| 16     | 38  | `kinds-and-namespaces`         | E80, E81                                                                        |
| 17     | 39  | `glossaries`                   | the maintainer's decision of 2026-12-30                                         |
| 18     | 40  | `look-site-first-round`        | the first look of the maintainer (map ticket 13)                                |
| 19     | 41  | `code-below-a-class-subfolder` | CHF-72                                                                          |
| 20     | 42  | `apidoc-loose-ends`            | CHF-73, 74, 75 and 77                                                           |
| 21     | 43  | `two-folders`                  | map ticket 04                                                                   |
| 22     | 44  | `myst-parser-5-2-floor`        | the maintainer's decision of 2026-12-31                                         |
| 23     | 45  | `docs-ground-work`             | map ticket 08                                                                   |
| 24     | 46  | `sphinx-autobuild-docs`        | map ticket 14                                                                   |
| 25     | 47  | `ready-for-file-types`         | map ticket 17, ADR 0010                                                         |
| 26     | 48  | `argument-sections`            | ADR 0008                                                                        |
| 27     | 49  | `arguments-blocks`             | map ticket 06                                                                   |
| 28     | 50  | `writing-help-text`            | map ticket 09                                                                   |
| 29     | 51  | `migrating-from-0x-skill`      | PR 21 (#404), map ticket 09                                                     |
| 30     | 52  | `docs-for-four-readers`        | map ticket 08, ADR 0009                                                         |
| 31     | 53  | `look-site-second-round`       | the second look of the maintainer (map ticket 10)                               |

### PR 23, ground work

The gauntlet's runner and a baseline from before every other change (J7), `--cov` at the front of `addopts` (J4), the four specs and plans that only `big-update` has (M3), and a GitHub pre-release for a release candidate (M7).

### PR 24, the parser and the releases

tree-sitter-matlab 1.3.5 (A6), the known issue on a tab after a command's name (J10), R2026b as the newest supported release and the default, with a config error for a later one (P4), and `Access = {}` as private (J9). `docs/reference/warnings.rst` gives every cause of `mat.invalid_matlab` (R14).

It also brings a script for the maintainer to run in MATLAB on Windows: the fallback encoding, the order of `genpath`, and letter case. The run is recorded in `tests/matlab_runs/` before PR 25 starts, since PR 25 and PR 29 build on it.

### PR 25, reading a file

`matlab_src_fallback_encoding` in place of `matlab_src_encoding` (B2), and the classification of LR 3 and 4: scripts whose local functions come first, help-only files beside a P-file, files MATLAB reads by name.

### PR 26, callable

LR 5: the name, the place and the classification decide. `mat.not_callable` has its new reasons (tickets 17 and 20) and what such a file gets. It starts the page of deviations (P6) with every deviation that is true by then, those of PRs 24 and 25 included; the entry "no search path" stands until PR 29.

### PR 27, paths

A path starts with `/`, `./` or `../` (LR 6, 8 and 9): the identity, the anchors, `mat/ref/`, `objects.inv` and every advice text. The widest PR: 97 scenario folders hold an anchor or an address. Also the hint for excluded files (C3), a relative docutils source (C4), the known issues of LR 11 with an issue file each, and the two corrected sentences on where a warning points (R15). "See also" goes on reading a path without a leading `/` as `help` does (P9), and a test says so.

### PR 28, refusals and hints

The near misses of LR 6 rule 8, but for the hints that need the search path; `mat:currentfolder` of a folder the project does not have (C5); a page that describes a member by hand is read again when the member's file changes (E3).

### PR 29, the search path

One PR, because neither half stands alone: with the settings and no order, the docs would promise what the lookup does not do, and once the path chooses, the chooser pages of shared names have no use. The gauntlet is run after each half.

**The settings and the index** (SP 1 and 5): `matlab_src_search_path`, required, `matlab_src_off_path_folders`, `matlab_src_search_path_changes` and `matlab_warn_shadowed`; `matlab_src_include_patterns` goes. What a listed folder brings, the config errors and warnings, a folder above a listed one (Q65), the hint to list a folder. `node_modules` is excluded by default (N3). The docs of the export from MATLAB. A missing listed folder fails the API check (K5).

- Every test project, example and gauntlet project gets a search path.
- The quickstart writes the setting, from `matlab.toml`, a `.prj` or `genpath`'s order, so that what it writes builds. Its answers file has the optional keys `search_path` and `off_path_folders`. Its suggestions of folders to exclude because they are not on the project path go, since such files are no longer in the index.
- `BUILDING_DOCS.md` and the skill say that a new folder has to be listed.

**The lookup** (LR 7, SP 2 to 4): the lookup order; superclasses; `mat.shadowed`, `mat.off_path` and `mat.undescribed`, and the hint for an off-path file's name; `mat.ambiguous` only for other projects. No text advises to exclude one of two files with a shared name any more. The docs say "superclass", not "base". "The lookup order of ADR 0004" becomes ADR 0006.

**The addresses and the inventory** (LR 9): `matlab_link_shadowed_files_to_chooser_pages` goes, and the shown name in `objects.inv` says which file was chosen.

The release notes' older entries that link removed settings are corrected; the strict docs build finds them.

### PR 30, members and signatures

A property and a method file of one name (C2) with `mat.property_and_method`, inherited members ([spec](../inherited-members/spec.md), added on 2026-12-26), outputs in signatures (A1), commas and brackets in default values (D3), and `method` for a static method in autodoc events (K6).

### PR 31, API pages

Nested toctrees with overview pages and the new template variables (A5, [ticket 18](../1.0-open-issues/issues/18-large-projects.md)), a MATLAB name first in the directives they write (P8), and the names that `matlab_apidoc_tocfile` takes (F3).

### PR 32, incremental builds

It merges before PR 30 (decided on 2026-12-26).

Stale link titles (C7), the environment saved when API cleanup is turned on (E4), a faster `remove_owned` (G1), then one place in the docs for `-E` (E6).

### PR 33, the checks

A file that is not parsed fails the API check, and the ignore patterns are asked first (K4); `object_type` in `api-check.json` (K7); `scmd unlisted-folders`. The gauntlet's `expected_rc` expects exit status 1 for an unparsed file too.

### PR 34, the quickstart

The names whose file depends on the order in its report, the Windows commands (F1), the question before an answers file is written over (F2), `_toml` without recursion (F4), a batch-file `uv` (F6), a test that runs the `Makefile` (F8), the git lines in the docs folder (K3), and the rest of the skill `setting-up-a-project`. The last rules are now in specs, so ADR 0006 loses its sentence that names the files of `1.0-open-issues/`.

### PR 35, docs for projects

Large projects, with numbers measured on pages of PR 31 (L1, ticket 23), publishing a site (L2, ticket 24), a roadmap page (L3) and "Making a release" (L5).

### PR 36, the test systems

The checks of a PR test macOS itself again, on Python 3.15 only (decided on 2026-12-28), and Windows on every supported Python as before. The monthly run and "Tests" by hand test macOS on every Python.

### PR 37, docs for newcomers

From `big-update`, brought to 1.0's names and settings: the Sphinx primer, the glossary page (with `docs/_ext/glossary_tips`, if it is kept), installation, the FAQ, and several projects or versions. No change of the package is expected. The last page is checked again: sphinx-multiproject's issue 12 was closed on 2026-12-15, sphinx-multiversion's issue 201 was open on 2026-12-23, and a relative path in a project's settings is read from its Sphinx source folder.

### PR 38, kinds of object and namespaces in "See also"

Added on 2026-12-24, from PR 28. A hand-written directive refuses an object of another kind (E80), and "See also" links a namespace (E81).

### PR 39, the two glossaries agree

Added on 2026-12-30, after the agent review of PR 37. `GLOSSARY.md` and the glossary page of the docs stay two, for two readers. Where both define a word, `GLOSSARY.md` is the authority; a test holds the list of shared words and the _Avoid_ words of the page, and `GLOSSARY.md` gets the Sphinx source folder and the configuration folder.

### PR 40, a site to look at, first round

Ticket 18. [A site to look at, first round](issues/18-pr-40-look-site-first-round.md): a small project and its pages in `test_slow/look-site/`, served with `sphinx-autobuild`. The maintainer browses it for the auto directives, the new features, the bug fixes and what does not fit. It was grilled in [map ticket 13](../1.0-after-39/issues/13-testing-on-real-projects-first-round.md).

### PR 41, the code below a class folder's subfolder

Ticket 19. [The code below a class folder's subfolder](issues/19-pr-41-code-below-a-class-subfolder.md): CHF-72, a naming fix.

### PR 42, loose ends of `scmd apidoc`

Ticket 20. [Loose ends of `scmd apidoc`](issues/20-pr-42-apidoc-loose-ends.md): CHF-73, 74, 75 and 77.

### PR 43, the two folders of `scmd apidoc` and `scmd unlisted-folders`

Ticket 21. [The two folders of `scmd apidoc` and `scmd unlisted-folders`](issues/21-pr-43-two-folders.md): the Sphinx source directory as a required positional and `--conf-dir` apart from it, as `sphinx-build` takes them, with the new words of the two folders everywhere; after the loose ends, which change the same files, and before the skills and the docs, which teach the command line.

### PR 44, myst-parser 5.2 as the oldest supported release

Ticket 22. [myst-parser 5.2 as the oldest supported release](issues/22-pr-44-myst-parser-5-2-floor.md): `myst-parser>=5.2,<6`, and the workarounds of MyST #1249 and #1165 go; ready, and needing nothing before it.

### PR 45, the ground work of the docs

Ticket 23. [The ground work of the docs](issues/23-pr-45-docs-ground-work.md): hover tips on glossary terms, snippets and live examples, so that the PRs after it write their pages in the style of [ADR 0009](../../.agents/adr/0009-docs-for-four-readers.md).

### PR 46, documenting sphinx-autobuild

Ticket 24. [Documenting sphinx-autobuild with `-M` and with `-b`](issues/24-pr-46-sphinx-autobuild-docs.md): a section of `building.rst` with both forms and the trap of `-M`, and the quickstart's `livehtml` on `-M` without `scmd apidoc` as its pre-build; grilled in [map ticket 14](../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md).

### PR 47, ready for file types after 1.0.0

Ticket 25. [Ready for file types after 1.0.0](issues/25-pr-47-ready-for-file-types.md): every extension MATLAB runs by name is refused as a folder name, the precedence order of run 30 is recorded, the API-check JSON may gain keys, the docs say what a 1.x release may change, and the roadmap lists the possible file types with what is known of each; grilled in [map ticket 17](../1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md).

### PR 48, the argument sections

Ticket 26. [The argument sections](issues/26-pr-48-argument-sections.md), matlabdomain's own parser.

### PR 49, the `arguments` blocks

Ticket 27. [The `arguments` blocks](issues/27-pr-49-arguments-blocks.md), after the parser: `scmd argument-sections`, which writes what each block declares into the help text under the headings it has; grilled in [map ticket 06](../1.0-after-39/issues/06-what-the-arguments-blocks-ticket-builds.md).

### PR 50, the skill `writing-help-text`

Ticket 28. [The skill `writing-help-text`](issues/28-pr-50-writing-help-text.md), which also makes `setting-up-a-project` hand over to it: setup stops changing help text, and its help-text fixes move into the new skill.

### PR 51, the skill `migrating-from-0x`

Ticket 29. [The skill `migrating-from-0x`, rebuilt on `1.0-rc`](issues/29-pr-51-migrating-from-0x-skill.md): PR 21 (#404) on a new branch cut from `1.0-rc`; it hands over to `writing-help-text`.

### PR 52, the README and the docs site for four readers

Ticket 30. [The README and the docs site for four readers](issues/30-pr-52-docs-for-four-readers.md): `big-update`'s shape with `1.0-rc`'s facts, for the four readers of ADR 0009; grilled in [map ticket 08](../1.0-after-39/issues/08-docs-for-four-readers.md).

### PR 53, a site to look at, second round

Ticket 31. [A site to look at, second round](issues/31-pr-53-look-site-second-round.md): the first round's site again, after the docs ticket, with pages for what came after the first round; grilled in [map ticket 10](../1.0-after-39/issues/10-testing-on-real-projects.md).

## After PR 39: the draft order

Decided by the maintainer from 2026-12-30 to 2027-01-01, in the planning PR #441; what each ticket needed was decided in [the map after PR 39](../1.0-after-39/map.md). On 2027-01-01 [map ticket 12](../1.0-after-39/issues/12-order-and-number-the-stack.md) gave the tickets their numbers, 18 to 31, and their PRs, 40 to 53, in the table and the sections above, and the criterion that the stack is done moved from ticket 17 to ticket 31. Why the order is what it is:

The maintainer added the first round on 2026-12-31: testing on real projects happens twice, so he can see the sites that are created and get a sense of them. On 2027-01-01, in map ticket 13, he made the first round a site to look at, because real projects were too much for a look. In map ticket 10, the same day, he made the second round the same site, built again at the end; the real projects stay release step #357. The next two are the characterization tickets that no PR had taken, pulled in by the maintainer on 2026-12-30; they come early because they are ready and need nothing before them. The two folders were placed by the maintainer on 2026-12-31: before 1.0.0, where the interface freezes. The maintainer added the myst-parser floor on 2026-12-31, after asking whether 5.2 supports every Python and Sphinx of matlabdomain (it does; the ticket has the facts); it comes early because it is ready and needs nothing before it, and after the two folders, which also change `quickstart/write.md`, `sidecars.rst` and the CH-QSTART-01 snapshot.

The maintainer split the ground work of the docs from the docs ticket on 2027-01-01, in [map ticket 08](../1.0-after-39/issues/08-docs-for-four-readers.md): it describes nothing that the argument sections, the `arguments` blocks or the skills change, and with it in place those PRs write their pages in the new style, so the docs ticket does not rewrite them.

The skills were one ticket, 9th, until the maintainer split them into two PRs on 2027-01-01, in [map ticket 09](../1.0-after-39/issues/09-the-three-skills-together.md): `writing-help-text` first, with the handover of `setting-up-a-project`, then `migrating-from-0x`, so that each handover points to a skill already on `1.0-rc`. #404 is rebuilt on `1.0-rc`, not reopened: its branch is 484 commits behind.

The maintainer added the ticket that gets 1.0.0 ready for file types on 2027-01-01, in [map ticket 17](../1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md): "We want the addition of Simulink to be 1.0 to 1.1 and not 1.0 to 2.0." By [ADR 0010](../../.agents/adr/0010-new-file-types-are-opt-in.md) a new file type lands behind an opt-in setting. So 1.0.0 only does what would change a project's pages whatever it turns on: it reserves folder names, lets the API-check JSON gain keys, says what a 1.x release may change, and adds the deviations. The new file types themselves get no tickets. They are on the roadmap as possible contributions, with what is known of each. The ticket comes after the ground work, whose style its pages take, and after CHF-72, which also changes `walk.md`, and well before the docs ticket, which carries its pages over.

Simulink was 8th from 2026-12-30 until the maintainer took it out again on 2026-12-31, after its grilling ([map ticket 07](../1.0-after-39/issues/07-simulink-in-1-0-0.md)): too many unknowns with high uncertainty. Its ticket is now [simulink 01](../simulink/issues/01-simulink-file-type.md), after 1.0.0.

The maintainer added the sphinx-autobuild ticket on 2026-12-31 and placed it on 2027-01-01, in [map ticket 14](../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md): a PR of its own, since it changes the quickstart's templates as well as pages. It comes after the ground work, whose style its section takes, and after the two folders and the myst-parser floor, which change the same templates and snapshots; before the skills, whose trials run `make livehtml`, and the docs ticket, which carries the section over. sphinx-autobuild is for authoring pages: when the API pages must change, `scmd apidoc` runs first, not as a pre-build.

## After the stack

PR 22 is rebuilt as a new PR on a branch cut from `1.0-rc`, not reopened: #405 stays closed, with a link to the new PR ([ticket 25](../big-update-try-2/issues/25-pr-22-polish-for-1.0.0.md), decided in [map ticket 11](../1.0-after-39/issues/11-pr-22-and-the-release-steps.md)). It also removes this folder, `1.0-open-issues/`, `1.0-after-39/` and `look-site/`. Then [the release steps](../release-1.0.0/issues/01-release-steps.md). PR 21 is no longer here: it is part of the stack, with the other skills.

## Out of scope

The "after" tickets ([sidecars 01](../sidecars/issues/01-warn-on-dead-fragment-links.md) and [02](../sidecars/issues/02-which-page-a-link-goes-to.md), kept after by [map ticket 05](../1.0-after-39/issues/05-sidecars-before-or-after.md); [file types 01](../file-types/issues/01-refuse-an-object-type-without-an-object-class.md); Simulink, [simulink 01](../simulink/issues/01-simulink-file-type.md) to [03](../simulink/issues/03-simulink-sidecar-docs-go-with-their-file.md), taken out again by [map ticket 07](../1.0-after-39/issues/07-simulink-in-1-0-0.md)), and the feature requests of the milestone "Parked, Wishlist": none of them joins 1.0.0 ([map ticket 03](../1.0-after-39/issues/03-wishlist-issues-for-1-0-0.md)).
