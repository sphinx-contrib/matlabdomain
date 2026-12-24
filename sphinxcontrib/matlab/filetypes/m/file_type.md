# `filetypes.m.file_type`

## Purpose

Reads MATLAB code files for the core. It is the `.m` **file type**, the **project part** of the file-type contract: `file_type_list` makes its one instance, and `index` and `objects` call it, always through the guarded calls of `filetype`. For each `.m` file it gives:

- the **classification**, `FUNCTION`, `CLASS` or `SCRIPT`, from the first line of code and, for a file that starts with `function` or `classdef`, from what the whole text reads as;
- the names, from the folder layout;
- the parsed **object**, from `filetypes.m.parser`.

It promises that a `.m` file is what MATLAB makes of it, and that a file that is not valid MATLAB is still documented as far as it could be read, with a warning that says what is wrong. Only a file that starts with `function` or `classdef` and declares neither, such as `function = 1;`, has no classification. A malformed file raises nothing; in a build the only exception is `OSError`, for a file that cannot be read.

It holds every rule that is about `.m` files and about nothing else: what the code of a file makes it, what a **help-only file** is, the rule on MEX files and P-files, the files MATLAB reads by name, and what is said when a file is not valid MATLAB. It words every warning about a `.m` file, except the three the parser gives. No core module knows any of this.

## Layer and imports

Layer 5. It is the upper of the two modules of the package `filetypes.m`.

- Imports: `filetypes.m.parser`, `filetype`, `model`, `naming`, `file_text`; also the standard library (`re`).
- Imports no Sphinx, no docutils and no tree-sitter.
- Called by: `file_type_list`, which makes the one instance of a build or tool run; `index` (`classify`, `name`) and `objects` (`parse`), only through the guarded calls of `filetype`.
- Calls at run time: nothing that is passed in. It never calls up.

## Public interface

`MFileType` is the module's only public name. It takes no argument and holds nothing. `classify` and `name` run in the index stage, and `classify` calls the parser only where the rest of the text can change what the first line of code says; `parse` runs in the parse stage. Each method returns its warnings as data.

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

Reads the whole file once, decodes it with `file_text.decode(data, settings.fallback_encoding)`, and finds the first line of code. That line gives the classification, or says that the parser is needed for it.

**The first line of code.** The text is looked at line by line:

- A line of code ends at LF, CRLF, a lone CR, a form feed or a vertical tab, and is looked at without the white space at its ends.
- White space is MATLAB's: space, tab, form feed and vertical tab, and the line ends. Other Unicode spaces, such as U+00A0, are invalid characters in MATLAB R2026b, so they are code.
- `file_text.decode` removes the leading byte-order mark. A U+FEFF other than the leading mark is code, as U+00A0 is.

Skipped are:

- an empty line;
- a line that starts with `%`, or with `...`, which MATLAB reads as a comment too (`tests/matlab_runs/matlab-checks-17.md`, section 7);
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

| The file                                                                                                           | Classification                                        |
| ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------- |
| the first line of code starts with neither word below: `x = 1;`, `functions = 1;`, `function_handle = @sin;`       | `SCRIPT`                                              |
| it starts with `function`, and the next character is not a letter, a digit or `_`                                  | `FUNCTION`, but for the two rows on such a file below |
| it starts with `classdef`, in the same way                                                                         | `CLASS`, but for the second of them                   |
| it starts with `function`, and code at the top level follows the functions, in a text without a syntax error       | `SCRIPT`: local functions may come first              |
| the same, and one of its functions has the name of the file                                                        | `FUNCTION`, with `mat.invalid_matlab`                 |
| it starts with `function` or `classdef` and declares neither: `function = 1;`, `classdef = 3;`, `function` alone   | `None`, with `invalid` true and `mat.invalid_matlab`  |
| there is no line of code, the text has a character other than white space, and a MEX file or a P-file is beside it | `FUNCTION`                                            |
| there is none, otherwise                                                                                           | `SCRIPT`                                              |

So a script with local functions is a script, wherever they stand. MATLAB runs each of these files as the table says, in R2024b and R2026b, an empty file included (`tests/matlab_runs/matlab-checks-17.md`, sections 1 to 3). A file with code at its top level and a function of its own name does not run there (section 7 of the same record), while `help` shows the text of the function; it stays a function, so that its documentation is not lost. A file with a syntax error does not run either. It keeps the object type of its first line, and `parse` says that it has a syntax error: a `classdef` without its `end`, or a function followed by broken code.

