# Reader questions for sphinxcontrib/matlab/page_records.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What do the page records keep about each page between builds, and what are they allowed to hold?

Key points:

- (a) For each page: its descriptions of objects in the order they were noted, the project files and sidecar docs it rendered with the stamp each had then and that file's parse-stage warnings, whether it looked a name up in the project index, whether it links to MATLAB objects, and the missing targets of the sidecar docs it rendered.
- (b) For each output (a builder and its output folder): whether it is in step with the doctrees, and the pages stored for it.
- (c) Only plain data that pickles and compares by value: an object type is held by its name, a `str`, and there is no `ObjectType`, no parsed object and no callable in it.
- (d) A test lists the fields of every stored class beside the data version, and fails when the fields change and the version does not.

Source: (a) and (b) `sphinxcontrib/matlab/page_records.py`, class `PageRecords` and its fields, and classes `Described`, `RenderedFile`, `MissingTarget`, `Output`. (c) `page_records.py`, `Described.object_type`; `tests/test_page_records.py`, `test_the_records_pickle_and_compare_by_value` and `test_the_records_hold_no_object_type_and_no_callable`. (d) `tests/test_stored_data.py`, `test_the_stored_fields_are_those_of_the_data_version`; `.scratch/big-update-try-2/decisions.md`, decision 27.

## Q2. A page describes an object that is already described, on the same page or on another page. What happens?

Key points:

- (a) Every description is stored, but `note_described` returns `True` only for the first description of that object on its page (two descriptions are of one object when the texts of their references are equal); with `False` the directive writes no anchor and no index entry.
- (b) `reconcile` gives one `mat.duplicate` for each later description on a page, naming the first one on that page, and for the first description on a page, naming the first one on the page before it in the order of the page names; folder objects, namespace objects and sidecar docs may be described on several pages without a duplicate.
- (c) The message is `duplicate object description of <reference>, other instance in <place>, use :no-index: for one of them`, where the place is the other description's path with `/` and `:<line>` when the line is known; the warning's location is the path and line of the later description.
- (d) `reconcile` runs in every build, changes nothing, and gives its warnings sorted by path, line and reference text, so the warning stays until one description is removed.

Source: `sphinxcontrib/matlab/page_records.py`, `PageRecords.note_described`, `PageRecords.reconcile`, `_duplicate`, `_place` and `_SHARED`; `tests/test_page_records.py`, `test_note_described_is_true_once_for_one_object_on_one_page`, `test_a_duplicate_on_three_pages_names_the_page_before_each`, `test_a_folder_a_namespace_or_a_sidecar_doc_may_be_on_several_pages`, `test_a_place_without_a_line_is_its_path` and `test_reconcile_and_parse_warnings_change_nothing`; the ticket `.scratch/big-update-try-2/issues/04-pr-03-page-records.md` (CHF-18). For (a), that the directive writes neither with `False`: `sphinxcontrib/matlab/domain.md`, where it calls `note_described`. For (d), that it runs in every build: `sphinxcontrib/matlab/domain.md`, the `env-updated` row, which calls `reporting.warn_all(records.reconcile())`, and `.scratch/big-update-try-2/module-map-notes.md`, item 2 of the changed behaviour ("Parse-stage warnings and `mat.duplicate` are reported in every build").

## Q3. After the project changed, which pages does `outdated` say must be read again?

Key points:

- (a) A page that rendered a file whose stored stamp differs from the file's stamp in the current index; a file that is gone has no stamp, so its pages are read again.
- (b) A page that rendered a file whose index record is unreadable, in every build.
- (c) Every page that looked a name up, when the changes can change what a name finds: a file, folder or sidecar doc added or removed, or a file with another object type; a changed stamp alone does not.
- (d) A page that only has roles is not read again: roles are resolved against the described objects when the page is written, and `pages_to_write` names the page instead.

Source: (a) to (c) `sphinxcontrib/matlab/page_records.py`, `PageRecords.outdated`; `sphinxcontrib/matlab/index.py`, `Changes.affects_lookups`; `tests/test_page_records.py`, `test_the_table_of_outdated` and `test_a_page_that_rendered_an_unreadable_file_is_read_in_every_build`. (d) `page_records.py`, `PageRecords.note_link` and `PageRecords.pages_to_write`; `tests/test_page_records.py`, the page `roles` in `pages` and the rows of `test_the_table_of_outdated`; `.scratch/big-update-try-2/module-map-notes.md`, "Roles are not lookups"; that roles are resolved against the described objects: `sphinxcontrib/matlab/domain.md`, `resolve_xref` and `resolve_any_xref`, which resolve on `records.names(...)`.

## Q4. An object is described on several pages. Which description do links go to, and what name table does the module give for resolving roles?

Key points:

- (a) The chosen description is the first one noted on the last page, in the order of the page names; for a sidecar doc it is the first one on the first page.
- (b) The choice depends only on what was noted, not on the order in which the pages were read.
- (c) `names` gives one `Entry` for each chosen description, sorted by the text of the reference, each with an empty member separator; a stored object type name that none of the build's object types has gives an entry without an object type (`None`).

Source: `sphinxcontrib/matlab/page_records.py`, `PageRecords.described_objects`, `PageRecords.description`, `_chosen` and `PageRecords.names`; `tests/test_page_records.py`, `test_the_chosen_description_is_the_first_on_the_last_page`, `test_the_chosen_description_of_a_sidecar_doc_is_the_first_on_the_first_page`, `test_the_chosen_description_does_not_depend_on_the_order_of_the_notes` and `test_names_gives_one_entry_for_each_chosen_description`.

## Q5. How do the records stay right when Sphinx reads pages again, or reads them in parallel with `-j`?

Key points:

- (a) `purge(page)` removes everything the five per-page parts hold of the page.
- (b) `merge(pages, other)` replaces, for each of those pages, the five per-page parts with those of `other`; a page that `other` has nothing of ends with nothing.
- (c) Neither `purge` nor `merge` touches the per-output parts, which only the main process changes.
- (d) A serial build and a `-j` build end with equal records and get equal lists from `reconcile` and `parse_warnings`.

Source: `sphinxcontrib/matlab/page_records.py`, `PageRecords.purge` and `PageRecords.merge`; `tests/test_page_records.py`, `test_purge_removes_the_page_from_every_per_page_part`, `test_merge_replaces_each_page_with_what_the_other_holds` and `test_a_parallel_build_ends_with_the_records_of_a_serial_build`.

## Q6. When must an output write pages again that Sphinx itself does not name?

Key points:

- (a) When the output is not in step with the doctrees (another builder changed them since it wrote), every page.
- (b) Otherwise, when the described objects differ from those before reading in reference, page, anchor, object type, MATLAB name or title, the pages that link to MATLAB objects; another change, such as a synopsis, writes none.
- (c) Otherwise no page. When a page was read or removed in the build, every output is taken out of step; the output that asked is then in step.
- (d) `replace_output_pages` stores the pages of an output and returns those stored before that are not among them, for the API pages that are gone.

Source: `sphinxcontrib/matlab/page_records.py`, `PageRecords.pages_to_write`, `_compared` and `PageRecords.replace_output_pages`; `tests/test_page_records.py`, `test_an_output_not_in_step_writes_every_page`, `test_an_output_in_step_writes_nothing_when_no_link_can_change`, `test_an_output_in_step_writes_the_linking_pages_when_a_link_can_change`, `test_a_read_page_takes_every_other_output_out_of_step` and `test_replace_output_pages_returns_the_pages_that_are_gone`. For (d), what the pages are for: `sphinxcontrib/matlab/html_output.md`, "API pages that are gone".
