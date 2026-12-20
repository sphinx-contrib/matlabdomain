# Reader questions for sphinxcontrib/matlab/apidoc/pages.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `build_pages` take and return, and what does it not do?

Key points:

- (a) It takes a `ProjectIndex`, the `FileTypes` and an `ApidocOptions` (group, separate, maxdepth, tocfile, page_size, private) and returns a `PageModel`: the pages sorted by name, by code point, and the `mat.apidoc` warnings as data.
- (b) Each `Page` has a `name` (its Sphinx document name relative to the output folder, with `/` and no suffix), a `template` (one of the five template names) and a `context`, the variables of that template by name.
- (c) It reads no file, parses nothing, imports no Sphinx and no jinja2 and gives nothing to a logger: the pages come from the index alone, and the same inputs give an equal result.

Source: `sphinxcontrib/matlab/apidoc/pages.py`, `build_pages`, `Page`, `PageModel`, `ApidocOptions`; `tests/test_apidoc_pages.py`, `test_the_model_reads_no_file`; `pyproject.toml`, the contract "The project model does not import Sphinx or docutils".

## Q2. Which files of the index does an API page list?

Key points:

- (a) A file whose record has a classification and is `listed`; so `Contents.m` and a file without a classification are not listed.
- (b) Not a method file of a class folder (`method_of` is set), and not a file below a private folder unless `private` is set; the other files of a class folder are listed, also without a class file.
- (c) Only a file whose object type has a `section`; the module names no object type of a file (function, class and the like), no file type and no extension, so a file type's own object type with a section is listed too.

Source: `sphinxcontrib/matlab/apidoc/pages.py`, `_listed_files`; `tests/test_apidoc_pages.py`, `test_which_files_are_listed`, `test_the_sections_follow_the_object_types` and `test_namespace_grouping_of_the_fixture`.

## Q3. In namespace grouping, which page does a file or a sidecar doc go on?

Key points:

- (a) Its page folder is its folder cut before the first class folder, so the files of a class folder go with the folder above it.
- (b) Its namespace is `FolderRecord.namespace` of the page folder without the private folders at its end; `None` is the global namespace, page `global`, titled `Global`, so `+for/` and `@Cls/private/` are in it.
- (c) A namespace spread over several folders is one group; sidecar docs, a README among them, are items of their namespace's page and get no page of their own.

Source: `sphinxcontrib/matlab/apidoc/pages.py`, `_page_folder`, `_namespace` and `_by_namespace`; `tests/test_apidoc_pages.py`, `test_namespace_grouping`.

## Q4. How are the pages named, and what keeps two names apart?

Key points:

- (a) Namespace pages are named by `output_names.namespace_page_names` (`global`, `a.b`), which gets the lower-case names of the pages of single files as `taken`; folder pages by one call of `output_names.api_page_names` (`a/+p/index`, the root folder `root`, or `~72oot` when the toc file is `root` or `root-<n>` in any case).
- (b) The page `n` of a split group is `<name>-<n>` from page 2 on; the root page is named the toc file, and a group's page that it would take is escaped (`~67lobal` for `tocfile = "global"`), so no two pages have one name in any letter case.
- (c) A collision that `api_page_names` reports gives one `mat.apidoc` warning, in both groupings.

Source: `sphinxcontrib/matlab/apidoc/pages.py`, `_by_namespace`, `_by_folder` and `_collision_warnings`; `sphinxcontrib/matlab/output_names.py`; `tests/test_apidoc_pages.py`, `test_the_names_of_ranged_pages_and_the_root_page_differ`, `test_a_namespace_page_does_not_take_the_name_of_a_file_page` and `test_collisions_are_warned_about_in_both_groupings`.

## Q5. How is a group with many items split over several pages?

Key points:

- (a) The items of a group are its listed files in the order of the sections, then its sidecar docs; a page holds at most `page_size` of them.
- (b) Each page has the sections of the files on it; its title ends in ` (<first>-<last>)` only when the group has several pages, and `first` and `last` count the items from 1 across the pages.
- (c) In folder grouping the folder's README is no item: only the first page gets it, as `readme`.

Source: `sphinxcontrib/matlab/apidoc/pages.py`, `_slices` and `_by_folder`; `tests/test_apidoc_pages.py`, `test_a_group_with_more_items_than_a_page_holds` and `test_a_folder_readme_is_on_the_first_page_only`.