**When the parser is asked.** `parser.reads_as` gives what the whole text reads as. Parsing every file is slow, so `classify` calls it only for a file that starts with one of the two words, and there only when the rest can matter:

- the first line does not show a declaration for certain: `function = 1;`, `function ...`;
- it declares a function, and code may follow the functions of the file.

For the second, the text is scanned without parsing it. The scan counts the blocks that a word at the start of a line opens, and every `end` that may close one. `arguments` opens one only before the first code of a function; later it is a command. An `end` counts unless it is in a comment or an index (`x(end)`), so the count is never above the true depth. When it reaches zero and something other than comments, separators and the next `function` follows, the parser is asked. So a file is skipped only when its type is certain, and one that is asked for nothing costs time and nothing else. A file whose function has no `end` is never asked for.

**A help-only file** has no line of code and at least one character other than white space: comments and nothing else. `help_only` is true for it. A file without any such character is empty, not help-only; it is a script and gets `mat.empty_code_file`.

**The rule on MEX files and P-files.** A help-only file is a function when `file.siblings` holds its stem followed by `.p`, `.mexw64`, `.mexa64`, `.mexmaci64`, `.mexmaca64`, `.mexw32`, `.mexglx`, `.mexmaci` or `.mexmac`, compared exactly (`siblings` holds files only). MATLAB runs the MEX file or the P-file and shows the help of the `.m` file. Without one it is a script. So `area.m` that holds only comments is a function beside `area.mexa64`, and its help text is those comments; alone, it is a script.

No other file is touched by the rule: a `.m` file with code beside a P-file is documented as usual, and a P-file alone is not. Because `siblings` is part of what `classify` is given, `index` classifies the file again when a MEX file or a P-file comes or goes.

**Files MATLAB reads by name.** `listed` is false for a file whose stem is one of these, compared with its letter case, in a folder of this kind:

| The file's own folder               | Stems                                                                                                |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------- |
| a plain folder, or the project root | `Contents`, `startup`, `finish`, `pathdef`, `matlabrc`, `slblocks`, `sl_customization`, `rtwmakecfg` |
| a **namespace** folder              | `Contents`                                                                                           |

