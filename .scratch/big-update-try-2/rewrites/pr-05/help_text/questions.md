# Reader questions for sphinxcontrib/matlab/help_text.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the module's code and tests, the ticket, the decisions and the ADRs, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does `render` take and give back, and which file line does each line it gives back have?

Key points:

- (a) It takes the help text with the file line of its first line (`Help`), the settings (`Options`: `auto_link`, `parentheses`, `link_ambiguous`, `tab_width`), the project's `NameTable`, and a `HelpContext` (the object's reference, the `resolution.Context` of the lookups, a callable that gives a parsed member, and the file's path).
- (b) It gives back `Rendered`: the reST lines, one file line for each of them (`line_of`, as long as `lines`), every text it gave to `resolution.resolve` once each in the order of first use (`looked_up`), and its warnings as data.
- (c) Line `i` of the text has file line `help.line + i`; the empty line added at the end has the number of the last line kept; every number is `None` when `help.line` is `None`.
- (d) The linking steps change lines in place and add or remove none, so the numbers come from the cleaning step alone.

Source: (a) and (b) `sphinxcontrib/matlab/help_text.py`, `Help`, `Options`, `HelpContext`, `Rendered`, `render` and `_Linker._resolve`; `tests/test_help_text.py`, `test_each_text_is_looked_up_once_in_the_order_of_first_use`. (c) `help_text.py`, `_prepared`; `tests/test_help_text.py`, `test_lines_and_indentation` (rows `indented`, `blank-start`, `no-line`). (d) `help_text.py`, `render` and `_joined`; `tests/test_help_text.py`, `test_the_invariants`.

## Q2. What happens to the text of a help text before any name is linked?

Key points:

