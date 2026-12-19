# Reader questions for sphinxcontrib/matlab/objects.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `ObjectStore.get` give me for a file, and when is the file parsed?

Key points:

- (a) The file is parsed on the first request for it; a later request returns the same result and parses nothing, so a store parses a file at most once.
- (b) The result (`Loaded`) holds the object, the warnings of the parse, and the files the object was made from, the file itself first.
- (c) A file without a classification is not parsed: its result has no object (`None`) and no warnings.
- (d) A file that cannot be read or parsed raises nothing: the result holds the object of its object type without content, and one `mat.parse_error` warning.

Source: (a) `sphinxcontrib/matlab/objects.py`, `ObjectStore.get` and `ObjectStore._own`; `tests/test_objects.py`, `test_a_store_parses_a_file_once_however_it_is_reached`. (b) `objects.py`, class `Loaded` and `ObjectStore._parse`. (c) `objects.py`, `ObjectStore._parse`; `tests/test_objects.py`, `test_a_file_without_a_classification_is_not_parsed`. (d) `objects.py`, `ObjectStore._parse`; `sphinxcontrib/matlab/filetype.py`, `_failed` and `parse_file`; `tests/test_objects.py`, `test_a_failed_parse_gives_the_object_without_content_and_one_warning`.

## Q2. How long does a store keep what it parsed, and what does that mean for the next build and for a parallel (`-j`) build?

Key points:

- (a) A store serves one build in one process: the parsed objects are held on the store instance only, and the module has no state of its own.
- (b) Nothing parsed is kept between builds: every build gets a new store, so a page that is read again parses its files again.
- (c) In a `-j` build each worker process has its own store and parses the files its own pages ask for; two stores share nothing.

Source: (a) `sphinxcontrib/matlab/objects.py`, `ObjectStore.__init__` (the only state is on `self`); `tests/test_objects.py`, `test_two_stores_share_nothing`. (b) and (c) `.scratch/big-update-try-2/module-map-notes.md`, flag "F12. Parsed objects are not kept between builds."; `docs/developer-guide/architecture.md`, "The steps of a build", step 3 ("makes a new `ObjectStore`") and step 5 ("A `-j` worker has its own `ObjectStore`"); for "two stores share nothing", `tests/test_objects.py`, `test_two_stores_share_nothing`.

## Q3. A class folder has a method in a file of its own (`@Box/open.m`). How does that method get into the class, and where does each part of it come from?

Key points:

- (a) A file of the folder whose index record names the class file as `method_of` is a method file of the class. When the class file is requested, a method file that is put in is parsed as its own file and gives one `Method` among the members of the class, whose key is the stem of the file.
- (b) The help text, the signature and the lines of the method are those of the method file's own function object.
- (c) The attributes are those of the class's declaration of that name (a signature without a body in the `classdef` file), none when the class does not declare it; a declaration whose `Static` is true makes the method a static method (`STATIC_METHOD`), any other a `METHOD`.
- (d) The class's `files` are the class file and then the method files, and its `warnings` hold those of all of them.

Source: `sphinxcontrib/matlab/objects.py`, `ObjectStore._with_method_files`; `sphinxcontrib/matlab/index.py`, `_Build.run` (where `method_of` is set) and the field `FileRecord.method_of`; `tests/test_objects.py`, `test_a_method_file_gives_one_method` with its table `METHOD_FILES`, and `test_the_method_files_follow_the_members_of_the_classdef_file`. (The code leaves three kinds of method file out of the class: a stem that is no member key, the second file of one stem, and an object that is no function. They are pinned by the rows `stem-is-no-member-key` and `second-of-one-stem` of the table `NOT_PUT_IN` and by `test_a_record_named_as_a_method_file_that_is_no_function_is_left_out`. Key point (a) does not ask for them.)

## Q4. What happens when a method file has the name of a member that the `classdef` file already declares?

Key points:

- (a) The method file takes the place of that member among the members of the class, and the declared member is left out.
- (b) The class gets one warning of the subtype `mat.invalid_matlab`, which names the class file, the key, and the method file, and says that the method file is documented.
- (c) The warning's location is the class file, at the line of the member that is left out.

Source: `sphinxcontrib/matlab/objects.py`, the end of `ObjectStore._with_method_files`; `tests/test_objects.py`, `test_a_method_file_takes_the_place_of_a_member_with_its_key` with its table `CLASHES`.

## Q5. Which members does `inherited` give for a class, and in which order does it walk the base classes?

Key points:

- (a) Depth-first, left to right in the order the class names its bases: a base, then that base's bases, then the next base. The walk uses a stack of its own, not recursion, and walks each class once, so a diamond and a cycle of base classes end.
- (b) The first owner of a key wins, and a key of the class's own members is never inherited.
- (c) A constructor, an enumeration member and a private member are not inherited.
- (d) A base is not walked when `stop` holds the stem of its file or its MATLAB name, or when the project has no file for it (its reference is `None`).

Source: `sphinxcontrib/matlab/objects.py`, `ObjectStore.inherited` and `ObjectStore._stopped`; `tests/test_objects.py`, `test_the_inherited_members_with_their_owners` with its table `INHERITED`, and `test_a_chain_deeper_than_the_recursion_limit_is_walked`; the ticket `.scratch/big-update-try-2/issues/03-pr-02-objects.md`, acceptance criteria.

## Q6. How do I look up one member, or the base classes of a class, and what do I get when the reference I pass is wrong or nothing is found?

Key points:

- (a) `member` returns the member of the file's object whose key equals the member key of the reference exactly, and `None` when the index has no such file, the file has no classification, or the object has no member with that key.
- (b) `bases` returns one `Base` for each base class the class names, in order; the `reference` of a `Base` is the file that the lookup of the name finds from the folder of the class, and `None` when that lookup finds no class of the project (`handle`) or several.
- (c) `get` and `bases` raise `KeyError` for a reference that is no file of the index, and `member` raises `ValueError` for a reference that has no member key.

Source: `sphinxcontrib/matlab/objects.py`, `ObjectStore.member`, `ObjectStore.bases` and `ObjectStore.get`; `sphinxcontrib/matlab/index.py`, `ProjectIndex.find_file`; `tests/test_objects.py`, `test_a_member_is_found_by_its_reference` with its table `MEMBERS`, `test_the_bases_of_a_class_in_order` with its table `BASES`, `test_a_reference_that_is_no_file_of_the_index_is_a_key_error` and `test_a_reference_without_a_member_key_is_a_value_error`.
