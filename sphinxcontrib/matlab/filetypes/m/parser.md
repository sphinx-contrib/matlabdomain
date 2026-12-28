# `filetypes.m.parser`

## Purpose

`filetypes.m.parser` turns the text of one `.m` file into a `model` object: a function, a class with its **members**, or a script, each with its **help text** and its line numbers. Its only caller is `filetypes.m.file_type`, in the parse stage. With the object it returns whether the code has a syntax error and on which line, and the warnings that only the code can give. In the index stage it also says what a whole text reads as, for the files whose first line of code does not settle that.

It promises three things. It raises nothing for any text read as a function, a class or a script. It reads broken code as far as it parsed. And it hides tree-sitter: the grammar, the queries, the shape of the tree and its error nodes. It is the only module that imports tree-sitter, and no tree-sitter object leaves it.

It reads no file and gives no **classification**. `filetypes.m.file_type` reads and decodes the file, decides what a file is, with `reads_as` where it needs it, and says what to read it as.

## Layer and imports

Layer 5. It is the lower of the two modules of the package `filetypes.m`.

- Imports: `model`, `naming`; also `tree_sitter`, `tree_sitter_matlab` and the standard library (`dataclasses`, `functools`, `pathlib`, `re`, `typing`).
- Both tree-sitter distributions are pinned exactly (decision 28). An import-linter contract keeps every other module from importing them.
- Imports no Sphinx and no docutils.
- Called by: `filetypes.m.file_type`, and by no other module.
- Calls at run time: nothing that is passed in.

## Public interface

`filetypes.m.file_type` calls `parse` with a file's decoded text and the object type the index stage gave the file. `parse` always returns an object of that type, whatever the code holds, and says beside it where the code is broken. The file type words the syntax error; the parser does not report it. `reads_as` is the other call: it gives an object type and no object, and the file type calls it before there is a classification.

```python
def parse(
    text: str, object_type: ObjectType, reference: PathReference, path: Path
) -> Parsed: ...
```

Reads `text`, the decoded content of one `.m` file, as an object of `object_type`: `model.FUNCTION`, `model.CLASS` or `model.SCRIPT`. `reference` and `path` are the file's **path reference** and absolute path. They are used only for the warnings: each message starts with the reference, and a class's name is compared with `reference.stem`.

```python
@dataclass(frozen=True)
class Parsed:
    object: FunctionObject | ClassObject | ScriptObject
    syntax_error: bool = False
    error_line: int | None = None
    warnings: tuple[ProjectWarning, ...] = ()
```

- `object`: the object, of `object_type`, whatever the code is.
- `syntax_error`: the tree holds an error. `error_line`: the line where the first break starts (see Broken code), or `None` when there is none or its place is not known.
- `warnings`: see Errors and warnings. The parser does not report a syntax error itself; the file type words it.

### Lines

A line ends at LF, CRLF or a lone CR, as in MATLAB. Every line number is counted from 1 by that rule, so a text gives the same result with any of the three line ends.

A Ctrl-Z (`0x1A`) outside a comment, a text and a command ends the code, as in MATLAB: the grammar gives it and all that follows as one comment (`tests/matlab_runs/matlab-checks-23.md`, section 3).

### What the code reads as

```python
def reads_as(text: str) -> ObjectType | None: ...
```

Gives what MATLAB would take the whole text for, from the top-level statements of its tree. Comments, line continuations and the separators `;` and `,` are no statements.

| The text                                                                                                            | `reads_as` |
| ------------------------------------------------------------------------------------------------------------------- | ---------- |
| no statement: only white space, comments and separators                                                             | `None`     |
| the first statement is a `classdef`                                                                                 | `CLASS`    |
| the first is a function, and only functions or a `classdef` follow                                                  | `FUNCTION` |
| the first is a function, other code follows at the top level, and the text has no syntax error                      | `SCRIPT`   |
| the first is a function, and the text has a syntax error anywhere                                                   | `FUNCTION` |
| the first is any other statement, or text that is no statement (`@@@`)                                              | `SCRIPT`   |
| the first is broken, and starts with `function` and then a name or `[`                                              | `FUNCTION` |
| the first is broken, and starts with `classdef`, attributes or none, and then a name                                | `CLASS`    |
| the first is broken, and is `function` or `classdef` with anything else after it: `function = 1;`, `function` alone | `None`     |

