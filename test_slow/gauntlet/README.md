# Real-project gauntlet

Runs `scmd apidoc` and `sphinx-build` on 15 real MATLAB projects (about 24,000 `.m` files) and on one [generated project](#the-generated-project). It reports crashes, warnings by type, times, and differences between a serial and a `-j` build.

## When to run it

Run it by hand, never in CI: after each PR that changes the lookup, the parser or the output. It passes when both hold:

- the run reports 0 problems;
- every difference from the [baseline](#the-baseline) is explained in the PR.

## Run it

It needs Git, about 4 GB of disk for the checkouts, and network access the first time. It needs no MATLAB. From the root of the repository:

```bash
uv run python test_slow/gauntlet/gauntlet.py --fetch --jobs
uv run python test_slow/gauntlet/compare.py test_slow/gauntlet/summaries/linux.json test_slow/gauntlet/runs/latest
```

On Windows, compare with `summaries/windows.json`.

`--fetch` clones the missing projects and moves each checkout to its commit; later runs can leave it out. `--jobs` also builds each project with `-j auto` and compares the two builds; on Windows, `-j` builds serially (no fork). The output goes to `runs/latest`, or to the folder that `--out` names. Git ignores `test_slow/repos/` (the checkouts) and `test_slow/gauntlet/runs/`, so a run leaves `git status` clean as long as `--out` stays in `runs/`. Name a folder directly in `runs/`: a page shows the path of an image that is missing as seen from the output folder, so in a deeper folder the size of the HTML files differs.

A name keeps the projects whose name contains it, in the same letter case. A name that no project has is an error:

```bash
uv run python test_slow/gauntlet/gauntlet.py matpower --trials 1 --out test_slow/gauntlet/runs/mp
```

For each project, `gauntlet.py`:

1. writes a `conf.py` into a new folder and generates the API pages there, 3 times (`--trials`). It lists every folder with MATLAB code: those of `genpath` as the search path, in its order, and the plain folders inside a namespace, class or private folder, which `genpath` leaves out, as off-path folders;
2. generates them again with `-f`, which must succeed, and create and update nothing;
3. builds them with the defaults (`conf`), with `matlab_auto_link = "all"` (`all`) and with `-b matlab-api-check` (`api`). `--variant` picks one of these. `--variant inherited`, which is not in the default set, gives every class full descriptions of its inherited members.

It exits with 1 when it finds a problem, and lists each one at the end:

- a checkout that is missing or not at its commit;
- in any step, the second generation and the `-j` builds too, an exit code other than 0 (for `api`: other than 1 with findings of severity `error`, and 0 without);
- in any step, a traceback, or in a build an object described twice;
- a second run of `scmd apidoc` that changes pages;
- a `-j` build that differs from the serial one, unless the project has `parallel_may_differ`. That allows other pages and warnings, never a `-j` build that fails.

A changed number of warnings is no problem of the run. `compare.py` shows it, and exits with 1 when a project differs. It does not compare times.

### What a comparison sees

- **With a baseline**, which holds numbers only: the commits, the pages and files that `scmd apidoc` counts, the warnings by type, the exit codes, the number and bytes of the HTML files, the numbers of the API check, and whether the `-j` build was the same as the serial one.
- **With another run folder**, also which generated pages changed, the texts of the warnings and the findings of the API check.

So a page that changes without changing its size is not seen, and a changed number does not say which page it comes from. To find that out, run the gauntlet on the commit before the change too, with another `--out`, and compare the two folders.

### The quickstart

```bash
uv run python test_slow/gauntlet/gauntlet.py --quickstart --out test_slow/gauntlet/runs/quickstart
```

This runs `scmd quickstart -q` in place of the steps above, on a temporary `git worktree` of each checkout (so not for the generated project), and then `sphinx-build -E -n` on what it wrote. The checkout must stay as it was. It has no baseline.

### The generated project

`synthetic` is for the cost of inherited members: 430 classes in chains up to 6 deep, with 1 to 4 of 30 mixins each, have 66,848 names in their inherited lists, against 17,234 in matpower. `synthetic.py` writes it into `test_slow/repos/synthetic` at the start of each run. It needs no download and has no commit. A test checks that the files are the same on every system. To run it alone:

```bash
uv run python test_slow/gauntlet/gauntlet.py synthetic --jobs
```

`--variant inherited` builds it too: the full descriptions take 164 s of CPU time and 144 MB, not much more than those of matpower.

### Coverage

`--coverage` measures the commands of a run with the coverage settings of the test suite, and writes `report.txt`, `coverage.json` and `htmlcov/` to `coverage/` in the output folder. Read the lines of the package's modules: the total also counts the files of `tests/`, which a run never imports.

## The files

| File                 | Purpose                                                                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `gauntlet.py`        | Runs the gauntlet, and writes `results.json` (the summary) and `manifest.json` (the hash of each generated page).                                       |
| `compare.py`         | Compares two runs, or a run and a baseline.                                                                                                             |
| `fetch.py`           | Clones a missing project into `test_slow/repos/<name>`, and moves an existing checkout to its commit.                                                   |
| `projects.toml`      | The projects: name, Git URL, commit and options. Edit it to change what is tested.                                                                      |
| `projects.lock.toml` | The commit of each checkout, written by `fetch.py`. Commit it, so that other systems and later runs use the same ones.                                  |
| `synthetic.py`       | Writes the generated project.                                                                                                                           |
| `projects.py`        | Reads the two lists, for the scripts.                                                                                                                   |
| `summaries/`         | The baseline of each system: the `results.json` of a full run with `--jobs`. There is one for Linux, `linux.json`, and one for Windows, `windows.json`. |

## The commits of the projects

- `commit` in `projects.toml` pins a project to a SHA (best in full) or a tag.
- Without `commit`, the first fetch takes the newest commit of the default branch and records it in `projects.lock.toml`. Later fetches keep it, and `fetch.py --update` moves it.
- A checkout with local changes is not moved, and `fetch.py` says so. `fetch.py --reset` discards the changes (`git reset --hard`, `git clean -fd`).
- New checkouts have no history (depth 1) and set `core.symlinks=true`. Without it, Git for Windows writes a symbolic link as a text file, and the pages differ from Linux.

## The cost of inherited members

The gauntlet compares no times, so these are compared by hand. They are the CPU time and the size of the site, without the doctrees, of the build `conf`, on 2026-12-26 on Linux with Python 3.15.2 and Sphinx 9.2.0. "None" is `1.0-rc` at `130f5ee4`, whose class pages do not show inherited members by default. The inherited list is the default of PR 30, and full descriptions are the variant `inherited`.

| Project   | None            | Inherited list  | Full descriptions |
| --------- | --------------- | --------------- | ----------------- |
| synthetic | 12.8 s, 12.2 MB | 17.7 s, 18.7 MB | 164.4 s, 143.5 MB |
| matpower  | 49.6 s, 26.9 MB | 48.9 s, 30.0 MB | 120.1 s, 92.0 MB  |
| mtex      | 19.7 s, 12.7 MB | 17.4 s, 13.7 MB | 42.4 s, 29.3 MB   |

Each time is the lower of two runs, but for the one run of the full descriptions of synthetic. Four builds ran at a time on a machine with other work, so a difference of a few seconds says nothing. Alone, synthetic takes 9.4 s without inherited members and 11.3 s with the list: about 0.03 ms and 100 bytes for each name.

## The baseline

`summaries/linux.json` is a run with `--jobs` of 2026-12-27 at the commit `765d5f53`, the package code of PR 31 with tree-sitter-matlab 1.3.6 (#424). Its `environment` gives the date, the commit and the versions of Python, Sphinx and the parser; compare with the same versions, since another Sphinx can change the HTML and the warnings.

Clone the projects into `test_slow/repos/` of the checkout that runs the gauntlet, as `fetch.py` does. When that folder is a symbolic link to another place, regularizeNd differs by some bytes of HTML: its pages hold the relative path of an image that Sphinx cannot read.

What it holds, for all 15 projects and the generated one:

- 0 problems: every exit code is 0, but 1 for `api`, since every project has findings of severity `error`. The `-j` builds have the same exit codes. There is no traceback and no object described twice, and the second run of `scmd apidoc` changes nothing.
- The `-j` builds are the same as the serial ones, except for matpower (`parallel_may_differ`): some HTML files differ, only in the numbers and the links of equations, and 47 warnings are missing. Its symbolic links make copies of files that define the same equation labels, and Sphinx merges the labels of the `-j` workers without a warning, in the order in which they finish. So which files differ changes from run to run: 2 to 9 of `global-<number>.html` and `mp-<number>.html`.

Against the baseline before it, a run at `00bb8f7d` after PR 30 with the same
versions, it holds the changes of PR 31:

- The API pages are nested. Each namespace or folder with more than 100 items has
  an overview page: one page more in 10 projects, and two in matpower. A
  namespace without files of its own has a page where two pages stand below it:
  4 in matnwb, 5 in vhlab-toolbox-matlab and 1 in widgets-toolbox. Each of these
  is described now, so it has two redirect files as well.
- Every project has fewer bytes of HTML, 1% in synthetic to 13% in
  vhlab-toolbox-matlab: the toctrees show pages and not the sections in them.
- matpower has 11 docutils warnings fewer, all `Duplicate ID` of an equation. It
  has copies of files, through its symbolic links. Of the files of one name, the
  one that the name finds is titled by the name, and no longer by its path, so it
  is sorted elsewhere. Some copies are on other ranged pages than before: 12 of
  their equations no longer meet on one page, and one does.
- Every other number of warnings, every exit code and every number of the API
  check is the same.

That baseline holds the changes of PR 30, against a run at `54e33389` after PR 29:

- Every project has more bytes of HTML: a signature shows the outputs, about
  19,800 signatures in the 15 projects.
- Psychtoolbox-3: three first help lines hold a value in brackets, such as
  `[CLUTMapLength=[256, 2048]]`, which is one argument now.
- chebfun has 3 and mtex 4 `mat.property_and_method`, in `conf`, `all` and `api`,
  and as many more HTML files. The method files of these names were on no page,
  and are described with their classes now. The API check counts them as methods,
  no longer as functions, with 1 finding fewer in chebfun and 2 in mtex, since the
  object of a method needs no description. The redirect files of the properties
  show the MATLAB name, as those of the methods do.
- A help text gives no signature, so its first line is help. About 60 functions
  show the signature of their `function` line in its place, and about 140 show the
  same signature and one help line more: 162 of the changes are in Psychtoolbox-3,
  the others in YALMIP, vhlab-toolbox-matlab, mtex, fieldtrip and eeglab.
- docutils has 4 warnings fewer in Psychtoolbox-3, for lines of `===` that stood
  first in a help text and now are under a title, and 1 more in
  vhlab-toolbox-matlab, in the help text of `kolmogorov_smirnov_cdf`.

- A class lists its inherited members by name. Against a run before that, at
  `f4ad51eb`, the pages of 8 projects are larger, by 1 kB in fieldtrip to 2.5 MB
  in matpower, and no warning count changes. With `all`, some words in help text
  link otherwise: a call of an inherited member goes to that member, no longer to
  a function of its name, and its name alone is a word of the text, as for a
  member of the class's own. In chebfun, mtex, matpower and spatialmath-matlab
  together, 34 more links lead to a member, and 34 fewer to a function or a class.

The variant `inherited` is not in the baseline.

`summaries/windows.json` is a run with `--jobs` of 2026-12-29 at commit
`541b0f47`, the package code after PR 34, with tree-sitter-matlab 1.3.6. Each
warning type has the same count as in the Linux baseline, but for the `-j` builds
of matpower. It holds:

- 0 problems across all 16 projects, synthetic included;
- the same exit codes, generated pages and warning counts as the serial run
  for every `-j` build, including matpower because Windows builds it serially;
- the Windows-specific HTML file counts and sizes.

Against the baseline before it, a run of 2026-12-27 at `96a8cf79`, the head of
PR 30, it holds the changes of PR 31 to 34:

- 1 to 16 HTML files more in each project but matlab2tikz, regularizeNd and
  synthetic: the overview pages and the pages of namespaces without files of
  their own, as on Linux.
- Every project has fewer bytes of HTML, 1% in synthetic to 13% in
  vhlab-toolbox-matlab: the toctrees show pages and not the sections in them,
  as on Linux.
- matpower has 11 docutils warnings fewer in each build, as on Linux.
- The API check counts properties under the key `attribute`, no longer
  `property` (PR 33), with the same counts. The Linux baseline, of PR 31, still
  has `property`.
- Every other number of warnings, every exit code and every number of the API
  check is the same.

That baseline holds the changes of PR 30 listed above for Linux, against a run
of 2026-12-25 at `54e33389` after PR 29, and the project synthetic, which that
run did not have. Against the baseline before that one, a run at `e4efe871`
with tree-sitter-matlab 1.3.5, the run at `54e33389` changes one thing, as on
Linux: fieldtrip has 5 `mat.invalid_matlab` in each build, no longer 6. The
numbers and bytes of the pages are the same.

The run at `54e33389` holds the changes of PR 29, against a run at `0503548c`
after PR 28:

- `mat.ambiguous` is gone, since the search path chooses among files of one
  name. With `all` it was 3168 in matpower, 344 in fieldtrip, 22 in
  vhlab-toolbox-matlab, 4 in WEC-Sim and 1 in chebfun, and with `conf` 615 in
  matpower.
- matnwb: 21 `mat.off_path` with `all`, for words in help text that are the
  names of scripts off the search path.
- widgets-toolbox: 2429 HTML files, 3 fewer.
- The bytes of the HTML change in every project but matlab2tikz.

The changes of PR 27 are in it too: the bytes of every page, and three more
warnings in matpower.

The parser changes of PR 24 are in this baseline too. In fieldtrip, `conf` and
`all` each lose 584 HTML bytes from the previous parser run, and `api` gains 19
`property-description` findings. Those are properties of
`ft_plot_mesh_interactive.m` that follow another property on their line
(`tri; pos; time;`): MATLAB gives the comment above such a line to its first
property alone. The Linux baseline holds them too.

The Windows baseline now holds the changes of PR 25:

- fieldtrip: 41 help-only files beside a P-file are functions, no longer
  scripts; 9 `Contents.m` files in class folders and private folders are
  listed, with one more page and the warnings of their help text; and
  `external/fastica/Contents.m` gives no `mat.encoding` any more.
- mtex: `startup.m` in the root is not listed any more.
- Psychtoolbox-3: `iViewXToolbox/contents.m` is listed.

It holds the changes of PR 26 too. Files that MATLAB cannot call are out of the
API pages and the API check, which counts them as hidden:

- Psychtoolbox-3: 294 functions of `MOGL/wrap/` whose names start with `_`,
  three pages fewer.
- vhlab-toolbox-matlab: 6 functions in `file/@dirstruct/notyetconverted/`, a
  subfolder of a class folder.

The Windows and Linux baselines differ in HTML counts and bytes. A file that is
not valid UTF-8 also uses a different fallback encoding on each system.

To replace the baseline after a change that is explained, copy `results.json` of a full run with `--jobs` to `summaries/<system>.json` (`linux`, `windows` or `macos`).
