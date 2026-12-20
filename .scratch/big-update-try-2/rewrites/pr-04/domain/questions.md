# Reader questions for sphinxcontrib/matlab/domain.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does the domain keep between builds, what does it keep only for one build, and what happens to an environment written by an older version?

Key points:

- (a) `env.domaindata["mat"]` holds the `ProjectIndex` of the last build Sphinx saved (`None` in a new environment) and the `PageRecords`; nothing else of the package is stored there.
- (b) The domain instance holds, for one build and one process, the `ObjectStore` of parsed objects, the name table of the described objects and the `Changes` of the index stage; they are never stored and never merged from a worker.
- (c) The domain's data version is `DATA_VERSION`, 37, above the last one `big-update` used; Sphinx discards an environment of another version and reads every page.
- (d) A test keeps the fields of every stored class beside the data version and fails when the fields change and the version does not.

Source: (a) and (b) `sphinxcontrib/matlab/domain.py`, `domain_class` (its `initial_data`), `_MatlabDomain.__init__`, `_Stage`, `index_stage` and `merge_domaindata`. (c) `domain.py`, `DATA_VERSION` and `domain_class`; `tests/test_domain.py`, `test_an_environment_of_another_data_version_is_read_anew`; the ticket `.scratch/big-update-try-2/issues/05-pr-04-domain.md`, "The data version starts above the last one `big-update` used". (d) `tests/test_stored_data.py`, `test_the_stored_fields_are_those_of_the_data_version`.

## Q2. A page has `.. mat:function:: <name>` written by hand. How does the directive decide which object it describes, and when does it describe nothing?

Key points:

- (a) With `:reference:`, that reference is the object; the signature's name is the MATLAB name, unless it is the reference's own text, and then the object has no MATLAB name.
- (b) In the content of an object whose type has members, the directive describes a member of it: the name loses the owner's MATLAB name and separator at its start, and the reference is the owner's reference with that member key.
- (c) Otherwise the name is looked up in the project index from where the text stands, accepting every object type of the file types, and the page is noted as one that looked a name up; one file or one member found is the object, and several give `mat.ambiguous` and then count as nothing found.
- (d) When nothing is found, the object has no file: its reference is `naming.written_reference(name, folder)` from the current folder or the root, its MATLAB name is the name unless the name holds `/` or was quoted; a name that `written_reference` cannot make, such as `a//b`, gives `mat.directive` and the directive describes nothing.

