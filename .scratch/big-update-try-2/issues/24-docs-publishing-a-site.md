# 24: Docs: publishing a site

**What to build:** A page of the user guide that says how to publish the HTML of a project: on GitHub Pages from the branch `gh-pages` with `ghp-import`, and on Read the Docs. It is a note for the documentation and no code. It is written in the stack of `.scratch/1.0-stack/`, before 1.0.0 (decided on 2026-12-23).

Blocked by: 15 (PR 14), 20 (PR 19): the page names `scmd apidoc` and the make files the quickstart writes.

Status: done

**Modules and their specs:** none.

**Estimated package lines:** 0.

**Characterization scenarios it brings over and makes pass:** none.

**Acceptance criteria:**

- [ ] The page gives the commands for GitHub Pages: `make html`, then `ghp-import -n -p -f docs/_build/html`. It says what `-n` is for: without `.nojekyll`, GitHub leaves out `_static` and every other folder that starts with `_`.
- [ ] It says that only the HTML folder is published and never the doctrees, and that `ghp-import` publishes a `.doctrees` folder when one is inside the HTML folder (the spec's "Build commands").
- [ ] It gives a `.readthedocs.yaml` for a project that installs its docs group with uv, and the `pre_build` line that runs `scmd apidoc` when the API pages are generated and not committed.
- [ ] It says what a MATLAB project does not need: MATLAB, and a checkout of its submodules.
- [ ] The points the notes list as not verified are checked first, or left out: whether `scmd` is found in Read the Docs' `pre_build` with uv, and whether GitHub Pages runs Jekyll for a site that a workflow deploys.
- [ ] The apidoc page's Read the Docs snippet and the words on GitHub Pages in `directives-and-roles.rst` point to this page. The skill `setting-up-a-project` may link to it where it speaks of publishing.
- [ ] `scmd quickstart` still writes no CI file and no `.readthedocs.yaml`.
- [ ] The docs build strictly.

**Notes:**

- The facts and their sources are in [notes/build-commands-and-publishing.md](../notes/build-commands-and-publishing.md).
- Asked for by the maintainer on 2026-12-13, as an issue that can be done later. It is outside the series PR 0 to PR 21 and brings no scenario.

## Comments

- 2026-12-28: done in PR 35 of the stack, https://github.com/sphinx-contrib/matlabdomain/pull/429.
