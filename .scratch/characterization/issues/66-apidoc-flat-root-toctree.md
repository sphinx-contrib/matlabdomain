# The root page of scmd apidoc is one flat toctree of every page

Status: done
Scenarios: CH-APIDOC-01, CH-APIDOC-02, CH-APIDOC-05

A defect found after the characterization suite of `big-update`, by the study of navigation and build time of 2026-12-13 ([notes](../../big-update-try-2/notes/navigation-build-time.md)); the scenarios above snapshot it as it is.

## What happens

The root page lists the pages of every namespace in one toctree, ranged pages included: `a.b` is beside `a`. Folder grouping lists the page of every folder the same way.

## Why it is wrong

- With a theme that shows the site tree in its sidebar and collapses it, writing one page costs as much as there are entries in the toctrees on the way from the root to it. With a flat root that is the number of namespaces, for every page. Measured with sphinx_rtd_theme on 4,000 pages in 400 namespaces: 294 s and 250 MB flat, 82 s and 81 MB with the namespaces under group pages.
- A reader gets one list with several hundred entries.

## Decided

2026-12-13, the maintainer: the toctrees are nested. A namespace page lists its child namespaces, and the root page only the top ones. The reference is the documentation of the Python standard library: narrow toctrees in page bodies, and a reader who clicks from a group page to a page. It has to stay clear how to click to a page. Real projects have namespaces six and seven deep (`nm1.nm2.nm3.nm4.nm5.nm6.nm7`), and there is no limit, so the pattern must not make deep pages tiresome to reach. The details can be decided later; they are recorded below.

## Proposed pattern (open, to settle before PR 13)

1. **A page's parent is the nearest namespace above it that has a page.** No page is made for a namespace that has nothing of its own, so no level is clicked through that only holds one link. The root page lists Global and every namespace page without such a parent. A namespace seven deep whose parents hold no file is on the root page.
2. **A title stays the whole name,** `namespace nm1.nm2.nm3`, so a reader sees where a page is from any list. Sphinx's line of parent links follows the toctrees, so it shows the way up.
3. **The pages of one group stay together.** A namespace with ranged pages is listed with all of them where it is listed. Its child namespaces are on its first page.
4. **Folder grouping does the same with page folders.** The page of the project's root folder is no parent, as Global is none.
5. **With `separate`,** the pages of single files stay in the toctree of their namespace or folder page, as now.

Open:

- The depth of a child toctree. `matlab_apidoc_maxdepth` is 4 by default; with nested pages the root page would then show four levels in its body.
- A level with very many children, for example more than 50: pages that group them, or only advice in the user guide. It matters for the build time too: a theme that collapses the tree is near linear only when every level is narrow.
- A flat list of every namespace, as Python's module index is one of every module, so that a deep namespace is two clicks away. Whether the domain offers such an index is not decided.
- The heading of the child toctree, and where on the page it stands.

## What it changes

`apidoc.pages` ("The root page", and a variable for the child pages in the namespace and the folder template), the default templates of `apidoc.command`, and the root page in the snapshots of the scenarios above.

## Comments

2026-12-13 (planning session): the maintainer decided the direction, see "Decided". The status stays `needs-triage` until the open points are settled; the pattern above is the session's proposal and the maintainer may revise it.

2026-12-23: the open points are settled in [ticket 18](../../1.0-open-issues/issues/18-large-projects.md) of the map "what 1.0 left open". Where its answer differs from the proposed pattern above, the answer holds: a namespace or folder without files gets a page when branches meet in it, and a split group is listed by its overview page only (points 1 and 3).

2026-12-25: done with PR 31 of the stack, by the rules of ticket 18. CH-APIDOC-01, CH-APIDOC-02 and CH-APIDOC-05 show the nested pages, and `matlab_apidoc_maxdepth` is 2 by default.
