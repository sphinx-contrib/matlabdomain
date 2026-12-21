# Reader questions for sphinxcontrib/matlab/api_check/rules.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and ticket in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. A public, non-static method `r = area(obj, units)` of a class file has a one-line help summary, no sections in its help and no arguments-block comments. Which input and output findings does it get, and which argument names do they list?

Key points:

- (a) an `inputs` finding that lists only `units`: the first input `obj` is left out because the method is neither static nor the constructor
- (b) an `outputs` finding that lists `r` (only a constructor has its outputs skipped)
- (c) both findings have the severity `error` by default, and are reported at the method's line in the class file

Source: sphinxcontrib/matlab/api_check/rules.py, `_method`, `_arguments`, `_members`, `DEFAULT_SEVERITIES`; tests/test_api_check_rules.py, `test_an_instance_method_leaves_out_the_object_and_a_class_has_no_name`.

## Q2. How do the builder and this module split the work of checking a sidecar doc?

Key points:

- (a) the builder supplies what it found while rendering: the pages on which a `mat:autosidecar` rendered the doc, each marked as root, in a toctree or orphan, and the relative links, downloads and images whose file does not exist; this module looks at no file itself
- (b) `check_sidecar` gives one `sidecar-documented` finding, without a line, when no page is the root, in a toctree or an orphan (including when there is no page at all)
- (c) `sidecar-links` gives one finding per distinct missing target, at the path and line of the file the target is written in, which may be a file the sidecar doc includes rather than the sidecar doc itself

Source: rules.py, `SidecarPage`, `MissingTarget`, `Sidecar`, `check_sidecar`; tests/test_api_check_rules.py, `test_sidecar_documented`, `test_sidecar_links_each_once_in_order`; .scratch/big-update-try-2/issues/16-pr-15-api-check-rules.md (E2E-F5).

## Q3. Which rules only warn by default, rather than fail the check?

Key points:

- (a) `property-description`, `event-description`, `example` and `method-example` are warnings by default
- (b) every other rule, including `sidecar-documented` and `sidecar-links`, is an error by default
- (c) a project overrides any rule's severity with `matlab_api_check_rules`, merged over the defaults; a rule set to `ignore` gives no finding but its objects are still counted as checked

Source: rules.py, `_WARN_BY_DEFAULT`, `DEFAULT_SEVERITIES`, `settings`, `_Subject.report`; tests/test_api_check_rules.py, `test_the_severities_merge_over_the_defaults`.
