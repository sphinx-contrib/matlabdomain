# 23: Docs: a page for large projects

**What to build:** A page of the user guide for a project with thousands of files: why its HTML build gets slow, and the layout and theme that keep it fast. It is documentation and no code. It is written in the stack of `.scratch/1.0-stack/`, before 1.0.0 (decided on 2026-12-23).

Blocked by: 15 (PR 14), 20 (PR 19): the page describes the nested pages `scmd apidoc` writes (CHF-66) and the theme the quickstart suggests.

Status: done

**Modules and their specs:** none.

**Estimated package lines:** 0.

**Characterization scenarios it brings over and makes pass:** none.

**Acceptance criteria:**

- [ ] The page states the cause: a theme that renders the site tree on every page, together with a wide toctree, makes the build grow with pages × entries, and the HTML folder with it.
- [ ] It documents the problem with furo: furo renders the whole tree on every page and has no option against it. The page gives measured times.
- [ ] It recommends the way of the Python standard library's documentation as the layout for a large site: no site tree in the sidebar (`html_sidebars` with the page's own contents and previous and next), the tree in page bodies in narrow, nested toctrees, and the indexes, search and the line of parent links to move around.
- [ ] It says which themes it measured as near linear and with which settings, what `toc_object_entries = False` costs and saves, that one page for each file (`matlab_apidoc_separate`) multiplies the pages, and that a theme's depth options do not make a build faster.
- [ ] It says how to reach a page in a namespace six or seven deep, as the pattern of CHF-66 settles it.
- [ ] Its numbers come from a project whose pages `scmd apidoc` wrote; the study behind this ticket measured plain pages.
- [ ] The quickstart page and the apidoc page point to it.
- [ ] The docs build strictly.

**Notes:**

- The study, its numbers and what was not measured are in [notes/navigation-build-time.md](../notes/navigation-build-time.md).
- Asked for by the maintainer on 2026-12-13. It is outside the series PR 0 to PR 21 and brings no scenario.
- 2026-12-23: it comes before 1.0.0. [Ticket 18](../../1.0-open-issues/issues/18-large-projects.md), point 3, says what the page recommends and in which order, that it names `matlab_apidoc_group = "folder"`, and that every number is measured on the nested pages.

## Comments

- 2026-12-28: done in PR 35 of the stack, https://github.com/sphinx-contrib/matlabdomain/pull/429.
