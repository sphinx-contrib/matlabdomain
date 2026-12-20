# Reader questions for sphinxcontrib/matlab/documenters.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. A file type brings its own object class. What does its page module write so that its objects get an auto directive, and what is refused?

Key points:

- (a) A subclass of `MatDocumenter` with `object_class` set; with `autos` left empty it gets `mat:auto<name>` for every object type of that class, and with `autos` set it gets exactly those `Auto(name, accepts, writes)`.
- (b) The documenter goes into a `Pages(documenters, callbacks)`, which `extension.setup_with` is given among its page parts; `setup_with` registers each directive that `auto_directives` makes as `mat:<name>` and connects the callbacks after the core's own.
- (c) `auto_directives` raises `ValueError` for a documenter without an object class, for `autos` that lack `auto<name>` of an object type of the class that is no member type, and for an `Auto` that accepts an object type of another class; `setup_with` turns each into an `ExtensionError` and registers nothing.

Source: `sphinxcontrib/matlab/documenters.py`, `Auto`, `Pages`, `Callback`, `MatDocumenter.auto_for` and `auto_directives`; `sphinxcontrib/matlab/extension.py`, `_checked` and `setup_with`; `tests/toy_pages.py`; `tests/test_documenters.py`, `test_auto_directives_refuses` and `test_the_default_auto_directives_are_derived_from_the_object_types`; `tests/test_extension.py`, `test_page_parts_that_do_not_fit_are_refused`.

## Q2. `.. mat:autofunction:: name` is given a name. How is the object found, and what does each kind of miss give?

Key points:

- (a) It notes one lookup of the page and calls `resolution.resolve` on the project's name table with the context of the page (`domain.context`) whose `accepts` is the directive's `Auto.accepts`; a file found is read through `load`, which notes each file it was made from with `note_rendered`.
- (b) Several objects: `mat.ambiguous` with `resolution.advice`; nothing at all: `mat.not_found`, whose text names `matlab_src_code_project_root` when it is not set. In both, nothing is written.
- (c) A name that finds only an object of another type: `mat.directive`, `mat:autofunction cannot document <reference>, whose object type is <label>, not function`; nothing is written.
- (d) A file that its file type gave no object type (a file without a classification) is documented without content, as the directive's own type (`Auto.writes`, else the first type it accepts); a directive of a member type gives `mat.not_found` for such a file.

Source: `sphinxcontrib/matlab/documenters.py`, `find_object`, `_unclassified`, `_member_subject`, `_not_found`, `_cannot_document` and `load`; `tests/test_documenters.py`, `test_a_name_that_is_not_one_object_of_the_directives_types_is_a_warning`, `test_without_a_project_root_the_warning_names_the_setting`, `test_a_file_without_a_classification_is_documented_without_content` and `test_the_files_a_page_shows_are_noted_and_one_lookup_each`.

## Q3. What lines does a documenter write for one object, in what order, and who parses them?

Key points:

- (a) An empty line, then `.. mat:<type>:: <name><signature>`: the type is `Auto.writes`, else the object's own; the name is the MATLAB name, or the quoted text of the reference without one.
- (b) Its options: `:no-index:` when asked, `:reference:` with the quoted reference (so the description is that object), the documenter's flags and `:annotation:`; then, indented, the documenter's lead lines, the help text, the content of the directive and the members.
- (c) The help text is rendered by `help_text.render` with the settings of the config, then `autodoc-process-docstring` is emitted, and each line keeps the source `<file>:docstring of <reference>` and its line in the file (`help_text.follow` for lines a callback rewrote).
- (d) Nothing is parsed by the documenter: the auto directive parses the whole result once, with `embedded.parse_into`, inside `domain.written_at` of the directive, so every description is recorded at the directive a person wrote.

Source: `sphinxcontrib/matlab/documenters.py`, `MatDocumenter.generate`, `add_directive_header`, `format_name`, `_add_help`, `AutoDirective.run` and `parse_result`; `tests/test_documenters.py`, `test_a_function_is_written_with_its_signature_help_and_content`, `test_each_help_line_has_the_source_and_line_of_its_file` and `test_the_two_events_may_change_the_signature_and_the_lines`.

