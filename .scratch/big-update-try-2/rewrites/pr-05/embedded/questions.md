# Reader questions for sphinxcontrib/matlab/embedded.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does a caller give `parse_into`, and what does it get back?

Key points:

- (a) The `state` of the directive that asks, the lines as a docutils `StringList` in which every line carries its own source and line (`lines_from` makes them for one text), and an `Origin`: the file's path, the file line of each line, and the reference of the object whose help text it is (`None` for a whole file).
- (b) An optional `parse` that turns the lines into nodes below an element, which `sidecars` uses for Markdown; without it the lines are reST, parsed with section titles allowed.
- (c) It returns `Parsed`: the nodes, the targets that do not exist as `Missing` (`LINK` or `IMAGE`, the target as written, the file and the line it is written at), and whether the text was refused.
- (d) The callers are the documenters, for what an auto directive wrote, and `sidecars`, which notes each `Missing` for the API check.

Source: (a) to (c) `sphinxcontrib/matlab/embedded.py`, `Origin`, `lines_from`, `Missing`, `Parsed`, `Parse` and `parse_into`; `tests/embedded_probe.py`; `tests/test_embedded.py`, `test_an_origin_gives_the_source_and_the_line_of_each_line` and `test_links_of_a_caller_s_parse`. (b) and (d) `sphinxcontrib/matlab/sidecars.md`, Purpose and steps 4 and 5 (the Markdown `parse`, `note_missing`); `sphinxcontrib/matlab/documenters.md`, `parse_result`; `docs/developer-guide/architecture.md`, the layers table and "It is described".

## Q2. Help text of `tools/f.m` holds `.. image:: img/pic.png`. Which file is shown, and what happens when it does not exist?

Key points:

- (a) The path resolves from the folder of the file it is written in, `tools/img/pic.png`, on every page; in a file that the help text includes, from the included file's own folder (E2E-F4, CHF-30).
- (b) The node's address becomes `/` and the file's path from the Sphinx source folder, which Sphinx reads as a path from that folder, so it copies the file into the build; a name ending in `.*` is matched in the file's folder.
- (c) A missing image is rewritten too, so Sphinx's `image.not_readable` warning names where it was looked for, and it is a `Missing(IMAGE)` with the file and line it is written at.
- (d) A target with a URL scheme, one starting with `/`, or an absolute path is left as written, and so is one on another drive than the Sphinx source folder.

Source: `sphinxcontrib/matlab/embedded.py`, `_resolve_paths`, `_resolve_file`, `_left_as_written`, `_from_srcdir` and `_exists`; `tests/test_embedded.py`, `test_paths_in_help_text_and_in_what_it_includes_resolve_from_their_files`, `test_a_warning_names_the_file_and_line_it_is_about` (the `image.not_readable` warning), `test_an_image_path` and `test_an_image_on_another_drive_is_left_as_written`.

## Q3. What does a relative link in a sidecar doc, such as `` `the guide <guide.md>`_ ``, become?

Key points:

- (a) A link to a sidecar doc of the index becomes a `mat` reference of the role `sidecar`, with its fragment as `reftargetid`; without its own text it shows the sidecar doc's title.
- (b) A link to a file of the index becomes a `mat` reference of the role `obj`, with the link's own text or else the file's MATLAB name.
- (c) A link to another file that exists becomes a download of it.
- (d) A link to nothing that exists stays as written without a warning (CHF-35, wontfix), is a `Missing(LINK)`, and its path is noted as a dependency so the page is read again until the file exists.

Source: `sphinxcontrib/matlab/embedded.py`, `link_node`, `_reference` and `_resolve_link`; for the title in (a), `sphinxcontrib/matlab/domain.py`, `_MatlabDomain._sidecar` (`described.title` when the node is not explicit); `tests/test_embedded.py`, `test_rest_hyperlinks_in_a_sidecar_doc`, `test_links_of_a_caller_s_parse` and `test_a_link_outside_parse_into_is_no_missing_of_a_call`; for CHF-35 in (d), the ticket `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, "Kept as pinned (`wontfix`)".

## Q4. Which lines count as embedded text, and how does `.. include::` in them find its file?

Key points:

- (a) Embedded text is every line of help text (its source names an object) and every line of the origin's file, and every line of a file that embedded text includes; lines of the page, of files the page includes and of any other file are parsed as Sphinx parses them.
- (b) While it parses, `parse_into` puts its own `env.relfn2path` in place: a directive that asks without a page name while the line being parsed is embedded text gets the name resolved from the folder of that line's file.
- (c) Afterwards, also when parsing raises, it puts back `env.relfn2path`, docutils' reporter and the document's source; inside a nested call the outer call's rule holds again once the inner one ends.
- (d) The state of the running calls is in `env.temp_data`, which Sphinx empties for each page; nothing is in a module-level variable.

Source: `sphinxcontrib/matlab/embedded.py`, `_relfn2path`, `_Run`, `_runs` and `parse_into`; `_help_files`; `tests/test_embedded.py`, `test_lines_of_the_page_are_parsed_as_sphinx_parses_them`, `test_a_file_the_page_includes_is_parsed_as_sphinx_parses_it`, `test_what_is_changed_is_put_back_when_the_parse_raises` and `test_a_nested_call_resolves_its_paths_once`.

## Q5. Where does a warning about help text, a sidecar doc or a file they include point?

Key points:

- (a) A warning of docutils or Sphinx in help text reads `<file>:docstring of <reference>:<line>`: the source of each line is `domain.help_source(path, reference)` and the line is the file's.
- (b) A warning of docutils or Sphinx in a sidecar doc or an included file reads `<file>:<line>`, also in an included file and in the lines after an include (LOC-1): the reporter takes the source and line of each line from the lines themselves.
- (c) A `mat.*` warning about embedded text, such as `help_text`'s `mat.ambiguous` or the refusal of `embedded`, reads `<file>:<line>`, the one form `reporting` words.
- (d) `<file>` is the absolute path with `/` on every system.

Source: (a), (b) and (d) `sphinxcontrib/matlab/embedded.py`, `Origin.source`, `lines_from` and `parse_into` (`switch_source_input`); `sphinxcontrib/matlab/domain.py`, `help_source`; `tests/test_embedded.py`, `test_a_warning_names_the_file_and_line_it_is_about`; the ticket `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, LOC-1. (c) `sphinxcontrib/matlab/reporting.py`, `_location` and `warn`; `help_text.py`, `render` (the warning's path and line); `domain.py`, `warning_at`; `tests/test_embedded.py`, `test_a_text_that_is_being_rendered_is_refused`.

## Q6. When does `parse_into` refuse a text, and what does a user see then?

Key points:

- (a) When a call with an equal path and object reference is already running for this page, as when a directive in a help text comes round to its own object, or a sidecar doc names itself.
- (b) It gives `mat.directive`, `<text> is already being rendered here and cannot be rendered inside itself`, where `<text>` is `the help text of <reference>` or, for a whole file, its path below the project root with `/`.
- (c) The warning is at docutils' place for the state, the last line of the directive that asked; nothing is parsed, and `Parsed` has no nodes and `refused` set.
- (d) So nesting ends: the depth is at most the number of help texts and sidecar docs, and the module has no recursive function.

Source: `sphinxcontrib/matlab/embedded.py`, `parse_into` and `_text_of`; `tests/test_embedded.py`, `test_a_text_that_is_being_rendered_is_refused`; the ticket `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, "A text that is already being rendered is refused with a warning, so nesting ends".
