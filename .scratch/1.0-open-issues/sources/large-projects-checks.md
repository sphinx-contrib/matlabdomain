# Checks of large projects: the shape of the API pages, and build times (ticket 18)

Run on 2026-12-23 for [ticket 18](../issues/18-large-projects.md), on Linux with 20 cores, with this branch at `5829b7ce`, Python 3.15.2, Sphinx 9.2.0, shibuya 2026.7.12, furo 2025.12.19 and alabaster 1.0.0. The projects are the 15 clones in `test_slow/repos/`, bids-matlab and bidspm, with the default settings of HEAD (no search path yet). The sites were made in a scratch folder.

## 1. The shape of the pages

From `apidoc.pages.build_pages`, 100 items a page. **Flat** is the number of pages the root page lists on HEAD. The other columns are the entries on the root page and, after the slash, on the widest page below it, under three rules:

- **A:** the pattern proposed in CHF-66: the parent is the nearest namespace or folder above that has a page.
- **B:** A, and a namespace or folder without files gets a page when two or more branches meet in it.
- **C:** B, and a group of more than 100 items is one entry, its overview page. The overview page's list of its own ranged pages is not counted.

| Project              | Grouping  | Flat | A     | B     | C     | Pages of the largest group |
| -------------------- | --------- | ---- | ----- | ----- | ----- | -------------------------- |
| Psychtoolbox-3       | namespace | 42   | 42/0  | 42/0  | 1/0   | 42                         |
| Psychtoolbox-3       | folder    | 128  | 4/33  | 3/33  | 3/31  | 27                         |
| WEC-Sim              | namespace | 3    | 3/0   | 3/0   | 2/0   | 2                          |
| WEC-Sim              | folder    | 69   | 8/38  | 5/8   | 5/8   | 1                          |
| WEC-Sim_Applications | namespace | 3    | 3/0   | 3/0   | 1/0   | 3                          |
| WEC-Sim_Applications | folder    | 102  | 32/6  | 28/6  | 28/6  | 1                          |
| YALMIP               | namespace | 17   | 17/0  | 17/0  | 1/0   | 17                         |
| YALMIP               | folder    | 45   | 15/22 | 15/18 | 7/18  | 6                          |
| chebfun              | namespace | 14   | 14/0  | 14/0  | 2/0   | 13                         |
| chebfun              | folder    | 49   | 49/0  | 4/46  | 3/45  | 2                          |
| eeglab               | namespace | 7    | 7/0   | 7/0   | 1/0   | 7                          |
| eeglab               | folder    | 15   | 2/13  | 2/13  | 2/9   | 2                          |
| fieldtrip            | namespace | 40   | 39/1  | 39/1  | 2/1   | 38                         |
| fieldtrip            | folder    | 158  | 126/8 | 29/77 | 18/70 | 11                         |
| matlab2tikz          | namespace | 1    | 1/0   | 1/0   | 1/0   | 1                          |
| matlab2tikz          | folder    | 5    | 2/2   | 2/2   | 2/2   | 1                          |
| matnwb               | namespace | 64   | 26/7  | 11/7  | 11/7  | 1                          |
| matnwb               | folder    | 70   | 29/7  | 14/7  | 14/7  | 1                          |
| matpower             | namespace | 24   | 24/0  | 24/0  | 2/0   | 18                         |
| matpower             | folder    | 57   | 32/5  | 10/9  | 9/5   | 4                          |
| mtex                 | namespace | 16   | 16/0  | 16/0  | 2/0   | 15                         |
| mtex                 | folder    | 129  | 23/23 | 22/23 | 22/23 | 1                          |
| regularizeNd         | namespace | 1    | 1/0   | 1/0   | 1/0   | 1                          |
| regularizeNd         | folder    | 9    | 7/2   | 7/2   | 7/2   | 1                          |
| spatialmath-matlab   | namespace | 2    | 2/0   | 2/0   | 1/0   | 2                          |
| spatialmath-matlab   | folder    | 7    | 5/2   | 5/2   | 4/2   | 2                          |
| vhlab-toolbox-matlab | namespace | 94   | 9/68  | 9/34  | 2/34  | 8                          |
| vhlab-toolbox-matlab | folder    | 170  | 53/68 | 29/34 | 29/34 | 1                          |
| widgets-toolbox      | namespace | 21   | 6/12  | 3/12  | 3/12  | 1                          |
| widgets-toolbox      | folder    | 27   | 4/10  | 4/10  | 4/10  | 1                          |
| bids-matlab          | namespace | 5    | 2/3   | 2/3   | 2/3   | 1                          |
| bids-matlab          | folder    | 19   | 4/7   | 4/7   | 4/7   | 1                          |
| bidspm               | namespace | 6    | 6/0   | 6/0   | 1/0   | 6                          |
| bidspm               | folder    | 86   | 50/12 | 7/16  | 7/16  | 1                          |

- In 12 of the 17 projects the global namespace has more than 100 files, so nesting the namespaces alone changes little.
- Under A the folders below a folder that holds only folders (`external/` of fieldtrip) all land on the root page.
- No project has namespaces deeper than four pages.

## 2. Build times

One full build each with `-j 1`, wall time; four builds ran at a time for fieldtrip and six for mtex, so a time is a rough one. **Nested** is a script's imitation of rule C with `:maxdepth: 1` and `:titlesonly:`, not the design itself, which has `:maxdepth: 2`.

fieldtrip, 3,822 listed files, `separate` off:

| Grouping  | Theme   | Flat | Nested | Pages, flat |
| --------- | ------- | ---- | ------ | ----------- |
| namespace | shibuya | 19 s | 18 s   | 41          |
| namespace | furo    | 28 s | 26 s   | 41          |
| folder    | shibuya | 21 s | 20 s   | 159         |
| folder    | furo    | 37 s | 40 s   | 159         |

mtex, 1,487 listed files, folder grouping, `separate` on, 1,617 pages:

| Theme                                                                                     | Flat                 | Nested               |
| ----------------------------------------------------------------------------------------- | -------------------- | -------------------- |
| shibuya, `toctree_collapse`, depth 8                                                      | 45 s, 104 MB         | 34 s, 85 MB          |
| alabaster, `html_sidebars` without the site tree (the way of the Python standard library) | 25 s, 66 MB          | 25 s, 66 MB          |
| furo                                                                                      | not done after 110 s | not done after 110 s |

- What makes a build slow is one page for each file, not the number of files.
- With `matlab_apidoc_maxdepth` at 4 and headings in the toctree, the body of the flat root page of fieldtrip has 3,928 links (namespace) and 4,196 (folder).

Not measured: `toc_object_entries`, the design itself, and a deep tree of namespaces.

## 3. Titles from the first and last item

Looked at for "Global (401-500)" and rejected. Files of one name are titled by path, so a title gets long (`Global: estimate_mask – external/jsonlab/base64decode.m`), and 41 of 284 ranged pages run from one object type into the next, where the alphabet seems to jump (`Global: vox2ras_tkreg – SGLX_readMeta`).
