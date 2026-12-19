# Reader questions for sphinxcontrib/matlab/config.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from `sphinxcontrib/matlab/config.py`, `sphinxcontrib/matlab/extension.py`, `tests/test_config.py`, the ticket `.scratch/big-update-try-2/issues/02-pr-01-foundation.md`, `.scratch/big-update-try-2/decisions.md` and `.agents/adr/0004-matlab-src-dir-removed-not-redefined.md`, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `config` do in a build, and how does the extension wire it in?

Key points:

- (a) It holds one table of `matlab_*` rows (name, default, types, rebuild, runs, check): the core's rows first, then one row for each setting of the file types, in order. A file type's row has the rebuild `"env"` and the runs pages and apidoc.
- (b) `register` calls `add(name, default, rebuild, types)` for every row with a deep copy of the default; in a build `add` is `app.add_config_value`, so no two callers share a default object.
- (c) `checks(file_types)` returns two callbacks that `extension.setup_with` connects: `config-inited` runs `check_names`, `check_start` with the run pages and `project_settings` (for its errors), then reports the warnings; `builder-inited` runs `check_builder` with `runs_of(app.builder)` and reports its warnings.
- (d) `project_settings` turns the checked config into the `walk.ProjectSettings` that the index stage reads (in PR 1, the extension's own `builder-inited` callback calls it again).

Source: (a) `config.py` 401-444 (`_file_type_rows`, `table`), `tests/test_config.py` `test_the_file_types_bring_rows_after_the_core` (163-172); (b) `config.py` 450-466, `tests/test_config.py` `test_register_gives_each_caller_its_own_default` (349); (c) `config.py` 796-827, `extension.py` 82-87; (d) `config.py` 748-793, `extension.py` 33-35.

## Q2. Which `matlab_*` names and defaults does the table hold, and which are checked late, at `builder-inited`?

Key points:

- (a) The core's 15 rows, in order, with their defaults: `matlab_src_code_project_root` `None`, `matlab_src_include_patterns` `["**/*"]`, `matlab_src_exclude_patterns` the README/CHANGES/LICENSE... list, `matlab_src_sidecar_suffixes` `[]`, `matlab_src_encoding` `None`, `matlab_version` `"R2026a"`, `matlab_show_property_default_value` `True`, `matlab_show_property_specs` `True`, `matlab_auto_link` `None`, `matlab_class_signature` `False`, `matlab_add_namespace_names` `True`, `matlab_inherited_members` `False`, `matlab_external_names` (five regular expressions, rebuild `"html"`), `matlab_link_shadowed_files_to_chooser_pages` `False`, `matlab_stable_urls` `True` (rebuild `"html"`).
- (b) A row is checked at `builder-inited` when no page build uses it and an HTML build or the API check does; today that is only `matlab_stable_urls`, whose run is HTML alone. Every other row is checked at `config-inited`.
- (c) `runs_of(builder)` is always pages, adds HTML when the builder's `format` is `"html"`, its class's `out_suffix` is `".html"` and its name does not start with `epub` (so `html_file_suffix = ".htm"` is still HTML; `json`, `pickle`, `epub` are not), and adds API check for the builder named `matlab-api-check`.
- (d) The rows of `scmd apidoc` and of the API check are not in the table yet; they come with PR 13 and PR 15. The `.m` file type brings no row.

Source: (a) `config.py` 338-380, `tests/test_config.py` `CORE` (106-152) and `test_the_core_rows`; (b) `config.py` 134-143, `tests/test_config.py` `test_the_invariants_of_the_table` (182) and `test_at_builder` (210-221); (c) `config.py` 74-103, `tests/test_config.py` `test_the_runs_of_a_builder` (277-302) and `test_the_runs_of_a_builder_of_another_package` (305-346); (d) ticket 02, acceptance criterion "The config table has the rows of the core; the rows of `scmd apidoc` and of the API check come with PR 13 and PR 15", `filetypes/m/file_type.py` 184 (`settings = ()`).

## Q3. What happens when `conf.py` or `-D` sets a `matlab_*` name that is not in the table, or one that 1.0 removed?

Key points:

- (a) Every `matlab_*` name that is no row is a `ConfigError`, whatever its value (a removed name set to `None` is still refused), whether it comes from `conf.py`, from an extension setting it on the `Config`, or from `-D`; names that only start with `matlab` without the underscore are left alone.
- (b) Unknown names come first, all in one error, sorted, each with a `difflib` hint: ` (did you mean <row>?)`, or for a close removed name with a replacement ` (did you mean matlab_src_code_project_root, which replaces matlab_src_dir?)`, or ` (<removed> was removed: <advice>)`. The error ends "Correct or delete these names in conf.py (a helper variable must not start with matlab_)."
- (c) The removed names are `matlab_src_dir` (replaced by `matlab_src_code_project_root` plus the include and exclude patterns), `matlab_keep_package_prefix` and `matlab_short_links`; they are not registered and have no alias (ADR 0004). Their error gives each advice in the order of `REMOVED`, then "Remove it from conf.py." or "Remove them from conf.py.".
- (d) A name given with `-D` is written `-D <name>`, and then the closing sentence drops "in conf.py"/"from conf.py" ("Correct or delete these names (a helper variable in conf.py must not start with matlab_).", "Remove it.", "Remove them.").

Source: (a) `config.py` 482-513, `tests/test_config.py` `removed-whatever-its-value`, `set-by-an-extension` and `test_check_names_takes_the_rows_and_other_names` (756-769); (b) `config.py` 469-479 and 515-531, `tests/test_config.py` 656-704; (c) `config.py` 201-215 and 532-539, `tests/test_config.py` `test_the_removed_names` (194-207), ADR 0004, decisions.md 23; (d) `config.py` 512-513, 521-530 and 538, `tests/test_config.py` `unknown-with-d`, `removed-with-d`, `removed-with-and-without-d`.

## Q4. When is a bad value an error that stops the run, and when only a warning?

Key points:

- (a) Each row has the runs that use it. If one of the runs of this process uses the row, a bad value raises `ConfigError` with the row's check text (for example `matlab_stable_urls = 0` in an HTML build); the first bad value in table order wins.
- (b) If no run of this process uses the row, the result is one `ProjectWarning("config", ...)` (`mat.config`): "<text> It is used only by <users>; <this build | scmd apidoc> ignores it.", with users named in the order sphinx-build, HTML builds, the matlab-api-check builder, scmd apidoc, joined with "and".
- (c) In a build, no `mat.config` warning is given where Sphinx's own type check already warns about the value: `matlab_stable_urls = "yes"` in a text build gives only Sphinx's warning, while `0` (an `int`, which shares a base with `bool`) gives ours. One message per bad value, never both.
- (d) A tool's own check reports through `bad_value(table, name, message, runs)`, which raises or warns by the same rule and raises `KeyError` for a name that is no row.

Source: (a) `config.py` 565-582, `tests/test_config.py` `test_a_step_raises_for_a_value_a_run_uses` (503-535) and `test_builder_inited_stops_an_html_build` (1013-1016); (b) `config.py` 66-71 and 556-562, `tests/test_config.py` `test_a_bad_value_no_run_uses_is_a_warning` (538-601); (c) `config.py` 542-553 and 579-580, `tests/test_config.py` `build-left-to-sphinx`, `build-shares-a-base-with-bool` and `test_one_warning_for_a_value_the_build_ignores` (1019-1045); (d) `config.py` 641-672, `tests/test_config.py` `test_bad_value` (628-640); decisions.md 22.

## Q5. Which value checks are stricter than a user would expect?

Key points:

- (a) A `bool` row checks the exact type: `0`, `1`, `"yes"` and `None` are refused ("<name> must be bool, not 0."). With `-D`, Sphinx itself turns `"0"`/`"1"` into `False`/`True` for a `bool` row.
- (b) `matlab_auto_link` takes only `None`, `"basic"` or `"all"` (`True` is refused); `matlab_version` must look like `R2026a` and be no older than R2024a.
- (c) `matlab_src_encoding` is `None` or a `str` that `str.encode` accepts as a text codec: `"rot13"`, a name with a NUL and a non-`str` are refused.
- (d) Pattern lists (`matlab_src_include_patterns`, `matlab_src_exclude_patterns`) must be a list or tuple, never a `str`, and every entry must pass `walk.normalize_pattern` (`/` as separator, relative, not leaving the root); `matlab_external_names` entries must be `str` and compile as regular expressions; `matlab_src_sidecar_suffixes` entries must be `'.md'` or `'.rst'`. No check changes the config.

Source: (a) `config.py` 227-237 and 347-354, `tests/test_config.py` `BAD_VALUES` (433-446), Sphinx `sphinx/config.py` `convert_overrides` (366-374); (b) `config.py` 302-313, `tests/test_config.py` `BAD_VALUES` (420-456) and `GOOD_VALUES`; (c) `config.py` 288-299, `tests/test_config.py` `BAD_VALUES` (405-419); (d) `config.py` 240-254, 278-285 and 316-328, `tests/test_config.py` `BAD_VALUES` (381-404, 457-463) and `test_the_check_reads_the_config_and_changes_no_value` (495-500).

## Q6. How is `matlab_src_code_project_root` resolved, and which combinations of source settings are refused?

Key points:

- (a) A relative root is relative to the Sphinx source folder (for a tool, the folder of `conf.py`), never the working folder; it is made absolute with `os.path.abspath` (links not resolved) and must be an existing folder, else "matlab_src_code_project_root '<absolute path with />' is not a folder. ...".
- (b) A root of `None` is no error: nothing is indexed. But without a root, include patterns other than the default, exclude patterns other than the default or `[]`, or any sidecar suffix is a `ConfigError`.
- (c) Sidecar suffixes need a root that differs from the Sphinx source folder (also when the root reaches it through a link), and a literal folder in an include pattern that resolves through a link outside the root is refused.
- (d) The result compares by value and pickles: patterns are normalized tuples, suffixes are kept once in the order `.md`, `.rst`, and in a file type's own values every exact `list` (also nested) becomes a `tuple`, while dicts and subclasses are kept as given; no recursion is used.

Source: (a) `config.py` 716-733, `tests/test_config.py` `root-no-folder`, `root-a-file` (887-898) and `test_an_absolute_root_and_no_file_types` (820-828), decisions.md 23, ADR 0004; (b) `config.py` 720-726, `tests/test_config.py` 869-886, `test_the_empty_exclude_patterns_need_no_root` (915-918) and `test_the_default_settings` (772-783); (c) `config.py` 734-744, `tests/test_config.py` `sidecars-in-the-source-folder`, `test_a_literal_folder_that_leaves_the_root` (921-940) and `test_a_root_through_a_link_is_not_the_source_folder` (943-951); (d) `config.py` 678-713 and 776-793, `tests/test_config.py` `test_the_settings_of_a_project` (786-817), `test_a_deep_list_needs_no_recursion`, `test_a_shared_list_and_a_cycle`, `test_a_tuple_subclass_is_kept`.
