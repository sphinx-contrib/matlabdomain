# 03: `%XX` and `*` in a file name in a Markdown link

Status: wontfix
Known issue: yes

From [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 11 (E71). Reproduced in PR 27 with Sphinx 9.2 and myst-parser 5.2, in a small project.

## What happens

MyST decodes a link's target first, so `[x](#/tools/a%20b.m)` names `/tools/a b.m`, also when the file `/tools/a%20b.m` exists. In `inv:lib#/tools/st*r.m` a `*` is a wildcard and matches every name of that form. The role `` {mat:func}`/tools/a%20b.m` `` works.

## Why nothing is done here

MyST changes the target before any domain sees it. The entry `known-issue-page-markup-03` of `docs/reference/known-issues.rst` says what a user sees and what to write.
