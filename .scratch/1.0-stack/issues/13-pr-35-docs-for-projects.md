# 13: PR 35: Docs for projects: large ones, publishing, the roadmap, making a release

**What to build:** The author of a project with thousands of files finds out why its HTML build gets slow, and which layout and theme keep it fast. An author who has built a site finds out how to publish it. A roadmap page says what may come after 1.0, and a maintainer finds the steps of a release in `DEVELOPMENT.rst`.

Blocked by: 01 (PR 23): the release steps describe the pre-release; 09 (PR 31): every number is measured on its pages; 12 (PR 34): the pages name what the quickstart writes and its Windows commands.

In the stack it follows PR 34, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-35-docs-for-projects`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E76 (L1), E77 (L2), E78 (L3), E79 (L5). It takes over tickets [23](../../big-update-try-2/issues/23-docs-large-projects.md) and [24](../../big-update-try-2/issues/24-docs-publishing-a-site.md) of `big-update-try-2`, whose criteria are below; both become `done` with this PR.

**Modules and their specs:** none. It is documentation and no code.

**Large projects.** The page recommends, in this order: leave `matlab_apidoc_separate` off, since one page for each file is what makes a build slow, not the number of files; where it is needed, shibuya with a collapsed tree and not furo; for several thousand pages the layout of the Python standard library's documentation, with no site tree in the sidebar. It names `matlab_apidoc_group = "folder"` as an option when most files are in the global namespace. The quickstart goes on suggesting `namespace`.

The cause: a theme that renders the site tree on every page makes the build grow with pages × entries. The study of 2026-12-13 ([notes](../../big-update-try-2/notes/navigation-build-time.md)) and [the checks of large projects](../../1.0-open-issues/sources/large-projects-checks.md) say what to measure. Their numbers are from synthetic pages and from an imitation of the nested pages, and do not go on the page.

**Publishing.** The facts and their sources are in [notes](../../big-update-try-2/notes/build-commands-and-publishing.md). Two were not verified: whether `scmd` is found in Read the Docs' `pre_build` with uv, and whether GitHub Pages runs Jekyll for a site that a workflow deploys.

**The roadmap** goes in the developer guide and is short. It points to the GitHub milestone "Parked, Wishlist" and says that the milestone is right where the two differ. It highlights Simulink (#409); MATLAB markup as the format of help text (#140), which someone else will likely need to build; and the `scmd` command that writes the comments of `arguments` blocks into the help text (#265). The old page of `big-update`, `docs/developer-guide/roadmap.rst`, speaks of a "file-type registry", which is gone from the design, and of a builder for `arguments` blocks.

**Making a release** is a section of `DEVELOPMENT.rst`, from the release steps in the closed GitHub issue #353 and [the release steps](../../release-1.0.0/issues/01-release-steps.md): the release candidate first, the bypass that the tag ruleset needs for each tag, the approval of the `pypi` deployment, and who owns what (PyPI, Read the Docs, Zenodo).

**Characterization snapshots that change:** none.

**Decisions it rests on:** [ticket 18](../../1.0-open-issues/issues/18-large-projects.md), point 3 (L1); [ticket 10](../../1.0-open-issues/issues/10-rows-l-m-and-n.md) (L2, L3, L5).

**Acceptance criteria:**

Large projects:

- [ ] The page states the cause: a theme that renders the site tree on every page, together with a wide toctree, makes the build grow with pages × entries, and the HTML folder with it.
- [ ] It documents the problem with furo: furo renders the whole tree on every page and has no option against it. The page gives measured times.
- [ ] It recommends the layout of the Python standard library's documentation for a large site: no site tree in the sidebar (`html_sidebars` with the page's own contents and previous and next), the tree in page bodies in narrow, nested toctrees, and the indexes, search and the line of parent links to move around.
- [ ] It says which themes were measured as near linear and with which settings, what `toc_object_entries = False` costs and saves, that `matlab_apidoc_separate` multiplies the pages, and that a theme's depth options do not make a build faster.
- [ ] It says how to reach a page in a namespace six or seven deep: through the MATLAB Folder Index, which the root page links to.
- [ ] It gives advice for a level that is wide, since no page groups it.
- [ ] Every number is measured on pages that `scmd apidoc` of PR 31 wrote, `toc_object_entries` included. The project, the versions and the commands are in the PR, so the numbers can be measured again.
- [ ] The quickstart page and the apidoc page point to it.

Publishing a site:

- [ ] The page gives the commands for GitHub Pages: `make html`, then `ghp-import -n -p -f docs/_build/html`, with the Windows form of the first. It says what `-n` is for: without `.nojekyll`, GitHub leaves out `_static` and every other folder that starts with `_`.
- [ ] It says that only the HTML folder is published and never the doctrees, and that `ghp-import` publishes a `.doctrees` folder when one is inside the HTML folder.
- [ ] It gives a `.readthedocs.yaml` for a project that installs its docs group with uv, and the `pre_build` line that runs `scmd apidoc` when the API pages are generated and not committed.
- [ ] It says what a MATLAB project does not need: MATLAB, and a checkout of its submodules.
- [ ] The two facts that were not verified are checked first, or left out.
- [ ] The apidoc page's Read the Docs snippet and the words on GitHub Pages in `directives-and-roles.rst` point to this page. The skill `setting-up-a-project` may link to it where it speaks of publishing.
- [ ] `scmd quickstart` still writes no CI file and no `.readthedocs.yaml`. `tests/test_build_commands.py` reads the page's commands.

The roadmap and the release:

- [ ] `docs/developer-guide/roadmap.rst` says what is above and no more, and is in `docs/index.rst`.
- [ ] A maintainer who has never made a release can follow "Making a release" from the version to the published docs, a release candidate included.
- [ ] Tickets 23 and 24 are `Status: done`, with a line that links this PR.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-29: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/429.
- 2026-12-28: branch `1.0-pr-35-docs-for-projects`, from PR 34. The lessons of the review of PR 33 are added to `lessons.md`; PR 34 had no review yet.
- 2026-12-28, built. What came out differently than the ticket says, for the maintainer to check:
  - `toc_object_entries = False` saved nothing measurable on the API pages (furo on mtex, 1,504 pages: 369 s on, 375 s off): only a class has a contents entry there. The page says so, where the study of 2026-12-13 had about half.
  - A theme's depth option made the build faster, not linear: shibuya without the collapse, `toctree_maxdepth` 2, took 1,012 s for 3,872 pages, and its defaults were not done in 30 minutes; collapsed, 68 s. The page says "somewhat faster" and that the growth stays, not that it makes no difference.
  - This branch has no Read the Docs snippet in `apidoc.rst` and no words on GitHub Pages in `directives-and-roles.rst`, so those pointers went to the sentence of `apidoc.rst` on pipelines and to the `404.html` paragraph of `stable-addresses.rst`.
  - Not verified, so left out: whether GitHub Pages runs Jekyll for a site that a workflow deploys; the page gives only the branch. Checked on Read the Docs, so on the page: with the package's own `readthedocs.yml`, a `pre_build` step finds `scmd` on `PATH`, in the folder of `$READTHEDOCS_VIRTUALENV_PATH` (build 37013326 of PR 429, commit `2d403ad8`, reverted in the next commit).
  - The `.readthedocs.yaml` is the form of the package's own `readthedocs.yml` (uv through `asdf` in `create_environment`), which runs on every PR, not the `python.install` form `method: uv` of the notes, which nothing here has run.
  - "Making a release": `doi` in `CITATION.bib` is the concept DOI of the Zenodo record, which stays; the release steps say the DOI changes before the tag. Read the Docs builds `latest` and `stable` and no version for each tag (its API, 2026-12-28).
- 2026-12-26: the page on large projects also names full descriptions of inherited members (`matlab_inherited_members = True`) as a cost, and the inherited list as the form for a large project. The numbers of [the design of inherited members](../../inherited-members/spec.md) are from prototypes; the page has numbers measured on the finished code.
