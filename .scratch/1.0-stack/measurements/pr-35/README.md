# Build times of large projects, for PR 35

The numbers of `docs/user-guide/large-projects.rst`, measured on 2026-12-28 so that they can be measured again.

- **Projects:** fieldtrip at `02149cb` and mtex at `e10898f`, the clones of `test_slow/repos/` (`test_slow/gauntlet/fetch.py` fetches them at the commits of `projects.lock.toml`).
- **Versions:** this branch, Python 3.15.2, Sphinx 9.2.0, tree-sitter-matlab 1.3.6, furo 2025.12.19, shibuya 2026.7.12, alabaster 1.0.0.
- **Machine:** Linux, 20 cores; four builds ran at a time (`PAR=4`), each with `-j 1`, so a time is good to about 20%.

## The commands

From the root of the checkout, with the clones in `<repos>` and a scratch folder `<m>` that holds these files:

```bash
uv run --with shibuya python <m>/setup.py test_slow/gauntlet <m>/sites <repos>
for d in <m>/sites/*; do uv run scmd apidoc -c "$d"; done
PAR=4 uv run --no-project python <m>/run.py "$PWD" <m>/jobs.txt 1800 > <m>/results.jsonl
```

- `setup.py` writes a docs folder for each project, grouping and `matlab_apidoc_separate`, with the `conf.py` of the gauntlet (`gauntlet.conf_text`: the search path is the folders of `genpath`) and an `index.rst` that lists `api/index`. The theme comes from the environment variable `EXTRA_CONF`, which `conf.py` runs.
- `run.py` builds each line of `jobs.txt`, a site and a variant, with `python -m sphinx -M html <site> <out> -j 1 -q -E`, and prints one line of JSON: the wall time, whether it ended within the limit, the number of HTML files (the stable addresses included) and the size of the HTML folder in MB.
- The variants are in `run.py`: `stdlib` is alabaster with `html_sidebars` of `localtoc.html`, `relations.html`, `sourcelink.html` and `searchbox.html`; `shibuya` is the collapsed tree that `scmd quickstart` writes; `-notoc` adds `toc_object_entries = False`; `-inherited` adds `matlab_inherited_members = True`.

`scmd apidoc` wrote: fieldtrip 43 pages (namespace), 175 (folder), 3,872 (namespace, separate), 4,004 (folder, separate), of 5,332 files indexed; mtex 18, 131, 1,504 and 1,617, of 3,414 files. With `matlab_src_exclude_patterns = ["external"]`, fieldtrip by folder had 58 pages of 3,023 files.

## Not measured

Other Sphinx versions, `-j N`, `dirhtml`, and a namespace tree deeper than these projects have (four levels at most).