The fourth row is a script whose local functions come first, which MATLAB runs as a script. With a syntax error MATLAB runs neither, and an `end` too many looks like code after the function, so there the first statement decides (`tests/matlab_runs/matlab-checks-17.md`, section 2).

`reads_as` gives no line, no warning and no reason, and `parse` does not use it.

```python
def code_beside_function(text: str, name: str) -> int | None: ...
```

For a text that reads as a script though it starts with `function`: the line of the first top-level code outside a definition, when a function at the top level is called `name`, compared exactly; else `None`. The line is counted as Lines above says, so a form feed or a vertical tab before the code does not add one. MATLAB refuses a file whose own name one of its functions has when it also holds such code.

### The object

The declaration is the first node of the tree that is neither a comment nor a line continuation. The object depends on `object_type` and on the declaration:

- `SCRIPT`: a `ScriptObject` with help text and no line.
- `FUNCTION`, when the declaration is a function definition: a `FunctionObject` read from the declaration. Local functions after it and nested functions in it are not in the model.
- `CLASS`, when the declaration is a `classdef`: a `ClassObject` read from the declaration. Functions after the `classdef` are not in the model.
- `FUNCTION` or `CLASS`, when the declaration is an error node: the object is read from that node, as "Broken code" below says.
- `FUNCTION` or `CLASS`, in any other case: the object has the help text a script would have, and nothing else. That is the case when there is no declaration, as in the help-only file beside a MEX file; when the declaration is another statement; and when it is a definition of the other kind (a `classdef` read as a function).

### Help text

A comment block is a run of comment lines with no blank line and no code between them. A comment that follows code on its line starts a block, which goes on with the comment lines right below it. A `%{ ... %}` block comment is a block of its own.

A `%{` opens a block comment only on a line by itself, as in MATLAB. After anything else on its line it is an ordinary comment, which ends with the line: in `x = 1; %{` / `x = 2;` the second line is code. The same holds for the `%}` that closes the block. Only spaces and tabs may stand beside the mark: with a no-break space there, it is an ordinary comment. A form feed or a vertical tab ends a line of code in MATLAB: a `%{` right after one is on a line by itself, and in `%}<form feed>x = 2;` the block is closed and the rest is code. Neither ends a line of help text or counts in the number of a line, in MATLAB or here: in `function f<form feed>% Note.` the comment is on the declaration line, and the lines of an object and of a warning are those between LFs. tree-sitter-matlab 1.3.6 also takes a mark that follows another `%` inside a block comment (`% %}`, `%%{`), and a mark beside other white space, which differs between systems, so the parser gives the grammar every other `%{` and `%}` as `%` and a space, and a form feed or a vertical tab as LF. Every text it returns comes from the file as written.

The text of a comment goes on to the LF. A form feed or a vertical tab can put more on that line, comments or code, and all of it is help text, as in MATLAB: `A = 1 % One.<form feed>% Two.` gives `A` the text `One.<form feed>% Two.`, and `% One.<form feed>x = 1;` gives `One.<form feed>x = 1;`. Three places differ from MATLAB. A comment after the `%}` of a block comment is a comment of its own. A comment line that starts with one of the two characters is part of its block, where MATLAB's `help` stops at it. And the lead block ends at the declaration and the block after at the first statement, also when that code stands on a comment's line, where `help` goes on with the comment lines below.

Each line of help text loses its leading spaces and tabs, then `%%` or else one `%`, then one space. So `%% Inputs:` gives `Inputs:` and `%%%%%%` gives `%%%%`. Control characters are kept: `help_text` removes them before a page or a check reads the text, for every file type (CHF-26, ready). Help text with no character other than ASCII white space (space, tab, form feed, vertical tab) and line breaks is no help text: `""`, with `help_line` `None`. Otherwise `help_line` is the line of the first line kept. Any other character counts, a control character or a no-break space included: `%\x1f` gives `\x1f`.

Nothing else is changed. The first line, the H1 line, is a line like the others. A copyright or licence line is not told apart: a header before the declaration is the help text. Indentation is left for the renderer.

