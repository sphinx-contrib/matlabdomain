# Windows characterization run

- Tested commit: `d4f6264eef7df32a9561507b2035a4af6f38e948` (`big-update-characterize`).
- Windows: `Microsoft Windows [Version 10.0.26200.10185]`; shell not elevated.
- Checkout drive: `D:`, NTFS.
- Python: `Python 3.14.3 (main, Feb  3 2026, 22:53:56) [MSC v.1944 64 bit (AMD64)]`.
- Sphinx 9.2.0; Docutils 0.22.4.
- Setup: clean checkout, `uv sync --all-extras` succeeded. `core.longpaths`
  was already `true`; no checkout errors. `core.autocrlf` was `true`, but
  checkout line endings matched `.gitattributes`, including its CRLF rule
  for batch files. `SNAPSHOT_UPDATE` was unset.

## Run totals

| Run | Passed | Failed | Skipped | Errors | Time |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Fixed order](characterization.txt) | 123 | 8 | 7 | 0 | 68.63 s |
| [Random order](characterization-random.txt) | 123 | 8 | 7 | 0 | 60.86 s |
| [Full suite](full-suite.txt) | 1911 | 8 | 21 | 0 | 405.23 s |

Both characterization runs failed the same seven scenarios and one index check.
The full suite also recorded one expected failure (`xfailed`).

## Failing characterization scenarios

| Scenario | Snapshot file(s) | Difference |
| --- | --- | --- |
| CH-APICHECK-03 | `files-from/stdout.txt` | Windows adds an `ESC[2K` clear-line sequence to the Sphinx read-progress line and omits the following blank line. |
| CH-APICHECK-05 | `clean/stdout.txt`, `errors-w/stdout.txt`, `errors/stdout.txt`, `warnings-w/stdout.txt`, `warnings/stdout.txt` | Same read-progress difference in all five cases. |
| CH-APIDOC-01 | `build/pages/api/index.txt`, `build/pages/api/nmpkg.txt`, `build/warnings.txt` | The run produces three build artifacts absent from the snapshot (missing snapshot, see the rerun). |
| CH-APIDOC-08 | `build/pages/api/global.txt`, `build/warnings.txt` | The run produces two build artifacts absent from the snapshot (missing snapshot, see the rerun). |
| CH-CONFIG-01 | `override/stdout.txt` | `ESC[2K` prefixes read/write progress, replacing the following blank lines; the `_static/language_data.js` message moves after the other two evaluated templates. |
| CH-CONFIG-07 | `missing-root/stderr.txt` | The error contains an absolute, backslash-separated Windows temp path instead of `<src>/nowhere`. |
| CH-REFS-10 | `stderr.txt`, `stdout.txt` | The traceback's "Last Messages" loses a build line and gains a blank line; stdout gains an `ESC[2K` prefix. |

The separate index check, `test_index_lists_every_scenario`, reports that
the generated characterization `README.md` adds the CH-APIDOC-01 build case
(missing snapshot, see the rerun).

### First lines from the diffs

CH-APICHECK-03:

```text
E   --- snapshot/files-from/stdout.txt
E   +++ actual/files-from/stdout.txt
E   @@ -5,8 +5,7 @@
E    writing output...
E    building [matlab-api-check]: the MATLAB sources
E    updating environment: [new config] 1 added, 0 changed, 0 removed
E   -reading sources... [100%] index
```

CH-APICHECK-05:

```text
E   --- snapshot/clean/stdout.txt
E   +++ actual/clean/stdout.txt
E   @@ -5,8 +5,7 @@
E   --- snapshot/errors-w/stdout.txt
E   +++ actual/errors-w/stdout.txt
E   @@ -5,8 +5,7 @@
E   --- snapshot/errors/stdout.txt
E   +++ actual/errors/stdout.txt
E   @@ -5,8 +5,7 @@
E   --- snapshot/warnings-w/stdout.txt
E   +++ actual/warnings-w/stdout.txt
E   @@ -5,8 +5,7 @@
E   --- snapshot/warnings/stdout.txt
E   +++ actual/warnings/stdout.txt
E   @@ -5,8 +5,7 @@
```

CH-APIDOC-01 and CH-APIDOC-08 (no unified diff for extra files):