Source: `sphinxcontrib/matlab/domain.py`, `ObjectDirective._object`, `_given_reference`, `_member` and `_looked_up`; `tests/test_domain.py`, the table `SIGNATURES` of `test_a_signature_shows_its_object` (rows `Manual`, `nmpkg.sub.written`, `tools/written`, `a//b`, `f`, the `:reference:` rows and the class contents); the ticket `.scratch/big-update-try-2/issues/05-pr-04-domain.md`, the criterion on `naming.written_reference` (finding 6 of #380).

## Q3. When a page is written, what does a role such as `:mat:func:` become?

Key points:

- (a) It is resolved with `resolution.resolve` against the objects the pages describe, not against the project index, with the sidecar docs left out; the role accepts the object types whose role it is.
- (b) One object found: a link to the page and anchor of its chosen description; when none of the role's own types is found but the lookup of any type finds one, the role links to that one all the same.
- (c) Several objects: a link to the chooser page of their shared MATLAB name when chooser pages are on, the build writes stable addresses and the chooser page lists every candidate; otherwise text with `mat.ambiguous` and advice, except that with chooser pages on, a build that writes no stable addresses keeps the text without a warning.
- (d) Nothing found: the role is left to Sphinx, which is silent, or warns `ref.<role>` under `-n`; under `-n` a role to a file that the include and exclude patterns leave out gives `mat.not_found` instead.

Source: `sphinxcontrib/matlab/domain.py`, `_MatlabDomain._described`, `_resolved`, `_link`, `_ambiguous`, `resolve_xref` and `excluded_target`; `tests/test_domain.py`, `test_a_role_shows_its_text_and_links_its_object`, `test_a_shared_name_links_to_its_chooser_page`, `test_a_build_without_chooser_pages_keeps_a_shared_name_as_text` and `test_a_role_to_a_file_the_patterns_leave_out_says_so`.

## Q4. What text does a role show, and when does it end in `()`?

Key points:

- (a) Without an explicit text it shows the text as written, including `./` and `../`, and a quoted target without its quotes; with `~` in front it shows the last part: the member key, the file name, or the folder's name. An explicit text is shown as it is, without `()`.
- (b) Without an explicit text and with `add_function_parentheses`, a linked text ends in `()` when the object it links to has a type with parentheses, whatever the role, so `:mat:class:` to a function shows `()` and `:mat:func:` to a class shows none; a text without a link, or a link to a chooser page, follows the role's own types; `:mat:obj:` and `:any:` add none.
- (c) A target in double quotes keeps its white space exactly, since the role reads it before Sphinx's role makes each run of white space one space.
- (d) A text with a leading dot that is not `./`, `../`, `.` or `..`, such as `.area`, is no reference: the role warns `mat.not_found` and stays text.

Source: `sphinxcontrib/matlab/domain.py`, `_MatXRefRole.process_link`, `_MatXRefRole._shown`, `_last_part`, `_with_parentheses`, `_MatlabDomain._link`, `_leading_dot` and `resolve_xref`; `tests/test_domain.py`, the table `ROLES` of `test_a_role_shows_its_text_and_links_its_object`; the issue `.scratch/characterization/issues/71-refs-leading-dot-suffix-form.md` (CHF-71).

## Q5. How does a page say where its texts stand, and what does a role or directive look from?

Key points:

- (a) `mat:folder` and `mat:currentfolder` set the current folder and `mat:namespace` the current namespace; each replaces what the one before set, they hold to the end of the page, and `mat:currentfolder:: None` clears them.
- (b) They are kept in `env.ref_context`, so Sphinx's `:any:` gets the same as a role of the domain.
- (c) A text in the help text of a file stands in that file's folder; otherwise in the folder of the object whose content it stands in; otherwise in the current folder; the current namespace counts only when no folder was found; and in the content of an object with members, that object is the current class.
- (d) `mat:folder` of a name of several folders warns `mat.ambiguous` and describes nothing and changes nothing; `mat:currentfolder` of such a name goes on with the name as a folder.

Source: `sphinxcontrib/matlab/domain.py`, `_context`, `_help_folder`, `_set_current`, `_Description.before_content`, `ObjectDirective.before_content`, `_FolderDirective.handle_signature`, `_CurrentFolderDirective.run` and `_folder_argument`; `tests/test_domain.py`, the table `FOLDERS` of `test_a_folder_directive_describes_a_folder_and_sets_where_text_stands`, the table `WHERE` of `test_a_role_shows_its_text_and_links_its_object`, and `test_a_role_in_help_text_stands_in_the_folder_of_its_file`.

## Q6. Which Sphinx events does the domain use, and what does each do in an incremental or a `-j` build?

Key points:

- (a) At `builder-inited` the index stage builds the project index with the stored index as the previous one, keeps the changes between them, reports the warnings of the index stage in every build, stores the new index and makes a new `ObjectStore`.
- (b) At `env-get-outdated` it returns the pages that `PageRecords.outdated` names for those changes.
- (c) At `env-updated` it reports `mat.duplicate` and the parse-stage warnings from the page records, once in every build in the main process, so a serial and a `-j` build give the same ones, also for pages not read again.
- (d) `clear_doc` purges a page from the records and `merge_domaindata` merges a worker's records only; a build that reads and writes no page saves no environment, so the next build compares its index with the last saved one.

Source: `sphinxcontrib/matlab/domain.py`, `index_stage`, `outdated`, `updated`, `_MatlabDomain.clear_doc` and `merge_domaindata`; `sphinxcontrib/matlab/extension.py`, `setup_with`; `tests/test_domain.py`, `test_a_build_reads_again_only_the_pages_whose_files_changed`, `test_the_index_is_kept_and_a_build_that_writes_nothing_saves_nothing` and `test_a_parallel_build_gives_what_a_serial_build_gives`.
