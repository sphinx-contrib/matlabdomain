# xx: PR xx: The README and the docs site, one whole, for four readers

**What to build:** `README.rst` and the docs site read as one whole, written for four readers. The maintainer finds the docs of 1.0-rc not as good as those of the branch `big-update`. Not settled yet: the ticket needs a grilling session (`/grill-with-docs`) before it is ready.

Blocked by: everything before it in the stack that changes what the docs describe: [Simulink](xx-simulink.md), [the skills together](xx-skills-together.md), [the argument sections](xx-argument-sections.md) and [the `arguments` blocks](xx-arguments-blocks.md).

Status: needs-triage

**Branch:** open; set with the number, when the tickets of the planning PR are put in order. The order of the stack and what holds for all of it are in [the spec](../spec.md).

## The four readers

In the maintainer's words, the docs serve users who are:

1. **Brand new.** Give them what they need to get started, make their path through the docs site short, and give them a "wow".
2. **New, but not brand new.** Let them get in and move on.
3. **Coming back for the next thing they need to know:** troubleshooting, and expanding what they do.
4. **Reading deeply,** because they want to know everything.

## What is known

- [Ticket 15](15-pr-37-docs-for-newcomers.md) (PR 37) brought five pages from `big-update`, renamed to the names and settings of 1.0.
- `README.rst` is 352 lines on `1.0-rc` and 82 on `big-update`.
- Pages on `big-update` with no page of the same kind on `1.0-rc` (a first list, not a judgement): `reference/cli.rst`, `reference/directives.rst`, `reference/templates.rst`, `reference/api-check-report.rst`, `getting-started/quickstart.rst`, `user-guide/migration.rst`, `user-guide/referencing.rst`, `user-guide/linking-projects.rst`, `developer-guide/contributing.rst`, `testing.rst`, `debugging.rst`.

## Decided before the grilling

- **The known issue `known-issue-sidecars-02`** ([map ticket 05](../../1.0-after-39/issues/05-sidecars-before-or-after.md)): an entry in `docs/reference/known-issues.rst` for a sidecar doc rendered on its API page and on a page a person wrote. Each object it describes by hand gives `mat.duplicate`, whose advice ("use :no-index: for one of them") cannot be followed: both places are one line of one file. What to do instead: render the sidecar doc only on its API page, or put `:no-index:` on the description and describe the object elsewhere. The same commit sets `Known issue: yes` on [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md).

## Open for the grilling

- [ ] What the maintainer finds better on `big-update`, page by page and in the README.
- [ ] Which page is each reader's way in, and the path from there; what the "wow" is.
- [ ] The structure of the site (sections, order, the front page), and what the README holds and leaves to the site.
- [ ] Whether the four readers get names in `GLOSSARY.md`.
- [ ] How to check the result: [ticket 360](https://github.com/sphinx-contrib/matlabdomain/issues/360) (reading the docs end to end) and `doc-rewrite-eval`.

## Comments

- 2026-12-30: from the maintainer, after reading the new docs.
