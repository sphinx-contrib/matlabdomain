# 04: A Markdown link that starts with `/` can become a download

Status: wontfix
Known issue: yes

From [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 11 (E71). Reproduced in PR 27 with Sphinx 9.2 and myst-parser 5.2, in a small project.

## What happens

`[x](/tools/f.m)` links to the function `/tools/f.m`, unless the Sphinx source folder has a file `tools/f.m`: then MyST makes a download link of that file, without a warning. `[x](#/tools/f.m)` always asks for the object.

## Why nothing is done here

MyST looks for a file of the source folder before it asks a domain, as for every link of a page. The entry `known-issue-page-markup-04` of `docs/reference/known-issues.rst` says what a user sees and what to write.
