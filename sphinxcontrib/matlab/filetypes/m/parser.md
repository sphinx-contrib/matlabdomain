# `filetypes.m.parser`

## Purpose

Reads the text of a `.m` file with tree-sitter and returns what the file defines as a `model` object: a function, a class with its **members**, or a script, each with its **help text** and its lines. With it come what the code reads as, whether it has a syntax error and where, and the warnings that only the code can give.

It hides tree-sitter: the grammar, the queries, the shape of the tree and its error nodes. It is the only module that imports tree-sitter, and no tree-sitter object leaves it. It reads no file and gives no **classification**: `filetypes.m.file_type` reads and decodes the file, says what to read it as, and compares.

## Layer and imports

Layer 5. It is the lower of the two modules of the package `filetypes.m`.

- Imports: `model`, `naming`; also `tree_sitter`, `tree_sitter_matlab` and the standard library (`dataclasses`, `functools`, `pathlib`, `re`, `typing`).
- Both tree-sitter distributions are pinned exactly (decision 28). An import-linter contract keeps every other module from importing them.
- Imports no Sphinx and no docutils.
- Called by: `filetypes.m.file_type`, and by no other module.
- Calls at run time: nothing that is passed in.

## Public interface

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
    found: ObjectType | None = None
    syntax_error: bool = False
    error_line: int | None = None
    warnings: tuple[ProjectWarning, ...] = ()