A block gives its lines in one of two ways:

- **its `%` lines**: the lines up to the first line that does not start with `%` after its leading white space. A `%{ ... %}` block comment so gives `{`.
- **all lines**: every line of the block; a line without `%` is kept as it is. A `%{ ... %}` block comment so gives `{`, its lines and `}`.

| Help text of                                                                                                | Taken from                                                         | Lines         |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ------------- |
| the function or class of a file                                                                             | the lead block, else the block after                               | its `%` lines |
| a method written in a `classdef`                                                                            | the block after                                                    | its `%` lines |
| a script                                                                                                    | the first comment block of the file, when no code stands before it | its `%` lines |
| a property, an enumeration member, an event, an abstract method's signature, a line of an `arguments` block | the member rule                                                    | all lines     |

- **The lead block** is the first comment block of the file, when it stands before the declaration. Blank lines and further comment blocks may lie between. When there is one, nothing after the declaration is looked at, also when the lead block gives no text. A script's help text is its lead block too: blank lines may come first, but no code.
- **The block after**, for a function or method, is the first comment block that stands directly in its body, before the first statement; blank lines and `arguments` blocks may come before it. For a class it is the comment block that follows the `classdef` line, before the first block of members; blank lines may come before it. A comment after the first statement, or inside a nested function, is never help text.
- A block after that starts on a line of code, which is the declaration line or the `end` of an `arguments` block, gives its lines without the first: a comment on the declaration line is not help text. When no line is left, the comment block that follows it is the block after; when a line is left that gives no text, there is no help text.
- **The member rule.** Only a member with nothing but white space before it on its line has help text: not one after the block's keyword, another member or a comment (`B = 1; A = 1`, `% Note.<form feed>A = 1`). The comment block right before the member counts when it ends on the line above the member; its first line is left out when that line stands on a line of code, the last line of the member before or the line of the block's keyword (`properties % ...`): it is that member's help, or no one's. The first comment on the member's first line counts too, also when it stands inside a member (`Rows = [1 2 % First.` over two lines); the text after `...` is no comment. A comment on a later line of a member over several lines is no one's help. When the block before gives text, it wins. A comment on the lines below a member is never its help: it belongs to the member below it, or to none.

The member rule on one `properties` block, with the help text each member gets:

```matlab
properties % No one's help: the line of the block's keyword.
    % Help of Speed.
    Speed = 1
    % Help of Gain, not of Speed.
    Gain = 2 % Not read: the block above gives text.
    Rows = [1 2 % Help of Rows.
            3 4] % No one's help: a later line of Rows.
    A = 1; B = 2 % Help of A; B has none.
end
```

The same holds in other blocks: `E1, E2 % Both.` in an `events` block gives `E1` the help text `Both.` and `E2` none. After `...` the text is no comment, so `Cols = [1 2 ... Cont.` over two lines has no help text.

A method file of a **class folder** is a function file here, so its lead block wins (CHF-31, `wontfix`).

These rules follow what `help` shows in MATLAB R2026b; they were checked in Update 1 and Update 3, and the maintainer chose to follow MATLAB in each: the `%{ ... %}` block of a script (CHF-23), one block between two members and the comment on a block's keyword line (CHF-28), the method file (CHF-31), a script's help after code (CHF-67), a comment on a member over several lines (CHF-68) and a declaration-line comment followed by `%` alone (CHF-69, ready).

### A function

`FunctionObject`, and `Method` for a method written in a `classdef`:

- `line`: the line of `function`.
- `signature.outputs`: the names before `=`, in order, `~` as written. `signature.brackets`: whether they stand in brackets, so that `[r] = f(x)` differs from `r = f(x)`. `signature.inputs`: the names in the parentheses, in order, `~` and `varargin` as written. Names over continuation lines are read like the others.
- Each `arguments` block that stands directly in the body, before the first statement, is read. A block with `Output` describes outputs; any other, inputs. A line fills the argument of its name: `size` (`("1", ":")`), `type`, `validators` (the source text of each), `default`, its help text and the block's `attributes`. A name that the declaration line does not have is added after the others. A line without a name (`~`) is not read.
- A line `opts.Name` of an input block is a field of the argument `opts`, named `opts.Name`, with its own values.
- `default`, here and for a property, is the source text after `=`. Each of its lines loses the white space at both ends; `...` and the rest of its line are not part of it, nor is a comment; each line break stays as `\n`, but an empty line at its start or end is left out (CHF-40, ready).
- The attributes of an `arguments` block (`Input`, `Output`, `Repeating`) are `True`.

