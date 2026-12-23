# 18: Large projects: nested toctrees, split pages and the docs page

Type: grilling
Status: open

## Question

What does 1.0 do for a project with thousands of files, and what does it tell its author? Settled before the stack is drawn, because the answers change what `scmd apidoc` writes, and nothing should break for large projects after 1.0.0 (the maintainer, 2026-12-23).

1. **The nested toctrees (A5, CHF-66).** Is the proposed pattern right for namespaces six and seven deep, and for a level that is wide? The issue has four open points.
2. **The names of split pages.** fieldtrip's sidebar has 38 like "Global (401-500)", which say nothing of what is in them ([ticket 07](07-rows-f-and-g.md)).
3. **The guidance (L1).** What the page for large projects recommends: the layout, the theme, `toc_object_entries`, `matlab_apidoc_separate`. Its criteria are in ticket 23. Which of its numbers have to be measured again on pages that `scmd apidoc` wrote?
4. **What cannot change after 1.0.0.** Do any of these answers change a page name, an address, a setting or a template variable?

## Sources

- [triage A5 and L1](../triage.md)
- [CHF-66](../../characterization/issues/66-apidoc-flat-root-toctree.md)
- `sphinxcontrib/matlab/apidoc/pages.md`, "Open (CHF-66)"
- [ticket 23](../../big-update-try-2/issues/23-docs-large-projects.md)
- [the navigation study](../../big-update-try-2/notes/navigation-build-time.md)
