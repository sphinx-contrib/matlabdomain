# 18: Large projects: nested toctrees, split pages and the docs page

Type: grilling
Status: resolved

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

## Answer

Grilled on 2026-12-23. The measurements are in [the checks of large projects](../sources/large-projects-checks.md). Rows A5 and L1 of [the triage](../triage.md) have their decisions.

**1. The toctrees are nested**, with the pattern of [CHF-66](../../characterization/issues/66-apidoc-flat-root-toctree.md) and these changes:

- **A page where branches meet.** A namespace or folder without files or sidecar docs of its own gets a page when two or more child pages would stand below it. With one it gets none, so no page holds only one link.
- **An overview page for a split group.** A group with more items than `matlab_apidoc_page_size` gets an overview page (`global`, `+geom/index`) and its items on ranged pages numbered from 1 (`global-1`, `global-2`). The overview page holds the description, the README, the child pages and the list of the ranged pages. The page above lists only the overview page.
- **Titles only, two levels.** Every toctree of the API pages has `:titlesonly:`, and the default of `matlab_apidoc_maxdepth` is 2 in place of 4.
- **Order.** The child pages stand after the description and the README and before the page's own files, under the heading "Namespaces" or "Folders". On an overview page the ranged pages follow under "Pages".
- **A wide level stays wide.** No pages group it by letter or number; the docs give advice. The widest level of the 17 projects is `external/` of fieldtrip, with 70 folders.
- **A deep namespace** is reached through the MATLAB Folder Index, which lists every described folder and namespace already. The root page links to it. There is no new index.
- **As proposed:** Global, or the project's root folder, is an entry of the root page and no parent. With `matlab_apidoc_separate` the pages of single files stay in the toctrees of their group's page or ranged pages.

**2. The titles of ranged pages keep their numbers,** "Global (401-500)". Titles from the first and last item were tried and rejected: long paths, and an alphabet that jumps where the object type changes. The overview page takes the ranged pages off the root page.

**3. The docs page (L1)** recommends, in this order: leave `matlab_apidoc_separate` off; where it is needed, shibuya with a collapsed tree and not furo; for several thousand pages the layout of the Python standard library, with no site tree in the sidebar. It names `matlab_apidoc_group = "folder"` as an option when most files are in the global namespace. Every number on it is measured on pages that `scmd apidoc` wrote with the new toctrees, `toc_object_entries` included; the numbers of the study stay in its notes. The quickstart goes on suggesting `namespace` for every project.

**4. What is fixed after 1.0.0:** the stable addresses and the names of the template variables. The name and the content of an API page can change with the project and between releases: with its 101st item, the items of `global` move to `global-1` and `global-2`. The user guide says so and points to the stable addresses for a lasting link.

**The template variables**, changed now because none is renamed or removed after 1.0.0. An overview page uses the template of its group.

| Variable        | In `namespace.rst.jinja` and `folder.rst.jinja`                                                              |
| --------------- | ------------------------------------------------------------------------------------------------------------ |
| `children`      | new: the names of the child pages                                                                            |
| `parts`         | in place of `pages`: the names of the ranged pages, empty when the group is not split                        |
| `part`          | in place of `page`: the number of a ranged page, `None` on the group's own page, which holds the description |
| `first`, `last` | unchanged: the numbers of the first and last item                                                            |

`root.rst.jinja` keeps `pages`, which lists the top pages only.

**For [ticket 12](12-draw-the-stack.md)** (before). Two pieces: the pages, then the docs page, which needs them for its numbers.

- The pages change `apidoc/pages.md` ("Open (CHF-66)" goes), `output_names.md` (`ranged_page_name` gives `<name>-1` for number 1, and rule 7 keeps `index-1` free as it does `index-2`), the default in `config.md`, the templates, the user guide's apidoc page, and the snapshots of CH-APIDOC-01, 02 and 05.
- The docs page is [ticket 23](../../big-update-try-2/issues/23-docs-large-projects.md), whose criteria hold with point 3 above.
- `GLOSSARY.md` has **Overview page** and **Ranged page**.
