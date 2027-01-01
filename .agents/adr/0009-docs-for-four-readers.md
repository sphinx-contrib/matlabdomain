# The docs are written for four readers, with as little context switching as we can

The README and the docs site are written for four readers, each with one way in, named at the top of the front page. Every page is written for one of them, and every page is held to one rule: **minimize context switching.** A reader who has to leave a page to understand it, and then come back, pays a cost in focus; a page should give its reader what the task needs where they are. Decided by the maintainer on 2027-01-01, in [the grilling of the docs](../../.scratch/1.0-after-39/issues/08-docs-for-four-readers.md).

## The readers

| Reader             | Kind                              | Way in                                |
| ------------------ | --------------------------------- | ------------------------------------- |
| **New user**       | new to Sphinx                     | the Sphinx primer                     |
|                    | knows Sphinx, new to matlabdomain | the quickstart                        |
| **Migrating user** | from 0.x                          | the migration page                    |
| **Returning user** | comes to look up one thing        | the task pages, search, the reference |
| **Contributor**    | changes matlabdomain itself       | the developer guide                   |

- The migrating user is not a kind of new user: they know Sphinx and the extension, but what they know of 0.x is now wrong. The migration page names the `migrating-from-0x` skill, which does the work.
- The returning user is defined by the need, not by skill: they come for one thing and leave.
- **Not a reader we write for:** someone who reads the whole site. No page is written for them alone; they read the reference pages and "Where matlabdomain differs from MATLAB", which exist for the returning user. A reader nobody writes for costs nothing to leave out, and effective docs leave something out.
- "Contributor", not "developer": the users are MATLAB developers. The section is still called "Developer guide", as on most Sphinx extension sites.

## What the rule asks of a page

- **Hover tips** on glossary terms (`docs/_ext/glossary_tips`): a reader who does not know a word reads its definition where they are, instead of opening the glossary.
- **Live examples:** the source of an example beside its rendered result, on the same page.
- **Each fact written once,** as a snippet that every page needing it includes: a task page shows the options and configuration values its task uses, and the reference page shows them all, from the same text.
- **One way in per reader:** the ways in are specific pages (the primer, the quickstart, the migration page), so a reader added later adds a page, not a copy of the site.

## Considered Options

- **One path for everyone,** from Installation through the primer. Rejected: it makes the reader who knows Sphinx, and the one coming from 0.x, read what they do not need.
- **Five readers, with one reading deeply.** Rejected, as above.
- **The readers as `GLOSSARY.md` terms.** Rejected: the glossary holds the words of the code and its names, and no user-facing page calls a person "the returning user".
- **Reference pages only for the options and values** (as on `big-update`). Rejected: a task page would send its reader away. **Each task page writing its own** (as on `1.0-rc` before this) was rejected too: the copies drift. A snippet included in both is the way between.
