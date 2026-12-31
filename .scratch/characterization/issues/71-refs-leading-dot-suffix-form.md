# A reference with a leading dot resolves by name suffix

Status: done
Scenarios: CH-REFS-02

A change the maintainer decided on 2026-12-14, while reviewing PR 1 (question Q8.2 of the PR 1 director log). It is for PR 4 (`domain`), where roles read their text.

## What happens

A role text with a leading dot that does not start `./` or `../` and is not `.` alone, such as ``:mat:func:`.area` ``, is a **suffix lookup**:

- it looks for `area` near the context first (the current class, the current folder and namespace, a top-level `area`);
- then it looks for any object whose MATLAB name ends in `.area`.

0.x and `big-update` both do this, copied from Sphinx's Python domain (`refspecific`, `find_obj` search mode 1). CH-REFS-02 pins it: "leading dot" links `geom.Circle.area`.

In 1.0 it is `resolution`'s `Context.by_suffix` (step 5 of `resolve`) and the `.area` row of the text table in `domain.md`.

## Why it is wrong

1.0's references are path references, and `./area.m` already means "relative to the current folder" (CHF-09). A leading dot that instead means "any name that ends in this" is fuzzy and easily read as `./`. The maintainer considers it a reST error.

## What to do

- A role text with a leading dot that is not `./`, `../` or `.` resolves to nothing. It gives a warning with advice, for example: `'.area' is no reference: a leading dot is not supported; write './area.m' for a file of the current folder, or the MATLAB name.` The spec settles the exact wording and subtype.
- Remove `Context.by_suffix` and step 5 from `resolution` (spec, code and tests), with the leading-dot handling in `Ambiguous.text`. Remove the `.area` row and the "dot of the suffix form" from `domain.md`. Update the architecture page's `Context(...)` line.
- CH-REFS-02's leading-dot case changes with this issue.
- `CHANGES.rst` lists it as a breaking change against 0.x.

## Comments

- 2026-12-14: Decided by the maintainer: a leading dot is an error with advice; the change lands in PR 4.

- 2026-12-30: set to `done`. PR 4 of big-update-try-2 (#386) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/05-pr-04-domain.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
