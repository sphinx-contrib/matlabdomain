# Reader questions for sphinxcontrib/matlab/html_output.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. Which builds write the stable addresses, and what happens to the files of an earlier build when another kind of build runs in the same output folder?

Key points:

- (a) Only a build for which `domain.writes_stable_addresses(builder)` is true writes them: an HTML run (`config.Run.HTML`) by the builder named `html` or `dirhtml`, with `matlab_stable_urls` true and an `out_suffix` that can name an address file; with such a builder and the setting true but a suffix that cannot, `builder-inited` gives the `mat.stable_url` warning "no stable addresses: html_file_suffix ..." and nothing is written.
- (b) An HTML run that writes no stable addresses (`singlehtml`, or `matlab_stable_urls = False`) removes at `build-finished`, by their marker, every file of the module below `mat/`, `404.html` and `_static/mat_urls.js` (CHF-32).
- (c) A build that is no HTML run (`text`, EPUB, LaTeX) writes and removes none of these files, so the files of an earlier HTML build in the same folder stay.

Source: `sphinxcontrib/matlab/html_output.py`, `_Build.builder_inited`, `_Build.updated`, `_Build.finished` and `_remove_all`; `sphinxcontrib/matlab/domain.py`, `writes_stable_addresses`; `tests/test_html_output.py`, `test_a_second_build_in_the_same_folder` and `test_a_suffix_that_cannot_name_an_address_file_gives_a_warning`.

## Q2. In a build with stable addresses, which files are written for one object and for one MATLAB name, and where do they lead?

Key points:

