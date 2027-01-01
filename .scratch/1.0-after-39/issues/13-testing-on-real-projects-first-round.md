# 13: Testing on real projects, first round

Type: grilling
Status: resolved
Blocked by: none

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the first round of testing on real projects](../../1.0-stack/issues/18-pr-40-look-site-first-round.md) do? Which projects, set up by hand since the skills are not on `1.0-rc` yet; how the maintainer sees the sites (served on this machine, or published); what is written down from a look and where the findings go; whether the sites come before the docs grilling (08), so that it can use them; on Linux, on the Windows machine with MATLAB, or both.

If a site shows a problem of [sidecars 01 or 02](05-sidecars-before-or-after.md), this grilling may bring that ticket before 1.0.0; it is the only way back in.

## Sources

- [The second round](10-testing-on-real-projects.md), which builds on this one.
- `update-gh-pages.sh` in the workspace (`--serve`); `test_slow/repos/`; [the release steps](../../release-1.0.0/issues/01-release-steps.md) (#357).

## Comments

- 2027-01-01, a fact for this grilling, from [ticket 09](09-the-three-skills-together.md): `setting-up-a-project` is on `1.0-rc` already (with its napoleon steps, until the argument sections); only `writing-help-text` and `migrating-from-0x` are not. The stack ticket says "the skills are not on `1.0-rc` yet".

## Answer

Resolved with the maintainer on 2027-01-01. The ticket is now [a site to look at, first round](../../1.0-stack/issues/18-pr-40-look-site-first-round.md), still first after PR 39. The maintainer wants to see what the extension produces, and real projects are too much for that.

- **What it is:** a small MATLAB project and about 30 pages in `test_slow/look-site/`, kept in the repo. It is its own project, not the docs' sample `docs/src/`, which teaches and stays small. It is not the characterization fixtures either, which are too scattered to browse.
- **What the maintainer checks:** what the auto directives render, the new features, the bug fixes, and whatever does not fit but no design described. The `mat` roles will be used rarely, so they get one page.
- **The pages:**
  - one page per object type, with its auto directive and options;
  - one page for the roles;
  - one page per new feature in the 1.0.0 section of `docs/CHANGES.rst`;
  - one page of the fixes that change what a page shows, each naming its issue and what 0.x did. There is no 0.x build.
  - Each example shows its source first, then the result.
- **Serving:** `sphinx-autobuild` with `-M html` first, `--nitpicky --keep-going`, and no `--fail-on-warning`. It serves the working tree of a branch cut from `1.0-rc` at `cbe6a7cf`. There is no script and no worktree, unlike `update-gh-pages.sh`. No test builds the site.
- **Findings:**
  - Every warning is either a finding or shown on purpose by its page.
  - The agent builds and serves the site. The maintainer looks, and the agent writes his words into `.scratch/look-site/`.
  - Each problem is a `needs-triage` ticket in its topic folder. One that no design described names the spec it falls outside.
  - A stale page after a `.m` change goes to the sphinx-autobuild ticket or to the incremental build.
  - A problem of sidecars 01 or 02 is still their one way back before 1.0.0.
- **The PR and the machine:** one stack PR, holding the project, the notes and the filed tickets, merged after the look. It runs on Linux only.
- **Real projects:** all of them move to [the second round](10-testing-on-real-projects.md), which starts from this site. The first-round facts found for them are kept here for that grilling:
  - bids-matlab, bidspm and spm_2_bids each have a `matlabdomain-1.0` branch of 2026-11-11, pinned to `big-update` at `0270cc88`, from before the search path was required. Their `main` branches are on 0.x.
  - regularizeNd is only in `test_slow/repos/`.
  - `setting-up-a-project` is on `1.0-rc`.

No new term: "look site" names a tool of the maintainer's, not something in the domain. No ADR: this can be undone.
