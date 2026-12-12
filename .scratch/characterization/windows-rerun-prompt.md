# Windows rerun after c25d05f

Follow this after the run in `windows-run-prompt.md`. Use the same PowerShell
setup as that run (`$env:PYTHONIOENCODING = "utf-8"`, output only through
`cmd /c "... > file 2>&1"`).

## Why

Commit `c25d05f` reached `jason-non-fork` while the first run was going. The
`CH-APIDOC-01` and `CH-APIDOC-08` snapshot folders were named `build/`. The
`.gitignore` rule `build/` hid them, so they were never committed. On a checkout
from before `c25d05f`, `test_ch_apidoc_01`, `test_ch_apidoc_08` and
`test_ch_index` fail because their snapshots are missing. That is a known
cause, not a Windows difference. `c25d05f` renames the folders to
`sphinx-build/` and commits them.

## Steps

1. Look at the commit recorded in `.scratch/characterization/windows-run/README.md`.
   If that run's `git rev-parse HEAD` was already `c25d05f` or a later commit,
   stop here: the first run had the fix, so nothing is left to do.
2. Commit the first run's results now if they are not committed yet. Follow
   `windows-run-prompt.md`, "Commit and push", but do not push yet.
3. `git pull --rebase jason-non-fork big-update-characterize`. Your commit
   touches only `.scratch/characterization/windows-run/` and so does not conflict.
4. Rerun the affected tests:

   `cmd /c "uv run pytest -o addopts= -p no:randomly -rA --tb=short tests/characterization/test_ch_apidoc.py tests/characterization/test_ch_index.py > .scratch\characterization\windows-run\apidoc-rerun.txt 2>&1"`

5. In `windows-run/README.md`, add a section `## Rerun after c25d05f` with:
   - the new `git rev-parse HEAD`;
   - the pass/fail count of the rerun;
   - for each failure, the test name and the first lines of the difference.

   Leave the earlier logs and sections as they are. In the first run's
   results, mark the three failures listed above as "missing snapshot, see the
   rerun".
6. Never set `SNAPSHOT_UPDATE`. Replace the user name in paths with `<user>`, as
   before.
7. Commit only `.scratch/characterization/windows-run/`, with a Conventional
   Commits message and no AI attribution or co-author lines. Then
   `git push jason-non-fork big-update-characterize`. Do not open a pull request.
