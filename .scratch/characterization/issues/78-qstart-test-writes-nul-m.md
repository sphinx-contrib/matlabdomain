# A quickstart test writes `nul.m`, which Windows 10 cannot

Status: done

Found by the agent review of PR 423 on Windows 10, build 19045 (contract pass, round 1, under "Not from this PR"). It is older than that PR.

## What happens

`test_the_survey_reads_only_classified_text_files_once` in `tests/test_quickstart_detect.py` fails there: it writes `nul.m`, and on Windows 10 `nul` with any extension is the null device. The Windows runners of the CI pass.

## Why it matters

Only the test is wrong, but whoever runs the suite on Windows 10 has a failure that says nothing about their change.

## What to do

Give the file another name, such as `nulbyte.m`, in the table of files, in its `function(...)` and in the expected list. It is there for the NUL byte in its text, not for its name. No other test writes a file with a device name (`con`, `aux`, `prn`, `com1`, `lpt1`).

PR 34 changes this test file too, so do it once PR 34 is merged, or on its branch.

## Comments

- 2026-12-28: done on the branch of PR 34 (#428): the file is `nulbyte.m`.

- 2026-12-30: set to `done`. The fix merged with PR 34 (#428), as the comment above says; `tests/test_quickstart_detect.py` writes `nulbyte.m`.
