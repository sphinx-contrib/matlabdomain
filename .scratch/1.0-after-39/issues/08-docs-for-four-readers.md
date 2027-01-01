# 08: The README and the docs site for four readers

Type: grilling
Status: resolved
Blocked by: 02, 03

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What does [the docs ticket](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md) build, starting from the comparison of [ticket 02](02-docs-of-big-update-and-1-0-rc.md)? What makes `big-update`'s docs better, in the maintainer's view; for each of the four readers (brand new, new but not brand new, coming back, reading deeply) the page they enter by and the path from there, and the "wow" for the brand-new reader; the structure of the site and what the README holds; whether the readers get names in `GLOSSARY.md`; and how the result is checked (#360, `doc-rewrite-eval`). A wishlist issue that joins 1.0.0 ([ticket 03](03-wishlist-issues-for-1-0-0.md)) may add a page.

## Sources

- [Ticket 02](02-docs-of-big-update-and-1-0-rc.md); `.agents/skills/doc-rewrite-eval/SKILL.md`.

## Answer

Decided by the maintainer on 2027-01-01, in a grilling. The decisions are written into [the docs ticket](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md), now `ready-for-agent`; a new ticket, [the ground work of the docs](../../1.0-stack/issues/23-pr-45-docs-ground-work.md), is 6th in the draft order of [spec.md](../../1.0-stack/spec.md), and the docs ticket moves to 10th. The why is [ADR 0009](../../../.agents/adr/0009-docs-for-four-readers.md); how to write a page by it is "Writing the docs" in `AGENTS.md`.

- **What is better on `big-update`:** all of it: a front page that leads somewhere, live examples, a tutorial quickstart with a path by hand, pages by task, reference pages of the commands and the directives, a migration page, a short README all about 1.0, and hover tips on glossary terms. The docs PR takes `big-update`'s shape and `1.0-rc`'s facts, with a lost-facts audit on each merged page.
- **The rule:** minimize context switching. The maintainer: "They hover, read the tip, and then keep moving." A task page shows the options and values its task uses, each written once as a snippet that the reference page includes too.
- **Four readers, not the five of the question:** the **new user** (new to Sphinx, by the primer; or knowing Sphinx, by the quickstart), the **migrating user** (from 0.x, by the migration page), the **returning user** (one thing to look up), the **contributor** (the developer guide). Reading the whole site is dropped as a reader to write for: "Effective usually leaves something out because it's focused." "Contributor", because the users are MATLAB developers; the caption stays "Developer guide".
- **One way in per reader,** named at the top of the front page; Installation is linked from the ways in. The ways in are specific pages, so a reader adds a page, not a multiplier.
- **The wow:** a live example on the front page, and the new user's own code as a site at the end of the primer.
- **The README:** about 80 lines, all 1.0, with links to the hosted site; the CI, Read the Docs (`stable`) and Zenodo badges stay; the 0.x text, the old demo and the list of users go.
- **The developer guide:** `DEVELOPMENT.rst` moves into it (it stays at the root as a pointer); debugging comes back; `big-update`'s spec and plan pages stay out. The roadmap reads as "what could be, if you contribute", not as what will be built.
- **The readers in `GLOSSARY.md`:** no. They are recorded permanently in ADR 0009 and `AGENTS.md`.
- **The check:** `doc-rewrite-eval` on the README and the front page, for the new user; for #360, three reads of the built site by fresh subagents (the new user by both ways in, the migrating user, the returning user), each finding fixed or filed, and the maintainer's own read, which closes #360.
- **Ground work first:** the hover tips, the snippets and the sample project for live examples are a ticket of their own, 6th, so the argument sections, the `arguments` blocks and the skills write their pages in the new style. A trial build on 2027-01-01 showed both work on this branch's code (facts in that ticket). No wishlist issue joined 1.0.0 ([ticket 03](03-wishlist-issues-for-1-0-0.md)), so none adds a page.
