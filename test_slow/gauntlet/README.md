# Real-project gauntlet

Runs `scmd apidoc` and `sphinx-build` on 15 real MATLAB projects (about 24,000 `.m` files). It reports crashes, warnings by type, times, and differences between a serial and a `-j` build.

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

`--fetch` clones the missing projects and moves each checkout to its commit; later runs can leave it out. `--jobs` also builds each project with `-j auto` and compares the two builds; on Windows, `-j` builds serially (no fork). The output goes to `runs/latest`, or to the folder that `--out` names. Git ignores `test_slow/repos/` (the checkouts) and `test_slow/gauntlet/runs/`, so a run leaves `git status` clean as long as `--out` stays in `runs/`.

A name keeps the projects whose name contains it:

```bash
uv run python test_slow/gauntlet/gauntlet.py matpower --trials 1 --out test_slow/gauntlet/runs/mp
```

For each project, `gauntlet.py`:

1. writes a `conf.py` into a new folder and generates the API pages there, 3 times (`--trials`);
2. generates them again with `-f`, which must create and update nothing;
3. builds them with the defaults (`conf`), with `matlab_auto_link = "all"` (`all`) and with `-b matlab-api-check` (`api`). `--variant` picks one of these. `--variant inherited`, which is not in the default set, documents the inherited members of every class.

It exits with 1 when it finds a problem, and lists each one at the end:

- a checkout that is missing or not at its commit;
- an exit code other than 0 (for `api`: other than 1 with findings of severity `error`, and 0 without);
- a traceback, or an object described twice;
- a second run of `scmd apidoc` that changes pages;
- a `-j` build that differs from the serial one, unless the project has `parallel_may_differ`.

A changed number of warnings is no problem of the run. `compare.py` shows it, and exits with 1 when a project differs. It does not compare times.

### The quickstart

```bash
uv run python test_slow/gauntlet/gauntlet.py --quickstart --out test_slow/gauntlet/runs/quickstart
```

This runs `scmd quickstart -q` in place of the steps above, on a temporary `git worktree` of each checkout, and then `sphinx-build -E -n` on what it wrote. The checkout must stay as it was. It has no baseline.

### Coverage

`--coverage` measures the commands of a run with the coverage settings of the test suite, and writes `report.txt`, `coverage.json` and `htmlcov/` to `coverage/` in the output folder. Read the lines of the package's modules: the total also counts the files of `tests/`, which a run never imports.

## The files

| File                 | Purpose                                                                                                                |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `gauntlet.py`        | Runs the gauntlet, and writes `results.json` (the summary) and `manifest.json` (the hash of each generated page).      |
| `compare.py`         | Compares two runs, or a run and a baseline.                                                                            |
| `fetch.py`           | Clones a missing project into `test_slow/repos/<name>`, and moves an existing checkout to its commit.                  |
| `projects.toml`      | The projects: name, Git URL, commit and options. Edit it to change what is tested.                                     |
| `projects.lock.toml` | The commit of each checkout, written by `fetch.py`. Commit it, so that other systems and later runs use the same ones. |
| `projects.py`        | Reads the two lists, for the scripts.                                                                                  |
| `summaries/`         | The baseline of each system: the `results.json` of a full run with `--jobs`. There is one for Linux, `linux.json`.     |

## The commits of the projects

- `commit` in `projects.toml` pins a project to a SHA (best in full) or a tag.
- Without `commit`, the first fetch takes the newest commit of the default branch and records it in `projects.lock.toml`. Later fetches keep it, and `fetch.py --update` moves it.
- A checkout with local changes is not moved, and `fetch.py` says so. `fetch.py --reset` discards the changes (`git reset --hard`, `git clean -fd`).
- New checkouts have no history (depth 1) and set `core.symlinks=true`. Without it, Git for Windows writes a symbolic link as a text file, and the pages differ from Linux.
