# Reader questions for sphinxcontrib/matlab/filetypes/mlapp.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What object type does the module declare, and what does a build get from it?

Key points:

- (a) `APPLICATION` is an `ObjectType` named `application` whose object class is `model.FileObject`, with the role `app`, the section `Apps` and the index text `%s (application in %s)`, and without parentheses, so an app's signature and link text have no `()`.
- (b) The core derives the directives `mat:application` and `mat:autoapplication` and the role `:mat:app:` from that object type; no other module types these words in.
- (c) An app has no page part and no members: the core's documenter of plain files renders a `FileObject`.

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, `APPLICATION` and `MlappFileType`; `tests/test_mlapp_file_type.py`, `test_the_object_type_of_an_app` and `test_the_declarations`; the ticket `.scratch/big-update-try-2/issues/12-pr-11-mlapp.md`, "What to build" and "Wiring".

## Q2. How does `classify` decide that a `.mlapp` file is an app, and what does it return when it is not?

Key points:

- (a) It calls `container.read_parts(file.path, ())`, which reads no part: a zip container within the limits is `Classified(APPLICATION)`, listed, with `folder_help` and `help_only` false, even when it has no metadata part.
- (b) When `container` refuses the file (`ContainerError`, such as a file that is no zip or is empty), it returns no object type and one `mat.parse_error`: `<reference> <reason>; it is left out of folder listings and API pages.`, with the file's path and no line.
- (c) An `OSError` of a file that cannot be opened is not caught: the guard of `filetype` (`classify_file`) turns it into a `Failed` result for a file that cannot be read.

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, `MlappFileType.classify`; `tests/test_mlapp_file_type.py`, `test_classify_takes_every_zip_container`, `test_classify_reads_no_part`, `test_classify_reports_any_container_error` and `test_a_file_that_cannot_be_opened_is_an_os_error`.

## Q3. What MATLAB name does an app get in a plain folder, a namespace folder, a private folder and a class folder?

Key points:

- (a) `naming.matlab_name` names it with `is_class` true wherever it is, since an app defines a class: `apps/Viewer.mlapp` is `Viewer`, `+pkg/App.mlapp` is `pkg.App`, and `tools/private/Dialog.mlapp` has no MATLAB name, because MATLAB does not call a class below a private folder.
- (b) In a class folder only an app with the folder's name has a MATLAB name (`@Panel/Panel.mlapp` is `Panel`); `@Cls/Panel.mlapp` has none, with the reason `a class in @Cls must be named Cls`; an app is never a class member (`class_member` is false).
- (c) An app with no MATLAB name gets one `mat.not_callable` warning, `<reference> is not callable in MATLAB <version> (<reason>); it is documented by its path reference.`, except below a private folder; `name` reads no file.

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, `MlappFileType.name`; `tests/test_mlapp_file_type.py`, `NAMES`, `test_the_names_of_an_app`, `test_the_reason_of_an_app_that_is_not_callable` and `test_name_reads_no_file`.

## Q4. Where does an app's help text come from, and in what order?

Key points:

- (a) `parse` reads the parts `metadata/appMetadata.xml` and `metadata/coreProperties.xml` in that order with `container.read_parts`, and the `description` element of each with `container.xml_texts`; it does not read `matlab/document.xml`, which may be missing.
- (b) The help text is the description of `coreProperties.xml` (the summary), then that of `appMetadata.xml` (the description), with one empty line between; an empty text is left out, both empty give `""`, and the texts are not stripped.
- (c) The object is a `FileObject` of `APPLICATION` with the key `""`, no members, and `line` and `help_line` `None`.

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, `MlappFileType.parse`; `tests/test_mlapp_file_type.py`, `HELP_TEXTS`, `test_the_help_text_is_the_summary_then_the_description`, `test_parse_reads_no_document_part`, `test_parse_reads_the_two_metadata_parts_in_order` and `test_the_object_of_an_app`.

## Q5. What does `parse` return when an app's metadata cannot be read?

Key points:

- (a) Any `ContainerError` from `read_parts` or `xml_texts` gives `ParsedFile(APPLICATION.empty())` with exactly one `mat.parse_error`, `<reference> <reason>; it has no help text.`, with the file's path and no line.
- (b) The reason is `container`'s words for the first problem found, such as `has no part metadata/appMetadata.xml`, `has invalid XML in metadata/appMetadata.xml (<parser message>)` or `has a DTD or entity declaration in <part>`; a file that is no zip gives `is not a zip container` here too.
- (c) Nothing raises out of `parse` but the `OSError` of a file that cannot be found or opened (from `stat` or `open` in `container.read_parts`); a failure while reading the zip or a part is a `ContainerError`, and so the warning of (a).

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, `MlappFileType.parse`; `sphinxcontrib/matlab/container.py`, `read_parts` and `_read_part`; `tests/test_mlapp_file_type.py`, `BROKEN`, `test_a_metadata_part_that_cannot_be_read_gives_one_warning`, `test_parse_reports_any_container_error`, `test_a_file_that_is_no_zip_gives_the_warning_of_parse_too` and `test_a_file_that_cannot_be_opened_is_an_os_error`.

## Q6. What may the module import, and what does it promise to the core as a file type?

Key points:

- (a) Of the package it imports only `filetype`, `model`, `naming` and `container`, and nothing outside the package but (at most) the standard library: no Sphinx, no docutils and no other file type.
- (b) It keeps no state: the settings and the classification it is given do not change what `classify` and `parse` return, and two instances give equal results.
- (c) It is added to the build by `file_type_list.file_types()`, after `.m`, with one import and one entry in that list, and no other module changes: a file type is an add (decision 18, ADR 0003).

Source: `sphinxcontrib/matlab/filetypes/mlapp.py`, its imports; `pyproject.toml`, the import-linter contracts "File types do not import each other" and "The project model does not import Sphinx or docutils"; `tests/test_mlapp_file_type.py`, `test_the_instance_holds_nothing`, `test_the_settings_and_the_classification_change_nothing` and `test_two_instances_give_equal_results`; `sphinxcontrib/matlab/file_type_list.py`; `.scratch/big-update-try-2/decisions.md`, decision 18.