Anywhere else they are ordinary files: `/+pkg/startup.m` is the function `pkg.startup`, `/@C/finish.m` and `/@C/Contents.m` are methods, and `contents.m` and `Startup.m` are functions or scripts like any other (`tests/matlab_runs/matlab-checks-17.md`, sections 4 and 5, for `startup`, `finish` and `Contents`; the other five follow MATLAB's documentation and the same rule). A file read by name:

- is indexed, classified from its content like any other, and documented when a directive names it;
- has no **MATLAB name**, so only its path reference finds it;
- is left out of folder listings, unless the page names it by its file name (`:members: Contents.m`), and of **API pages**;
- is never warned about by this file type, at any stage, `mat.encoding` included.

`folder_help` is true for `Contents` alone.

### `name`

Reads no file. A file whose `classified.listed` is false, one that MATLAB reads by name, has no MATLAB name: `callable` is false, `not_callable_reason` is `MATLAB reads a file of this name in this folder by its name`, and there is no warning. For any other file, with `defines` the `naming.Definition` of the classification, `FUNCTION`, `CLASS` or `SCRIPT`:

- `matlab_name`: `naming.matlab_name(file.placement, file.reference.stem, version, defines=...)`.
- `callable`: that name is not `None`. `not_callable_reason`: `naming.not_callable_reason(...)` with the same arguments, or `""`.
- `class_member`: the classification is `FUNCTION`, the file's own folder is a **class folder**, the stem is not the folder's name, and `naming.valid_stem` is true: no code can call `/@Box/bad-name.m` as a method. This is the layout alone: `name` cannot know whether the folder holds a `classdef`, so whether the file is a method is for `index` and `objects`. Old-style classes, without a `classdef`, are not supported (CHF-11, wontfix).
- `warnings`: one `mat.not_callable` for a file that is not **callable**. A function or script below a **private folder** gets it only when its own name is wrong (`naming.valid_stem` is false), since other code of the project may still name it correctly where it is seen. A class gets it there too: MATLAB allows no class in a private folder. So does every file of a namespace or class folder in a private folder (`Placement.folder_in_private`: `/private/+q/f.m`, `/private/@Y/run.m`), which no code can call.

A function named unlike its file, and a class named unlike its file, are named by the file.

### `parse`

Reads and decodes the file again, calls `parser.parse(text, classified.object_type, file.reference, file.path)`, and returns the parser's object. That object has the classification's object type, always: also when the file has changed since `classify` and its code reads as something else, and also for a help-only file that the rule on MEX files and P-files made a function, whose help text is its comments.

The help text of a script whose local functions come first is the comment block at its top. Without one it has none. MATLAB shows the help of the first local function there; that is not followed, because it describes another function (`tests/matlab_runs/matlab-checks-17.md`, section 2).

When the parser's `syntax_error` is true, it adds one warning to the parser's, at the parser's `error_line` when that is known.

`parse` returns no warning at all, not even the parser's, when:

- `classified.listed` is false;
- the text holds a NUL character: `classify` has reported that file, and what the parser makes of it adds nothing.

A decoding problem is reported by `classify` only.

## Invariants

- The instance has no attribute of its own. Each method's result depends only on its arguments and the file's content; two instances cannot be told apart.
- `classify` gives `FUNCTION`, `CLASS`, `SCRIPT` or `None`, never another object type. `invalid` is true exactly with `None`, except for a file MATLAB reads by name: it has no MATLAB name to keep, so `invalid` stays false.
- For a file with a line of code that starts with `function` or `classdef`, `classify` gives what `parser.reads_as` gives for its text, whether it called it or not, but `FUNCTION` for a script with a function of the name of the file.
- `classify` depends only on the file's bytes, its name and the kind of its folder, `file.siblings` and `settings.fallback_encoding`.
- `help_only` is true only with `SCRIPT` or `FUNCTION`; a help-only file is a `FUNCTION` exactly when a MEX file or a P-file of its stem is among its siblings.
- `folder_help` is true only when `listed` is false. A file that is not `listed` has no MATLAB name and no warning.
- `name` reads no file, and `matlab_name` is `None` exactly when `callable` is false and `not_callable_reason` is not empty.
- `parse(...).object.object_type is classified.object_type`.
- `name` never calls the parser. `classify` calls `parser.reads_as`, and `parser.code_beside_function` when that gives a script.
- A cause gives one warning in a build: what `classify` reports, `parse` does not report again.
- Every warning has `file.path` as its path and a message that starts with `str(file.reference)`, so it reads the same on every system.
- Nothing is recursive.

## Errors and warnings

Exceptions. The file type catches none; the guard of `filetype` does.

| Condition                                              | Type          | What follows                                                                                                                                                       |
| ------------------------------------------------------ | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| the file cannot be read, in `classify` or `parse`      | `OSError`     | the guard's `mat.parse_error`, `<reference> cannot be read (<strerror>); ...` (see `filetype.md`)                                                                  |
| `settings.fallback_encoding` names no text codec       | `LookupError` | does not happen in a build: `config` refuses the value with a `ConfigError`                                                                                        |
| `parse` is given a `classified` without an object type | `ValueError`  | `<reference>: the .m file type parses a classified file, and this one has no object type.`; the core never does this, and inside the guard it is `mat.parse_error` |

The `.m` file type gives no `mat.parse_error` of its own. A file that is malformed is reported in words by the warnings below, and is still documented. The guard is left with what was not expected: a file that cannot be read, and a defect of this code.

Warnings, returned as data. The path is always the file's; "none" means `line` is `None`.

| Stage      | Condition                                                                                                                                     | Subtype               | Message                                                                                                                                                                                                                             | Line                      |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- |
| `classify` | `decode` took the fallback                                                                                                                    | `mat.encoding`        | `<reference> is not valid UTF-8 (line <line>: <reason>); decoded as <fallback>, which MATLAB mostly uses.`                                                                                                                          | `Decoded.line`            |
| `classify` | `decode` replaced bytes                                                                                                                       | `mat.encoding`        | `<reference> is not valid <encoding> (line <line>: <reason>); undecodable bytes are shown as U+FFFD.`                                                                                                                               | `Decoded.line`            |
| `classify` | the text holds a NUL character                                                                                                                | `mat.invalid_matlab`  | `<reference> contains NUL bytes; it may be a binary file, not MATLAB code.`                                                                                                                                                         | of the first NUL          |
| `classify` | no character other than white space                                                                                                           | `mat.empty_code_file` | `<reference> is empty; it is documented as a script.`                                                                                                                                                                               | none                      |
| `classify` | the first line of code starts with `function` or `classdef`, and the code declares neither                                                    | `mat.invalid_matlab`  | `<reference>: its first line of code starts with '<keyword>', but the code declares no <label>; the file may be invalid MATLAB. It is left out of folder listings and API pages, and mat:auto<label> documents it without content.` | of the first line of code |
| `classify` | the first line of code starts with `function`, code stands outside the functions, and one of them has the name of the file                    | `mat.invalid_matlab`  | `<reference> has code outside its functions, and its function <stem> has the name of the file; MATLAB does not run such a file. It is documented as a function.`                                                                    | of the first such code    |
| `name`     | not callable; a function or script below a **private folder** only when `naming.valid_stem` is false or `Placement.folder_in_private` is true | `mat.not_callable`    | `<reference> is not callable in MATLAB <version> (<reason>); it is left out of folder listings and API pages, and a page can document it by its path reference.`                                                                    | none                      |
| `parse`    | a syntax error, the line is known                                                                                                             | `mat.invalid_matlab`  | `<reference> has a syntax error at line <line>; it is documented as far as it could be read.`                                                                                                                                       | `error_line`              |
| `parse`    | a syntax error, the line is not known                                                                                                         | `mat.invalid_matlab`  | `<reference> has a syntax error; it is documented as far as it could be read.`                                                                                                                                                      | none                      |
| `parse`    | the parser's three                                                                                                                            | `mat.invalid_matlab`  | see `parser.md`: a dotted function name, a class named unlike its file, a key declared twice                                                                                                                                        | the parser's              |

- One file gets at most one of the last four of `classify`. `<label>` is function for the keyword `function` and class for `classdef`. `<version>` is `str(version)`. `<encoding>`, `<fallback>`, `<reason>` are `Decoded`'s.
- `mat.empty_code_file` and `mat.not_callable` have the file as their location (CHF-22, ready). The two syntax-error texts are CHF-24's (ready). The second `mat.encoding` text names the encoding by its `Decoded` label, so a configured UTF-8 reads `UTF-8`, not `utf-8` (CHF-27, ready).
- `mat.empty_code_file` and the classification agree: the file is a script (CHF-25, ready). `mat:autofunction` does not document it as a function: the directive checks the classification, in `documenters`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                    | Status                                                                                                                                                                                                                                             |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CLASSIFY-01             | The 13 cases: comments, block comments with and without `%}`, a byte-order mark, leading spaces and tabs, a blank file.                                                                         | Changes with CHF-22 (ready): `mat.empty_code_file` has the file as its location.                                                                                                                                                                   |
| CH-CLASSIFY-02             | The keyword must be a whole word: `functions = 1;`, `classdefs = 2;` and `function_handle = @sin;` are scripts; `function` before spaces is a function.                                         | As pinned.                                                                                                                                                                                                                                         |
| CH-CLASSIFY-03             | The rule on MEX files: a help-only file beside a `.mexa64` of its stem is a function with that help; without one, a script.                                                                     | As pinned.                                                                                                                                                                                                                                         |
| CH-CLASSIFY-04             | `function = 1;`, `classdef = 3;` and a class whose method lacks its `end`.                                                                                                                      | As pinned: the first two have no classification, with `mat.invalid_matlab` at their line of code, and are in no listing; the third is a class with a syntax error.                                                                                 |
| CH-CLASSIFY-05             | A class and a function named unlike their files are named by their files.                                                                                                                       | As pinned.                                                                                                                                                                                                                                         |
| CH-CLASSIFY-06             | The line of `mat.encoding` in a file with CR line ends.                                                                                                                                         | As pinned.                                                                                                                                                                                                                                         |
| CH-FAULT-01                | The corpus: one `mat.encoding`, one `mat.not_callable`, `ClassWithErrors.m`, one class named unlike its file.                                                                                   | Changes with CHF-22 and CHF-24 (ready): `mat.not_callable` and the warning of `ClassWithErrors.m` have a location; `ClassWithErrors.m` is documented as a class as far as it could be read; every other corpus file with a syntax error now warns. |
| CH-FAULT-02                | A `classdef` without its final `end`, garbage in a `methods` block, unbalanced parentheses.                                                                                                     | Changes with CHF-22 and CHF-24 (ready): the first is documented as a class with its help and members and its warning has the file as location; the other two each get the syntax-error warning at its line.                                        |
| CH-FAULT-03                | An empty file and a file of blank lines are scripts with `mat.empty_code_file`.                                                                                                                 | Changes with CHF-22 (ready): the warning has the file as its location. With CHF-25 (ready) the text stays and `documenters` no longer lets `mat:autofunction` make the file a function.                                                            |
| CH-FAULT-04                | `mat.encoding` for the fallback and for replaced bytes; UTF-16 without a mark gives `mat.invalid_matlab` for NUL bytes at line 1 and no second warning from `parse`.                            | Changes with CHF-27 (ready): `not valid UTF-8` in both texts.                                                                                                                                                                                      |
| CH-FAULT-05                | A NUL character gives `mat.invalid_matlab` at its line.                                                                                                                                         | The warning is as pinned. With CHF-26 (ready) `help_text` removes the NUL from the help text.                                                                                                                                                      |
| CH-FTYPE-07                | `.m` files go through the three calls of the contract; their signatures come from the parser.                                                                                                   | Signatures show inputs only. Decided (CHF-10): the outputs are shown before 1.0, `arguments` blocks after it. Nothing here changes with that.                                                                                                      |
| CH-NAMES-08, CH-NAMES-10   | `mat.not_callable` for `bad-name.m`, `/+for/nm_kw.m`, `/@Bad/Other.m`, `/@NmBox/sub/nm_legacy.m`, with `naming`'s reason and the MATLAB version.                                                | Changes with CHF-22 (ready): the warning has the file as its location.                                                                                                                                                                             |
| CH-NAMES-08, CH-FAULT-01   | Function files in an `@` folder without a `classdef` have `class_member` true and stay functions.                                                                                               | Stays (CHF-11, wontfix): `/@OldStyle/display.m` is the function `OldStyle.display`; old-style classes are not supported.                                                                                                                           |
| CH-NAMES-09                | `x.m/` is refused because `.m` is this file type's extension.                                                                                                                                   | Changes with CHF-22 (ready): the walk, which reports `mat.folder_name`, gives it a location. The extension is as pinned.                                                                                                                           |
| CH-NAMES-11                | `Contents.m`, `pathdef.m`, `slblocks.m`, `matlabrc.m` and `sl_customization.m` in plain folders are not listed, have no MATLAB name and can be documented by a directive that gives their path. | As pinned.                                                                                                                                                                                                                                         |
| CH-NSPACE-06               | `Contents.m` has `folder_help`; no page shows it as the help of its folder or **namespace**.                                                                                                    | As pinned.                                                                                                                                                                                                                                         |
| CH-CONFIG-11               | A configured `latin-1` reads a Latin-1 file without a warning, and a UTF-8 file as UTF-8.                                                                                                       | Changes with CHF-06 (done): the UTF-8 file no longer reads as mojibake.                                                                                                                                                                            |
| CH-APICHECK-04             | An invalid `classdef` file with its `mat.invalid_matlab`.                                                                                                                                       | Changes with CHF-24 (ready): it is a class with a syntax error, checked as far as it could be read, not a script without help.                                                                                                                     |
| CH-APIDOC-08, CH-QSTART-04 | `thing.m` gets the MATLAB name `thing` from this file type's `name`.                                                                                                                            | Changes with FT1-R8 (ready): the `.m` naming rule names `.m` files only; whether `thing.mlapp` shares the name is that file type's rule.                                                                                                           |

No scenario covers a script whose local functions come first, a P-file, a MEX file that comes or goes between builds, a file below a private folder that has no MATLAB name, the MEX extensions other than `.mexa64`, `startup.m`, `finish.m` and `rtwmakecfg.m`, the files read by name in a class folder or a namespace, one that is empty or invalid, or a file that changes between `classify` and `parse`. Such a file is rare, and its warnings are accepted as they are: a NUL character that appears only after `classify` gives no warning at all. Unit tests do: a table of texts for `classify`, a table of texts for which the parser is or is not asked, a table of sibling names for the rule on MEX files and P-files, a table of paths for the files MATLAB reads by name, and a table of files for the warnings of `parse`, with the parser real. The module arrives in the foundation PR, so these tests also cover the scenarios above until the first page scenario passes (PR 6).
