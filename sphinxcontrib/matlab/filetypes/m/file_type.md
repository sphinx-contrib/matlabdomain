# `filetypes.m.file_type`

## Purpose

Reads MATLAB code files for the core. It is the `.m` **file type**, the **project part** of the file-type contract: `file_type_list` makes its one instance, and `index` and `objects` call it, always through the guarded calls of `filetype`. For each `.m` file it gives:

- the **classification**, `FUNCTION`, `CLASS` or `SCRIPT`, from the first line of code, without parsing;
- the names, from the folder layout;
- the parsed **object**, from `filetypes.m.parser`.

It promises that every `.m` file that can be read is one of the three object types, and that a file that is not valid MATLAB is still documented, with a warning that says what is wrong. A malformed file raises nothing; in a build the only exception is `OSError`, for a file that cannot be read.

It holds every rule that is about `.m` files and about nothing else: what the first line of code decides, what a **help-only file** is, the MEX rule, the files MATLAB reads by name, and what is said when a file is not valid MATLAB. It words every warning about a `.m` file, except the three the parser gives. No core module knows any of this.

## Layer and imports

Layer 5. It is the upper of the two modules of the package `filetypes.m`.

- Imports: `filetypes.m.parser`, `filetype`, `model`, `naming`, `file_text`; also the standard library (`re`).
- Imports no Sphinx, no docutils and no tree-sitter.
- Called by: `file_type_list`, which makes the one instance of a build or tool run; `index` (`classify`, `name`) and `objects` (`parse`), only through the guarded calls of `filetype`.
- Calls at run time: nothing that is passed in. It never calls up.

## Public interface

`MFileType` is the module's only public name. It takes no argument and holds nothing. `classify` and `name` run in the index stage and never call the parser; `parse` runs in the parse stage. Each method returns its warnings as data.

```python
class MFileType(FileType):
    extensions = (".m",)
    object_types = (
        FUNCTION,
        CLASS,
        SCRIPT,
        DATA,
        METHOD,
        STATIC_METHOD,
        ATTRIBUTE,
        EVENT,
    )
    member_separator = "."
    settings = ()

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified: ...
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName: ...
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile: ...
```

- `object_types`: all are `model`'s. A file is a `FUNCTION`, a `CLASS` or a `SCRIPT`. `METHOD`, `STATIC_METHOD`, `ATTRIBUTE` and `EVENT` are the types of the **members** of a class. `DATA` is declared because a page may document a script as data; no file has it as its classification.
- `settings`: the `.m` file type has no config value of its own. The encoding and the **MATLAB version** are the core's and reach it in `ReadSettings`; what a page shows of a class is the documenters'.

### `classify`

Reads the whole file once, decodes it with `file_text.decode(data, settings.encoding)`, and finds the first line of code. That line gives the classification. `classify` does not call the parser.

**The first line of code.** The text is looked at line by line:

- A line of code ends at LF, CRLF, a lone CR, a form feed or a vertical tab, and is looked at without the white space at its ends.
- White space is MATLAB's: space, tab, form feed and vertical tab, and the line ends. Other Unicode spaces, such as U+00A0, are invalid characters in MATLAB R2026b, so they are code.
- `file_text.decode` removes the leading byte-order mark. A U+FEFF other than the leading mark is code, as U+00A0 is.

Skipped are:

- an empty line;
- a line that starts with `%`;
- a block comment: from a line that is exactly `%{` to the line that is exactly `%}` and closes it, both included, or to the end of the file when there is none. Block comments nest, as in MATLAB and in the parser: a `%{` line inside a block opens one more, which its own `%}` closes. `%{ note` is a line that starts with `%`, not the start of a block.

The first line that is left is the first line of code. In this file it is line 9, so the file is a function:

```matlab
% AREA  The area of a circle.
%{
function notes
  %{
  nested
  %}
%}

function a = area(r)
```

Line 1 is a comment. Lines 2 to 7 are one block comment, with a second nested in it; line 3 is inside the block, so it is not code. Line 8 is empty.

| The first line of code                                                                      | Classification |
| ------------------------------------------------------------------------------------------- | -------------- |
| starts with `function`, and the next character is not a letter, a digit or `_`              | `FUNCTION`     |
| starts with `classdef`, in the same way                                                     | `CLASS`        |
| anything else: `x = 1;`, `functions = 1;`, `function_handle = @sin;`, `classdefs = 2;`      | `SCRIPT`       |
| there is none, the text has a character other than white space, and a MEX file is beside it | `FUNCTION`     |
| there is none, otherwise                                                                    | `SCRIPT`       |

So a script with local functions is a script, and `function = 1;` is a function until `parse` says what is wrong with it. The object type is never `None`: every `.m` file that can be read is one of the three.

