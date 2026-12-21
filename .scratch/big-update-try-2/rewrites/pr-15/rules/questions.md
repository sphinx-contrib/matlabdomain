# Reader questions for sphinxcontrib/matlab/api_check/rules.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests and ticket in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. I am writing the builder. Which functions do I call for one file of the project, and when must the file be parsed?

Key points:

- (a) `before_parse(target, ignored)` is called first, without a parsed object, and returns an outcome for a file that is not checked
- (b) when it returns `None`, the builder parses the file and calls `check_file`
- (c) for a method file of a class folder, `check_file` also gets the object of the class file as `owner`

Source: sphinxcontrib/matlab/api_check/rules.py, `before_parse`, `check_file`.

## Q2. When does the API check fail?

Key points:

- (a) when any finding has the severity error; warnings alone do not fail it
- (b) when an entry of the selection matched nothing, unless `matlab_api_check_ignore_unmatched` is true
- (c) when something is counted as unreadable: a selected file that could not be read, or any folder that could not be read

Source: rules.py, `before_parse` (order of the tests), `UNREADABLE_FOLDER`, `report` (`failed`).

## Q3. Which members of a class are not checked with the class file, and which of them are checked elsewhere?

Key points:

- (a) members that are not public (private, protected, access list or hidden)
- (b) enumeration members
- (c) with the class file, abstract methods are left out, and so is a method in its own file of the class folder; that method is checked and counted through its own file if it is public and the class is not hidden, and a file that joins no class is checked as the function it is

Source: rules.py, `_members`, `_method_file`; tests/test_api_check_rules.py, `test_which_members_are_checked`, `test_the_members_of_a_class`.

## Q4. A project sets `matlab_api_check_section_labels` for one section. Which labels does that section accept, and what heading does a finding then suggest, also when the list is empty?

Key points:

- (a) only the given labels, as plain text in any case; the built-in ones only with the entry `<built-in>`
- (b) with the built-in labels in effect the built-in heading is suggested, otherwise the first configured label with a colon
- (c) with an empty list no label starts the section and a finding suggests no label; for `example`, a `.. rubric::` line still counts, and is what the finding suggests

Source: rules.py, `_section`, `_arguments`, `_example`.

## Q5. A new file type brings an object class of its own. How does the check treat its files?

Key points:

- (a) rules are chosen by the object class, never by the object type's name or a file extension
- (b) a class that is none of `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject` or derived from one has no rules
- (c) such files are counted as not checked under the object type's name

Source: rules.py, `before_parse`, `report`.

## Q6. What happens when `matlab_api_check_rules` names a rule that does not exist?

Key points:

- (a) `config_messages` returns a message as data that names the setting; the module logs nothing and raises nothing there
- (b) `settings` raises `ValueError` for such a config

Source: rules.py, `config_messages`, `settings`.