## Q4. Where does the signature that `mat:autofunction` shows come from?

Key points:

- (a) A signature written in the directive's argument wins: `name(arguments) -> text`, with no parentheses inside the arguments; a quoted reference may stand for the name, and a `(` inside its quotes is no argument.
- (b) Otherwise, with Sphinx's `autodoc_docstring_signature` on, a first help line that is the function's name (after optional names ending in `.`), optionally followed by `(arguments)` and, only after them, `-> text`, is read as the signature, and that line and the blank lines after it are left out of the help. A line with the name alone is left out too, and the arguments then come from the code.
- (c) Otherwise the names of the function's inputs, as `(a, b)`; a function without inputs shows `()` from its object type; outputs and what an `arguments` block declares are not shown (CHF-10).
- (d) `autodoc-process-signature` is emitted with the arguments and the text, and a pair it returns replaces both.

Source: `sphinxcontrib/matlab/documenters.py`, `split_argument`, `_help_signature`, `MatDocumenter.generate` and `format_signature`, `FunctionDocumenter.format_args`; for the `()` in (c), `sphinxcontrib/matlab/domain.py`, `ObjectDirective.handle_signature` (the `object_type.parentheses` branch); `tests/test_documenters.py`, `test_split_argument`, `test_the_signature_comes_from_the_directive_the_help_or_the_code`, `test_a_function_without_inputs_has_no_arguments_but_its_parentheses` and `test_the_two_events_may_change_the_signature_and_the_lines`; the ticket `.scratch/big-update-try-2/issues/07-pr-06-documenters.md`, CHF-10.

## Q5. How are the options of a documenter decided, and what happens with a wrong one?

Key points:

- (a) The defaults are the entries of `autodoc_default_options` that the documenter's `option_spec` has and that are not `False`; `:no-<option>:` drops a default; a written value replaces it, and one that starts with `+` adds its names to the default's.
- (b) An option the spec does not have, or a value its converter refuses, is an error at the directive (`mat.directive`, printed as `ERROR:`, `An option to <directive> is either unknown or has an invalid value: <reason>`), and the directive writes nothing.
- (c) `friend-members` is read as `access-list-members`; `inherited-members` is dropped while `matlab_inherited_members` is off, and written in a directive it warns `mat.directive`.
- (d) A documenter run inside another reads its options afresh from the defaults, and gets only the converted values the outer one hands on by name.

Source: `sphinxcontrib/matlab/documenters.py`, `read_options`, `directive_options` and `run_inside`; `tests/test_documenters.py`, `test_read_options`, `test_read_options_refuses` and the option rows of `test_a_name_that_is_not_one_object_of_the_directives_types_is_a_warning`.

## Q6. A documenter of an object with members calls `select_members`. Which members does it get back, and in what order?

Key points:

- (a) Without `:members:`, none; with `:members:` alone, every candidate; with names, those named, and the names no candidate has are returned as `missing`. `:exclude-members:` removes those it names.
- (b) Only when `:members:` has no names, access decides: a private member needs `:private-members:`, a protected one `:protected-members:`, else a hidden one `:hidden-members:`, else one with a list of classes `:access-list-members:`.
- (c) A member is kept when it has help or `:undoc-members:` is set; `autodoc-skip-member` is emitted for each and a `True` or `False` it returns decides.
- (d) The order is `:member-order:`, else `autodoc_member_order`: `alphabetical` by the first name, `groupwise` by the caller's group and then alphabetically, `bysource` as given.

Source: `sphinxcontrib/matlab/documenters.py`, `select_members`, `_access_passes`, `_allowed` and `_sorted`; `tests/test_documenters.py`, `test_select_members`, `test_select_members_reports_names_no_candidate_has`, `test_select_members_groupwise_and_documented` and `test_autodoc_skip_member_decides`.