The model holds all that is declared. A signature shows the inputs and the outputs of the declaration line; nothing shows what an `arguments` block declares.

### A class

`ClassObject`:

- `line`: the line of `classdef`. `attributes`: those in the parentheses after `classdef`. `superclasses`: the names after `<`, as written (`pkg.Base`), in order.
- `members`: in the order the file declares them.
- A `properties` block gives a `Property` for each line: key, `line`, the block's `attributes`, `size`, `type`, `validators`, `default`, help text. The old size words after `@` and the type give a size too (`A@double scalar`): `scalar` is `("1", "1")`, `vector` is `(":", "1")`, `matrix` is `(":", ":")`.
- A `methods` block gives a `Method` for each function in it, with the block's `attributes`. A function named `get.<Name>` or `set.<Name>`, or with any other name that holds a dot (a converter, `pkg.Other`), is not a member (decision 25).
- A signature without a body in a `methods` block gives a `MethodDeclaration` in `declarations`, with the block's attributes and its name as written (`get.Value`); a name is kept once: the last, at its own place. When the block's `Abstract` is true it also gives a `Method`, with outputs, inputs and help text by the member rule.
- A `Method` has the object type `STATIC_METHOD` when its block's `Static` is true, else `METHOD`. Its `file` is `None`.
- An `enumeration` block gives an `EnumerationMember` for each line: key, `line`, `arguments` (the source text of each argument: `("1", "0", "0")` for `Red (1, 0, 0)`), help text.
- An `events` block gives an `Event` for each name, with the block's `attributes`, `line` and help text.
- A key that is declared more than once is kept once: the last declaration in the file, at its own place among the members. Each earlier one gives a warning. A method that gives way to a property stays among the `declarations`, since the class declares it.

### Attributes

`Attributes` holds each name as written, in source order; a name written twice is kept once: the last, at its own place. An attribute whose name could not be read is left out.

| Written                                                 | Value                                                                                                   |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `Name`, and the name is a logical attribute             | `True`                                                                                                  |
| `Name`, any other name (`Test`, `TestMethodSetup`)      | `None`                                                                                                  |
| `~Name`                                                 | `False`                                                                                                 |
| `Name = true`, `Name = false`                           | `True`, `False`                                                                                         |
| `Name = 1`, `Name = 0`, another decimal number          | whether it is not zero                                                                                  |
| `Name = ~<value>`                                       | the opposite, when the value is `true`, `false` or a decimal number; else the text as written, with `~` |
| `Name = {?A, ?B}`, `Name = {'a', 'b'}`                  | a tuple, one text per element                                                                           |
| anything else: `private`, `'private'`, `?Friend`, `0x1` | the text as written, quotes kept                                                                        |

The logical attributes are `AbortSet`, `Abstract`, `ClassSetupParameter`, `Constant`, `ConstructOnLoad`, `Dependent`, `DiscreteState`, `GetObservable`, `HandleCompatible`, `Hidden`, `MethodSetupParameter`, `NonCopyable`, `Nontunable`, `PartialMatchPriority`, `Sealed`, `SetObservable`, `Static`, `Transient`, and for an `arguments` block `Input`, `Output` and `Repeating`.

### Broken code

tree-sitter gives a tree for any text; where it could not read the code, the tree holds error nodes. The parser raises nothing for any text, and it drops no more than the broken part (CHF-24, ready):

