# 05: `:any:` makes two spaces in a file name one

Status: wontfix
Known issue: yes

From [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 11 (E71). Reproduced in PR 27 with Sphinx 9.2 and myst-parser 5.2, in a small project.

## What happens

`` :any:`/tools/two  sp.m` `` looks for `/tools/two sp.m`, and under `-n` warns `ref.any` with that text. `` :mat:obj:`/tools/two  sp.m` `` links.

## Why nothing is done here

The role is Sphinx's own; its `XRefRole` squeezes white space in the target. The roles of this domain do not. The entry `known-issue-page-markup-05` of `docs/reference/known-issues.rst` says what a user sees and what to write.
