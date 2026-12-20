# Reader questions for sphinxcontrib/matlab/class_documenters.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

The question on `:inherited-members:` was not approved in three rounds and is left out (spec-rewrite.md, "Approving the questions").

## Q1. Which auto directives does the module bring, which objects does each accept, and which description directive does each write?

Key points:

- (a) `mat:autoclass` is the class documenter's default auto directive; it documents a class and writes `mat:class`, whose hand-written directive `ClassDirective` has the flags `abstract` and `sealed`.
- (b) `mat:automethod` accepts both a method and a static method (the object types `method` and `staticmethod`) and writes the member's own type, `mat:method` or `mat:staticmethod`; there is no `mat:autostaticmethod`.
- (c) `mat:autoattribute` and `mat:autoenum` belong to one documenter, and each accepts a property and an enumeration member (both of the object type `attribute`) and writes `mat:attribute`; `mat:autoevent` documents an event and writes `mat:event`.

Source: `sphinxcontrib/matlab/class_documenters.py`, the `autos` of `MethodDocumenter` and `AttributeDocumenter`, `ClassDirective`, `EventDocumenter` and `PAGES`; `sphinxcontrib/matlab/documenters.py`, `Auto` (`writes = None` writes the object's own type) and `auto_directives` (the default `auto<name>` of a documenter without `autos`); `tests/test_class_documenters.py`, `test_the_page_part_and_the_directives`, `test_the_auto_directive_of_a_method`, `test_the_auto_directives_of_an_attribute` and `test_an_event`.

## Q2. With `:members:`, how does a class page lay out the members it shows?

Key points:

- (a) In up to five sections, in this order: "Constructor Summary" (the method whose key is the name of the class file without its extension), "Property Summary", "Enumeration Values", "Method Summary" and "Event Summary".
- (b) A section without a member is not written, and when no section has a member nothing is written at all (CHF-39).
- (c) The sections are one definition list inside a `.. container:: members` in the content of the class: the title is the term and the members are the definition; within a section the members keep the order `documenters.select_members` gives (`:member-order:`, else `autodoc_member_order`; with `groupwise` a static method has the place 49, before the other methods at 50).
- (d) With Sphinx's `autoclass_content` set to `both` or `init`, the constructor's section is not written.

Source: `sphinxcontrib/matlab/class_documenters.py`, `ClassDocumenter.document_members`, `ClassDocumenter._section` and `_group`; `tests/test_class_documenters.py`, `test_the_sections_of_a_class`, `test_no_section_title_over_nothing` and `test_the_help_by_autoclass_content`.

## Q3. Which members does `:members:` alone show, and what decides it?

Key points:

- (a) `documenters.select_members` with `model.access` decides; the class documenter reads no access attribute itself. A private member needs `:private-members:`, a protected one `:protected-members:`, then a hidden one `:hidden-members:`, then one whose access is a list of classes `:access-list-members:` (alone, or naming one of its classes with or without `?`; `:friend-members:` is its old name).
- (b) A member is shown only with help text unless `:undoc-members:` is given; an enumeration member counts as documented without help text.
- (c) A member that `:members:` names is shown whatever its access; a name in `:members:` that is no member of the class gives the warning `mat.not_found` "missing attribute <name> in object <class reference>".

Source: `sphinxcontrib/matlab/documenters.py`, `select_members` and `_access_passes`; `sphinxcontrib/matlab/class_documenters.py`, `ClassDocumenter.document_members`; `tests/test_class_documenters.py`, `test_the_access_rows`, `test_a_member_that_members_names_is_shown_whatever_its_access` and `test_a_name_of_members_that_the_class_does_not_have`.

## Q4. What does the description of a property or an enumeration member show around its name, and when?

Key points:

- (a) Before the name, a property's flags: `abstract`, `constant` and `dependent` when those attributes are true, and `read-only` when it is not `Constant`, its `SetAccess` (else `Access`) is given and is not `public`, and that differs from its `GetAccess` (else `Access`, `public` when neither is given).
- (b) After the name, with `matlab_show_property_specs`: the size as `(1,:)`, the class and the validators as `{a,b}`, each only when declared; with `matlab_show_property_default_value` and a default: `= ` and the default, a default over several lines shortened to its first line, `...` and its last line (CHF-40).
- (c) An enumeration member has no flags and, with `matlab_show_property_default_value`, shows its arguments as `(1, 0, 0)` after its name. The option `:annotation:` with a value shows `= <value>` after the name in place of the specification, default or arguments (the flags stay), and without a value shows nothing there; a member that `:members:` writes gets the option from `autodoc_default_options` only.

Source: `sphinxcontrib/matlab/class_documenters.py`, `AttributeDocumenter.flags`, `AttributeDocumenter.annotation`, `_read_only` and `_default`; `sphinxcontrib/matlab/documenters.py`, `run_inside` (the inner documenter gets no written option); `tests/test_class_documenters.py`, `test_the_flags_and_annotations_of_properties`, `test_the_read_only_rows` and `test_the_auto_directives_of_an_attribute`.

## Q5. What signature and attribute words do a class and a method show?

Key points:

- (a) A class shows no arguments unless `matlab_class_signature` is on and it has a constructor; then the names of all the constructor's inputs, or, with `autodoc_docstring_signature`, the arguments of the first line of the constructor's help text when that line is a signature with arguments. A signature written in the directive is always shown.
- (b) A method shows the names of its inputs, without a first input named `obj` or `self`, which is kept for the constructor and a static method; a method with no inputs left shows `()`; a first help line that is the method's signature gives it, as for a function.
- (c) A class shows `abstract` and `sealed` when its `Abstract` and `Sealed` attributes are true and no other class attribute; a method shows `abstract` and `sealed` from its `methods` block.

Source: `sphinxcontrib/matlab/class_documenters.py`, `ClassDocumenter.format_args`, `ClassDocumenter._constructor_help`, `ClassDocumenter.flags`, `MethodDocumenter.format_args`, `MethodDocumenter.flags` and `MethodDocumenter.help_signature`; `sphinxcontrib/matlab/documenters.py`, `MatDocumenter.generate` and `read_help_signature`; `tests/test_class_documenters.py`, `test_the_signature_of_a_class`, `test_the_signatures_and_flags_of_methods` and `test_the_flags_of_a_class`.