```text
E   Failed: CH-APIDOC-01 differs from its snapshot:
E   build/pages/api/index.txt: produced, not in the snapshot
E   build/pages/api/nmpkg.txt: produced, not in the snapshot
E   build/warnings.txt: produced, not in the snapshot
E   Failed: CH-APIDOC-08 differs from its snapshot:
E   build/pages/api/global.txt: produced, not in the snapshot
E   build/warnings.txt: produced, not in the snapshot
```

CH-CONFIG-01:

```text
E   --- snapshot/override/stdout.txt
E   +++ actual/override/stdout.txt
E   @@ -5,24 +5,22 @@
E    writing output...
E    building [html]: targets for 1 source files that are out of date
E    updating environment: [new config] 1 added, 0 changed, 0 removed
E   -reading sources... [100%] index
```

CH-CONFIG-07:

```text
E   --- snapshot/missing-root/stderr.txt
E   +++ actual/missing-root/stderr.txt
E   @@ -19,7 +19,7 @@
E   -sphinx.errors.ConfigError: matlab_src_code_project_root '<src>/nowhere' is not a folder. Set it to the folder of the MATLAB code; a relative path is relative to the Sphinx source folder.
E   +sphinx.errors.ConfigError: matlab_src_code_project_root 'C:\\Users\\<user>\\AppData\\Local\\Temp\\pytest-of-<user>\\pytest-720\\test_ch_config_07_project_root0\\missing-root\\src\\nowhere' is not a folder. Set it to the folder of the MATLAB code; a relative path is relative to the Sphinx source folder.
```

Generated index:

```text
E     - g page) | 1 cases (apidoc): exit, files (5), stderr, stdout |  | apidoc/ is the scmd apidoc run, build/ the sphinx build after it |
E     ?           ^
E     + g page) | 2 cases (apidoc, build): exit, files (5), stderr, stdout, pages (2), warnings |  | apidoc/ is the scmd apidoc run, build/ the sphinx build after it |
```

CH-REFS-10:

```text
E   --- snapshot/stderr.txt
E   +++ actual/stderr.txt
E   @@ -8,13 +8,13 @@
E   --- snapshot/stdout.txt
E   +++ actual/stdout.txt
E   @@ -5,4 +5,4 @@
```

## Characterization skips

| Test | Reason |
| --- | --- |
| `test_ch_apicheck_06_unreadable` | POSIX only: chmod 000 |
| `test_ch_apidoc_09_unreadable_file` | POSIX only: a file without read permission (chmod 000) |
| `test_ch_fault_06_unreadable` | POSIX only: chmod 000 |
| `test_ch_fault_07_symlinks` | POSIX only: symbolic links |
| `test_ch_fault_09_undecodable_name` | POSIX only: file names as bytes |
| `test_ch_qstart_06_no_permission` | POSIX only: chmod 000 makes a file unreadable |
| `test_ch_skills_06_destination_is_a_file` | POSIX only: the error text of a path through a file is the system's |

## Full-suite failures outside characterization

None. The eight full-suite failures were the same seven scenarios and index
check as above.

## Machine-specific output

The CH-CONFIG-07 diff includes the `C:` drive, the Windows user profile,
and a pytest run directory under `AppData\Local\Temp\pytest-of-<user>`.
Tracebacks also include the `D:` checkout path. The username was replaced
with `<user>` throughout the logs. No DOS short paths were found.

## Rerun after c25d05f

[Apidoc and index rerun](apidoc-rerun.txt) on commit
`7533410cb2dd51b263e34b85adbcb7a69a76c761`: 11 passed, 0 failed,
1 skipped, 0 errors in 10.38 s. The skip was
`test_ch_apidoc_09_unreadable_file` (POSIX-only file permissions).

CH-APIDOC-01, CH-APIDOC-08, and `test_index_lists_every_scenario` all passed.
Their first-run failures were caused by missing snapshots, not Windows
differences. The other five first-run failures were outside this rerun.

## Rerun 2 after the harness fixes

Tested commit: `8a9bf354f6f2ec3411dd8ea52f7bd477103a69de`.

| Run | Passed | Failed | Skipped | Time |
| --- | ---: | ---: | ---: | ---: |
| [Fixed order](characterization-2.txt) | 131 | 0 | 7 | 95.17 s |
| [Random order](characterization-random-2.txt) | 131 | 0 | 7 | 110.14 s |

All five scenarios that showed Windows differences in the first run passed
in both orders. The seven skips were the same POSIX-only tests as before.
