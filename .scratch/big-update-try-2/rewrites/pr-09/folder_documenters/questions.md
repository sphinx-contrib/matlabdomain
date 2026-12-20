# Reader questions for sphinxcontrib/matlab/folder_documenters.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

The question on the names in `:members:` was not approved in three rounds and is left out (spec-rewrite.md, "Approving the questions").

## Q1. How do the documenters get into `mat:autofolder` and `mat:autonamespace`, and what does `directives` refuse?

Key points:

- (a) `extension.setup_with` calls `directives(documenters)` once with the documenters of every page part; it returns two directive classes, `AutoFolder` and `AutoNamespace`, which `setup_with` registers as `mat:autofolder` and `mat:autonamespace`.
- (b) `directives` keeps each documenter by its object class (`object_class`), leaves out a documenter without one, and each call makes two new classes that hold that mapping; the module keeps no state and names no documenter, so a file type's documenter is used in a listing without a change to the module.
- (c) Two documenters of one object class raise `ValueError` with the text `<A> and <B> both render <Class>.` (for example `FunctionDocumenter and Twin both render FunctionObject.`).

Source: `sphinxcontrib/matlab/folder_documenters.py`, `directives`; `sphinxcontrib/matlab/extension.py`, `_checked` (`folder_documenters.directives(every)`), which `setup_with` calls once, and `_LISTINGS` with the registration in `setup_with`; `tests/test_folder_documenters.py`, `test_directives_makes_two_new_classes_that_hold_the_documenters`, `test_directives_refuses_two_documenters_of_one_object_class`, `test_the_module_knows_no_documenter` and `test_a_folder_listing_renders_each_file_with_its_own_documenter` (the made-up file type's gadget is listed).

## Q2. With `:members:` alone, which files does a listing show, and which does it note?

Key points:

- (a) A folder listing has only the files directly in the folder (`index.files_in`): no subfolder is listed, not `private/`, a plain subfolder, a class folder or an inner namespace.
- (b) A namespace listing has the files directly in each of the namespace's folders and the class file of each class folder directly in one of them; when shown files of two or more folders have one name without extension, each is listed and one `mat.ambiguous` warning names them: `'<namespace>.<name>' matches several objects: <references>; each is documented; link to one by its path reference`.
- (c) A file is shown only when it has a classification, its object class has a documenter in the mapping, its record is `listed` (so `Contents.m` is not), and its help text is not blank unless `:undoc-members:` is given.
- (d) Every file the listing considers (the files directly in its folders, and for a namespace the class files) is noted with `records.note_rendered` for the page, shown or not; without `:members:` nothing is noted or listed.

Source: `sphinxcontrib/matlab/folder_documenters.py`, `FolderDocumenter._files`, `NamespaceDocumenter._files`, `FolderDocumenter._candidates`, `FolderDocumenter.document_members` and `NamespaceDocumenter._warn_several`; `sphinxcontrib/matlab/index.py`, `ProjectIndex.files_in` (every file directly in a folder) and `ProjectIndex.folders_in` (the folders directly in a folder); `sphinxcontrib/matlab/documenters.py`, `select_members`; `tests/test_folder_documenters.py`, `test_a_listing_leaves_out_what_is_not_listed_or_has_no_help`, `test_a_namespace_lists_all_its_folders_and_their_classes`, `test_a_folder_listing_lists_no_class_folder`, `test_the_files_of_a_listing_are_noted_shown_or_not`, `test_without_members_nothing_is_listed_or_noted` and `test_a_documenter_that_is_not_given_is_not_listed`.

## Q3. What do `:exclude-members:`, the access options and `autodoc-skip-member` do to a listing, and in what order are its files written?

Key points:

- (a) `documenters.select_members` decides: `:exclude-members:` leaves files out by name and the access options do nothing to a file; `autodoc-skip-member` is called with `folder` or `namespace`, the file's name without extension, its parsed object, the decision so far and the listing's options, and an answer other than `None` decides.
- (b) The order is `:member-order:`, else `autodoc_member_order`; `alphabetical` sorts by the name without extension, in code-point order (upper case before lower case), then by the text of the path reference.
- (c) `groupwise` sorts first by the `member_order` of each file's documenter (for example a script's 0 before a function's 30), then as `alphabetical`.
- (d) `bysource` is the order of the texts of the files' path references (`f/C.m`, `f/a.toy`, `f/b.m`).

Source: `sphinxcontrib/matlab/folder_documenters.py`, `FolderDocumenter._candidates` (sorted by `str(each.reference)`) and `document_members` (`group=`); `sphinxcontrib/matlab/documenters.py`, `select_members`, `_sorted`, `MatDocumenter.member_order` (0) and `FunctionDocumenter.member_order` (30); `sphinxcontrib/matlab/model.py`, `access` (an object that is no method, property or event is public); `tests/test_folder_documenters.py`, `test_the_order_of_a_listing`, `test_bysource_follows_the_texts_of_the_references` and `test_the_skip_event_gets_the_listing_and_decides`.

## Q4. What does the documenter write for a listing, and which options reach each listed file?

Key points:

- (a) It writes `.. mat:folder:: <path reference>` (quoted when it needs quotes) (or `.. mat:namespace:: <MATLAB name>`), then `:no-index:` when `no-index` or `noindex` is set, `:synopsis:`, `:platform:` and `:deprecated:` as given, then the directive's content not indented, so the content and the listed files follow the description and are not inside it.
- (b) Each selected file is written by `documenters.run_inside` with the documenter of its object class and the `Auto` that the documenter's `auto_for` gives for the file's object type (so a script is written as `mat:script`, not `mat:data`).
- (c) Handed on to each file's documenter are `members` as `ALL` and every option of `documenters.MEMBER_OPTIONS` set at the listing, each only if the documenter's own option spec has it; so a class in a listing shows its members. Its other options come from `autodoc_default_options`, never from the listing.

Source: `sphinxcontrib/matlab/folder_documenters.py`, `FolderDocumenter.generate`, `NamespaceDocumenter._header` and `FolderDocumenter.document_members` (`handed_on`); `sphinxcontrib/matlab/documenters.py`, `run_inside`, `read_options`, `MatDocumenter.auto_for` and `ScriptDocumenter.autos`; `tests/test_folder_documenters.py`, `test_a_folder_listing_renders_each_file_with_its_own_documenter` (`script run_me`), `test_options_reach_the_description_and_the_files` and `test_a_namespace_lists_all_its_folders_and_their_classes` (the class shows its property `Size`).

## Q5. How is the argument of each directive read, and what warnings does a bad argument give?

Key points:

- (a) `mat:autofolder` reads its argument as `mat:folder` does, with `domain.folder_argument`: `.` or `./` is the project root, a path reference is found with or without its last `/`, and the MATLAB name of a namespace with one folder is accepted; a name of several folders gives `mat.ambiguous`, and a text that cannot be a folder (`a//b`, a quote that does not close, the path of a file) gives `domain`'s `mat.directive`; then nothing is written.
- (b) A folder the project does not have gives the `mat.not_found` warning of `documenters.not_found` with this module's advice: `don't know which object to document for '<argument>' (use a path reference from the project root, such as tools/, or the MATLAB name of a namespace of one folder)`, or, without a project root, that `matlab_src_code_project_root` is not set.
- (c) The argument of `mat:autonamespace` is the MATLAB name of a namespace (a key of `index.namespaces`); another text gives `mat.not_found`: `'<name>' is not a namespace of the project; write the MATLAB name of a namespace (a.b for +a/+b/)`.
- (d) Arguments or a text after `->` give the `mat.directive` warning `signature arguments or return annotation given for autofolder <path reference>` (or `autonamespace <MATLAB name>`), and the directive goes on without them.

Source: `sphinxcontrib/matlab/folder_documenters.py`, `_Listing.run`, `_AutoFolder.find`, `_AutoNamespace.find`, `_NOT_A_NAMESPACE`, `_SIGNATURE` and `_FOLDER_ADVICE`; `sphinxcontrib/matlab/documenters.py`, `not_found`; `sphinxcontrib/matlab/domain.py`, `folder_argument`; `tests/test_folder_documenters.py`, `test_the_argument_of_a_listing` and `test_without_a_project_root_the_warning_says_so`.
