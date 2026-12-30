# `help_text`

## Purpose

`help_text` turns the **help text** of an object into the reST lines a documenter writes, and gives each line the line of the file it came from, so that a problem docutils finds in it names the file and its line. The documenters call it for the help texts they write; the **API check** calls it for an object's summary and its section headings.

It does four things between the parsed text and docutils: it removes control characters, it removes the indentation the lines share, it links the names of a "See also" line and of the member lists of a class, and with `matlab_auto_link = "all"` it links the names of objects anywhere in the text. Everything else in a help text is reST as written, and stays so: a link changes inline text, never a block docutils reads, except that a member list of a class becomes a list. The module is pure: it reads no file, imports no Sphinx, and returns the names it looked up as data, for which the documenter warns.

## Layer and imports

Layer 8.

- Imports: `resolution`, `model`, `naming`; also only the standard library (`re`, `difflib`, `unicodedata`, `collections.abc`, `dataclasses`, `enum`).
- Imports no Sphinx and no docutils.
- Called by: `documenters`, `class_documenters` and `folder_documenters` (`render`, `follow`, `summary`), `api_check.rules` (`summary`, `has_section`).
- Calls at run time: `HelpContext.member` and `HelpContext.members`, callables the documenter passes in. They read the parsed objects through `domain`, which this module does not import.

## Public interface

A documenter calls `render` with the help text, the settings, the project's name table and a `HelpContext`, and gets back the lines, the file line of each and the names it looked up. When another extension has rewritten the lines (napoleon, through `autodoc-process-docstring`), `follow` gives the new lines their file lines. `summary` and `has_section` read a help text without rendering it.

### What `render` is given

```python
AUTO_LINK: tuple[str, ...]  # ("basic", "all")


@dataclass(frozen=True)
class Help:
    text: str
    line: int | None = None


@dataclass(frozen=True)
class Options:
    auto_link: str | None = None
    parentheses: bool = True
    tab_width: int = 8
```

- `Help`: a help text, its lines joined by `\n`, and the line of the file, from 1, of its first line: `Object.help_text` and `Object.help_line`. A documenter that writes only part of a help text, or the help text of a constructor below that of its class, makes a `Help` of that part with its own first line.
- `Options.auto_link`: the value of `matlab_auto_link`: `None`, or one of `AUTO_LINK`.
- `parentheses`: Sphinx's `add_function_parentheses`. `tab_width`: the columns of a tab, docutils' `tab_width`.

```python
@dataclass(frozen=True, kw_only=True)
class HelpContext:
    reference: PathReference
    lookup: Context
    member: Callable[[PathReference], Object | None] | None = None
    members: Members | None = None
```

- `reference`: the **path reference** of the object whose help text it is. A name that finds this object is not linked.
- `lookup`: the `resolution.Context` every name is looked up with. It is `index.text_context` of the object's file, so a name finds from there what MATLAB finds when it runs the code of the file. The documenter sets `current_class` to the file of the class when the object is a class or a **member** of one, and `accepts` to the object types of the file types, so the name of a folder or a namespace finds an object that it does not accept: only "See also" links a namespace object (below).
- `member`: gives the parsed member with that reference, or `None` when its class has no such member. Which members a class has is the documenter's: they include those it inherits, whatever the settings. With `member=None` no member is linked. A call can parse a file, so the documenter notes the file of every reference asked for as rendered.
- `members`: gives a lookup the member keys of a file, as `resolution.resolve` takes them. With `None` a file is taken to have every member.

### `render`

```python
@dataclass(frozen=True)
class Used:
    name: str
    line: int | None
    found: Found | None
    see_also: bool = False

    @property
    def readings(self) -> tuple[tuple[str, bool], ...]: ...


@dataclass(frozen=True)
class Rendered:
    lines: tuple[str, ...]
    line_of: tuple[int | None, ...]
    looked_up: bool = False
    used: tuple[Used, ...] = ()
    quiet: tuple[str, ...] = ()


def render(
    help: Help, options: Options, names: NameTable, context: HelpContext
) -> Rendered: ...
def link_role(role: str, text: str, target: str) -> str: ...
```

