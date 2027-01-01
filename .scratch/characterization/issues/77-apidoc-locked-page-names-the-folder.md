# `scmd apidoc` names the output folder, not the page, when a page is locked

Status: ready-for-agent

Found by the agent review of PR 423 on Windows 10 (contract pass, round 1, under "Not from this PR"). It is older than that PR.

## What happens

When another program holds a page open and locked, `scmd apidoc` ends with exit code 1 and

```text
scmd apidoc: error: cannot write <output folder> (Permission denied).
```

The user cannot tell which page to close.

## Cause

The command prints `error.filename`, or the output folder when the error has none (`main` in `sphinxcontrib/matlab/apidoc/command.py`). An `OSError` of opening a file has the name. One of reading or writing a file that is already open has none, and a lock on a part of a file gives that one. Reproduced on Linux with a `Path.read_bytes` that raises `PermissionError(13, "Permission denied")` for `global.rst`: the same line, with the output folder.

## What to do

Give the error the path of the page where `generate` calls `write_if_changed`, or in `write_if_changed` itself, for reading and for writing. Look at the other callers of `sphinxcontrib/matlab/owned_files.py` for the same gap. The errors table in `sphinxcontrib/matlab/apidoc/command.md` then no longer needs "or the output folder" for this case.

A test beside `test_a_page_that_cannot_be_written_is_exit_code_1_with_the_path` can raise the error without a file name on every system.

## Comments

- 2026-12-30: pulled into the stack by the maintainer: [the ticket of the loose ends of `scmd apidoc`](../../1.0-stack/issues/20-pr-42-apidoc-loose-ends.md).
