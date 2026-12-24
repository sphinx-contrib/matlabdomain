# `naming`

## Purpose

`naming` holds every naming rule of the package, each written once. Given a text, it says which **path reference** or **quoted reference** the text is; given a file's folders and stem, it says which **MATLAB name** the file has, or why it is not **callable**. It also holds identifiers and keywords, the rules that change with the **MATLAB version**, and the **anchor** of a reference.

It is pure functions and frozen dataclasses over text. It reads no file, knows no project and imports only the standard library. It names no file type and holds no extension: the extensions and their member separators arrive as a `ReferenceSyntax`, which `filetype` builds from the file types (ADR 0003). No other module splits the text of a reference, looks at the first character of a folder's name or escapes an anchor.

Its main callers: `resolution` reads the text that a page writes; `walk` and `index` place each file and folder; the file types name each file; `domain` makes anchors and the references of hand-written objects; `config` reads `matlab_version`.

## Layer and imports

Layer 1.

- Imports: none; also only the standard library (`dataclasses`, `enum`, `re`, `typing`, `unicodedata`).
- Imports no Sphinx and no docutils.
- Called by: `output_names`, `model`, `filetype`, the file types, `resolution`, `walk`, `index`, `config`, and every module above them whose spec lists `naming` among its imports.
- Calls at run time: nothing it does not import.

## Public interface

A path reference is the identity of every object: its path from the project root, such as `target/+package/ClassBar.m.myMethod`. The module turns such a text into a `PathReference` and back, and derives the rest from that reference. Take that text, with `.m` and its separator `.`:

1. **It is parsed.** `parse_reference` finds the file `ClassBar.m`, the folders `target` and `+package` before it, and the member key `myMethod` after the separator.
2. **It is placed.** `placement` says that `target` is a plain folder and `+package` a namespace folder.
3. **It is named.** The name takes the unbroken row of namespace folders right above the file, here `+package`; the plain folder `target` ends that row (its **run**, see Names). So `matlab_name` gives the file `package.ClassBar`, and `member_name` gives the member `package.ClassBar.myMethod`.
4. **It is anchored.** `anchor` gives `mat-target/+package/ClassBar.m.myMethod`: every character of this text is kept.

Every function gives the same result for the same arguments, and every dataclass is frozen, hashable, picklable and compares by value (Invariants).

### The MATLAB version

```python
@dataclass(frozen=True, order=True)
class MatlabVersion:
    year: int
    half: str  # "a" or "b"

    @classmethod
    def parse(cls, text: object) -> Self: ...
    def __str__(self) -> str: ...
    @property
    def name_length_max(self) -> int: ...
    @property
    def class_subfolders_callable(self) -> bool: ...


OLDEST_VERSION: MatlabVersion  # R2024a
NEWEST_VERSION: MatlabVersion  # R2026b
DEFAULT_VERSION: MatlabVersion  # NEWEST_VERSION
```

- `parse` reads the version written as `R`, four digits and `a` or `b`, compared exactly: `R2026a`, but not `r2026a`, `2026a`, `R2026c` or `None`. It raises `ValueError` for another text, for a value that is no `str`, for a version older than `OLDEST_VERSION` and for one newer than `NEWEST_VERSION`. Other modules make a `MatlabVersion` only with `parse` or from the three constants.
- The supported releases are those from `OLDEST_VERSION` to `NEWEST_VERSION`, and the newest is the default. A later MATLAB release is supported when what it changes has been assessed (ADR 0006), not by raising the constant alone. For R2026b that is done: no rule of this module changes from R2026a (`tests/matlab_runs/matlab-checks-10.md`).
- Versions order by year, then `a` before `b`. `str` gives the text back.
- The rules that depend on the version are the two properties. No other module compares a version with a fixed one.

