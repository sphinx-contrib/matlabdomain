# Navigation and HTML build time

A study of 2026-12-13, by a subagent, for the question: why does the HTML build of a site with several hundred namespaces and thousands of files grow with pages × navigation entries, and what layout avoids it. The numbers are from synthetic projects, not from MATLAB pages. What follows from it for the design is in [open-points.md](../open-points.md).

## Cause

Sphinx 9.2 was measured; the source read was the checkout of 9.3.0b0, whose `sphinx/environment/adapters/toctree.py` differs by a comment.

- A theme's `toctree()` call goes to `StandaloneHTMLBuilder._get_local_toctree`, then to `global_toctree_for_doc`, then to `_resolve_toctree` for each toctree of the root document. Each call reads the root doctree again and builds the parent map again (`_get_toctree_ancestors`). Nothing is kept from one page to the next.
- With `collapse=False`, `_entries_from_toctree` copies the table of contents of every page, sections and object entries included, and cuts it to `titles_only` and `maxdepth` only afterwards. One page costs as much as the site has entries, so the build costs pages × entries.
- With `collapse=True`, the subtrees of pages that are not ancestors of the page are dropped. One page costs the number of entries in the toctrees on the way from the root to it. With one flat toctree of K namespaces at the root that is K for every page.
- A depth limit (`maxdepth`, `navigation_depth`) and `titles_only` make the HTML smaller. They do not make the build faster.
- Every page holds the rendered tree, so the size of the HTML folder grows the same way.

## What each theme does

| Theme | Its sidebar | What changes the cost |
|---|---|---|
| alabaster | `navigation.html`: `toctree(collapse=true, includehidden=true)` | `html_sidebars` without `navigation.html` |
| sphinx_rtd_theme | `collapse_navigation=True`, `navigation_depth=4` | nothing more; it collapses already |
| furo | always the whole tree: `collapse=False`, `titles_only=True`, `maxdepth=-1`; made for every page, also when the sidebar template is removed | no option |
| sphinx-book-theme | the whole tree | `collapse_navbar`, `max_navbar_depth`: little effect |
| pydata-sphinx-theme 0.25 | only the current top-level section; with `collapse_navigation=False` it keeps the rendered sidebar of a section | its docs advise a lower navigation depth, or `sphinx-remove-toctrees` |
| python-docs-theme | `localtoc`, `relations`, the source link; no global tree | adding `globaltoc.html` makes it slow |

## How the Python standard library is laid out

- `library/index.rst` is one toctree of 37 chapter pages. Each chapter page has a toctree of its 5 to 20 modules. About 330 pages in all.
- `html_sidebars = {'**': ['localtoc.html', 'relations.html', 'customsourcelink.html']}`: a module page shows its own contents, previous and next. It never shows the site tree.
- A reader moves by the chapter pages, the module index, the general index, search and the line of links at the top.
- So the site tree is only in page bodies, the sidebar costs the same on every page, and each toctree has a few dozen entries.

## Measurements

Full builds with `sphinx-build -M html -j 1`. A page has 3 sections and 3 `py:function`. K namespaces with 10 files each.

- **A:** the root toctree lists K namespace pages; each namespace page has a toctree of 10 file pages. 10·K + 1 pages.
- **B:** as A, with the namespaces under about 20 group pages.
- **C:** one page for each namespace, the files as sections. K + 1 pages.
- **D:** A with the sidebar's tree switched off or limited, as the row says.

Each cell is wall time / read / write in seconds. Growth is the slope of wall time against pages on log scales: 1.0 is linear, 1.7 or more is quadratic. The last column is the size of the HTML folder at the largest K that ran. Ten builds ran at a time on 20 cores, so a time is good to about 20%.