**A help-only file** has no line of code and at least one character other than white space: comments and nothing else. `help_only` is true for it. A file without any such character is empty, not help-only; it is a script and gets `mat.empty_code_file`.

**The MEX rule.** A help-only file is a function when `file.siblings` holds its stem followed by `.mexw64`, `.mexa64`, `.mexmaci64`, `.mexmaca64`, `.mexw32`, `.mexglx`, `.mexmaci` or `.mexmac`, compared exactly (`siblings` holds files only). MATLAB runs the MEX file and shows the help of the `.m` file. Without one it is a script. So `area.m` that holds only comments is a function beside `area.mexa64`, and its help text is those comments; alone, it is a script.

No other file is touched by the rule. Because `siblings` is part of what `classify` is given, `index` classifies the file again when a MEX file comes or goes.

**Files MATLAB reads by name.** `listed` is false for a file whose stem, compared without letter case, is `Contents`, `slblocks`, `sl_customization`, `pathdef`, `matlabrc` or `rtwmakecfg`. Such a file:

- is indexed, classified from its content like any other, and documented when a directive names it;
- is left out of folder listings and **API pages**;
- never gets `mat.invalid_matlab`, `mat.empty_code_file` or `mat.not_callable`, at any stage. It can get `mat.encoding`.

`folder_help` is true for `Contents` alone.

### `name`

Reads no file. With `is_class` true when the classification is `CLASS`:

- `matlab_name`: `naming.matlab_name(file.placement, file.reference.stem, version, is_class=...)`.
- `callable`: that name is not `None`. `not_callable_reason`: `naming.not_callable_reason(...)` with the same arguments, or `""`.
- `class_member`: the classification is `FUNCTION`, the file's own folder is a **class folder**, and the stem is not the folder's name. This is the layout alone: `name` cannot know whether the folder holds a `classdef`, so whether the file is a method is for `index` and `objects` (CHF-11, open).
- `warnings`: one `mat.not_callable` for a file that is not **callable**, unless `file.placement.private` is true or `classified.listed` is false.

A function named unlike its file, and a class named unlike its file, are named by the file.

### `parse`

Reads and decodes the file again, calls `parser.parse(text, classified.object_type, file.reference, file.path)`, and returns the parser's object. That object has the classification's object type, always: also when the code reads as something else, and also for a help-only file that the MEX rule made a function, whose help text is its comments.

It adds one warning to the parser's when the file is not valid MATLAB as a whole:

- the parser's `found` is not `None` and is not the classification: the first line of code and the code disagree;
- otherwise, the parser's `syntax_error` is true.

One file gets one of the two, at the parser's `error_line` when that is known. For example, `demo.m` holding `function = 1;` is classified a function, and the parser finds a script. `parse` returns a function object and this warning, at line 1:

```text
demo.m: its first line of code makes it a function, but the file reads as a script; the file may be invalid MATLAB. It is documented as a function.
```

`parse` returns no warning at all, not even the parser's, when:

- `classified.listed` is false;
- the text holds a NUL character: `classify` has reported that file, and what the parser makes of it adds nothing.

A decoding problem is reported by `classify` only.

## Invariants

- The instance has no attribute of its own. Each method's result depends only on its arguments and the file's content; two instances cannot be told apart.
- `classify` gives `FUNCTION`, `CLASS` or `SCRIPT`, never `None` and never another object type.
- `classify` depends only on the file's bytes, its name, `file.siblings` and `settings.encoding`.
- `help_only` is true only with `SCRIPT` or `FUNCTION`; a help-only file is a `FUNCTION` exactly when a MEX file is among its siblings.
- `folder_help` is true only when `listed` is false.
- `name` reads no file, and `matlab_name` is `None` exactly when `callable` is false and `not_callable_reason` is not empty.
- `parse(...).object.object_type is classified.object_type`.
- `classify` and `name` never call the parser, so indexing a project compiles no query.
- A cause gives one warning in a build: what `classify` reports, `parse` does not report again.
- Every warning has `file.path` as its path and a message that starts with `str(file.reference)`, so it reads the same on every system.
- Nothing is recursive.

## Errors and warnings

Exceptions. The file type catches none; the guard of `filetype` does.

| Condition                                              | Type          | What follows                                                                                                                                                       |
| ------------------------------------------------------ | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| the file cannot be read, in `classify` or `parse`      | `OSError`     | the guard's `mat.parse_error`, `<reference> cannot be read (<strerror>); ...` (see `filetype.md`)                                                                  |
| `settings.encoding` names no text codec                | `LookupError` | does not happen in a build: `config` refuses the value with a `ConfigError`                                                                                        |
| `parse` is given a `classified` without an object type | `ValueError`  | `<reference>: the .m file type parses a classified file, and this one has no object type.`; the core never does this, and inside the guard it is `mat.parse_error` |