| Property                                     | Before | From   | Value   |
| -------------------------------------------- | ------ | ------ | ------- |
| `name_length_max` (MATLAB's `namelengthmax`) | 63     | R2025a | 2048    |
| `class_subfolders_callable`                  | `True` | R2026a | `False` |

### Path references

```python
@dataclass(frozen=True)
class ReferenceSyntax:
    separators: tuple[tuple[str, str], ...]  # (extension, member separator)

    @property
    def extensions(self) -> tuple[str, ...]: ...
    def separator(self, extension: str) -> str: ...
```

A `ReferenceSyntax` pairs each extension with the separator that a **member** follows the file with, in the order of the file types. `filetype.FileTypes.syntax()` builds it and has checked it: an extension is a dot and lower-case letters or digits, and a separator is not empty and has no white space. `separator` raises `KeyError` for another extension.

```python
@dataclass(frozen=True)
class PathReference:
    folders: tuple[str, ...] = ()
    file: str | None = None
    member: str | None = None
    separator: str = ""
    namespace: bool = False

    def __str__(self) -> str: ...
    @property
    def folder(self) -> Self: ...
    @property
    def parent(self) -> Self | None: ...
    @property
    def stem(self) -> str | None: ...
    @property
    def extension(self) -> str | None: ...
    def with_folder(self, name: str) -> Self: ...
    def with_file(self, name: str) -> Self: ...
    def with_member(self, key: str, separator: str) -> Self: ...


ROOT: PathReference  # "./"


def is_member_key(key: str) -> bool: ...
```

A reference has one of five forms. `str` gives its text, the identity of the object.

| Form             | `folders`      | `file`  | `member` | `namespace` | Text         |
| ---------------- | -------------- | ------- | -------- | ----------- | ------------ |
| the project root | `()`           | `None`  | `None`   | `False`     | `./`         |
| a folder         | `("a", "+b")`  | `None`  | `None`   | `False`     | `a/+b/`      |
| a file           | `("a",)`       | `"F.m"` | `None`   | `False`     | `a/F.m`      |
| a member         | `("a",)`       | `"F.m"` | `"area"` | `False`     | `a/F.m.area` |
| a **namespace**  | `("+a", "+b")` | `None`  | `None`   | `True`      | `+a/+b`      |

- `folders`: the folder names from the project root, as they are on disk. `separator` is the member separator of a member reference and empty otherwise.
- A namespace reference is the `+` folder names of the namespace's MATLAB name, joined with `/`, without a `/` at the end. It names the namespace whatever folders hold it; no file or folder has this form.
- `folder`: the folder of a file or member. A folder, the root and a namespace reference give themselves.
- `parent`: one step up: the file of a member, the folder of a file, the folder above a folder. `None` for the root and for a namespace reference.
- `stem`, `extension`: the file's name before and from its last dot (`Odd.m.m` gives `Odd.m` and `.m`); `None` without a file. A file name without a dot, which `with_file` can make (`Manual`), is its own stem and has no extension (`None`). An extension holds one dot, so this needs no syntax.
- `with_folder`, `with_file`: the folder or file of that name in this folder. `with_member`: the member of this file. `walk`, `index` and `objects` use them to make a reference from names they already hold. They parse nothing and check no extension, so a sidecar doc gets a reference too. A name holds no `/`; a hand-written object without a file gets its reference from `written_reference` (`tools/written`).

`is_member_key` is the rule of a **member** key, written once. A key is:

- one line and not empty;
- without white space at either end;
- without `/` at its end, because a text that ends with `/` is a folder.

It takes the key as given. Its NFC form gives the same answer, so `with_member`, which checks the key after NFC, and `model`, which keeps a key as the file type wrote it, agree. `parse_reference` gives `None` for a text whose member key it refuses.

| Key                                                                         | `is_member_key` |
| --------------------------------------------------------------------------- | --------------- |
| `myMethod`, `Inner.prop`, `Group/Gain`, `a b`, `/x`, `é`                    | yes             |
| empty; ` x`, `x\t`, `x\n` (white space at an end); `a\nb`, `a\u2028b`; `x/` | no              |

All text in a reference is Unicode NFC. Other modules make a reference with `parse_reference`, `namespace_reference`, `ROOT` and the `with_` methods, which normalize, and never with the constructor. Otherwise a name is used as given: case and white space are kept. Only `/` separates names, so a backslash is an ordinary character (CH-NAMES-07). A page writes a name with white space that it would drop or squeeze as a **quoted reference** (below). A name that holds a tab, a line break or another control character cannot be written on a page at all, since docutils turns a tab into spaces first; `walk` leaves such a file or folder out.

```python
def parse_reference(text: str, syntax: ReferenceSyntax) -> PathReference | None: ...
```

`parse_reference` gives the reference that `text` is, or `None`. It is a rule about the text alone: it does not know which files exist. It puts the text in NFC, splits it at `/` into segments, and the first of these steps that applies decides:

1. `./` is the root.
2. A segment is the file's name. The segments are tried from the left, so an earlier segment wins over the last one:
   - an earlier segment is the file's name when it ends with an extension of the syntax, after at least one character, and the text after it starts with that extension's separator and goes on;
   - the last segment is the file's name when an extension stands in it after at least one character and is followed by the end of the text, or by its separator and at least one more character. In the last segment, the extension can start at any character but the first. The leftmost start that fits counts, and at one start the extensions are tried in the syntax's order.

   The segments before it are the folders. What follows the separator, to the end of the text, is the member key. So a key holds `/` only after a separator that starts with `/`. A key does not end with `/`: this step does not apply to a text that ends with `/`, which step 3 reads as a folder.

3. A text that ends with `/` is a folder.
4. A text whose segments each start with `+`, are longer than one character and hold no `.` is a namespace reference.

The result is `None` when:

- no step applies;
- a folder name is empty, `.` or `..`;
- `is_member_key` refuses the member key.

| Text (`.m` and `.mlapp` with `.`)                                                                             | Result                                            |
| ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| `target/+package/ClassBar.m.myMethod`                                                                         | file `target/+package/ClassBar.m`, key `myMethod` |
| `Cls.m.Inner.prop`                                                                                            | file `Cls.m`, key `Inner.prop`                    |
| `apps/My App.mlapp`                                                                                           | a file                                            |
| `a.m/b/F.m.x`                                                                                                 | folders `a.m`, `b`; file `F.m`; key `x`           |
| `a.m.x/b/F.m`                                                                                                 | folders `a.m.x`, `b`; file `F.m`                  |
| `Odd.m.m`                                                                                                     | file `Odd.m`, key `m` (CHF-19)                    |
| `x/Cls.m/`, `target/+package/`                                                                                | a folder                                          |
| `+a/+b`                                                                                                       | a namespace                                       |
| `target/x.mat`, `package.ClassBar`, `target/+package`, `Cls.m.`, `.m`, `F.M`, `a//f.m`, `./a/f.m`, `a/../f.m` | `None`                                            |
| `lib.slx/Group/Gain`, when `.slx` has `/`                                                                     | file `lib.slx`, key `Group/Gain`                  |
| `lib.slx/x/`, when `.slx` has `/`                                                                             | folders `lib.slx`, `x`                            |

```python
def resolve_relative(text: str, current_folder: PathReference) -> str | None: ...
```

`resolve_relative` gives the text of the reference that `text` means when it is read from `current_folder`, which is the root or a folder:

- Each `./` at the start is dropped.
- Each `../` at the start drops the last folder of `current_folder`.
- `.` and `..` alone are read as `./` and `../`.
- The rest is appended as it is, so a `./` or `../` later in the text is not read (`a/./f.m` stays as it is, and does not parse).

The result is `None` for an empty text and when a `../` goes above the project root.

The **lookup order** of ADR 0004, which `resolution` runs, reads a text in four steps: as a path reference from the project root, then where it stands (from the current folder), then as a MATLAB name, and last as a folder path. A lookup calls `resolve_relative` with `ROOT` for the first step and with the current folder for the second, and gives each result to `parse_reference`.

| Text          | From     | Result      |
| ------------- | -------- | ----------- |
| `f.m`         | `alpha/` | `alpha/f.m` |
| `./alpha/f.m` | `./`     | `alpha/f.m` |
| `../beta/f.m` | `alpha/` | `beta/f.m`  |
| `../beta/f.m` | `./`     | `None`      |
| `.`, `./`     | `alpha/` | `alpha/`    |
| `..`          | `alpha/` | `./`        |

```python
def namespace_reference(matlab_name: str) -> PathReference | None: ...
def namespace_name(reference: PathReference) -> str | None: ...
```

`a.b` gives `+a/+b`, and back. `namespace_reference` gives `None` when a part of the name is empty or holds `/`. `namespace_name` gives `None` for a reference that is no namespace reference. Neither checks identifiers.

```python
def written_reference(text: str, folder: PathReference) -> PathReference | None: ...
```

`written_reference` gives the reference of an object that a person describes on a page and the project does not have. `domain` makes one when the name of a hand-written directive finds nothing. `text` is the name as the directive gives it, a quoted reference already read by `read_quoted`, in NFC.

- `resolve_relative(text, folder)` reads its `./` and `../`.
- The result is split at `/`. Each segment but the last is a folder, made with `with_folder`, and the last is the file, made with `with_file`.
- It checks no extension, since the object has no file.

It is `None` when `resolve_relative` gives `None`, when the result ends with `/`, and when a segment is empty, `.` or `..`.

| Text                     | From     | Result                          |
| ------------------------ | -------- | ------------------------------- |
| `Manual`                 | `./`     | the file `Manual`               |
| `nmpkg.sub.written`      | `./`     | the file `nmpkg.sub.written`    |
| `tools/written`          | `./`     | `tools/` and the file `written` |
| `written`, `./written`   | `alpha/` | `alpha/written`                 |
| `../x`                   | `alpha/` | `x`                             |
| `two  sp/w`              | `./`     | `two  sp/` and the file `w`     |
| `a//b`, `tools/`, `../x` | `./`     | `None`                          |

### Quoted references

```python
QUOTE = '"'


def quote(text: str) -> str: ...
def read_quoted(text: str) -> tuple[str, str] | None: ...
```

A page writes the text of a reference as it is, or in double quotes when reading it back as it is would give another text. Quoting is only how a page writes a name; the reference, and the identity of the object, stay the same. The quotes are the one way to keep white space that Sphinx drops or squeezes: docutils strips a directive's argument and option values, and `XRefRole` makes each run of white space in a role's target one space. The rule is written here once, for the directives, the roles, `resolution`, `walk.normalize_pattern`, `sidecars` and the pages `scmd apidoc` writes.

Two terms, as this module uses them:

- **White space** is every character for which Python's `str.isspace` is true. That includes U+00A0 NO-BREAK SPACE and U+3000 IDEOGRAPHIC SPACE, which a role makes a plain space and a directive strips at the ends (Sphinx 8.0 to 9.1 alike).
- **A line break** is every character at which `str.splitlines` splits, as docutils does: `\n`, `\r`, U+000B, U+000C, U+001C to U+001E, U+0085, U+2028 and U+2029.

Every line break is white space. `walk` leaves out a name that holds a control character (Unicode category `Cc`, every line break but U+2028 and U+2029 among them) or U+2028 or U+2029. So the only white space a name from disk can hold is of category `Zs`, such as U+0020, U+00A0 and U+3000, and every such name can be written in quotes on one line.

`quote` gives `text` unchanged, or the text with each `"` doubled and a `"` added at each end. It quotes when:

- a name in the text, a part between `/`, has white space at its start or end (as `walk`'s `mat.name_spacing` warning asks);
- the text has two white-space characters in a row, or a white-space character other than U+0020 SPACE;
- the text starts with `!`, `~` or `.`: the marks of a role, and a dot that a role reads;
- the text holds `"`, `(`, `)`, `<`, `>` or `,`: a quote that a lookup or a list of patterns reads, a signature's arguments, a role's explicit target, a list split at commas.

`./` is never quoted. A single space inside a name, as in `my folder/f.m`, is not quoted.

`read_quoted` reads a text that starts with `QUOTE`. It gives the name between the quotes, with each `""` read as one `"`, and the text after the closing quote. It takes the name exactly: no white space is stripped, and no `./`, `../` or `()` is read. The caller puts the name in NFC, as every text is. `read_quoted` gives `None` when:

- the text does not start with `QUOTE`: it is no quoted reference;
- the closing quote is missing;
- a line break comes before it, since a quoted reference stays on one line;
- the name is empty.

| Text                                                   | `quote`                       | `read_quoted` of the result |
| ------------------------------------------------------ | ----------------------------- | --------------------------- |
| `util/scale.m`, `my folder/f.m`, `./`                  | unchanged                     | `None`: not quoted          |
| `two  spaces/g2.m`                                     | `"two  spaces/g2.m"`          | `('two  spaces/g2.m', '')`  |
| ` lead/f.m`, `trail /f.m`                              | `" lead/f.m"`, `"trail /f.m"` | the text, `''`              |
| `two`, U+00A0, `spaces/f.m`; `cjk`, U+3000, `name/f.m` | in quotes                     | the text, `''`              |
| `say "hi".m`                                           | `"say ""hi"".m"`              | `('say "hi".m', '')`        |
| `~tmp.m`, `.hidden.m`, `old (copy)/f.m`, `a,b.m`       | in quotes                     | the text, `''`              |

| Text given to `read_quoted`                           | Result                         |
| ----------------------------------------------------- | ------------------------------ |
| `"two  sp/g2.m"(x) -> y`                              | `('two  sp/g2.m', '(x) -> y')` |
| `"two  sp/g2.m`, `""`, `"a` and a line break and `b"` | `None`                         |

### The folder layout

```python
class FolderKind(Enum):
    NAMESPACE = "namespace"
    CLASS = "class"
    PRIVATE = "private"
    PLAIN = "plain"


@dataclass(frozen=True)
class PlacedFolder:
    kind: FolderKind
    name: str

    @property
    def text(self) -> str: ...


@dataclass(frozen=True)
class Placement:
    folders: tuple[PlacedFolder, ...] = ()

    @property
    def last(self) -> PlacedFolder | None: ...
    @property
    def private(self) -> bool: ...
    @property
    def folder_in_private(self) -> bool: ...


def placement(reference: PathReference) -> Placement: ...
def folder_namespace(placement: Placement, version: MatlabVersion) -> str | None: ...
def visible_from(reference: PathReference) -> PathReference: ...
```

- `placement`: the folders of a reference, from the project root to the folder of its file, each with its kind. The kind comes from the name, compared exactly:
  - a name that starts with `+` is a **namespace folder**;
  - one that starts with `@` is a **class folder**;
  - the name `private` is a **private folder**, and `Private` is not;
  - any other name is a **plain folder**. The project root is a plain folder and is not in the tuple.
- `PlacedFolder.name` is the name without its `+` or `@`; `text` is the name as it is on disk.
- `last`: the file's own folder; `None` at the root. `private`: one of the folders is a private folder.
- `folder_in_private`: the file's own folder is a namespace or class folder in a private folder, directly (`private/+q/`) or in another such folder there (`private/+q/@C/`). A plain folder in between ends the row, so it is false for `private/x/+q/`. MATLAB finds no such folder, not even from a private function, and the file types warn about each file in it.
- `folder_namespace`: the MATLAB name of the namespace that the last folder is a folder of (`a.b` for `x/+a/+b/`). `None` when it is no namespace folder or gives no names (below).
- `visible_from`: the folder that must be the **current folder** for the MATLAB names of the reference's folder to be found in the second step of the lookup order (see `resolve_relative`). It looks at the folders of the reference:
  - when the last of them is a private folder, it is the folder above it;
  - otherwise, take the folders up to the first class folder, not counting it, or all of them when there is no class folder; then drop the namespace folders at the end of what is left.

| Folder                                            | `visible_from`   |
| ------------------------------------------------- | ---------------- |
| `a/private/`, `a/+p/+q/`, `a/+p/@C/`, `a/@C/sub/` | `a/`             |
| `a/@C/private/`                                   | `a/@C/`          |
| `a/+p/private/`                                   | `a/+p/`          |
| `private/mcode/`                                  | `private/mcode/` |

### Names

```python
def is_identifier(name: str, version: MatlabVersion) -> bool: ...
def is_keyword(name: str, version: MatlabVersion) -> bool: ...


class Definition(Enum):
    FUNCTION = "function"
    CLASS = "class"
    SCRIPT = "script"


def valid_stem(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> bool: ...
def matlab_name(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> str | None: ...
def not_callable_reason(
    placement: Placement,
    stem: str,
    version: MatlabVersion,
    *,
    defines: Definition | None = None,
) -> str | None: ...
def member_name(matlab_name: str, key: str, separator: str) -> str: ...
```

- `is_identifier`: an ASCII letter, then ASCII letters, digits and `_`, at most `version.name_length_max` characters in all. A keyword is an identifier.
- `is_keyword`: one of `break case catch classdef continue else elseif end for function global if otherwise parfor persistent return spmd switch try while`. The list is the same at every supported version.
- `Definition`: what a file defines, as far as a rule here depends on it. A file type gives it from the **classification**, and `None` for a file whose object type is none of the three. This module cannot take an `ObjectType`: `model` stands above it.
- `valid_stem`: whether the file's own name is one MATLAB can call there, whatever the folders above it. The stem is an identifier. When it is a keyword, the file is a function or a script directly in a namespace folder or a class folder: there a dot comes before the name, and MATLAB reads a keyword after a dot as a name. It is never a class, and never a file with no `Definition`. Whether the code declares the keyword as its name, which MATLAB cannot parse, plays no part.
- `matlab_name`: the MATLAB name of the file with this stem in this placement, or `None` when the file is not callable. `defines` says what the file defines. Whether its code is valid plays no part. A file type's `name` calls it. `index` also calls it and `not_callable_reason` without `defines`, for a file that no file type named: a file with no object type, or one whose file type's `name` gave `Failed`.
- `not_callable_reason`: why, in words for a warning; `None` when the file is callable.
- `member_name`: the MATLAB name of a member: the name of its file, the separator and the key.

The **run** of a folder is the unbroken row of namespace folders that ends with it, or, for a class folder, right above it. `<run>` below is its names joined with `.`. A run is valid when its first name is an identifier and no keyword, and its other names are identifiers.

A folder **gives names** when it is:

- a plain folder (the root is one) with no class folder above it, or with one when `version.class_subfolders_callable`;
- a namespace folder with a valid run and no class folder above it, whose run is not directly in a private folder;
- a class folder whose name is an identifier and no keyword, with a valid run or none, and no class folder above it; neither it nor its run is directly in a private folder.

Only the file's own folder, its run, the folder that holds the run and the class folders above it count. A plain folder ends a run, so `+a/x/f.m` is `f`.

A file has a name only when `valid_stem` is true for it. The table gives what else it takes:

| The file's folder                                         | The file has a name when                                                         | MATLAB name                                                                                               |
| --------------------------------------------------------- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| a plain folder that gives names, no class folder above    | always                                                                           | `<stem>`                                                                                                  |
| a plain folder that gives names, below a class folder     | the file defines no class                                                        | `<stem>`                                                                                                  |
| a namespace folder that gives names                       | always                                                                           | `<run>.<stem>`                                                                                            |
| a class folder that gives names; the file defines a class | the stem is the folder's name                                                    | `<run>.<Class>`, or `<Class>`                                                                             |
| the same; another file                                    | always                                                                           | the class's name, `.` and the stem; `<stem>` alone when the stem is the folder's name and there is no run |
| a private folder                                          | the file defines no class; the folder above is no private folder and gives names | `<stem>`                                                                                                  |

Examples at R2026a:

- With a name: `+pkg/+sub/demo.m` is `pkg.sub.demo`; `+pkg/@Class/Class.m` is `pkg.Class` and `+pkg/@Class/helper.m` is `pkg.Class.helper`; `@Class/end.m` is `Class.end` and `@Class/for.m` is `Class.for`; `+pkg/+for/demo.m` is `pkg.for.demo`; `+pkg/while.m` (a script) is `pkg.while`; `+pkg/if.m` (a function) is `pkg.if`; `+pkg/private/pf.m` is `pf`; `@C/private/cp.m` is `cp`; `private/mcode/tut.m` is `tut`; `private/x/+q/f.m` is `q.f`.
- Without a name: `+for/f.m`, `+1bad/f.m`, `@Bad/Other.m` (a class), `@Outer/@Inner/Inner.m`, `@C/+p/f.m`, `@C/sub/f.m`, `private/PrivCls.m` (a class), `private/private/z.m`, `private/@Y/Y.m`, `private/+q/f.m`, `end.m`, `bad-name.m`, `+pkg/end.m` (a class), `private/for.m`, `@C/sub/private/y.m`.

Before R2026a `@C/sub/f.m` is `f` and `@C/sub/private/y.m` is `y`.

### Anchors

```python
ANCHOR_PREFIX = "mat-"


def anchor(reference: PathReference) -> str: ...
```

An anchor is `mat-` and the text of the reference, in which every ASCII character other than letters, digits and `- . _ ! $ & ' ( ) * + , ; = : @ /` is written as `~` and two upper-case hex digits. Characters that are not ASCII are kept. `~` itself becomes `~7E`, so the text can be read back. `my folder/f.m` gives `mat-my~20folder/f.m`; `café/f.m` gives `mat-café/f.m`.

## Invariants

- Every function gives the same result for the same arguments. The module reads no file, no environment and no clock, and holds only constants.
- The rule of `anchor`, with `ANCHOR_PREFIX`, cannot change after 1.0.0. A link with a fragment, `api/util.html#mat-util/scale.m`, is published as a stable address is, and the script finds its object through `mat/refs.js` by the anchor, so a changed rule would break such links without a warning; a change needs a major release, as for the rules of a stable address in output_names.md.
- Every dataclass is frozen, hashable, picklable and compares by value.
- The module names no file type and holds no extension.
- Nothing here is recursive.
- For a reference `r` that `parse_reference` returned, `parse_reference(str(r), syntax) == r`. Two parsed references are equal exactly when their texts are.
- A reference made by `with_file`, and a member of it, can have the text of another reference: the file `Odd.m.m` has the text of the member `m` of `Odd.m` (CHF-19). `parse_reference(str(r), syntax) != r` tells such a file; `index` checks it. A reference made by `with_folder` reads back: its text ends with `/`, and a member key never does.
- The text of a reference is NFC and has no empty folder name.
- `resolve_relative(str(r), ROOT) == str(r)` for every reference `r`.
- Two references have the same anchor exactly when they have the same text. An anchor holds no ASCII white space.
- `matlab_name(...)` is `None` exactly when `not_callable_reason(...)` with the same arguments is not.
- `matlab_name` looks at the layout and at what the file defines. It does not know whether a class folder holds a `classdef`; the names are the same either way. MATLAB's old-style classes are not supported (CHF-11, wontfix).
- A name that is an identifier at one version is one at every later version.
- `MatlabVersion.parse(str(v)) == v`, and no parsed version is older than `OLDEST_VERSION` or newer than `NEWEST_VERSION`.
- For every text `t` without a line break, `quote(t)` is `t` or `read_quoted(quote(t)) == (t, "")`. A text that `quote` leaves as it is reads back as itself in a directive's argument, and in a role when it holds no `\` and no `` ` ``. A role's text is reST interpreted text: docutils takes a backslash as an escape and a backquote as the role's end, and Sphinx's `SphinxRole` drops the escapes (`docutils.utils.unescape`), so `a\b.m` in a role reads `ab.m`, in quotes or not. Such a name is written in a role with a backslash before each `\` and `` ` `` (`a\\b.m`), which `quote` does not add. A directive's argument takes both as they are, while Sphinx's `strip_signature_backslash` is off, as it is by default.
- `matlab_name` agrees with the layouts that were checked against MATLAB R2026a (`tests/naming_oracle_edge_cases.json` on `big-update`: 45 rows; two of them, the files of the class folder `@Outer/@Inner/`, were set aside there, and here they have no name) on which files have a name and on the name, with two exceptions. A method file of a class folder gets its class's name in front, as the table above says: `@Class/helper.m` is `Class.helper` where MATLAB calls it `helper`. And `+pkg/@Old2/Old2.m`, a function named like its class folder in a namespace, is `pkg.Old2.Old2` here and has no name in MATLAB.
- `matlab_name` agrees with the layouts checked in MATLAB R2026b Update 3 (2026-12-14):
  - with `+nm1/+for/scooby.m`, `nm1.for.scooby()` runs, so a keyword is allowed after the first name of a run;
  - with `+for/scooby.m`, `for.scooby()` is a syntax error ("Illegal use of reserved keyword") though `feval("for.scooby")` runs, so a run that starts with a keyword gives no callable name;
  - `+nm1/+end/@obj/obj.m` gives the class `nm1.end.obj`;
  - a class `@while/while.m` fails to load;
  - with `+for/x` on the path, `fx()` in `+for/x/fx.m` runs.
- The keyword rules of `valid_stem`, and who can call a file of a private folder or below it, are recorded runs of R2024b and R2026b (`tests/matlab_runs/matlab-checks-19.md`). Private folders below a subfolder of a class folder are `matlab-checks-18.md` there, and the names of apps and of classes in a private folder `matlab-checks-9.md`.

## Errors and warnings

The module gives no warning. `mat.not_callable` is worded by the file type that reports it, around the reason from here; the `.m` and `.mlapp` file types do.

The `ValueError`s:

| Condition                                                                                                       | Type         | Message                                                         |
| --------------------------------------------------------------------------------------------------------------- | ------------ | --------------------------------------------------------------- |
| `MatlabVersion.parse`: not a `str`, or not `R`, four digits and `a` or `b`                                      | `ValueError` | `must look like 'R2026a' or 'R2025b'; got <repr of the value>.` |
| `MatlabVersion.parse`: older than R2024a                                                                        | `ValueError` | `<version> is older than the oldest supported release R2024a.`  |
| `MatlabVersion.parse`: newer than R2026b                                                                        | `ValueError` | `<version> is newer than the newest supported release R2026b.`  |
| `with_folder`, `with_file`: not called on a folder or the root, or a name that is empty, `.`, `..` or holds `/` | `ValueError` | names the method and the value                                  |
| `with_member`: not called on a file, an empty separator, or a key that `is_member_key` refuses after NFC        | `ValueError` | names the method and the value                                  |
| `resolve_relative`: `current_folder` is no folder                                                               | `ValueError` | names the method and the value                                  |
| `written_reference`: `folder` is no folder                                                                      | `ValueError` | `resolve_relative`'s, which names that method and the value     |

The caller of `parse` puts the setting's name and a space in front: `matlab_version must look like …` and `matlab_version R2023b is older than …`.

`not_callable_reason` gives one reason for each file that has no name. A class whose own folder is a private folder gets `MATLAB allows no class in a private folder`, whatever else is wrong. A file for which `folder_in_private` is true gets `<kind> folder <text> is in a private folder, where MATLAB finds none`, such as `namespace folder +q is in a private folder, where MATLAB finds none`, also when its own name is wrong: another name would not make it callable. Any other file below a private folder for which `valid_stem` is false gets rule 5: the file types warn about such a file for its own name alone. Every other file gets the first rule below that applies. Rules 1 to 3 are tried on each folder in turn; then rules 4 to 6 on the file. Rules 1 to 3 look only at the folders after the last plain folder that has no class folder above it, or at every folder when there is no such plain folder. Such a plain folder gives names, and no run reaches above it, so the folders above it play no part in the file's name (see Names). For example:

- `+for/x/f.m` has the name `f`, so it gets no reason;
- `+for/x/bad-name.m` gets rule 5, not rule 2;
- `x/+for/f.m` gets rule 2.

| #   | Applies to                                                                                                                             | Reason                                                                                                                                                                        |
| --- | -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | a namespace or class folder, when the last namespace or class folder before it is a class folder                                       | `namespace folder +p is inside a class folder`, `class folder @I is inside a class folder`                                                                                    |
| 2   | a namespace or class folder whose name is no identifier, or is a keyword and the folder is a class folder or the first of its run      | `folder name '<name>' <problem>`                                                                                                                                              |
| 3   | another folder, other than the private folder of the class folder, when the last namespace or class folder before it is a class folder | for a class: `classes in subfolders of a class folder are not callable`; for another file, from R2026a: `files in subfolders of a class folder are not callable since R2026a` |
| 4   | a class in a class folder whose stem is not the folder's name                                                                          | `a class in @C must be named C`                                                                                                                                               |
| 5   | a file for which `valid_stem` is false                                                                                                 | `its name '<stem>' <problem>`                                                                                                                                                 |
| 6   | anything else                                                                                                                          | `MATLAB cannot form a name for it`                                                                                                                                            |

`<problem>` is the first of: `is not a valid MATLAB identifier` (the characters are wrong), `is longer than <name_length_max> characters`, `is a MATLAB keyword`. A name is quoted as Python's `repr` does.

Rule 6 is reached only by a file of a private folder that is itself in a private folder, or in a namespace or class folder of one (`private/+q/private/f.m`). No warning shows its reason, because the two file types do not warn about a private function or script whose own name is valid. The text is kept so that every file without a name has a reason.

## Scenarios

| Scenario                    | What it shows of this module                                                                                                            | Status                                                                                                                                                                                                          |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-NAMES-01                 | Files at the root: the MATLAB name is the stem and the path reference is the file's name.                                               | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-02, CH-NSPACE-07   | Namespace folders, also nested and with class folders in them: `nmpkg.sub.sub_fn`, `a.b.Cls`.                                           | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-04, CH-CLASS-06    | Class folders: the class has the folder's name, and another file is the class's name, `.` and its stem.                                 | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-05                 | Private folders, also in a class folder: the name is the stem, the file is private, and it is seen from the folder above.               | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-06                 | Namespace, class, plain, private and keyword-named folders and a folder with a space, on one page.                                      | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-07                 | The forms of a path reference in roles: files, folders, members; a backslash is no separator.                                           | Changes with CHF-09 (ready): a text may start with `./` and `../`, so `./alpha/f.m` is found from the project root and `../beta/f.m` from the current folder `alpha/`.                                          |
| CH-NAMES-08                 | The reasons of `bad-name.m`, `+for/nm_kw.m`, `@Bad/Other.m` and `@NmBox/sub/nm_legacy.m`.                                               | As pinned.                                                                                                                                                                                                      |
| CH-NAMES-08, CH-FAULT-01    | An `@` folder without a `classdef`: `@OldStyle/display.m` is `OldStyle.display` and the function `@OldStyle/OldStyle.m` is `OldStyle`.  | Stays (CHF-11, wontfix): the name comes from the layout alone, and old-style classes are not supported.                                                                                                         |
| CH-NAMES-10                 | `name_length_max` 63 against 2048 for a file and a namespace folder, and a file in a subfolder of a class folder, at R2024a and R2026a. | As pinned.                                                                                                                                                                                                      |
| CH-CONFIG-06                | The messages for a `matlab_version` of another form and for one older than R2024a.                                                      | As pinned.                                                                                                                                                                                                      |
| CH-FAULT-01                 | `@NestedClassFolder/folder1/func.m` is not callable since R2026a.                                                                       | As pinned.                                                                                                                                                                                                      |
| CH-FAULT-08                 | A reference written in NFD is the one written in NFC.                                                                                   | As pinned.                                                                                                                                                                                                      |
| CH-NSPACE-08, CH-ANCHORS-01 | A namespace reference (`+shapes`, `+package/+subpkg`) and its anchor; the anchors of files, folders and members.                        | As pinned.                                                                                                                                                                                                      |
| CH-ANCHORS-07               | `~20` for a space; a character that is not ASCII is kept in the anchor.                                                                 | Stays (CHF-21, wontfix).                                                                                                                                                                                        |
| CH-ANCHORS-08               | The file `Odd.m.m` and the method `m` of `Odd.m` have one text and one anchor.                                                          | Stays (CHF-19), an accepted cost: `parse_reference` reads `Odd.m.m` as the member, so the file is never found by its text and only its `mat.not_callable` (stem `Odd.m`) shows. MATLAB cannot call such a file. |

No scenario covers a quoted reference, a separator other than `.`, a key with `/`, a `../` above the project root, the rows of private folders that give no name, the keyword rules but for a keyword folder, `is_keyword` and `visible_from` on their own, or the escape of every ASCII character. Unit tests do, from the tables of this spec (the table of `written_reference` holds finding 6 of the agent review of #380, and the two tables of quoted references finding 5), the layouts checked against MATLAB, and the made-up file type of the test suite (module-map notes, "The proof"), whose separator is `/`.