- A part that parsed is read by the rules above, wherever it stands: a class with garbage in a `methods` block keeps its help text and its other members. Inside a declaration, a block of members or an `arguments` block, the children of an error node are read in its place, as if they stood there. Only whole nodes are read, and recovery adds no name: a member, an argument line or a method that shares a line with an error node outside it is a fragment of the break and gives nothing. So `b char` on the line after `@@@ (` in an `arguments` block gives no argument `char`, and `pkg.Conv(o)` without a body, which tree-sitter does not read as a signature, gives no declaration `pkg` or `Conv`.
- When the declaration itself did not parse and the first code is an error node, that node's children are read as the declaration's would be: for a class, the name, the superclasses, the block after and the blocks of members; for a function, the name, the outputs, the inputs, the `arguments` blocks and the block after. A `classdef` without its final `end` so keeps its help text and its members.
- A member or argument whose name could not be read is left out.
- `syntax_error` is true when the tree holds an error node or a missing node. `error_line` is the line where the break starts: the earliest line of an error node or a missing node, not counting an error node that wraps the file from its first code to its end. It is `None` when there is no other: the place is then not known.

### What is kept between calls

The first call of `parse` or `reads_as` in a process makes the grammar (`tree_sitter.Language`) and the compiled queries. They are kept for the life of the process, in the cache of one private function of this module. Importing the module compiles nothing, so a build that classifies no file anew and renders none never pays for it.

This is not build state. The kept values are made from the grammar and from query text that is constant in this module. They depend on no **project**, no config, no file and no earlier call; a result is the same with a cold cache and a warm one. They are never stored, pickled or handed to another module, and each worker of a `-j` build makes its own.

## Invariants

- `parse` raises nothing for any `str` and any of the three object types.
- `parsed.object.object_type is object_type`, and the object is an instance of that type's object class.
- The same arguments give an equal result on every call, the first in a process included.
- The result holds no tree-sitter object and can be pickled.
- `reads_as` and `code_beside_function` raise nothing for any `str`, and give equal results for a text and the same text with other line ends.
- `error_line` is given only when `syntax_error` is true.
- No two members have one key; a member has a key that is a name of the code, in its letter case; no member is a `get.` or `set.` method or has a dot in its key.
- When `help_line` is given, line `i` of `help_text`, from 0, comes from line `help_line + i` of the text.
- A text and the same text with other line ends (LF, CRLF, CR) give equal results.
- Every warning has `path` as its path and a message that starts with `str(reference)`.
- The tree is walked with the node and query API and with loops. Nothing is recursive: code nested deeper than Python's recursion limit is parsed.
- No other module imports `tree_sitter` or `tree_sitter_matlab`.

## Errors and warnings

| Condition                                            | Type         | Message                                                                              |
| ---------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------ |
| `object_type` is not `FUNCTION`, `CLASS` or `SCRIPT` | `ValueError` | `The .m parser reads a function, a class or a script, not the object type '<name>'.` |

The file type never gives another object type; inside its `parse` the guard of `filetype` would turn the exception into `mat.parse_error`.

Warnings, returned as data. The path is the file's.

| Condition                                                                               | Subtype              | Message                                                                                                                                                                  | Line                    |
| --------------------------------------------------------------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------- |
| read as a function, the declaration is no error node, and the declared name holds a dot | `mat.invalid_matlab` | `<reference> declares the dotted function name <name>; MATLAB allows dotted names only in a classdef file. It is documented under its file name.`                        | of the name             |
| read as a class, and the declared name is not the file's stem; letter case counts       | `mat.invalid_matlab` | `<reference> declares the class <Name>, but its file is <file name>; MATLAB requires a classdef file to be named after its class. It is documented under its file name.` | of `classdef`           |
| a member key is declared again later in the class                                       | `mat.invalid_matlab` | `<reference> declares '<key>' more than once (lines <a> and <b>); the declaration at line <b> is documented.`                                                            | `<a>`, the one left out |

- `<b>` is the line of the last declaration of the key.
- A function named unlike its file is valid MATLAB and gives no warning.
- A syntax error is reported by the file type, from `syntax_error` and `error_line`. So is a text that declares nothing, from `reads_as`.

## Scenarios