The `.m` file type gives no `mat.parse_error` of its own. A file that is malformed is reported in words by the warnings below, and is still documented. The guard is left with what was not expected: a file that cannot be read, and a defect of this code.

Warnings, returned as data. The path is always the file's; "none" means `line` is `None`.

| Stage      | Condition                                             | Subtype               | Message                                                                                                                                                            | Line                  |
| ---------- | ----------------------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------- |
| `classify` | `decode` took the fallback                            | `mat.encoding`        | `<reference> is not valid UTF-8 (line <line>: <reason>); decoded as <fallback> like MATLAB.`                                                                       | `Decoded.line`        |
| `classify` | `decode` replaced bytes                               | `mat.encoding`        | `<reference> is not valid <encoding> (line <line>: <reason>); undecodable bytes are shown as U+FFFD.`                                                              | `Decoded.line`        |
| `classify` | the text holds a NUL character                        | `mat.invalid_matlab`  | `<reference> contains NUL bytes; it may be a binary file, not MATLAB code.`                                                                                        | of the first NUL      |
| `classify` | no character other than white space                   | `mat.empty_code_file` | `<reference> is empty; it is documented as a script.`                                                                                                              | none                  |
| `name`     | not callable, not below a **private folder**          | `mat.not_callable`    | `<reference> is not callable in MATLAB <version> (<reason>); it is documented by its path reference.`                                                              | none                  |
| `parse`    | `found` is not the classification                     | `mat.invalid_matlab`  | `<reference>: its first line of code makes it a <label>, but the file reads as a <label of found>; the file may be invalid MATLAB. It is documented as a <label>.` | `error_line`, or none |
| `parse`    | a syntax error, `found` agrees, the line is known     | `mat.invalid_matlab`  | `<reference> has a syntax error at line <line>; it is documented as far as it could be read.`                                                                      | `error_line`          |
| `parse`    | a syntax error, `found` agrees, the line is not known | `mat.invalid_matlab`  | `<reference> has a syntax error; it is documented as far as it could be read.`                                                                                     | none                  |
| `parse`    | the parser's three                                    | `mat.invalid_matlab`  | see `parser.md`: a dotted function name, a class named unlike its file, a key declared twice                                                                       | the parser's          |

