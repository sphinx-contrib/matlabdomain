# Build times of large projects, for PR 35

The numbers of `docs/user-guide/large-projects.rst`, measured on 2026-12-28 so that they can be measured again.

- **Projects:** fieldtrip at `02149cb` and mtex at `e10898f`, the clones of `test_slow/repos/` (`test_slow/gauntlet/fetch.py` fetches them at the commits of `projects.lock.toml`).
- **Versions:** this branch, Python 3.15.2, Sphinx 9.2.0, tree-sitter-matlab 1.3.6, furo 2025.12.19, shibuya 2026.7.12, alabaster 1.0.0.
- **Machine:** a fast Linux machine with 20 cores. `results.jsonl` (2026-12-28): four builds at a time (`PAR=4`), each with `-j 1`. `results-auto.jsonl` (2026-12-30, the jobs of `jobs-auto.txt`): one build at a time (`PAR=1`), each with `-j auto`, beside another session's tests; `load` is the load average of one minute when the build started (1 to 9). Each build ran once, so a time is a rough one.
- **Windows:** not measured with these scripts. The gauntlet's summary on the maintainer's Windows machine, `test_slow/gauntlet/summaries/windows.json` (the run after PR 34, commit `410ad997`; Python 3.14.3, Sphinx 9.2.0), has each project's default build (`conf`) and the same with `-j auto` (`conf_jobs`): the two take the same time, as Sphinx runs in parallel only where it can fork (`sphinx/util/parallel.py`, `os.name == 'posix'`). Against `summaries/linux.json` of `1.0-rc` (`conf`, one process), the Windows machine took 2.0 to 4.6 times as long for the 14 projects that take more than 1.5 s on Linux: fieldtrip 41.0 s against 16.5 s, mtex 40.9 s against 12.8 s.
- **300 namespaces** (2026-12-30): `namespaces.py` writes a generated project in two shapes, `flat` (`+ns000` to `+ns299`) and `nested` (`+top00` to `+top09`, each with `+sub00` to `+sub29`), each namespace with 7 functions and 3 classes, 3,000 files in all, and a docs folder for each shape with `matlab_apidoc_separate` off and on. `scmd apidoc` wrote 301, 3,301, 311 and 3,311 pages. The jobs of `jobs-ns.txt` ran one at a time, with a limit of 900 s: `results-ns-auto.jsonl` with `-j auto`, then `results-ns.jsonl` with `-j 1`. The `load` at the start was 0.3 to 4.5 with `-j auto`; with `-j 1` it fell from 14.0, just after the last `-j auto` build, to 1.1, as the load of the series' own builds decays. The record shows no other work beside them.

## The commands

From the root of the checkout, with the clones in `<repos>` and a scratch folder `<m>` that holds these files:

```bash
uv run --with shibuya python <m>/setup.py test_slow/gauntlet <m>/sites <repos>
for d in <m>/sites/*; do uv run scmd apidoc -c "$d"; done
PAR=4 uv run --no-project python <m>/run.py "$PWD" <m>/jobs.txt 1800 > <m>/results.jsonl
PAR=1 SPHINX_JOBS=auto uv run --no-project python <m>/run.py "$PWD" <m>/jobs-auto.txt 1800 > <m>/results-auto.jsonl
```

For the 300 namespaces, with `run.py` in a scratch folder `<n>`:

```bash
uv run python <m>/namespaces.py <n>/sites
for d in <n>/sites/*-one <n>/sites/*-sep; do uv run scmd apidoc -c "$d"; done
PAR=1 SPHINX_JOBS=auto uv run --no-project python <n>/run.py "$PWD" <m>/jobs-ns.txt 900 > <n>/results-ns-auto.jsonl
PAR=1 SPHINX_JOBS=1 uv run --no-project python <n>/run.py "$PWD" <m>/jobs-ns.txt 900 > <n>/results-ns.jsonl
```

- `setup.py` writes a docs folder for each project, grouping and `matlab_apidoc_separate`, with the `conf.py` of the gauntlet (`gauntlet.conf_text`: the search path is the folders of `genpath`) and an `index.rst` that lists `api/index`. The theme comes from the environment variable `EXTRA_CONF`, which `conf.py` runs.
- `run.py` builds each line of `jobs.txt`, a site and a variant, with `python -m sphinx -M html <site> <out> -j <SPHINX_JOBS> -q -E` (default 1), and prints one line of JSON: the `-j`, the load average, the wall time, whether it ended within the limit, the number of HTML files (the stable addresses included) and the size of the HTML folder in MB.
- The variants are in `run.py`: `stdlib` is alabaster with `html_sidebars` of `localtoc.html`, `relations.html`, `sourcelink.html` and `searchbox.html`; `shibuya` is the collapsed tree that `scmd quickstart` writes; `-notoc` adds `toc_object_entries = False`; `-inherited` adds `matlab_inherited_members = True`.

`scmd apidoc` wrote: fieldtrip 43 pages (namespace), 175 (folder), 3,872 (namespace, separate), 4,004 (folder, separate), of 5,332 files indexed; mtex 18, 131, 1,504 and 1,617, of 3,414 files. With `matlab_src_exclude_patterns = ["external"]`, fieldtrip by folder had 58 pages of 3,023 files.

## Not measured

macOS, the scripts on Windows, other Sphinx versions, `-j` other than 1 and `auto`, `dirhtml`, and a namespace tree deeper than these projects have (four levels at most).