- (a) Each addressed object (each entry of the domain's `get_objects()`, so no sidecar doc) gets the redirect file `<address><out_suffix>`, with the address `mat/ref/<folders>/<last segment>` from `output_names.ref_addresses` over all of them; it leads to the object's page and anchor, by a relative URL from the file's own URL, which carries `html_link_suffix`.
- (b) Each MATLAB name of `domain.name_objects` (not private) gets `<address><out_suffix>`, with the address `mat/name/<name>` from `output_names.name_addresses`: a redirect file when it has one object, a chooser page that lists each object's reference, object type and target when it has two or more. Case twins (names or references that differ only in case) keep their exact addresses, and share one chooser page, spelled as the first in sorted order, only where `owned_files.folds_case` finds that the output folder takes them as one (ADR 0005).
- (c) A chooser page is themed, given to Sphinx at `html-collect-pages` as `(address, {"title", "body"}, "page.html")`, when the builder writes page `mat/name/x` to `mat/name/x<out_suffix>` and links it as `mat/name/x<link_suffix>` (`html`); otherwise (`dirhtml`) `build-finished` writes a plain file.

Source: `sphinxcontrib/matlab/html_output.py`, `_make_plan`, `_redirect`, `_chooser_body`, `_plain_chooser`, `_themed` and `_Build.collect_pages`; `tests/test_html_output.py`, `test_an_html_build_writes_every_file_of_the_stable_addresses` and `test_a_dirhtml_build_writes_plain_chooser_pages`.

## Q3. How do the inventory and the "¶" links of objects change in a build with stable addresses?

Key points:

- (a) At `build-finished` the module reads `objects.inv` and points each `mat` item whose name is the reference of an addressed object to `output_names.address_uri` of that object's own address; an address whose file could not be written keeps the page's address.
- (b) For each name with several objects whose chooser page was written, it adds `<name> mat:<object type> -1 <address of the name> -` for each object type among them, unless an item of that name and type is already there.
- (c) At `html-page-context` each `<a class="headerlink" href="#mat-...">` of an addressed object gets the relative URL of its name's address when `name_objects` has this object alone for its name, and of its own address otherwise; other links stay.

Source: `sphinxcontrib/matlab/html_output.py`, `_inventory`, `_make_plan` (`permalinks`) and `_Build.page_context`; `tests/test_html_output.py`, `test_an_html_build_writes_every_file_of_the_stable_addresses`, `test_no_chooser_item_where_an_item_of_that_name_and_type_exists` and `test_an_address_that_could_not_be_written_keeps_the_page_address`.

## Q4. What happens when a path the build is about to write already holds something the module did not write?

Key points:

- (a) A file is the module's when it carries the text `sphinxcontrib-matlabdomain stable address` anywhere (`owned_files.is_owned` with `MARKER`), or when it is a `mat/choosers.json` that is no JSON.
- (b) A link at the path or on the way to it below the output folder, and a file without the marker, are in the way: a `ConfigError` "matlab_stable_urls: '<path>' is in the way of a file of the stable addresses ..." through `config.bad_value`, and nothing is written over. A folder at the path of a file is in the way at `builder-inited` (the script, `mat/refs.js`, `mat/choosers.json`), at `html-collect-pages` and at `build-finished`, not at `env-get-updated`, whose clearing comes after its check.
- (c) It is checked at `builder-inited` (`mat`, `_static/mat_urls.js`, `mat/refs.js`, `mat/choosers.json`), at `env-get-updated` for the paths below `mat/` before the clearing, at `html-collect-pages` for the chooser pages, and at `build-finished` before the first write.
- (d) A `404.html` that is not the module's, or that is a link, stays without an error, and the build writes none.

Source: `sphinxcontrib/matlab/html_output.py`, `_owned`, `_is_state`, `_blocker`, `_check`, `_not_found_is_ours` and the callbacks of `_Build`; `tests/test_html_output.py`, `test_a_file_in_the_way_is_an_error_and_nothing_is_written_over`, `test_a_link_on_the_way_of_a_file_is_in_the_way`, `test_a_404_page_of_the_project_stays` and `test_a_404_page_that_is_a_link_stays_and_is_not_opened`.

## Q5. How does an incremental build end with the files of a clean build?

Key points:

- (a) `env-get-outdated` remembers the described objects and a copy of `env.all_docs`; `env-get-updated` calls `records.pages_to_write` once in every build, with the output (builder name and normcased absolute folder), the described objects from before reading, and whether `env.all_docs` changed since then, so a page that links to an object that moved is written again.
- (b) In a build with stable addresses, `env-get-updated` first removes every marked file below `mat/` that this build does not write, then every empty folder below `mat/`, entering no link; `build-finished` sweeps once more after it writes.
- (c) A file is written only when its bytes changed (`owned_files.write_if_changed`), so it keeps its time stamp; `mat/choosers.json` says what the themed chooser pages were made from, and when it matches, the pages exist and no page of a document was written, no chooser page is given to Sphinx; when they are not current, the root document is added to the pages to write.

Source: `sphinxcontrib/matlab/html_output.py`, `_Build.outdated`, `_Build.updated`, `_current`, `_write` and `_Build.collect_pages`; `tests/test_html_output.py`, `test_an_incremental_build_writes_what_a_clean_build_writes`, `test_a_page_that_links_is_written_again_when_its_target_moves`, `test_chooser_pages_that_are_current_are_not_written_again` and `test_stale_files_and_empty_folders_are_cleared_before_the_build_writes`.

## Q6. What does the module remove that it did not write, and when?

Key points:

- (a) In an HTML run, `env-get-updated` removes the HTML (`builder.get_outfilename`) and the source copy `_sources/<page><suffix><html_sourcelink_suffix>` (one suffix when the two are equal) of each API page that this output wrote before and that is no longer a document, and then the folders this leaves empty, up to the output folder.
- (b) The API pages are the documents whose source is below the folder `matlab_apidoc_output_dir` names from the Sphinx source folder (it may be that folder itself) and whose first line is `.. Generated by scmd apidoc.` (`owned_files.API_PAGE_MARKER`); there are none when the setting is `None` or not registered, or names a folder outside; `records.replace_output_pages` gives those that are gone.
- (c) A page that lost its marker but is still a document keeps its HTML, and nothing reached through a link is removed.

Source: `sphinxcontrib/matlab/html_output.py`, `_api_pages`, `_remove_gone_api_pages` and `_remove_page_file`; `tests/test_html_output.py`, `test_the_html_of_an_api_page_that_is_gone_is_removed`, `test_the_folders_an_api_page_leaves_empty_are_removed` and `test_the_html_of_an_api_page_reached_through_a_link_stays`.
