# Reader questions for sphinxcontrib/matlab/sidecars.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `mat:autosidecar` take as its argument, and what does it do when the argument names no sidecar doc?

Key points:

- (a) The argument is stripped; a quoted reference is read with `naming.read_quoted` and keeps the white space between its quotes, and one that does not close or has text after its closing quote finds nothing; the text is put in NFC and compared exactly with the texts of the references of `ProjectIndex.sidecars`: no lookup order, no current folder, and a file name alone finds only a file directly below the project root, whose reference it is.
- (b) The directive notes a lookup for its page (`records.note_lookup`) for every argument, found or not, so the page is read again when a sidecar doc is added or removed.
- (c) When nothing is found it writes no nodes and gives one `mat.sidecar` warning at the directive, which says why: when the text starts with the reference of a folder of the index that holds a `conf.py`, `<argument> is not a sidecar doc: <folder> has a conf.py, so its files are the pages of another Sphinx project.`; when the text does not end in a configured suffix, `<argument> is not a sidecar doc (see matlab_src_sidecar_suffixes).`; when no include pattern selects it, or an exclude pattern leaves it out, a message that names the setting (and the exclude pattern); otherwise, that no file below `matlab_src_code_project_root` has this path reference.

Source: `sphinxcontrib/matlab/sidecars.py`, `_wanted`, `AutoSidecar.run`, `_not_found` and `_reference_of`; `tests/test_sidecars.py`, `test_the_argument_is_the_text_of_a_reference`, `test_the_argument_is_put_in_nfc`, `test_a_lookup_is_noted_also_when_nothing_is_found` and `test_a_folder_of_another_sphinx_project_is_named`.

## Q2. How does a rendered sidecar doc get its title, its section and its anchor, with and without `:no-title:`?

Key points:

- (a) When a section is directly among the parsed nodes, the title is the text of the first section's title (`clean_astext`), or the file's name with a `mat.sidecar` warning when that title has no text, and the anchor is that section's first id; with `:no-title:` that section is replaced by what it holds without its title, and the anchor is empty.
- (b) Without a section, the title is the file's name; without `:no-title:` the nodes go into one new section titled with the file's name, noted as an implicit target, whose id is the anchor (`plain-rst` for `plain.rst`), with one `mat.sidecar` warning `<reference> has no heading; its file name is its title.` at the file's line 1; with `:no-title:` the nodes stay as parsed and the anchor is empty.
- (c) The sidecar doc's top heading becomes a section directly below the section the directive stands in; two top headings give two sections side by side, and the first is the title.

Source: `sphinxcontrib/matlab/sidecars.py`, `_titled` and `render`; `tests/test_sidecars.py`, `test_the_title_and_the_section`, `test_a_new_section_is_a_target_and_a_contents_entry` and `test_a_markdown_sidecar_doc_is_below_the_section_of_the_directive`.

## Q3. What does rendering a sidecar doc record in the page records?

Key points:

