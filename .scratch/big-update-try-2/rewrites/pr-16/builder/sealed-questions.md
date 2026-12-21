# Reader questions for sphinxcontrib/matlab/api_check/builder.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests, user guide and ticket in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How does the check learn which pages render a sidecar doc, and where those pages sit in the project?

Key points:

- (a) the pages come from the page records of the build (`domain.of(env).records.rendered`), which `mat:autosidecar` fills when a page is read; the builder imports neither `sidecars` nor `embedded`
- (b) for each such page, `root` is whether it is `root_doc`, `in_toctree` is whether it is in some list of `env.toctree_includes`, and `orphan` is whether its metadata holds `orphan`
- (c) the missing targets come from `records.missing_targets()`, those whose `sidecar` is that sidecar doc's reference

Source: builder.py, `_check_sidecars`; tests/test_api_check_builder.py, `test_the_pages_of_a_sidecar_doc`.

## Q2. CI runs the API check with `-W`, and the project has only findings of warning severity. What exit status does the job get, and are the reports there?

Key points:

- (a) the status is 1, set by Sphinx's `-W` rule, not by the builder: the report has not failed, so `set_status` leaves the status alone
- (b) the two reports are the same as without `-W` and are written before anything is logged, so they are in the output folder
- (c) on Sphinx 8.0 without `--keep-going`, `-W` stops at the first warning with status 2; when that is a finding the reports are already written by then, and when it is a warning of the index or of a page no report is written

Source: builder.py, `finish`, `_write`, `_log`, `set_status`; tests/characterization/test_ch_apicheck.py, `test_ch_apicheck_05_exit_status`; docs/user-guide/api-check.rst, "The exit status".

## Q3. Does `suppress_warnings = ["mat.api_check"]` change the result of the check?

Key points:

- (a) it hides the log records of the findings and of the unmatched entries
- (b) the two reports are byte for byte the same, and the status that the check sets is the same (1 for a failing check); but `-W` counts only logged records, so a check with only warning findings exits 0 under `-W` with it

Source: tests/test_api_check_builder.py, `test_suppress_warnings_hides_the_records_but_not_the_reports`; docs/user-guide/api-check.rst, "The exit status".
