# 02: ` #` in a file name ends the value of a MyST option

Status: wontfix
Known issue: yes

From [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 11 (E71). Reproduced in PR 27 with Sphinx 9.1 and myst-parser 5.2, in a small project.

## What happens

In a Markdown page `:reference: /tools/a #b.m` gives the directive `/tools/a`: MyST reads the options as YAML, where a space and `#` start a comment. It warns `myst.directive_comments`, and matlabdomain warns `mat.directive`. `:reference: "/tools/a #b.m"` works.

## Why nothing is done here

YAML reads the value before the directive gets it. The entry `known-issue-page-markup-02` of `docs/reference/known-issues.rst` says what a user sees and what to write.
