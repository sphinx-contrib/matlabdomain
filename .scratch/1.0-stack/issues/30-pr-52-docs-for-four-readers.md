# 30: PR 52: The README and the docs site, one whole, for four readers

**What to build:** `README.rst` and the docs site read as one whole, written for the four readers of [ADR 0009](../../../.agents/adr/0009-docs-for-four-readers.md), held to its rule: minimize context switching. The site takes the shape of the docs of the branch `big-update`, which the maintainer finds better, and the facts of `1.0-rc`, which are right. Grilled in [map ticket 08](../../1.0-after-39/issues/08-docs-for-four-readers.md) on 2027-01-01.

Blocked by: [the ground work of the docs](23-pr-45-docs-ground-work.md) (hover tips, snippets, live examples), and everything before it in the stack that changes what the docs describe: [the argument sections](26-pr-48-argument-sections.md), [the `arguments` blocks](27-pr-49-arguments-blocks.md) and the two skills, [`writing-help-text`](28-pr-50-writing-help-text.md) and [`migrating-from-0x`](29-pr-51-migrating-from-0x-skill.md).

In the stack it follows PR 51, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-52-docs-for-four-readers`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## Sources

- The comparison of the two branches, page by page: [map ticket 02](../../1.0-after-39/issues/02-docs-of-big-update-and-1-0-rc.md), findings on the branch `research/docs-of-big-update-and-1-0-rc`. `big-update` is `sphinx-contrib/big-update` at `cddfbbb4`.
- [ADR 0009](../../../.agents/adr/0009-docs-for-four-readers.md) and "Writing the docs" in `AGENTS.md`.

## The readers and their ways in

Each way in is named at the top of the front page, in plain words. Installation is a page the ways in link to, not a way in of its own.

| Reader         | Kind                              | Way in                                                                 | Path from there                                                       |
| -------------- | --------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------- |
| New user       | new to Sphinx                     | "New to Sphinx?": the Sphinx primer                                    | one path, about fifteen minutes, ending with their own code as a site |
|                | knows Sphinx, new to matlabdomain | "Know Sphinx?": the quickstart                                         | `scmd quickstart`, or by hand; then the task page they need           |
| Migrating user | from 0.x                          | "Using 0.x?": the migration page                                       | the `migrating-from-0x` skill, then the release notes                 |
| Returning user | comes to look up one thing        | the task pages in the sidebar, search, the FAQ, warnings, known issues | the reference pages                                                   |
| Contributor    | changes matlabdomain              | the developer guide                                                    | contributing                                                          |

**The "wow" of the new user,** in two places: on the front page, a live example (a short MATLAB function beside its rendered description), seen before anything is installed; at the end of the primer, their own code as a site, with API pages from `scmd apidoc`, links between objects and hover tips on the words they do not know.

## What to build

- **`big-update`'s shape, `1.0-rc`'s facts.** From `big-update`: a front page that leads somewhere (an example, the tools, the requirements, the ways in); live examples; a tutorial quickstart with a path by hand (`conf.py` and one `mat:autofunction`, with its rendered result); user-guide pages by task ("Documenting MATLAB code", "Names, references and links", "Linking between projects") in place of pages by mechanism; reference pages of the commands and of the directives; a migration page; hover tips. `big-update`'s facts are out of date (pins, paths without `/`, a removed setting, no `matlab_src_search_path`) and are not taken.
- **Nothing of `1.0-rc` is lost.** Its pages with no match on `big-update` (the search path, `scmd unlisted-folders`, stable addresses, large projects, publishing, `scmd skills`, "Where matlabdomain differs from MATLAB", known issues) each keep a place. Each page made by merging pages gets the lost-facts audit of `doc-rewrite-eval` (its step 5).
- **sphinx-autobuild, once.** `big-update`'s `builds.rst` has `sphinx-autobuild docs docs/_build/html --watch src …`. What comes over takes the command of `building.rst`'s "Rebuilding as you edit", from [the sphinx-autobuild ticket](24-pr-46-sphinx-autobuild-docs.md): `-M html docs docs/_build`, with `--watch` and the two `--ignore`s, no `-d` and no `--pre-build`. That section keeps a place, and says `scmd apidoc` runs first when the API pages must change ([map ticket 14](../../1.0-after-39/issues/14-sphinx-autobuild-with-m-and-b.md)).
- **Each fact written once.** A task page shows the options and configuration values its task uses, from a snippet that the reference page (`reference/cli.rst`, `reference/configuration.rst`) includes too.
- **The README,** about 80 lines, all 1.0: what the extension does; one picture or short example of the output; the install line; the commands of a first build; links (not paths) to the hosted site's primer, migration page and release notes. It keeps the CI badge, pointed at the status of `tests.yml` (it asks for `python-package.yml`, which no longer exists and gives 404), the Read the Docs badge (pointed at `stable`) and the Zenodo citation. It gives the requirements as `pyproject.toml` has them: Python 3.11 to 3.15 and Sphinx 8.0 or later, not "Python >= 3.10 and Sphinx >= 7.2.0". It drops the 0.x text, the online demo marked "highly outdated", and the list of users (Cantera, CoSMo MVPA, The Cobra Toolbox, RepLAB) until those projects run 1.0.
- **The developer guide,** for the contributor: contributing, testing and making a release, moved from `DEVELOPMENT.rst`, with which systems a PR tests; debugging and profiling, from `big-update`; architecture; the roadmap. `DEVELOPMENT.rst` stays at the root, a few lines that link to the hosted contributing page. `big-update`'s four spec and plan pages (MATLAB markup, the MATLAB help system) stay out.
- **The roadmap reads as "what could be, if you contribute":** possible projects for an interested contributor, each with its issue, not a list of what will be built. The GitHub milestone stays the list of record. (The maintainer, 2027-01-01.) The entries of [ready for file types](25-pr-47-ready-for-file-types.md), 8th, are carried over as they are: the new file types, with what is known of each and no GitHub issue ([map ticket 17](../../1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md)).
- **The known issue `known-issue-sidecars-02`** ([map ticket 05](../../1.0-after-39/issues/05-sidecars-before-or-after.md)): an entry in `docs/reference/known-issues.rst` for a sidecar doc rendered on its API page and on a page a person wrote. Each object it describes by hand gives `mat.duplicate`, whose advice ("use :no-index: for one of them") cannot be followed: both places are one line of one file. What to do instead: render the sidecar doc only on its API page, or put `:no-index:` on the description and describe the object elsewhere. The same commit sets `Known issue: yes` on [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md).

## How it is checked

- **`doc-rewrite-eval`** on `README.rst` and on the front page, each for the new user, with the page before this PR as the baseline.
- **[#360](https://github.com/sphinx-contrib/matlabdomain/issues/360), reading the docs end to end:** three reads of the built site by fresh subagents, one each as the new user (both ways in), the migrating user and the returning user, each following its path and writing down what is wrong, missing, unclear or inconsistent. Each finding is fixed in the PR or filed as a ticket. The examples are checked by building them (`test_the_docs_build_without_warnings`). The maintainer's own read is the fourth, and settles #360. The PR body says `Closes #360`; GitHub closes it only when `1.0-rc` merges into `master`, where the release steps list it too.

