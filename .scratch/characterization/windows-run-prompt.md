# Prompt: run the characterization suite on Windows

Paste everything below the line into an AI coding agent on a Windows machine (GitHub Copilot
agent mode in VS Code, or Claude Code), opened on a clone of `matlabdomain` (any folder). The suite was built and passes on Linux; this run finds
out whether the same snapshots pass on Windows. It records results only; it changes no test,
snapshot or package code.

---

## Goal

Run the characterization suite of the `big-update-characterize` branch on Windows and commit
the results to that branch, so the session that built the suite can fix what differs. Do not
fix anything yourself.

## Shell

Run every command in PowerShell (VS Code's default terminal on Windows). First set, in that
terminal, so Python writes its output as UTF-8 (the diffs contain non-ASCII text):

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

Write output files only with `cmd /c "... > file 2>&1"` as given below: PowerShell 5.1's own
`>` writes UTF-16. Don't rely on reading long output in the terminal; read the files.

## Setup

1. Fetch and check out the branch from the remote `jason-non-fork`
   (`https://github.com/jasonnicholson/matlabdomain-non-fork.git`; add it if missing):
   `git fetch jason-non-fork big-update-characterize` and
   `git switch -c big-update-characterize --track jason-non-fork/big-update-characterize`
   (or `git switch big-update-characterize` and `git pull` if it exists).
2. Check the checkout is clean and has LF line ends where `.gitattributes` says so:
   `git status` shows nothing, and `git config core.autocrlf` does not override `.gitattributes`
   (it does not need changing; `* text=auto eol=lf` wins). If any path is too long for the
   checkout, run `git config core.longpaths true`, check out again, and note it.
3. `uv sync --all-extras`. Use `uv` for everything; never `pip`.
4. Record: `git rev-parse HEAD`, Windows version (`cmd /c ver`), `uv run python -VV`,
   `uv run python -c "import sphinx, docutils; print(sphinx.__version__, docutils.__version__)"`,
   the file system of the checkout's drive (NTFS or other), and whether the session runs as
   administrator.

## Runs

Run from the repository root. Never set `SNAPSHOT_UPDATE`: it would overwrite the Linux
snapshots with Windows output.

1. The characterization suite, fixed order, full failure text:
   `cmd /c "uv run pytest -o addopts= -p no:randomly -rA --tb=short tests/characterization > .scratch\characterization\windows-run\characterization.txt 2>&1"`
2. The same in random order once, summary only:
   `cmd /c "uv run pytest -q -o addopts= tests/characterization > .scratch\characterization\windows-run\characterization-random.txt 2>&1"`
3. The whole test suite, to check that the new fixture folders under `tests/` do not disturb the
   existing tests on Windows:
   `cmd /c "uv run pytest -q -o addopts= -rfEs > .scratch\characterization\windows-run\full-suite.txt 2>&1"`

Each run takes a few minutes (the full suite about two); wait for it to finish. Check that each
file is UTF-8 text and ends with pytest's summary line (`passed`, `failed` ...).

Create the folder `.scratch/characterization/windows-run/` first. If a run hangs for more than
15 minutes, stop it and record which test it was on.

## Results file

Write `.scratch/characterization/windows-run/README.md`:

- The facts from Setup step 4 and any setup problem (long paths, checkout errors).
- The counts of each run (passed, failed, skipped, errors) and the run time.
- A table of every failing characterization scenario: scenario ID (from the test name, e.g.
  `test_ch_names_07_...` is `CH-NAMES-07`), the snapshot file that differs (the failure text
  names it: `snapshot/<file>` against `actual/<file>`), and one line on what differs, for example
  "backslash in a relative path", "order of two files", "Windows ANSI decoding", "path too
  long". Copy each diff's first lines exactly; do not paraphrase the snapshot text.
- The skipped characterization tests and their reasons (several are POSIX only by design).
- Failures or errors in the full suite outside `tests/characterization/`, with their test names
  and the first lines of the error.
- Anything that looked machine-specific in a diff: the Windows user name, a drive letter, a
  short `RUNNER~1` style path, a temporary folder. Replace the user name with `<user>` in the
  results files before committing them.

Leave the raw output files in the folder (with the user name replaced). Do not edit any other
file.

## Commit and push

Commit only `.scratch/characterization/windows-run/` on `big-update-characterize`:
`test: Windows run of the characterization suite` with a body giving the counts, using
Conventional Commits and no AI attribution or co-author lines (no Copilot or Claude trailer). Make sure pre-commit's
whitespace hooks did not change the raw output in a way that hides a difference (they may trim
trailing spaces in the `.txt` files; that is fine). Push to `jason-non-fork`
(`git push jason-non-fork big-update-characterize`). Do not open a pull request.

Report back in a few lines: the counts, the number of failing scenarios, and the commit id.

Start every reply by addressing me as Scoob.