- (a) It notes the sidecar doc as rendered on the page with the stamp the index has for it (`note_rendered`), before the file is read, so the page is read again when the file changes.
- (b) It notes each missing link or image target of the rendering (`note_missing`, a `MissingTarget` with the sidecar doc's reference, whether it is an image, the target as written, and the file and line it is written in, which may be an included file), for the API check.
- (c) It describes the sidecar doc (`note_described`) with no MATLAB name, the object type `sidecar`, the page, the anchor, the title, and the file and line of the directive that asked, which may stand in another sidecar doc; a second rendering on one page renders it again, and links go to the first.

Source: `sphinxcontrib/matlab/sidecars.py`, `render`; `sphinxcontrib/matlab/page_records.py`, `Described`, `MissingTarget` and `PageRecords.note_described`; `tests/test_sidecars.py`, `test_rendering_notes_the_file_with_its_stamp_and_describes_it`, `test_missing_targets_are_noted_with_their_file_and_line`, `test_a_sidecar_doc_named_in_another_is_described_where_it_is_named` and `test_a_second_rendering_on_a_page_renders_it_again`.

## Q4. How is the file of a sidecar doc read and decoded, and what happens when that fails?

Key points:

- (a) Its bytes are read from the index's path; an `OSError` gives one `mat.parse_error` warning `<reference> cannot be read (<the system's message>).` at the file's line 1, marks the page to be read again in the next build (`env.note_reread`), and the result is an empty list with nothing described.
- (b) The bytes are decoded as UTF-8 whatever `matlab_src_encoding` says (`file_text.decode(data, "utf-8")`); a byte-order mark decides and is removed; bytes that cannot be decoded become U+FFFD with one `mat.encoding` warning `<reference> is not valid <encoding>; the invalid bytes are replaced.` at the line of the first such byte.
- (c) A file whose name ends in `.rst` is parsed with the directive's own state, so as reST on a reST page or in an `{eval-rst}` block of a MyST page (written directly in a MyST page, it is read as Markdown), and one that ends in `.md` with MyST, both through `embedded.parse_into` with the file as origin, so relative paths resolve from the sidecar doc's folder and warnings name its file and line.

Source: `sphinxcontrib/matlab/sidecars.py`, `render`; `sphinxcontrib/matlab/file_text.py`, `decode`; `tests/test_sidecars.py`, `test_a_file_that_cannot_be_read_is_a_warning_and_the_page_is_read_again` and `test_a_sidecar_doc_is_utf_8`.

## Q5. When is MyST needed, and how does the Markdown renderer differ from MyST's own?

Key points:

- (a) `myst_parser` is imported only when the first Markdown sidecar doc is rendered, never when the module or the extension is imported, so a project whose sidecar docs are all `.rst` builds without MyST.
- (b) The renderer is a subclass of MyST's `SphinxRenderer`, made inside the function that renders: the file's sections go below the element it is given, a MyST warning names the file being rendered and its line, and an `{eval-rst}` block reports its own lines.
- (c) A link MyST does not know is given to `embedded.link_node`, which makes a link to a sidecar doc, to a file of the index or a download; when it gives nothing, MyST handles the link as on a page and warns `myst.xref_missing` for a missing target.
- (d) The word count is not stored for the page, and the heading slugs of the file are kept on the page's document; `merge_slugs`, at `doctree-read`, puts them into `env.metadata[page]["myst_slugs"]` where the page has no such slug itself, for `:mat:sidecar:` links with a fragment.

Source: `sphinxcontrib/matlab/sidecars.py`, `_markdown`, `_renderer_class` and `merge_slugs`; `sphinxcontrib/matlab/extension.py`, `setup_with`; `tests/test_sidecars.py`, `test_importing_the_module_does_not_import_myst`, `test_rest_sidecar_docs_need_no_myst`, `test_links_of_a_markdown_sidecar_doc`, `test_a_warning_of_myst_names_the_sidecar_doc_and_its_line`, `test_the_word_count_and_the_slugs_are_not_the_page_s`, `test_a_slug_of_the_page_wins_over_one_of_a_sidecar_doc` and `test_merge_slugs_keeps_the_page_s_own`.

## Q6. How does the module keep sidecar docs out of Sphinx's own documents, and what does it check when the configuration is read?

Key points:

- (a) `exclusion(file_types)` is the `config-inited` callback, connected after the callback of `config`; it does nothing when `matlab_src_sidecar_suffixes` is empty.
- (b) With `".md"` among the suffixes and `myst_parser` not among the loaded extensions it raises a `ConfigError` (through `config.bad_value`): `matlab_src_sidecar_suffixes has '.md': add 'myst_parser' to extensions (pip install sphinxcontrib-matlabdomain[markdown]).`; with the project root on another drive than the Sphinx source folder it gives one `mat.sidecar` warning without a location and adds nothing.
- (c) It walks the project and appends to `exclude_patterns` one pattern for each sidecar doc and then one for each folder with a `conf.py`, in walk order, for those below the Sphinx source folder; the same files give the same list, so Sphinx does not see a changed config and read every page again.
- (d) A pattern is the path from the Sphinx source folder with `/`, with `*`, `?` and `[` written `[*]`, `[?]` and `[][]`, so it matches its own path.

Source: `sphinxcontrib/matlab/sidecars.py`, `exclusion` and `_pattern`; `sphinxcontrib/matlab/extension.py`, `setup_with`; `tests/test_sidecars.py`, `test_a_pattern_matches_its_own_path`, `test_the_exclusion_adds_each_sidecar_doc_and_each_other_project`, `test_the_exclusion_adds_nothing_for_a_root_outside_the_source_folder`, `test_without_suffixes_the_exclusion_does_nothing`, `test_markdown_without_myst_is_an_error` and `test_a_root_on_another_drive_is_a_warning_and_adds_nothing`.