## Acceptance criteria

- [ ] The front page names the four ways in, and has a live example.
- [ ] The primer ends with the reader's own code as a site, with API pages, links and hover tips.
- [ ] The site's sections are those of `big-update` (Getting started, User guide, Reference, Developer guide, Changes), with every page of `1.0-rc` kept or merged, and a lost-facts audit for each merged page with nothing lost.
- [ ] Each option and configuration value a task page uses comes from a snippet that its reference page includes too.
- [ ] `README.rst` as above, its CI badge on `tests.yml` and its requirements those of `pyproject.toml`; `DEVELOPMENT.rst` is a pointer, and the contributing page says which systems a PR tests; the roadmap reads as possible projects.
- [ ] `known-issue-sidecars-02` is on the known issues page, and sidecars 02 has `Known issue: yes`.
- [ ] `doc-rewrite-eval` results for the README and the front page are in the PR description.
- [ ] Three subagent reads for #360, each finding fixed or filed; the maintainer's read.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.

## Comments

- 2026-12-30: from the maintainer, after reading the new docs: they are not as good as those of `big-update`.
- 2027-01-01: grilled in [map ticket 08](../../1.0-after-39/issues/08-docs-for-four-readers.md); `needs-triage` to `ready-for-agent`.
- 2027-01-01: from [map ticket 11](../../1.0-after-39/issues/11-pr-22-and-the-release-steps.md): three boxes of PR 22 moved here, since this PR rewrites those files: the badge, the requirements in the README, and which systems a PR tests. PR 22 only checks the README and the front page afterwards. #360 is no longer a release step of its own.