| Scenario                       | What it shows of this module                                                                                                                                               | Status                                                                                                                                                                                                                                                                                                |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-HELP-01                     | The lead block wins over the block after, also across a blank line; a licence header at the top of a file is the help text.                                                | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-HELP-02                     | The block after: on the next line, after blank lines, after an `arguments` block.                                                                                          | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-HELP-03                     | A comment on the declaration line is not help text, the rest of its block is; a comment after the first statement is not.                                                  | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-HELP-04                     | A method in a `classdef` takes only the block after; local functions give the main function nothing. A method file takes its lead block.                                   | As pinned (CHF-31, `wontfix`): `help Dial.turn` in MATLAB R2026b shows the block before `function` too.                                                                                                                                                                                               |
| CH-HELP-05                     | The member rule for properties and enumeration members; comments in `arguments` blocks are read into the model and shown nowhere.                                          | Changes with CHF-28 (ready): pinned behaviour: one block between two members is the help text of both. Intended: it is the help text of the member below only, and a comment on the lines below a member is never that member's help.                                                                 |
| CH-HELP-06, CH-CLASSIFY-01     | Script help is the first comment block with no code before it; `%%` lines lose `%%`; a `%{ ... %}` block.                                                                  | Changes with CHF-23 and CHF-67 (ready): pinned behaviour: a `%{ ... %}` block gives a script `{`, its lines and `}`, and a block after code is the script's help. Intended: `{` alone, as for a function or class and as the user guide says; `code_first.m` has no help text. The rest is as pinned. |
| CH-HELP-07                     | Class help: the lead block, else the block after `classdef`.                                                                                                               | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-HELP-08                     | A nested function's help is not its parent's.                                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-HELP-11, CH-CLASSIFY-06     | `help_line` and `line` are the file's lines, also with CR and CRLF line ends.                                                                                              | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-FTYPE-07, CH-NAMES-01       | Inputs, outputs, `~`, `varargin`, no parentheses, continuation lines; input and output `arguments` blocks with sizes, classes, validators, defaults and name-value fields. | Changed with CHF-10: all of it is read, and a signature shows the inputs and the outputs. Nothing shows what an `arguments` block declares.                                                                                                                                                           |
| CH-CLASS-01                    | Class attributes as logical values, text and tuples; superclasses in order.                                                                                                | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASS-02                    | A property's size, class, validators and default; the attributes of its block.                                                                                             | Changes with CHF-40 (ready): a default over several lines keeps its line breaks with or without `...`, and the `...` is not part of it. Changes with CHF-68 (ready) too: `Table` and `Rows`, whose comments stand on the last line of a default over three lines, have no help text.                  |
| CH-CLASS-03                    | Static methods, abstract signatures as methods, the attributes of `methods` blocks, the constructor as a method.                                                           | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASS-04                    | Events with their block's attributes; enumeration members with their arguments.                                                                                            | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASS-05                    | `get.` and `set.` methods and a dotted converter are not members; a converter without a dot (`double`) is.                                                                 | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASS-06                    | A method file is read as a function file, and a signature without a body is a `MethodDeclaration`; `objects` puts the two together.                                        | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASSIFY-04, CH-CLASSIFY-06 | A dotted function name warns at the line of the name.                                                                                                                      | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-CLASSIFY-05, CH-FAULT-01    | A class named unlike its file warns at the line of `classdef`; a function named unlike its file does not warn.                                                             | As pinned.                                                                                                                                                                                                                                                                                            |
| CH-FAULT-02                    | A `classdef` without its final `end`; garbage in a `methods` block; unbalanced parentheses.                                                                                | Changes with CHF-24 (ready): the class without its `end` keeps its help text, its property and its method; all three report `syntax_error`, with a line where the place is known.                                                                                                                     |
| CH-FAULT-05                    | A NUL character in help text.                                                                                                                                              | The parser keeps the NUL in the help text. With CHF-26 (ready) `help_text` removes it, so the page reads "help here.".                                                                                                                                                                                |

No scenario covers a key declared twice, the attributes of an `arguments` block, a default that is not a number or a name, the old size words, a missing node, or code nested deeper than the recursion limit. Unit tests do, on text, in `tests/test_m_parser.py`: one table of help positions, one of declarations, one of attribute values, one of broken files with what they read as, their `syntax_error` and `error_line`, one of what a declaration reads as. They also cover the scenarios above until the first page scenario passes (PR 6); the module arrives in the foundation PR.
