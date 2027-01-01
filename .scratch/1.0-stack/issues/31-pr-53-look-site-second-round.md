# 31: PR 53: A site to look at, second round

**What to build:** [the first round's](18-pr-40-look-site-first-round.md) look site again, at the end of the stack. It is the same project and the same pages in `test_slow/look-site/`, brought up to date with what the PRs after the first round added, built with `1.0-rc` as it stands after [the docs for four readers](30-pr-52-docs-for-four-readers.md) and served with `sphinx-autobuild`. The maintainer browses it as he did the first time. What the look finds is filed as tickets before the PR merges. It is the last ticket after PR 39. Grilled in [map ticket 10](../../1.0-after-39/issues/10-testing-on-real-projects.md) on 2027-01-01. Until then this ticket was "Testing on real projects, second round". No real project is in it.

Blocked by: every ticket before it in the stack. It comes after the docs ticket.

In the stack it follows PR 52, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-53-look-site-second-round`, cut from `1.0-rc` after the docs ticket's PR has merged. One stack PR holds the new and changed pages, the notes of the look and the tickets it files. It merges after the look.

## What is known

- The first round's site, its README and its command are on `1.0-rc` once the first round's PR has merged. This round changes them; it does not start another site.
- The first round took its list of features from the 1.0.0 section of `docs/CHANGES.rst` after PR 39. The PRs after it add their own lines there: the argument sections, the `arguments` blocks with `scmd argument-sections`, the two folders of `scmd apidoc`, and others.

## What changes

- **New pages:** one page per feature added to the 1.0.0 section of `docs/CHANGES.rst` since the first round, and examples for the fixes added since then that change what a page shows. This ticket writes them all; the PRs in between add no look-site page.
- **`scmd argument-sections`:** its page shows help text before and after the command, then the rendered result.
- **Changed pages:** a first-round page whose output a later PR changed is brought up to date, so that its example still shows what it set out to show.
- **Not covered:** a feature that shows nothing on a page is left out. The three skills keep the trials of their own PRs (the migration trial on `bids-matlab`'s `main`, in [`migrating-from-0x`](29-pr-51-migrating-from-0x-skill.md)). The docs are read end to end in release step #360.
- The build, the serving and the rules for warnings are the first round's: the command of `test_slow/look-site/README.md`, `--nitpicky --keep-going`, no `--fail-on-warning`, the working tree of this ticket's branch.
- `.scratch/look-site/`: a section for the second round in the notes of the look.

## The look

As in the first round. The agent brings the pages up to date and serves the site. The maintainer browses it, and the agent writes down what he says. Each problem becomes a `needs-triage` ticket in the topic folder it belongs to, linked from the notes. A problem that no design described names the spec it falls outside. A stale page after a `.m` change goes to [the sphinx-autobuild ticket](24-pr-46-sphinx-autobuild-docs.md) or to the incremental build. A problem of [sidecars 01](../../sidecars/issues/01-warn-on-dead-fragment-links.md) or [02](../../sidecars/issues/02-which-page-a-link-goes-to.md) names that ticket.

The look runs on Linux only.

## Acceptance criteria

- [ ] `test_slow/look-site/` serves with the command of its README, on the branch cut after the docs ticket's PR.
- [ ] Each feature added to the 1.0.0 section of `docs/CHANGES.rst` since the first round that shows on a page has a page. Each fix added since then that changes what a page shows has an example that names its issue.
- [ ] The page of `scmd argument-sections` shows help text before and after the command.
- [ ] Every first-round page still shows what it set out to show.
- [ ] Every warning of the build is a filed finding, or is shown on purpose by the page it comes from.
- [ ] The maintainer has looked. His words are in the second-round section of `.scratch/look-site/`, and each problem is a `needs-triage` ticket linked from there.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] When this PR merges, the stack is done and PR 22 is rebuilt as a new PR ([ticket 25 of the series](../../big-update-try-2/issues/25-pr-22-polish-for-1.0.0.md)): every other ticket of this folder is `done`.

## Comments

- 2026-12-30: from the maintainer: test all of this on real projects.
- 2026-12-31: from the maintainer: testing on real projects happens twice; this is the second round, at the end. The first is [its own ticket](18-pr-40-look-site-first-round.md), first after PR 39.
- 2027-01-01: from the maintainer, in map ticket 10: "This should cover the same project as the previous ticket. It's just run later." The real projects, and #357, stay with the release steps.
- 2027-01-01: numbered 31, PR 53, by the planning PR #441; the last ticket of the stack, so the criterion that the stack is done moved here from ticket 17.