`link_role(role, text, target)` writes one `mat` role with a text of its own, and escapes what reST would read otherwise. `class_documenters` writes its links to classes with it.

`names` is the name table of the project (`ProjectIndex.names`). `lines` are the reST lines; `line_of[i]` is the line of the file that `lines[i]` came from, or `None` when `help.line` is `None`. `looked_up` says whether a name was looked up; the documenter then calls `page_records.note_lookup`.

`used` holds the names for which the documenter may warn about the **search path**: each name that found a file by it (`Found.by_name`), or that found nothing, where `found` is `None`. Each name stands there once, with the first line that has it, in the order of the text. The object's own name is none of them. `see_also` says that the name is an entry of "See also"; `readings` are then the MATLAB names it was looked up as (`K.run` for `K/run`), each with whether letter case was left out of account. For another name it is the name alone. The documenter gives `mat.shadowed` and `mat.off_path` for them, with the words of `domain`.

`quiet` holds the roles that step 3 wrote for a namespace, as written. Whether a page describes the namespace is known only when the link is made, so the documenter hands them to `domain.note_quiet_roles`: such a role that finds nothing is text without a warning, also under `-n`. A role that the help text itself writes is not among them.

`render` takes five steps, in this order. The first two clean the text and fix the line numbers; the last three link names, and only when `auto_link` asks for it.

