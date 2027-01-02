# 18: PR 40: A site to look at, first round

**What to build:** a small MATLAB project and about 30 pages in `test_slow/look-site/`, built with `1.0-rc` as it stands after PR 39 and served on this machine with `sphinx-autobuild`, so the maintainer can browse what the extension produces. He looks for four things: what the auto directives render, the new features, the bug fixes, and whatever does not fit but no design described. What the look finds is filed as tickets before the PR merges. It comes before any other ticket after PR 39. Grilled in [map ticket 13](../../1.0-after-39/issues/13-testing-on-real-projects-first-round.md) on 2027-01-01. Until then this ticket was "Testing on real projects, first round". Real projects were dropped from this round as too much for a look. [The second round](31-pr-53-look-site-second-round.md) builds this site again at the end of the stack.

Blocked by: nothing. It is the first ticket after PR 39.

Status: done

**Branch:** `1.0-pr-40-look-site-first-round`, cut from `1.0-rc` at `cbe6a7cf` (the merge of PR 39). One stack PR holds the project, its pages, the notes of the look and the tickets it files. It merges after the look.

## What is known

- `1.0-rc`'s own docs set no `matlab_*` value, so no site shows rendered MATLAB objects today. The docs' sample project, `docs/src/`, comes with [the ground work of the docs](23-pr-45-docs-ground-work.md). It teaches, so it stays small. The look site needs coverage instead, so it is a project of its own. It may borrow files from `docs/src/` on `big-update` and from the fixtures in `tests/characterization/projects/`.
- The characterization fixtures are 55 small projects, each for one behavior. Their snapshots are text, not a site to browse.
- `sphinx-autobuild` is in the `dev` dependency group already.
- The 1.0.0 section of `docs/CHANGES.rst` lists what is new and what changed since 0.x.

## What changes

- `test_slow/look-site/`: a Sphinx source folder with its own `conf.py`, its MATLAB project below it and its pages. It is not part of the package, and no test builds it.
- The pages, about 30 at most:
  - **Auto directives:** one page per object type. Each shows its auto directive with its options.
  - **Roles:** one page for the `mat` roles. They will be used rarely, so one page is enough.
  - **New features:** one page per new feature in the 1.0.0 section of `docs/CHANGES.rst`.
  - **Bug fixes:** one page of fixes that change what a page shows, grouped by area. Each example names its issue and says in one line what 0.x did. There is no 0.x build.
  - More pages than these wait for the maintainer's first look.
- Each example is a live example: the MATLAB file and the reST of the directive with `literalinclude`, then the rendered result.
- `test_slow/look-site/README.md`: what the site is for, and the one command that serves it, run from `matlabdomain/`:

  ```bash
  uv run sphinx-autobuild -M html test_slow/look-site test_slow/look-site/_build --nitpicky --keep-going
  ```

  `-M html` comes first, as in `docs/Makefile`. `_build` is already ignored by git. The site serves the working tree, so an example edited during the look is rebuilt at once.

- The build is not run with `--fail-on-warning`. Each warning is either a finding, or an example that warns on purpose, which its page says.
- `.scratch/look-site/`: a notes file of the look, with what the maintainer says about each page, written by the agent.

## The look

The agent writes the project and the pages and serves the site. The maintainer browses it, and the agent writes down what he says. Each problem becomes a `needs-triage` ticket in the topic folder it belongs to, linked from the notes.

- A problem that does not fit and that no design described names the spec it falls outside.
- A page that stays stale after its `.m` file changes is a finding. It goes to [the sphinx-autobuild ticket](24-pr-46-sphinx-autobuild-docs.md) or to the incremental build, whichever is at fault.
- A problem of [sidecars 01](../../sidecars/issues/01-warn-on-dead-fragment-links.md) or [02](../../sidecars/issues/02-which-page-a-link-goes-to.md) names that ticket. A finding here is the one way either comes back before 1.0.0.

The look runs on Linux, in both rounds.

## Acceptance criteria

- [ ] `test_slow/look-site/` serves with the command of its README, on the branch cut at `cbe6a7cf`.
- [ ] Every auto directive has an example on the page of each object type it takes, with its options.
- [ ] Each new feature of the 1.0.0 section of `docs/CHANGES.rst` has a page. Each fix that changes what a page shows has an example that names its issue.
- [ ] Each example shows its source before its result.
- [ ] Every warning of the build is a filed finding, or is shown on purpose by the page it comes from.
- [ ] The maintainer has looked. His words are in `.scratch/look-site/`, and each problem is a `needs-triage` ticket linked from there.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.

## Comments

- 2026-12-31: from the maintainer: testing on real projects happens twice, first as the first ticket after PR 39 and again at the end, so he can see the sites that are created and get a sense of them.
- 2027-01-01: from the maintainer, in map ticket 13: "I need to get my eyes on what this project produces. i.e. browse through a small site that represents the output. While projects are helpful, I think its overkill." He asked for sphinx-autobuild rather than a copy of `update-gh-pages.sh`.
- 2027-01-01: branch `1.0-pr-40-look-site-first-round`, from `1.0-rc` at `4ddaa1e7`, which has `cbe6a7cf` and after it only the planning PRs #441 and #443. PR 39 (#440) merged, and ticket 17 is done already. The lessons of the review of PR 39 are added to `lessons.md`.
- 2027-01-01: done. PR 40 merged as [#444](https://github.com/sphinx-contrib/matlabdomain/pull/444).