- `<label>` is `ObjectType.label`: function, class, script. `<version>` is `str(version)`. `<encoding>`, `<fallback>`, `<reason>` are `Decoded`'s.
- `mat.empty_code_file`, `mat.not_callable` and the disagreement have the file as their location (CHF-22, ready); the disagreement does not name the parser. The two syntax-error texts are CHF-24's (ready). The second `mat.encoding` text names the encoding by its `Decoded` label, so a configured UTF-8 reads `UTF-8`, not `utf-8` (CHF-27, ready).
- `mat.empty_code_file` and the classification agree: the file is a script (CHF-25, ready). `mat:autofunction` does not document it as a function: the directive checks the classification, in `documenters`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                         | Status                                                                                                                                                                                                                                                                                    |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CLASSIFY-01             | The 13 cases: comments, block comments with and without `%}`, a byte-order mark, leading spaces and tabs, a blank file.                                              | Changes with CHF-22 (ready): `mat.empty_code_file` has the file as its location.                                                                                                                                                                                                          |
| CH-CLASSIFY-02             | The keyword must be a whole word: `functions = 1;`, `classdefs = 2;` and `function_handle = @sin;` are scripts; `function` before spaces is a function.              | As pinned.                                                                                                                                                                                                                                                                                |
| CH-CLASSIFY-03             | The MEX rule: a help-only file beside a `.mexa64` of its stem is a function with that help; without one, a script.                                                   | As pinned.                                                                                                                                                                                                                                                                                |
| CH-CLASSIFY-04             | `function = 1;`, `classdef = 3;` and a class whose method lacks its `end`: the first line of code and the code disagree.                                             | Changes with CHF-22 and CHF-24 (ready): the warning does not name the parser and has the file, and the line of the syntax error where it is known, as its location. By the contract of `filetype`, each file is documented as its classification, a function or a class, not as a script. |
| CH-CLASSIFY-05             | A class and a function named unlike their files are named by their files.                                                                                            | As pinned.                                                                                                                                                                                                                                                                                |
| CH-CLASSIFY-06             | The line of `mat.encoding` in a file with CR line ends.                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                |
| CH-FAULT-01                | The corpus: one `mat.encoding`, one `mat.not_callable`, `ClassWithErrors.m`, one class named unlike its file.                                                        | Changes with CHF-22 and CHF-24 (ready): `mat.not_callable` and the warning of `ClassWithErrors.m` have a location; `ClassWithErrors.m` is documented as a class as far as it could be read; every other corpus file with a syntax error now warns.                                        |
| CH-FAULT-02                | A `classdef` without its final `end`, garbage in a `methods` block, unbalanced parentheses.                                                                          | Changes with CHF-22 and CHF-24 (ready): the first is documented as a class with its help and members and its warning has the file as location; the other two each get the syntax-error warning at its line.                                                                               |
| CH-FAULT-03                | An empty file and a file of blank lines are scripts with `mat.empty_code_file`.                                                                                      | Changes with CHF-22 (ready): the warning has the file as its location. With CHF-25 (ready) the text stays and `documenters` no longer lets `mat:autofunction` make the file a function.                                                                                                   |
| CH-FAULT-04                | `mat.encoding` for the fallback and for replaced bytes; UTF-16 without a mark gives `mat.invalid_matlab` for NUL bytes at line 1 and no second warning from `parse`. | Changes with CHF-27 (ready): `not valid UTF-8` in both texts.                                                                                                                                                                                                                             |
| CH-FAULT-05                | A NUL character gives `mat.invalid_matlab` at its line.                                                                                                              | The warning is as pinned. With CHF-26 (ready) `help_text` removes the NUL from the help text.                                                                                                                                                                                             |
| CH-FTYPE-07                | `.m` files go through the three calls of the contract; their signatures come from the parser.                                                                        | Open (CHF-10): pinned behaviour: signatures show inputs only; recommendation: keep that for 1.0. Nothing here changes with the answer.                                                                                                                                                    |
| CH-NAMES-08, CH-NAMES-10   | `mat.not_callable` for `bad-name.m`, `+for/nm_kw.m`, `@Bad/Other.m`, `@NmBox/sub/nm_legacy.m`, with `naming`'s reason and the MATLAB version.                        | Changes with CHF-22 (ready): the warning has the file as its location.                                                                                                                                                                                                                    |
| CH-NAMES-08, CH-FAULT-01   | Function files in an `@` folder without a `classdef` have `class_member` true and stay functions.                                                                    | Open (CHF-11): pinned behaviour: `@OldStyle/display.m` is the function `OldStyle.display`; recommendation: document the `@` folder as a class with those files as its methods. That would change `index` and `objects`, and here at most what `class_member` means.                       |
| CH-NAMES-09                | `x.m/` is refused because `.m` is this file type's extension.                                                                                                        | Changes with CHF-22 (ready): the walk, which reports `mat.folder_name`, gives it a location. The extension is as pinned.                                                                                                                                                                  |
| CH-NAMES-11                | `Contents.m`, `pathdef.m`, `slblocks.m`, `matlabrc.m` and `sl_customization.m` are not listed and can be documented by a directive.                                  | As pinned.                                                                                                                                                                                                                                                                                |
| CH-NSPACE-06               | `Contents.m` has `folder_help`; no page shows it as the help of its folder or **namespace**.                                                                         | As pinned.                                                                                                                                                                                                                                                                                |
| CH-CONFIG-11               | A configured `latin-1` reads a UTF-8 file without a warning, as mojibake.                                                                                            | Stays (CHF-06, wontfix).                                                                                                                                                                                                                                                                  |
| CH-APICHECK-04             | An invalid `classdef` file with its `mat.invalid_matlab`.                                                                                                            | Changes with CHF-24 (ready): it is checked as a class, as far as it could be read, not as a script without help.                                                                                                                                                                          |
| CH-APIDOC-08, CH-QSTART-04 | `thing.m` gets the MATLAB name `thing` from this file type's `name`.                                                                                                 | Changes with FT1-R8 (ready): the `.m` naming rule names `.m` files only; whether `thing.mlapp` shares the name is that file type's rule.                                                                                                                                                  |

No scenario covers a MEX file that comes or goes between builds, a file below a private folder that has no MATLAB name, the MEX extensions other than `.mexa64`, `rtwmakecfg.m`, an unlisted file that is empty or invalid, a syntax error in a file whose code agrees with its first line (other than CH-FAULT-02), or a file that changes between `classify` and `parse`. Such a file is rare, and its warnings are accepted as they are: a NUL character that appears only after `classify` gives no warning at all. Unit tests do: a table of first lines for `classify`, a table of sibling names for the MEX rule, a table of names for `listed`, and a table of files for the warnings of `parse`, with the parser real. The module arrives in the foundation PR, so these tests also cover the scenarios above until the first page scenario passes (PR 6).