```

- `object`: the object, of `object_type`, whatever the code is.
- `found`: what the code reads as (below). The caller compares it with `object_type`.
- `syntax_error`: the tree holds an error. `error_line`: the line where the first break starts (see Broken code), or `None` when there is none or its place is not known.
- `warnings`: see Errors and warnings. The parser does not report a syntax error itself; the file type words it, together with the comparison.

### Lines

A line ends at LF, CRLF or a lone CR, as in MATLAB. Every line number is counted from 1 by that rule, so a text gives the same result with any of the three line ends.

### What the code reads as

The declaration is the first node of the tree that is neither a comment nor a line continuation. `found` is `CLASS` when it is a `classdef`, `FUNCTION` when it is a function definition, `SCRIPT` when it is anything else, an error node included, and `None` when there is none: the text holds no statement, only white space, comments, line continuations and the separators `;` and `,`.

- `SCRIPT`: a `ScriptObject` with help text and no line.
- `FUNCTION`, when `found` is `FUNCTION`: a `FunctionObject` read from the declaration. Local functions after it and nested functions in it are not in the model.
- `CLASS`, when `found` is `CLASS`: a `ClassObject` read from the declaration. Functions after the `classdef` are not in the model.
- `FUNCTION` or `CLASS`, when `found` is `None`: the object has the help text a script would have, and nothing else. This is the help-only file beside a MEX file.
- `FUNCTION` or `CLASS`, when `found` is something else: the object has the help text of a comment block before the first code, and what "Broken code" below reads.

### Help text

A comment block is a run of comment lines with no blank line and no code between them. A comment that follows code on its line starts a block, which goes on with the comment lines right below it. A `%{ ... %}` block comment is a block of its own.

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

- **The lead block** is the first comment block of the file, when it stands before the declaration. Blank lines and further comment blocks may lie between. When there is one, nothing after the declaration is looked at, also when the lead block gives no text.
- **The block after**, for a function or method, is the first comment block that stands directly in its body, before the first statement; blank lines and `arguments` blocks may come before it. For a class it is the comment block that follows the `classdef` line, before the first block of members; blank lines may come before it. A comment after the first statement, or inside a nested function, is never help text.
- A block after that starts on a line of code, which is the declaration line or the `end` of an `arguments` block, gives its lines without the first: a comment on the declaration line is not help text. When no line is left, the comment block that follows it is the block after; when a line is left that gives no text, there is no help text.
- **The member rule.** The comment block right before the member counts when it ends on the line above the member; its first line is left out when that line stands on a line of code, the last line of the member before or the line of the block's keyword (`properties % ...`): it is that member's help, or no one's. The comment that follows code on the member's first line counts too, that comment alone, also when it stands inside the member (`Rows = [1 2 % First.` over two lines); the text after `...` is no comment. When two members start on one line, it counts for the first only. A comment on a later line of a member over several lines is no one's help. When the block before gives text, it wins. A comment on the lines below a member is never its help: it belongs to the member below it, or to none.

Five of these rules were checked with `help` in MATLAB R2026b Update 1 on 2026-12-13, and the maintainer decided the same day to follow MATLAB in each; the rules above are MATLAB's.

- A method file of a **class folder** is a function file here, so its lead block wins. MATLAB does the same (CHF-31, `wontfix`): `big-update` was right.
- One block between two members is the help text of the member below it only (CHF-28). On `big-update` it was the help text of both, because a block that started on the line below a member counted for that member too.
- A script whose first comment is a `%{ ... %}` block gets `{`, as a function does (CHF-23). On `big-update` it got `{`, the block's lines and `}`.

- A script's help text is a comment block with no code before it; blank lines may come first (CHF-67). On `big-update` it was the first comment block, also after code or on a line of code.
- A comment on a line of a member over several lines other than its first is no one's help text (CHF-68). On `big-update` a comment on the member's last line was its help.

Two more were checked in MATLAB R2026b Update 3 on 2026-12-13, while the parser was built; the rules above follow MATLAB in both.

- A comment on the line of a block's keyword (`properties % ...`) is no one's help text; the comment lines below it are the help text of the member below them (CHF-28). On `big-update` it was part of the help text of the first member of the block.
- A comment on the declaration line followed by `%` alone gives no help text; MATLAB does not go on to the next block. `big-update` went on when the text was empty. This one is CHF-69, `needs-triage`: built as MATLAB does, it waits for the maintainer's decision.

Two refinements of CHF-68 were checked in MATLAB R2026b Update 3 on 2026-12-14; the rules above follow MATLAB in both.

- A comment on the first line of a member over several lines is its help, also inside brackets (`Rows = [1 2 % First.` / `3 4]`). After `...` the text is no comment (`Cols = [1 2 ... Cont.` / `3 4]` has no help).
- A comment on a line where two members start is the help of the first only: `A = 1; B = 2 % Shared.` gives `A` its help and `B` none, and so do `E1, E2 % Both.` in an `events` block.

### A function

`FunctionObject`, and `Method` for a method written in a `classdef`:

- `line`: the line of `function`.
- `signature.outputs`: the names before `=`, in order, `~` as written. `signature.inputs`: the names in the parentheses, in order, `~` and `varargin` as written. Names over continuation lines are read like the others.
- Each `arguments` block that stands directly in the body, before the first statement, is read. A block with `Output` describes outputs; any other, inputs. A line fills the argument of its name: `size` (`("1", ":")`), `type`, `validators` (the source text of each), `default`, its help text and the block's `attributes`. A name that the declaration line does not have is added after the others. A line without a name (`~`) is not read.
- A line `opts.Name` of an input block is a field of the argument `opts`, named `opts.Name`, with its own values.
- `default`, here and for a property, is the source text after `=`. Each of its lines loses the white space at both ends; `...` and the rest of its line are not part of it, nor is a comment; each line break stays as `\n`, but an empty line at its start or end is left out (CHF-40, ready).
- The attributes of an `arguments` block (`Input`, `Output`, `Repeating`) are `True`.

On `big-update` a default was kept only when it was a number or a name, the argument `opts` took the values of its last field, and a block's attributes had no value. The model holds what is declared, because either answer to CHF-10 needs it.

### A class

`ClassObject`:

- `line`: the line of `classdef`. `attributes`: those in the parentheses after `classdef`. `superclasses`: the names after `<`, as written (`pkg.Base`), in order.
- `members`: in the order the file declares them. On `big-update` they were grouped: properties, enumeration members, methods, events.
- A `properties` block gives a `Property` for each line: key, `line`, the block's `attributes`, `size`, `type`, `validators`, `default`, help text. The old size words after `@` and the type give a size too (`A@double scalar`): `scalar` is `("1", "1")`, `vector` is `(":", "1")`, `matrix` is `(":", ":")`.
- A `methods` block gives a `Method` for each function in it, with the block's `attributes`. A function named `get.<Name>` or `set.<Name>`, or with any other name that holds a dot (a converter, `pkg.Other`), is not a member (decision 25).
- A signature without a body in a `methods` block gives a `MethodDeclaration` in `declarations`, with the block's attributes and its name as written (`get.Value`); a name is kept once: the last, at its own place. When the block's `Abstract` is true it also gives a `Method`, with outputs, inputs and help text by the member rule.
- A `Method` has the object type `STATIC_METHOD` when its block's `Static` is true, else `METHOD`. Its `file` is `None`.
- An `enumeration` block gives an `EnumerationMember` for each line: key, `line`, `arguments` (the source text of each argument: `("1", "0", "0")` for `Red (1, 0, 0)`), help text.
- An `events` block gives an `Event` for each name, with the block's `attributes`, `line` and help text.
- A key that is declared more than once is kept once: the last declaration in the file, at its own place among the members. Each earlier one gives a warning. On `big-update` the last won within properties, methods, enumeration members or events, silently, and one name could be in two of them.

### Attributes

`Attributes` holds each name as written, in source order; a name written twice is kept once: the last, at its own place. An attribute whose name could not be read is left out.

| Written                                                 | Value                                                             |
| ------------------------------------------------------- | ----------------------------------------------------------------- |
| `Name`, and the name is a logical attribute             | `True`                                                            |
| `Name`, any other name (`Test`, `TestMethodSetup`)      | `None`                                                            |
| `~Name`                                                 | `False`                                                           |
| `Name = true`, `Name = false`                           | `True`, `False`                                                   |
| `Name = 1`, `Name = 0`, another decimal number          | whether it is not zero                                            |
| `Name = ~<value>`                                       | the opposite, when the value is logical; else the text as written |
| `Name = {?A, ?B}`, `Name = {'a', 'b'}`                  | a tuple, one text per element                                     |
| anything else: `private`, `'private'`, `?Friend`, `0x1` | the text as written, quotes kept                                  |

The logical attributes are `AbortSet`, `Abstract`, `ClassSetupParameter`, `Constant`, `ConstructOnLoad`, `Dependent`, `DiscreteState`, `GetObservable`, `HandleCompatible`, `Hidden`, `MethodSetupParameter`, `NonCopyable`, `Nontunable`, `PartialMatchPriority`, `Sealed`, `SetObservable`, `Static`, `Transient`, and for an `arguments` block `Input`, `Output` and `Repeating`.

### Broken code

tree-sitter gives a tree for any text; where it could not read the code, the tree holds error nodes. The parser raises nothing for any text, and it drops no more than the broken part (CHF-24, ready):

- A part that parsed is read by the rules above, wherever it stands: a class with garbage in a `methods` block keeps its help text and its other members. Inside a declaration, a block of members or an `arguments` block, the children of an error node are read in its place, as if they stood there. Only whole nodes are read, and recovery adds no name: a member, an argument line or a method that shares a line with an error node outside it is a fragment of the break and gives nothing. So `b char` on the line after `@@@ (` in an `arguments` block gives no argument `char`, and `pkg.Conv(o)` without a body, which tree-sitter does not read as a signature, gives no declaration `pkg` or `Conv`.
- When the declaration itself did not parse and the first code is an error node, that node's children are read as the declaration's would be: for a class, the name, the superclasses, the block after and the blocks of members; for a function, the name, the outputs, the inputs, the `arguments` blocks and the block after. A `classdef` without its final `end` so keeps its help text and its members. On `big-update` such a file was an object without content.
- A member or argument whose name could not be read is left out.
- `syntax_error` is true when the tree holds an error node or a missing node. `error_line` is the line where the break starts: the earliest line of an error node or a missing node, not counting an error node that wraps the file from its first code to its end. It is `None` when there is no other: the place is then not known.

### What is kept between calls

The grammar (`tree_sitter.Language`) and the compiled queries are made on the first call of `parse` in a process and kept for the life of the process, in the cache of one private function of this module. Importing the module compiles nothing, so the index stage, which does not parse, never pays for it.

This is not build state. The kept values are made from the grammar and from query text that is constant in this module. They depend on no **project**, no config, no file and no earlier call; a result is the same with a cold cache and a warm one. They are never stored, pickled or handed to another module, and each worker of a `-j` build makes its own.

## Invariants

- `parse` raises nothing for any `str` and any of the three object types.
- `parsed.object.object_type is object_type`, and the object is an instance of that type's object class.
- The same arguments give an equal result on every call, the first in a process included.
- The result holds no tree-sitter object and can be pickled.
- `found` is `None` exactly when the text holds no statement.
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

| Condition                                                                         | Subtype              | Message                                                                                                                                                                  | Line                    |
| --------------------------------------------------------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------- |
| read as a function, `found` is `FUNCTION`, and the declared name holds a dot      | `mat.invalid_matlab` | `<reference> declares the dotted function name <name>; MATLAB allows dotted names only in a classdef file. It is documented under its file name.`                        | of the name             |
| read as a class, and the declared name is not the file's stem; letter case counts | `mat.invalid_matlab` | `<reference> declares the class <Name>, but its file is <file name>; MATLAB requires a classdef file to be named after its class. It is documented under its file name.` | of `classdef`           |
| a member key is declared again later in the class                                 | `mat.invalid_matlab` | `<reference> declares '<key>' more than once (lines <a> and <b>); the declaration at line <b> is documented.`                                                            | `<a>`, the one left out |

- The first two texts are `big-update`'s. The third is new: there the earlier declaration was dropped without a word. `<b>` is the line of the last declaration of the key.
- A function named unlike its file is valid MATLAB and gives no warning.
- A syntax error and a disagreement between `found` and `object_type` are reported by the file type, from `found`, `syntax_error` and `error_line`.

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
| CH-FTYPE-07, CH-NAMES-01       | Inputs, outputs, `~`, `varargin`, no parentheses, continuation lines; input and output `arguments` blocks with sizes, classes, validators, defaults and name-value fields. | Open (CHF-10): pinned behaviour: all of it is read, and a signature shows the inputs only; recommendation: keep that for 1.0. The parser's part does not change with the answer.                                                                                                                      |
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

No scenario covers a key declared twice, the attributes of an `arguments` block, a default that is not a number or a name, the old size words, a missing node, or code nested deeper than the recursion limit. Unit tests do, on text, in `tests/test_m_parser.py`: one table of help positions, one of declarations, one of attribute values, one of broken files with their `found`, `syntax_error` and `error_line`. They also cover the scenarios above until the first page scenario passes (PR 6); the module arrives in the foundation PR.
