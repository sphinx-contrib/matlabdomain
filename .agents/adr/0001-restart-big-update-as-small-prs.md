# Restart the 1.0 work as small PRs, with big-update as a reference

The 1.0 work on `big-update` (#373: about 400 commits, 63,000 added lines) is too large to review, and its modules are tangled: imports go in cycles, core modules import the command-line tools, and `.m` handling is spread through the core. We restart from `master` and land the work as a series of PRs into an upstream release-candidate branch, which merges into `master` once at the end. `big-update` stays untouched as the reference for behaviour, not as a base to port from: its behaviour is first pinned by characterization tests, specs are extracted from those, and each PR brings its tests over and makes them pass. A PR aims at about 400 lines of package code, because a reviewer can read that, with its spec and docs, in one short sitting, so it gets reviewed sooner. The target is soft and module boundaries come first: a PR never cuts a module in half to meet it. Tests and docs do not count against it, and docs go in the same PR as the code they describe. The first PR may be larger, because it lays the new foundation.

## Considered Options

- **Keep refactoring `big-update`.** Rejected: the tangles run through every module, and the result would still be one unreviewable PR.
- **PRs straight into `master`.** Rejected: the in-between states, some of them red for a stated reason, would block 0.x fix releases, and a maintainer asked for a release-candidate branch (#349).
