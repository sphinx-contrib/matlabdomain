# Windows rerun 2: check the harness fixes

Follow this after the first run (`windows-run-prompt.md`) and the first rerun
(already recorded in `.scratch/characterization/windows-run/README.md`). Use the
same PowerShell setup as those runs (`$env:PYTHONIOENCODING = "utf-8"`, output
only through `cmd /c "... > file 2>&1"`).

## Why

The first run had five Windows differences. All five came from the test
harness, not from the package:

- CH-APICHECK-03, CH-APICHECK-05, CH-CONFIG-01 and CH-REFS-10: Sphinx 9.2
  treats every Windows run as a colour terminal and writes `ESC[2K` progress
  lines. The suite now sets `NO_COLOR`.
- CH-CONFIG-01: Sphinx copies static templates in the order the file system
  lists them. The suite now sorts those lines.
- CH-CONFIG-07: a message quotes a path with doubled backslashes. The
  normalizer now replaces that form too.

## Steps

1. `git pull --ff-only jason-non-fork big-update-characterize`. Record the new
   `git rev-parse HEAD`.
2. Run the characterization suite in fixed order and in random order:

   `cmd /c "uv run pytest -o addopts= -p no:randomly -rA --tb=short tests/characterization > .scratch\characterization\windows-run\characterization-2.txt 2>&1"`

   `cmd /c "uv run pytest -q -o addopts= tests/characterization > .scratch\characterization\windows-run\characterization-random-2.txt 2>&1"`

3. In `windows-run/README.md`, add a section `## Rerun 2 after the harness fixes`
   with:
   - the HEAD;
   - the passed, failed and skipped counts of each run, linked to its log;
   - for each failure, the scenario, the snapshot file and the first lines of
     the difference, in the same form as the first run's table.

   Leave the earlier sections and logs as they are.
4. Never set `SNAPSHOT_UPDATE`. Replace the user name in paths with `<user>`.
5. Commit only `.scratch/characterization/windows-run/`, with a Conventional
   Commits message and no AI attribution or co-author lines. Then
   `git push jason-non-fork big-update-characterize`. Do not open a pull request.
