# 01: A comma in a file name splits `:members:`

Status: wontfix
Known issue: yes

From [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 11 (E71). Reproduced in PR 27 with Sphinx 9.2 and myst-parser 5.2, in a small project.

## What happens

For the file `/tools/x,y.m`, `:members: x,y.m` names `x` and `y.m`, and each warns `mat.not_found`. `:exclude-members: x,y.m` leaves neither out. Sphinx's autodoc options split a list at every comma, and have no way to write one in an item.

## Why nothing is done here

The options read as they do in Sphinx's autodoc; a quoting rule of its own was left out with the quoted references. MATLAB cannot call such a file, so no listing shows it unless it is named. The entry `known-issue-page-markup-01` of `docs/reference/known-issues.rst` says what a user sees and what to write.