| Theme and layout | K=50 | K=100 | K=200 | K=400 | Growth | MB |
|---|---|---|---|---|---|---|
| alabaster A | 8.8/3.3/3.9 | 23/8/13 | 67/16/48 | 297/37/254 | 1.7 | 232 |
| alabaster B | 8.3/3.4/3.4 | 17/7/7 | 41/19/18 | 81/37/35 | 1.1 | 60 |
| alabaster C | 5.2/2.4/1.4 | 12/6/3 | 25/12/10 | 65/23/37 | 1.2 | 48 |
| alabaster D, no `navigation.html` | 7.0/3.3/2.0 | 15/7/4 | 29/16/9 | 64/36/23 | 1.05 | 43 |
| sphinx_rtd_theme A | 8.9/3.3/4.3 | 24/9/13 | 67/17/47 | 294/35/253 | 1.7 | 250 |
| sphinx_rtd_theme B | 8.4/3.3/3.5 | 18/8/7 | 36/16/16 | 82/35/40 | 1.1 | 81 |
| sphinx_rtd_theme D, `navigation_depth=1`, `titles_only` | 8.6/3.3/3.7 | 22/8/13 | 69/19/46 | 263/36/221 | 1.65 | 243 |
| furo A | 60/3.4/55 | 323/7/314 | not run | not run | 2.4 | 175 |
| furo B | 65/3.4/61 | 328/8/318 | not run | not run | 2.4 | 187 |
| furo C | 8.3/2.6/4.5 | 24/6/16 | 75/11/62 | 254/22/228 | 1.7 | 56 |
| sphinx-book-theme A | 19/3.3/14 | 63/7/51 | 224/18/190 | not run | 1.8 | 592 |
| sphinx-book-theme D, `collapse_navbar`, depth 1 | 12/3.3/7 | 32/8/22 | 98/16/79 | 407/35/364 | 1.7 | 280 |
| pydata-sphinx-theme A | 8.7/3.3/3.5 | 19/7/9 | 40/16/19 | 100/39/51 | 1.2 | 548 |
| pydata-sphinx-theme B | 9.5/3.4/4.3 | 21/8/10 | 48/16/28 | 120/37/72 | 1.2 | 236 |
| python-docs-theme A | 7.2/3.3/2.1 | 15/7/4 | 31/17/9 | 65/37/23 | 1.06 | 84 |
| python-docs-theme A with `globaltoc` | 10/3.3/5.4 | 33/7/23 | 104/16/84 | 442/37/401 | 1.8 | 461 |

- Reading is linear everywhere, about 8 ms a page.
- In the slow rows `_resolve_toctree` takes 75 to 90% of the write time.
- `toc_object_entries = False` about halves the time of the themes that do not collapse: furo C at K=200 went from 75 s to 36 s, furo A at K=100 from 323 s to 186 s.

## What keeps a large site's build linear, by effect

1. A theme that does not render the whole site tree on every page. furo and sphinx-book-theme do, and furo has no option against it. pydata-sphinx-theme, python-docs-theme, and alabaster or sphinx_rtd_theme with narrow toctrees do not.
2. Narrow toctrees, about 20 to 50 entries each, through group pages or a hierarchy. This alone makes alabaster and sphinx_rtd_theme linear. It does not help furo or sphinx-book-theme.
3. `toc_object_entries = False`, for a theme that does not collapse. The cost is that a page's own contents list no longer names its functions and members.
4. Not one page for each file where sections will do. `separate` gives about ten times the pages.
5. The themes' depth options are worth about 10%.

## What `scmd apidoc` and `scmd quickstart` write

- The root page is one flat toctree of every namespace page (`apidoc/pages.md`, "The root page"): `a.b` is beside `a`. Folder grouping lists every folder page the same way.
- `scmd quickstart` suggests `furo` (`quickstart/command.md`).
- So a project with several hundred namespaces gets layout C on furo, and layout A with `separate`: the slow case.

## Not measured

- Pages with `mat:auto` directives and members; a namespace hierarchy as such (layout B stands for it).
- furo A and B from K=200, sphinx-book-theme A at K=400: each would take 15 minutes or more.
- `dirhtml`, `-j N`, other Sphinx versions, a build of the CPython docs themselves.
