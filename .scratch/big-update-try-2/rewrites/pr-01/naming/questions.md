# Reader questions for sphinxcontrib/matlab/naming.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from `naming.py`, `tests/test_naming.py`, the modules that call it, the ticket `.scratch/big-update-try-2/issues/02-pr-01-foundation.md`, `.scratch/big-update-try-2/decisions.md` and `.agents/adr/`, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What is this module for, what does it refuse to know, and which modules call it?

Key points:

- (a) It holds the package's naming rules as pure functions and frozen, hashable, picklable dataclasses over text: it reads no file, knows no project and imports only the standard library (no Sphinx, no docutils).
- (b) It names no file type and holds no extension: the extensions and their member separators arrive as a `ReferenceSyntax`, which `filetype.FileTypes` builds and has checked (an extension is a dot and lower-case letters or digits; a separator is not empty and has no white space).
- (c) Its callers include `resolution` (parsing and reading the text of a reference), `index` and the `.m` file type (MATLAB names and not-callable reasons), `walk` (placement and quoting), and `config` (`MatlabVersion.parse` for `matlab_version`).

Source: (a) `naming.py` lines 1-15 (module docstring and imports), `tests/test_naming.py` `test_a_value_is_frozen_hashable_picklable_and_compares_by_value` (lines 1217-1236), ADR 0002; (b) `naming.py` `ReferenceSyntax` (lines 103-144), `filetype.py` `_check_declarations` (lines 325-338) and line 422, ADR 0003, decisions.md item 18; (c) the `from sphinxcontrib.matlab.naming import` lines of `resolution.py` (16-27), `index.py` (38-48), `filetypes/m/file_type.py` (36-41), `walk.py` (27-36) and `config.py` (30, 302-306).

## Q2. When a user writes a path reference in a role, how is the text split into folders, file and member?

Key points:

- (a) The file is found by an extension of the syntax standing after at least one character: in the last segment the leftmost place wins, with ties going by the syntax's order. An earlier segment counts only when it ends with an extension and the text after it starts with that extension's separator and goes on (`a.m/b/F.m.x` has the folder `a.m`).
- (b) Everything after the separator is one member key, dots and `/` included: `Cls.m.Inner.prop` is the member `Inner.prop` of `Cls.m`, and `lib.slx/Group/Gain` is the member `Group/Gain` when `.slx` has the separator `/`. A key with white space at either end or a line break gives `None`.
- (c) A text that ends with `/` is a folder, even `x/Cls.m/`. A text whose segments all start with `+`, are longer than one character and hold no `.` is a namespace (`+a/+b`). `./` is the root. Anything else gives `None`, including a dotted MATLAB name (`package.ClassBar`), a wrong-case or unknown extension (`F.M`, `target/x.mat`), an empty, `.` or `..` folder name (`a//f.m`, `./a/f.m`, `a/../f.m`).
- (d) The text is put in NFC first, so a reference written in NFD is the same reference.

Source: (a) `naming.py` `parse_reference` and `_find_file` (lines 358-444), `tests/test_naming.py` `test_the_syntax_decides_where_the_file_ends` (lines 397-410) and PARSE (lines 331-381); (b) PARSE rows `Cls.m.Inner.prop`, `lib.slx/Group/Gain`, `F.m. x`, `F.m.x `, `F.m.a\nb`; `naming.py` `is_member_key` (lines 156-178); (c) `naming.py` lines 390-408, PARSE rows `x/Cls.m/`, `+a/+b`, `package.ClassBar`, `F.M`, `a//f.m`, `./a/f.m`, `a/../f.m`; (d) `naming.py` line 390, `test_a_text_in_nfd_is_the_reference_in_nfc` (lines 413-416).

## Q3. How are `./` and `../` at the start of a reference read, and where does that fit in the lookup?

Key points:

- (a) `resolve_relative` drops each leading `./` and, for each leading `../`, drops the last folder of the current folder; `.` and `..` alone read as `./` and `../`. A `./` or `../` later in the text is not read (`a/./f.m` stays as it is).
- (b) It gives `None` for an empty text and when a `../` goes above the project root (`../beta/f.m` from `./`).
- (c) `resolution` calls it first with the project root and later with the current folder, and parses each result as a path reference: the first steps of the fixed lookup order (path reference, then relative to the current folder), before MATLAB names.
- (d) The current folder must be the root or a folder; a file, member or namespace reference raises `ValueError`.

Source: (a) `naming.py` `resolve_relative` (lines 447-486), `tests/test_naming.py` `test_a_relative_text_is_resolved` (lines 434-458); (b) rows `../beta/f.m` from `./`, `../../f.m` from `alpha/`, `""` in the same table; (c) `resolution.py` `_steps` (lines 396-425), ADR 0004, ticket line 40 (CHF-09); (d) `naming.py` lines 472-473, `test_only_a_folder_is_a_current_folder` (lines 461-468).

## Q4. When must a page write a reference in double quotes, and how is a quoted reference read?

Key points:

- (a) `quote` adds quotes when a name between `/` has white space at its start or end, when the text has two white-space characters in a row or any white space other than U+0020 (white space is `str.isspace`, so U+00A0 and U+3000 count), or when it starts with `!`, `~` or `.`, or holds `"`, `(`, `)`, `<`, `>` or `,`. `./` is never quoted; `my folder/f.m` is not quoted.
- (b) Inside the quotes each `"` is written `""`. `read_quoted` gives the name, taken exactly (nothing stripped, no `./`, `../` or `()` read), and the text after the closing quote, so `"two  sp/g2.m"(x) -> y` gives the name and `(x) -> y`.
- (c) `read_quoted` gives `None` when the text does not start with `"`, the closing quote is missing, a line break (as `str.splitlines` splits, U+2028 included) comes before it, or the name is empty (`""`).
- (d) Quoting is only how a page writes a name; the identity of the object is unchanged.

Source: (a) `naming.py` `_needs_quotes` and `quote` (lines 575-614), `tests/test_naming.py` `test_a_text_is_quoted_when_a_page_would_read_another` (lines 542-566), ticket lines 109 and 112 (finding 5); (b) `naming.py` `read_quoted` (lines 617-642), rows `say "hi".m` and `"two  sp/g2.m"(x) -> y`; (c) `test_a_quoted_reference_is_read` (lines 568-581), ticket line 113; (d) ticket line 109.

## Q5. How does the folder layout give a file its MATLAB name, and what changes with `matlab_version`?

Key points:

- (a) A folder name starting with `+` is a namespace folder, with `@` a class folder, exactly `private` a private folder (`Private` is plain), and anything else plain. A plain folder ends the namespace run, so `+a/x/f.m` is `f` and `+pkg/+sub/demo.m` is `pkg.sub.demo`.
- (b) In a class folder the class file must be named like the folder (`+pkg/@Class/Class.m` is `pkg.Class`; a class `@Bad/Other.m` has no name). Any other file there is the class name, `.` and its stem, and a keyword stem is allowed (`+pkg/@Class/helper.m` is `pkg.Class.helper`, `@Class/end.m` is `Class.end`). A file in a private folder is its bare stem (`+pkg/private/pf.m` is `pf`).
- (c) A run whose first name is a keyword gives no name (`+for/f.m`), but a keyword later in the run is allowed (`+pkg/+for/demo.m` is `pkg.for.demo`); a stem that is a keyword outside a class folder (`end.m`) has no name. Identifiers are ASCII only.
- (d) Two rules depend on the version: identifiers may be 63 characters before R2025a and 2048 from it, and files in subfolders of a class folder are callable before R2026a and not from it. The default version is R2026a and the oldest accepted is R2024a.

Source: (a) `naming.py` `_placed`, `placement`, `_run`, `_gives_names` (lines 706-772), `tests/test_naming.py` NAMES (lines 740-797); (b) `naming.py` `_class_folder_name` and `_private_name` (lines 931-968), NAMES rows; (c) `naming.py` `_valid_run`, `is_identifier`, `_KEYWORDS` (lines 749-754, 830-887), NAMES rows "Checked in MATLAB R2026b Update 3"; (d) `naming.py` lines 76-98, `test_the_rules_that_depend_on_the_version` (lines 135-151), `test_files_in_subfolders_of_a_class_folder` (lines 867-884), `test_a_name_is_as_long_as_the_version_allows` (lines 887-903).

## Q6. What errors and warnings come from this module, and what anchor does a reference get?

Key points:

- (a) The module gives no warning. The `.m` file type wraps the reason from `not_callable_reason` in `mat.not_callable` ("is not callable in MATLAB <version> (<reason>)"), only for a listed file not below a private folder; the reason is the first that applies, from folder problems (a namespace or class folder inside a class folder, a bad folder name, a subfolder of a class folder) to the stem (a class not named like its folder, a bad stem) to "MATLAB cannot form a name for it".
- (b) `MatlabVersion.parse` raises `ValueError` "must look like 'R2026a' or 'R2025b'; got <repr>." for anything but exactly `R`, four digits and `a` or `b` (so `r2026a`, `R2026A`, `None` fail), and "<v> is older than the oldest supported release R2024a."; `config` puts `matlab_version` and a space in front.
- (c) `with_folder`, `with_file`, `with_member` and `resolve_relative` raise `ValueError` naming the method and the value for a reference of the wrong form or a bad name or key.
- (d) An anchor is `mat-` and the reference's text, with every ASCII character other than letters, digits and `- . _ ! $ & ' ( ) * + , ; = : @ /` written as `~` and two upper-case hex digits (`~` itself as `~7E`) and non-ASCII kept: `my folder/f.m` gives `mat-my~20folder/f.m`. Two references share an anchor only when they share a text, as the file `Odd.m.m` and the member `m` of `Odd.m` do (CHF-19). There are no legacy anchors.

Source: (a) `filetypes/m/file_type.py` lines 254-268, `naming.py` `not_callable_reason` and `_folder_reason` (lines 980-1062), `tests/test_naming.py` REASONS (lines 908-1110); (b) `naming.py` lines 61-70, `config.py` lines 302-306, `test_a_wrong_version_is_refused` (lines 96-120); (c) `naming.py` lines 314-351 and 472-473, `test_the_with_methods_refuse_what_is_no_reference` (lines 283-326); (d) `naming.py` `anchor` (lines 1087-1117), `test_the_anchor_of_a_reference`, `test_every_ascii_character_is_kept_or_escaped`, `test_two_references_share_an_anchor_only_with_their_text` (lines 1157-1212), `test_a_file_named_like_a_member_does_not_read_back` (lines 426-431), decisions.md item 23, ticket line 58 (CHF-19).
