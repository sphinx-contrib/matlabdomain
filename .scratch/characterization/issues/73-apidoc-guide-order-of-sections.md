# The guide gives one order of the sections of an API page, and folder grouping has another

Status: done

Found by the agent review of PR 423 (user pass, round 1, under "Not from this PR"). It is older than that PR.

## What happens

`docs/user-guide/apidoc.rst` says: "In both groupings a page lists its files in sections, by object type: Functions, Classes, Scripts and Apps." That is the order of namespace grouping. With `matlab_apidoc_group = "folder"` a page has Classes, Functions, Scripts, Apps.

## Why it is wrong

The code does what its spec says ("Sections" in `sphinxcontrib/matlab/apidoc/pages.md`): on a folder page the object types that are classes come first. Only the guide is wrong.

## What to do

Say both orders in that paragraph of the guide. The code, its spec and the snapshots stay.

## Comments

- 2026-12-30: pulled into the stack by the maintainer: [the ticket of the loose ends of `scmd apidoc`](../../1.0-stack/issues/20-pr-42-apidoc-loose-ends.md).
- 2027-01-01: fixed in PR 42, [#446](https://github.com/sphinx-contrib/matlabdomain/pull/446): `apidoc.rst` gives the order of the sections of a namespace page and of a folder page, and where the sidecar docs go. The code, its spec and the snapshots stay.