1. **Lines.** The text is split at `\n`. Every character of the Unicode category `Cc` other than a tab is removed from every line (CHF-26, ready), so a NUL byte or a carriage return never reaches docutils.
2. **Indentation.** Tabs become spaces up to the next multiple of `tab_width`. The first line loses its leading white space. The other lines lose the indentation that all non-blank ones of them share. Blank lines at the start and at the end are removed, and one empty line is added at the end. A text that is blank gives no lines. Line `i` of the text, from 0, has file line `help.line + i`; the added empty line has that of the last line. These numbers are final: steps 3 to 5 change lines in place and add or remove none.
3. **"See also"**, when `auto_link` is not `None`. MATLAB's `help` links the names of the same lines, and none after "See also" in the middle of a line.
   - A line is a "See also" line when it starts, after white space, with `See also` in any case, with or without a colon, and that `See also` is not in markup of the help text (below). The lines after it continue it up to the next blank line, the next line without a word, the next line left as written, or the next line that starts explicit markup, a field or an option (below).
   - The entries run from the first character after `See also` that is not white space (on a line that continues it, from the line's first) to the last word character, `)`, `"` or backquote; what follows, such as a full stop, stays text. They are split at the commas that stand outside backquotes, and each is looked up without a trailing `()`.
   - An entry that links becomes a link with the entry as its text. An entry that does not becomes a literal (` ``entry`` `): the object's own name is among them.
   - An entry that holds a backquote, such as a role or a hyperlink reference, a URL, or an entry that stands in markup of the help text, such as a literal that goes on over the lines, is left as written.
4. **Member lists of a class**, when `auto_link` is not `None` and `context.reference` is `lookup.current_class`.
   - A line that ends in ` Properties:` or ` Methods:` in any case, after its trailing white space, starts a list, which ends at the next blank line.
   - In it, a line whose first word is followed by spaces and `-` becomes a list item (`* ` before the word; a line that starts with `* ` keeps its one). The word becomes a link when the class has a member of that key. The rest of the line keeps its markup of the help text (below).
5. **Names anywhere**, when `auto_link` is `"all"`. A name is linked where it stands as a whole word, outside the lines left as written and outside markup of the help text (both below).
   - A name is a run of letters, digits, `_` and dots between them. A run is looked up, whole, when the table has a row of that MATLAB name (`names.named`) or of the name before its last dot, or of one of them with the namespace of the file before it.
   - A member of the current class is linked only where its key stands with `()` after it and its object type has `parentheses`. Elsewhere the key is a word of the text, and is not looked up as another object. A `()` right after a run becomes part of the link when the link's text ends in `()`.
   - A name is not linked when the character before it is one of `` ` . + < @ * / | `` or a no-break space, or the character after it one of `` ` @ * / | `` or a no-break space, or when ` Properties:` or ` Methods:`, in any case, follows it.
   - A word that names no object today can name one after a file is added; the documenter's lookup of its own argument already makes the page be read again then.

For example, with `"all"`, in the help of `/tools/report.m`:

```text
REPORT Write a report with scale.          ->  REPORT Write a report with :mat:func:`scale() </tools/scale.m>`.
:param scale: the factor                   ->  :param scale: the factor
See also scale, nothing                    ->  See also :mat:func:`scale() </tools/scale.m>`, ``nothing``
```

### What a name links to

A name finds what `resolution.resolve` finds for it with `context.lookup` and `context.members`: the object that MATLAB finds from the code of the file. So it finds one object, also where several files have the name, and that object is linked: a file with an object type, or a member for which `context.member(found.reference)` gives an object. An object that `context.lookup` does not accept, such as a folder or a **namespace object**, is no link, but for an entry of "See also": there a namespace object is linked, as `help` shows the contents of a namespace (`tests/matlab_runs/matlab-checks-20.md`, section 5), when the text that found it has a dot. `help` links no namespace by a name without a dot, `geom`, and takes `PLOT` beside a namespace `plot` for MATLAB's function (`tests/matlab_runs/matlab-checks-28.md`, section 1), so such an entry stays text. So does a namespace none of whose folders the search path brings (`NameTable.place` of each of its folders with `context.lookup` is `None`), as `help` does not find it there (section 1), though a role finds it. It is what the lookup finds when no file and no member has the name: a member `sub` of the class `Cls` comes before the namespace `Cls.sub`, as MATLAB runs a static method, a constant or an enumeration member before a nested namespace of its name (section 1; it was not run with an ordinary method or a property), and `Cls` is the class. A plain folder is no link in "See also" either, also when an entry finds it: `tools/` finds `/tools/` as the path of step 2, since the path reference of a folder ends in `/`, and `tools` finds no folder. `help` links both (`tests/matlab_runs/matlab-checks-28.md`, section 1), a difference that the page of differences lists. No namespace is linked elsewhere in the text.

An entry of "See also" (step 3) may be written in more ways, as in MATLAB's `help`. The first of these that finds something decides:

1. for a text that starts with `/`, `./` or `../`, the text itself, alone;
2. for any other, `/<text>` and `./<text>`, a path from the project root and from the file's own folder, so "See also" reads `tools/scale.m`; then the text, a MATLAB name;
3. for `Class/method`, `Class.method`;
4. the texts of 2 and 3 that are no path once more, without regard to letter case (`fold`), as `help` finds `SCALE`. In step 5 letter case counts, since a word in capitals is often no name.

Step 4 uses the members of the current class only: `lookup.current_class` is set and `context.member` gives a member of that class with the key `text`. Its reference is made with the `member_separator` of the class's row; a class without a row, or whose row has no separator, has no member found here. Step 5 asks for such a member before it looks a run up. The members include the inherited ones, as `resolution.member_found` gives them. Of a property and a method of one name it is the property below ` Properties:`, and the method below ` Methods:` and where `()` follows the word.

The link is `` :mat:<role>:`<text> <<reference>>` ``:

- The role is the `ObjectType.role` of the object found, never a typed-in name.
- The reference of a namespace object is its MATLAB name, `` :mat:namespace:`geom.sub <geom.sub>` ``, as a namespace is written. Whether the link goes to the namespace's description or to that of its folder, and that it stays text when a page describes neither, is the domain's, as for the role.
- `()` follows the text when that type's `parentheses` and `options.parentheses` are both true.
- The reference is written as it is. In the text a backslash, a backquote and `<` are escaped with a backslash, and in the reference a backslash and a backquote, so the role reads back the text and the reference as they are.
- Where a link or a literal touches text that docutils does not allow beside inline markup, `\ ` is put between them. Before it, docutils allows white space, one of `- : / ' " < ( [ {` and a character of the Unicode categories Ps, Pi, Pf, Pd and Po; after it, white space, one of `- . , : ; ! ? \ / ' " ) ] } >` and a character of Pe, Pi, Pf, Pd and Po.

### What is never linked

**Lines left as written.** Steps 3 to 5 change no line of a literal block, of the content of a comment, of the content of a directive whose content is no reST (`code`, `code-block`, `sourcecode`, `math`, `raw` and `csv-table`), of the options of a directive, of a section title or of a table. The options of a directive are no inline text, and a longer line would break the layout of a title or a table.

- A literal block is the lines after a line that ends in `::`, which is no explicit markup, and a blank line, that are indented more than that line; or, as docutils' quoted literal block, the lines at that line's indentation that each start with the same punctuation character (`> scale(2)`), up to the next blank line.
- The content of a comment or a directive is the lines after its `..` line that are indented more than it, with or without a blank line between.
- Blank lines between them belong to them; they end at the first line that is not blank and not indented more. The content of every other directive, such as `note`, is linked as any text.
- The options of a directive are its lines after the `..` line that are indented more than it, up to the first blank line, from the first that starts with a field marker (`:alt: scale`). A substitution definition (`.. |pic| image::`) has them too. Its text and the directive after it may go on over the lines after the `..` line that are indented more, as docutils allows; those lines, up to the one that names the directive, are left as written too.
- A section title is a line followed by an underline that docutils takes for one: one punctuation character, written at least four times or as many times as the title is long, so once under a title of one character. An overline changes nothing.
- A table is a grid table, from its top border (`+---+`) to the next blank line, or a simple table, from a top border of two columns or more (`===  ===`) to the border that ends it as docutils finds it: the second after the top, or one followed by a blank line.

**Markup of the help text** is not searched, and stays as written:

- inline markup, also where it goes on over the lines of a paragraph: text between backquotes (a literal, interpreted text or a role, a hyperlink reference), emphasis and strong emphasis (`*...*`, `**...**`) and a substitution reference (`|...|`), found as docutils finds them: an escaped backslash (`\\`) before the end-string ends them. docutils puts no other markup inside them, so no link either;
- a line of explicit markup, one that starts with `..` (a directive, a comment, a target);
- a field name at the start of a line (`:param scale:`), and an option at the start of a line (`--scale`, `-k`);
- a URL (`scheme://...`, `mailto:...`).

### After other extensions changed the lines

```python
def follow(
    before: Sequence[str], line_of: Sequence[int | None], after: Sequence[str]
) -> tuple[int | None, ...]: ...
```

`autodoc-process-docstring` lets an extension such as napoleon rewrite the lines. `follow` gives the file line of each line of `after`, from the lines `before` the rewrite and their `line_of`:

- Lines are compared by their words, so a change of white space is no change. An unchanged line keeps its number.
- In a block replaced by another, each new line takes the number of the old line of the block whose words are most like its own (the share of the words, `\w+`, that `difflib` matches), never an earlier one than the line before it took.
- A new line like none of them keeps the number of the old line at its place when the block keeps its length, and otherwise takes the number of the line before, as an added line does; an added line before every other takes the number of the old line at its place.

Napoleon keeps the length of `Returns:` and its entry, so the number of the old line at its place would give `:returns:` the heading's line; the words give it the entry's. No result is `None` unless `line_of` holds `None` (LOC-4 and CHF-29, ready): a problem in an `Args:` or `Returns:` entry is reported at that entry's line.

### For listings and the API check

```python
def summary(text: str) -> str: ...
def has_section(
    text: str, labels: Sequence[str], names: Collection[str] = ()
) -> bool: ...
```

- `summary`: the first line of a help text, with control characters removed as in step 1 and white space removed at both ends; `""` when that line is blank. It is the one summary of an object: in a folder listing, in the summary of a class and in the API check's rule for a description. A help text whose first line is blank has no summary, as in MATLAB.
- `has_section`: whether the help text has a line that starts a section with one of `labels`; with no label, `False`. The labels are regular expressions and are the caller's; the API check passes its built-in or configured ones, and this module holds none. A line starts a section when it is a label, in any case, followed by a colon, with at most a short qualifier between them (`Inputs (all optional):`), or when it is a label alone on its line. Two exceptions: a label in lower case alone on a line after a line of text is a word of that text unless the next line underlines it (three or more of `-`, `=` or `~`); and a label that is one of `names`, with text after its colon, is an entry of a list. `names` are the lower-case names of the object's arguments.

## Invariants

- `len(lines) == len(line_of)`. When `help.line` is given, no `line_of` is `None` and the numbers never decrease.
- Steps 3 to 5 change a line in place; they add and remove no line. So `line_of` is decided by step 2 alone.
- With `auto_link=None`, `render` calls neither `resolve` nor `context.member`, `looked_up` is false and `used` is empty.
- No line of the result holds a control character; a tab has become spaces.
- A name is linked to the one object that the lookup finds for it, and never to a file that this one **shadows**. A name that finds `context.reference` is not linked.
- No role name is written in this module except through `ObjectType.role`.
- Text this module wrote as a link is not searched again, and nothing in a line left as written or in markup of the help text is linked. Linking changes inline text only: docutils reads the same blocks from the lines with and without links, except that step 4 makes a list of a member list.
- Every reference can stand in a role: the text and the reference of a link are escaped as above, so one with a backslash or a backquote links too.
- `render(help, ...)` on the same arguments gives the same result; the result depends on no file, no config object and no earlier call.
- When the first line of a help text is not blank, `summary` and the first line that `render` gives with `auto_link=None` have the same words, so a listing and a page agree.
- The module names no file type, no extension and no object type. ` Properties:` and ` Methods:` are words of a help text, not object types.
- No function recurses, and the module keeps nothing between calls.

## Errors and warnings

The module raises no exception of its own, and gives no warning: the names in `Rendered.used` are the documenter's to warn for. A `ValueError` of `naming` or an exception of a callable passes through unchanged.

## Scenarios

| Scenario         | What it shows of this module                                                                                                                                                    | Status                                                                                                                                                               |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-09       | `"basic"`: the entries of "See also" and the member lists of a class link, an unknown name becomes a literal. `"all"`: names anywhere link, also `Class.member` and `method()`. | Changes with FT1-R11 (ready): the script and the app link too. Changes with CHF-15 (ready): `tool` in its own help and a method's own name are not linked.           |
| CH-REFS-10       | `mat:autoclass` of a function whose help says "See also sin".                                                                                                                   | Changes with FT1-R9 (ready): no crash. `render` needs no class: without `current_class` and `member` it links no member. Refusing the directive is the documenter's. |
| CH-ANCHORS-04    | "See also helper" for a name of two files links the one that the search path chooses, and `used` has the name with its line, for `mat.shadowed`.                                | As pinned.                                                                                                                                                           |
| CH-ANCHORS-05    | The same link while `matlab_warn_shadowed` is off, without a warning.                                                                                                           | As pinned.                                                                                                                                                           |
| CH-ANCHORS-06    | "See also h" in `a/` links to `/a/private/h.m`; `g` in `c/`, where a public and a private `g.m` are seen, links to `/c/private/g.m`.                                            | As pinned: in `/c/private/g.m` the name `g` finds that file, which is the object itself, so it is not linked (CHF-20, ready).                                        |
| CH-FAULT-05      | A NUL in a help text.                                                                                                                                                           | Changes with CHF-26 (ready): only the NUL is removed, so the page reads `FT_NUL help here.`.                                                                         |
| CH-HELP-09       | With napoleon, problems in `Args:` and `Returns:` entries are reported at the `Args:` line and without a line.                                                                  | Changes with LOC-4 and CHF-29 (ready): `follow` gives each rewritten line the number of its own entry, and never none.                                               |
| CH-HELP-11       | A reST problem in a help text is reported with the line of the file: `line_of`.                                                                                                 | As pinned.                                                                                                                                                           |
| CH-HELP-01 to 07 | The indentation of a help text and its first line, whatever place in the file it came from.                                                                                     | As pinned.                                                                                                                                                           |

No scenario covers tabs, the continuation lines of "See also", a literal block, a title, a table, the options of a directive, the characters that stop a link, `has_section` on its own, or `follow` with a line added or dropped. Unit tests with tables of help texts cover them; the rows of `has_section` are those of `big-update`'s tests of the API check's sections.
