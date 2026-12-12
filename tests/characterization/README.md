# Characterization suite of big-update

End-to-end snapshots of what `big-update` does, one row per scenario. A snapshot is the folder `snapshots/<ID>/`: `pages/` (resolved doctrees as pseudo-XML), `objects.inv`, `warnings`, `files/` (generated `.rst` and reports), `stdout`/`stderr`, `exit` and others named in the row. Defects are IDs of `open-items.md`: the snapshot records the defective behaviour, not the intended one. `SNAPSHOT_UPDATE=1 uv run pytest tests/characterization` rewrites the snapshots and this file.

| ID | Area | Fixture | Intent | Snapshot | Defects | Note |
|---|---|---|---|---|---|---|
| CH-NAMES-06 | MATLAB names and path references | roots/test_naming | namespaces, class folders, plain, spaced, private and keyword folders: MATLAB names, path references and roles on one page | objects.inv, pages (1), warnings |  |  |