- (a) Every character of the Unicode category Cc other than a tab is removed from every line, so a NUL byte no longer drops the character after it (CHF-26).
- (b) Tabs become spaces up to the next multiple of `tab_width` (docutils' `tab_width`, 8 by default).
- (c) The first line loses its leading white space, and the other lines lose the indentation that their non-blank lines share.
- (d) Blank lines at the start and the end are removed and one empty line is added at the end; a help text that is blank gives no lines at all.

Source: `sphinxcontrib/matlab/help_text.py`, `_CONTROL`, `_clean` and `_prepared`; `tests/test_help_text.py`, `test_lines_and_indentation` (rows `control-characters`, `tabs`, `tab-width`, `first-line-indented`, `blank`, `empty`); the ticket `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, CHF-26.

## Q3. Which lines are "See also" lines, and what becomes of each entry on them?

Key points:

- (a) A line that starts, after white space, with `See also` in any case, with or without a colon; the lines after it continue it up to the next blank line, the next line without a word character, the next line left as written, or the next line that starts explicit markup, a field or an option. "See also" in the middle of a line, or inside markup of the help text, starts nothing.
- (b) Each entry, split at commas, is looked up without a trailing `()`: first as an object of a row of the name table, then as a member of the current class, then as a member of another class (`Class.member`).
- (c) An entry that finds an object becomes a role of that object's `ObjectType.role`, with the entry without its `()` as its text, and `()` after that text when the type has `parentheses` and Sphinx's `add_function_parentheses` is on.
- (d) An entry that links to nothing becomes a literal (` ``entry`` `): among them the object's own name and, unless `link_ambiguous` is on, a name of several objects; an entry that ends in a backquote is left as written.

Source: `sphinxcontrib/matlab/help_text.py`, `_Linker.see_also`, `_entries`, `_entry`, `_object`, `_own_member`, `_other_member` and `_link`; `tests/test_help_text.py`, `test_see_also` (rows `mid-line`, `continued`, `no-word-ends`, `markup-ends-it`, `in-markup`, `unknown`, `backquote`, `member-of-another-class`), `test_see_also_without_function_parentheses` and `test_an_object_s_own_name_is_not_linked`.

## Q4. With `matlab_auto_link = "all"`, where in a help text is a name linked, and where is it not?

Key points:

- (a) A name is a whole run of letters, digits, `_` and dots between them; it is looked up only when the name table has a row of that MATLAB name or of the name before its last dot.
- (b) Nothing is linked inside a literal block (after a line ending in `::` and a blank line: the lines indented more, or the lines at its indentation that start with the same punctuation character) or inside inline markup that the help text holds (text between backquotes, emphasis, strong emphasis, a substitution reference).
- (c) A name is not linked with one of `` ` . + < @ * / | `` or a no-break space right before it, with one of `` ` * / | `` or a no-break space right after it, or with ` Properties:` or ` Methods:` after it.
- (d) In running text a bare member key of the current class (no class name before it) is linked only where it is written with `()` and its type has parentheses; the object whose help text it is is never linked (CHF-15).

Source: `sphinxcontrib/matlab/help_text.py`, `_RUN`, `_INLINE`, `_markup`, `_verbatim_lines`, `_stands_alone`, `_Linker.anywhere` and `_run_link`; `tests/test_help_text.py`, `test_names_anywhere` (rows `not-after`, `not-before`, `no-break-space`, `markup`, `literal-block`, `quoted-literal-block`, `emphasis-and-substitution`, `escaped-backslash-before-the-end`, `list-heading`), `test_names_anywhere_in_a_class` and `test_an_object_s_own_name_is_not_linked`.

## Q5. What happens to a name in a help text that finds several objects?

Key points:

- (a) Without `link_ambiguous` it gets no link, and `render` returns one `mat.ambiguous` warning for the name, however often it stands in the text, at the file line of the first line it stands on.
- (b) The message is `'<name>' in the docstring of <reference> matches several objects: <references>; use a path reference`, and the warning's path is `HelpContext.path`.
- (c) With `link_ambiguous` (`matlab_link_shadowed_files_to_chooser_pages`) the name becomes a link of the role `obj` (`resolution.ANY_ROLE`) with the name as its target, and no warning is returned: the role finds the chooser page or reports the name (E2E-F1).
- (d) The module reports nothing itself: the warnings are data, which the documenter gives to `reporting.warn_all`.

Source: (a) to (c) `sphinxcontrib/matlab/help_text.py`, `_Linker._ambiguous` and `render`; `tests/test_help_text.py`, `test_an_ambiguous_name_warns_once_at_its_first_line` and `test_with_chooser_pages_an_ambiguous_name_links_to_its_name`; `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, E2E-F1. (d) `help_text.py`, the module docstring and `Rendered`; `sphinxcontrib/matlab/documenters.md`, step 5 of `generate` (`Rendered.warnings` go to `reporting.warn_all`).

## Q6. What is `follow` for, and how does it number the lines another extension rewrote?

Key points:

- (a) After `autodoc-process-docstring` lets an extension such as napoleon rewrite the lines, it gives each new line the file line it came from, from the old lines and their numbers.
- (b) Lines are compared by their words, so a change of white space is no change; an unchanged line keeps its number.
- (c) In a rewritten block each new line takes the number of the old line of the block whose words are most like its own, never an earlier one than the line before it took; a line like none keeps the number of the old line at its place when the block keeps its length, and otherwise, like an added line, takes the number of the line before.
- (d) No number is `None` unless the old numbers hold `None` or there are none, so a problem in a napoleon `Args:` or `Returns:` entry is reported at that entry's line (LOC-4, CHF-29).

Source: (a) `sphinxcontrib/matlab/documenters.md`, step 5 of `generate` (`autodoc-process-docstring`, then `help_text.follow`); `help_text.py`, `follow`. (b) to (d) `sphinxcontrib/matlab/help_text.py`, `follow`, `_likeness` and `_first`; `tests/test_help_text.py`, `test_follow` (rows `empty-before`, `no-numbers`) and `test_follow_gives_each_napoleon_line_the_line_of_its_entry`; the ticket `.scratch/big-update-try-2/issues/06-pr-05-help-text-and-embedded.md`, LOC-4 and CHF-29.
