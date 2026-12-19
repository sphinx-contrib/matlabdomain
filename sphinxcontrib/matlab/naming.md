# `naming`

## Purpose

Every naming rule of the package, written once: the syntax of a **path reference** and of a **quoted reference**, how the folder layout gives a file its **MATLAB name**, when a file is not **callable** and why, identifiers and keywords, what changes with the **MATLAB version**, and the **anchor** of a reference.

It is pure functions and frozen dataclasses over text. It reads no file and knows no project. It names no file type and no extension: the extensions and their member separators arrive as a `ReferenceSyntax`. No other module splits the text of a reference, looks at the first character of a folder's name or escapes an anchor.

## Layer and imports

Layer 1.

- Imports: none; also only the standard library (`dataclasses`, `enum`, `re`, `typing`, `unicodedata`).
- Imports no Sphinx and no docutils.
- Called by: `output_names`, `model`, `filetype`, the file types, `resolution`, `walk`, `index`, and every module above them whose spec lists `naming` among its imports.
- Calls at run time: nothing it does not import.

## Public interface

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
DEFAULT_VERSION: MatlabVersion  # R2026a
```

- `parse`: the version written as `R`, four digits and `a` or `b`, compared exactly (`R2026a`; not `r2026a`, `2026a`, `R2026c`, `None`). It raises `ValueError` for another text, for a value that is no `str`, and for a version older than `OLDEST_VERSION`. Other modules make a `MatlabVersion` only with `parse` or from the two constants.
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

Each extension with what a **member** follows the file with, in the order of the file types. `filetype.FileTypes.syntax()` builds it and has checked it: an extension is a dot and lower-case letters or digits, and a separator is not empty and has no white space. `separator` raises `KeyError` for another extension.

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
- `folder`: the folder of a file or member; a folder, the root and a namespace reference give themselves.
- `parent`: one step up: the file of a member, the folder of a file, the folder above a folder; `None` for the root and for a namespace reference.
- `stem`, `extension`: the file's name before and from its last dot (`Odd.m.m` gives `Odd.m` and `.m`); `None` without a file. A file name without a dot, which `with_file` can make (`Manual`), is its own stem and has no extension (`None`). An extension holds one dot, so this needs no syntax.
- `with_folder`, `with_file`: the folder or file of that name in this folder. `with_member`: the member of this file. They are how `walk`, `index` and `objects` make a reference from names they already hold. They parse nothing and check no extension, so a sidecar doc gets a reference too. A name holds no `/`; a hand-written object without a file gets its reference from `written_reference` (`tools/written`).

`is_member_key` is the rule of a **member** key, written once: one line, not empty, no white space at either end, and no `/` at its end, because a text that ends with `/` is a folder. It takes the key as given. Its NFC form gives the same answer, so `with_member`, which checks the key after NFC, and `model`, which keeps a key as the file type wrote it, agree. `parse_reference` gives `None` for a text whose member key it refuses.

| Key                                                                         | `is_member_key` |
| --------------------------------------------------------------------------- | --------------- |
| `myMethod`, `Inner.prop`, `Group/Gain`, `a b`, `/x`, `é`                    | yes             |
| empty; ` x`, `x\t`, `x\n` (white space at an end); `a\nb`, `a\u2028b`; `x/` | no              |

All text in a reference is Unicode NFC. Other modules make a reference with `parse_reference`, `namespace_reference`, `ROOT` and the `with_` methods, which normalize, and never with the constructor. A name is used as given otherwise: case and white space are kept, and a backslash is an ordinary character (ADR 0004). A page writes a name with white space that it would drop or squeeze as a **quoted reference** (below). A name that holds a tab, a line break or another control character cannot be written on a page at all, since docutils turns a tab into spaces first; `walk` leaves such a file or folder out.

```python
def parse_reference(text: str, syntax: ReferenceSyntax) -> PathReference | None: ...
```

The reference that `text` is, or `None`. It is a rule about the text alone: it does not know which files exist. The text is split at `/` into segments, and the first of these that applies decides:

1. `./` is the root.
2. A segment is the file's name, the first such from the left:
   - the last segment, when an extension of the syntax stands in it after at least one character and is followed by the end of the text, or by its separator and at least one more character. The leftmost such place counts; at one place, the syntax's order.
   - an earlier segment, when it ends with an extension, after at least one character, and the text after it starts with that extension's separator and goes on.

   The segments before it are the folders. What follows the separator, to the end of the text, is the member key. So a key holds `/` only after a separator that starts with `/`. A key does not end with `/`: this step does not apply to a text that ends with `/`, which step 3 reads as a folder.

3. A text that ends with `/` is a folder.
4. A text whose segments each start with `+`, are longer than one character and hold no `.` is a namespace reference.

The result is `None` when no step applies, when a folder name is empty, `.` or `..`, or when `is_member_key` refuses the member key.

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

On `big-update` the extensions came from a registry and the members were a list split at every dot; here the syntax is an argument and the rest is one key (ADR 0003; architecture page, "File types"). There a namespace reference was told by a second function and a folder name could be empty, `.` or `..`; here one function decides what a text is. For the two shipped file types every other text parses as it did.

```python
def resolve_relative(text: str, current_folder: PathReference) -> str | None: ...
```

The text of the reference that `text` means when it is read from `current_folder`, which is the root or a folder. Each `./` at the start is dropped. Each `../` at the start drops the last folder of `current_folder`. The rest is appended as it is. `.` and `..` alone are read as `./` and `../`. The result is `None` for an empty text and when a `../` goes above the project root.

A lookup calls it with `ROOT` and then with the current folder, and gives each result to `parse_reference`: the first two steps of the lookup order (ADR 0004). On `big-update` a `./` or `../` at the start was not read; CHF-09 (ready) asks the spec to say that it is.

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

The reference of an object that a person describes on a page and the project does not have: `domain` makes it when the name of a hand-written directive finds nothing. `text` is the name as the directive gives it, a quoted reference already read by `read_quoted`, in NFC. `resolve_relative(text, folder)` reads its `./` and `../`; the result is split at `/`, and each segment but the last is a folder, made with `with_folder`, and the last is the file, made with `with_file`. It is `None` when `resolve_relative` gives `None`, when the result ends with `/`, and when a segment is empty, `.` or `..`. It checks no extension, since the object has no file.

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

A page writes the text of a reference as it is, or in double quotes when reading it back as it is would give another text. The quotes are the one way to keep white space that Sphinx drops or squeezes: docutils strips a directive's argument and option values, and `XRefRole` makes each run of white space in a role's target one space. White space is every character for which Python's `str.isspace` is true: U+00A0 NO-BREAK SPACE and U+3000 IDEOGRAPHIC SPACE too, which a role makes a plain space and a directive strips at the ends (Sphinx 8.0 to 9.1 alike). A line break is every character at which `str.splitlines` splits, as docutils does: `\n`, `\r`, U+000B, U+000C, U+001C to U+001E, U+0085, U+2028 and U+2029. Every line break is white space, and every one but U+2028 and U+2029 is a control character, so `walk` leaves out a name that holds one. The white space a name from disk can hold is then of Unicode category `Zs`, and each such name can be written in quotes on one line. The rule is written here once, for the directives, the roles, `resolution`, `walk.normalize_pattern`, `sidecars` and the pages `scmd apidoc` writes.

- `quote`: `text`, or `"`, the text with each `"` written `""`, and `"`. It quotes when a name in the text, a part between `/`, has white space at its start or end (as `walk`'s `mat.name_spacing` warning asks); when the text has two white-space characters in a row, or a white-space character other than U+0020 SPACE; or when it starts with `!`, `~` or `.` (the marks of a role, and a dot that a role reads), or holds `"`, `(`, `)`, `<`, `>` or `,` (a quote that a lookup or a list of patterns reads, a signature's arguments, a role's explicit target, a list split at commas). `./` is never quoted.
- `read_quoted`: for a text that starts with `QUOTE`, the name between the quotes, with each `""` read as one `"`, and the text after the closing quote. It gives `None` when the closing quote is missing, when a line break comes before it, or when the name is empty: a quoted reference stays on one line. It takes the name exactly: no white space is stripped, and no `./`, `../` or `()` is read. The caller puts the name in NFC, as every text is. A text that does not start with `QUOTE` is no quoted reference, and `read_quoted` gives `None` for it.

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


def placement(reference: PathReference) -> Placement: ...
def folder_namespace(placement: Placement, version: MatlabVersion) -> str | None: ...
def visible_from(reference: PathReference) -> PathReference: ...
```

- `placement`: the folders of a reference, from the project root to the folder of its file, each with what it is. A name that starts with `+` is a **namespace folder**, one that starts with `@` a **class folder**, the name `private` a **private folder**, and any other a **plain folder**. The comparison is exact: `Private` is a plain folder. The project root is a plain folder and is not in the tuple.
- `PlacedFolder.name` is the name without its `+` or `@`; `text` is the name as it is on disk.
- `last`: the file's own folder; `None` at the root. `private`: one of the folders is a private folder.
- `folder_namespace`: the MATLAB name of the namespace that the last folder is a folder of (`a.b` for `x/+a/+b/`); `None` when it is no namespace folder or gives no names (below).
- `visible_from`: the folder that must be the **current folder** for the MATLAB names of the reference's folder to be found in the second step of the lookup order (ADR 0004). For a private folder it is the folder above. Otherwise it is the folders above the first class folder, without the namespace folders at their end.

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
def matlab_name(
    placement: Placement, stem: str, version: MatlabVersion, *, is_class: bool = False
) -> str | None: ...
def not_callable_reason(
    placement: Placement, stem: str, version: MatlabVersion, *, is_class: bool = False
) -> str | None: ...
def member_name(matlab_name: str, key: str, separator: str) -> str: ...
```

- `is_identifier`: an ASCII letter, then ASCII letters, digits and `_`, at most `version.name_length_max` characters in all. A keyword is an identifier.
- `is_keyword`: one of `break case catch classdef continue else elseif end for function global if otherwise parfor persistent return spmd switch try while`. The list is the same at every supported version.
- `matlab_name`: the MATLAB name of the file with this stem in this placement, or `None` when the file is not callable. `is_class` says that the file defines a class. A file type's `name` calls it; a file type whose files define no class leaves `is_class` out.
- `not_callable_reason`: why, in words for a warning; `None` when the file is callable.
- `member_name`: the MATLAB name of a member: the name of its file, the separator and the key.

The run of a folder is the unbroken row of namespace folders that ends with it, or for a class folder right above it; `<run>` below is its names joined with `.`. A run is valid when its first name is an identifier and no keyword and its other names are identifiers. A folder gives names when it is:

- a plain folder (the root is one) with no class folder above it, or with one when `version.class_subfolders_callable`;
- a namespace folder with a valid run and no class folder above it;
- a class folder whose name is an identifier and no keyword, with a valid run or none, and no class folder above it.

Only the file's own folder, its run and the class folders above it count. A plain folder ends a run, so `+a/x/f.m` is `f`.

| The file's folder                                         | The file has a name when                                                                                                                                                                            | MATLAB name                                                                                               |
| --------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| a plain folder that gives names, no class folder above    | the stem is an identifier and no keyword                                                                                                                                                            | `<stem>`                                                                                                  |
| a plain folder that gives names, below a class folder     | the same, and the file defines no class                                                                                                                                                             | `<stem>`                                                                                                  |
| a namespace folder that gives names                       | the stem is an identifier and no keyword                                                                                                                                                            | `<run>.<stem>`                                                                                            |
| a class folder that gives names; the file defines a class | the stem is the folder's name                                                                                                                                                                       | `<run>.<Class>`, or `<Class>`                                                                             |
| the same; another file                                    | the stem is an identifier; a keyword is allowed                                                                                                                                                     | the class's name, `.` and the stem; `<stem>` alone when the stem is the folder's name and there is no run |
| a private folder                                          | the file defines no class; the stem is an identifier and no keyword; the folder above is no private folder and gives names, where a plain folder below a class folder does not count at any version | `<stem>`                                                                                                  |

Examples at R2026a: `+pkg/+sub/demo.m` is `pkg.sub.demo`; `+pkg/@Class/Class.m` is `pkg.Class` and `+pkg/@Class/helper.m` is `pkg.Class.helper`; `@Class/end.m` is `Class.end`; `+pkg/+for/demo.m` is `pkg.for.demo`; `+pkg/private/pf.m` is `pf`; `@C/private/cp.m` is `cp`; `private/mcode/tut.m` is `tut`. Without a name: `+for/f.m`, `+1bad/f.m`, `@Bad/Other.m` (a class), `@Outer/@Inner/Inner.m`, `@C/+p/f.m`, `@C/sub/f.m`, `private/PrivCls.m` (a class), `private/private/z.m`, `end.m`, `bad-name.m`.

### Anchors

```python
ANCHOR_PREFIX = "mat-"


def anchor(reference: PathReference) -> str: ...
```

`mat-` and the text of the reference, in which every ASCII character other than letters, digits and `- . _ ! $ & ' ( ) * + , ; = : @ /` is written as `~` and two upper-case hex digits. Characters that are not ASCII are kept. `~` itself becomes `~7E`, so the text can be read back. `my folder/f.m` gives `mat-my~20folder/f.m`; `café/f.m` gives `mat-café/f.m`.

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
- `matlab_name` looks at the layout alone. It does not know whether a class folder holds a `classdef` (CHF-11).
- A name that is an identifier at one version is one at every later version.
- `MatlabVersion.parse(str(v)) == v`, and no parsed version is older than `OLDEST_VERSION`.
- For every text `t` without a line break, `quote(t)` is `t` or `read_quoted(quote(t)) == (t, "")`. A text that `quote` leaves as it is reads back as itself in a directive's argument, and in a role when it holds no `\` and no `` ` ``. A role's text is reST interpreted text: docutils takes a backslash as an escape and a backquote as the role's end, and Sphinx's `SphinxRole` drops the escapes (`docutils.utils.unescape`), so `a\b.m` in a role reads `ab.m`, in quotes or not. Such a name is written in a role with a backslash before each `\` and `` ` `` (`a\\b.m`), which `quote` does not add. A directive's argument takes both as they are, while Sphinx's `strip_signature_backslash` is off, as it is by default.
- `matlab_name` agrees with the layouts that were checked against MATLAB R2026a (`tests/naming_oracle_edge_cases.json` on `big-update`: 45 rows, two of them set aside there) on which files have a name and on the name, except that a method file of a class folder gets its class's name in front, as the table above says: `@Class/helper.m` is `Class.helper` where MATLAB calls it `helper` (`big-update`'s `pseudo_package.pseudo_name`). One row differs: `+pkg/@Old2/Old2.m`, a function named like its class folder in a namespace, is `pkg.Old2.Old2` here and has no name in MATLAB.
- `matlab_name` agrees with the layouts checked in MATLAB R2026b Update 3 (2026-12-14): with `+nm1/+for/scooby.m`, `nm1.for.scooby()` runs, so a keyword is allowed after the first name of a run; with `+for/scooby.m`, `for.scooby()` is a syntax error ("Illegal use of reserved keyword") though `feval("for.scooby")` runs, so a run that starts with a keyword gives no callable name; `+nm1/+end/@obj/obj.m` gives the class `nm1.end.obj`; a class `@while/while.m` fails to load; with `+for/x` on the path, `fx()` in `+for/x/fx.m` runs.

## Errors and warnings

The module gives no warning. `mat.not_callable` is worded by the file type that reports it, around the reason from here.

| Condition                                                                                                       | Type         | Message                                                         |
| --------------------------------------------------------------------------------------------------------------- | ------------ | --------------------------------------------------------------- |
| `MatlabVersion.parse`: not a `str`, or not `R`, four digits and `a` or `b`                                      | `ValueError` | `must look like 'R2026a' or 'R2025b'; got <repr of the value>.` |
| `MatlabVersion.parse`: older than R2024a                                                                        | `ValueError` | `<version> is older than the oldest supported release R2024a.`  |
| `with_folder`, `with_file`: not called on a folder or the root, or a name that is empty, `.`, `..` or holds `/` | `ValueError` | names the method and the value                                  |
| `with_member`: not called on a file, an empty separator, or a key that `is_member_key` refuses after NFC        | `ValueError` | names the method and the value                                  |
| `resolve_relative`: `current_folder` is no folder                                                               | `ValueError` | names the value                                                 |

The caller of `parse` puts the setting's name and a space in front, which gives `big-update`'s texts: `matlab_version must look like …` and `matlab_version R2023b is older than …`.

The reasons of `not_callable_reason`, for a file that has no name. Rules 1 to 3 are tried on each folder in turn, from the folder after the last plain folder with no class folder above it, or from the project root when there is none; then rules 4 to 6. The first that applies is returned. Such a plain folder gives names, and no run reaches above it, so the folders above it play no part in the file's name (the section on names above): `+for/x/f.m` is `f`, `+for/x/bad-name.m` gets rule 5 and not rule 2, and `x/+for/f.m` gets rule 2.

| #   | Applies to                                                                                                                             | Reason                                                                                                                                                                        |
| --- | -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | a namespace or class folder, when the last namespace or class folder before it is a class folder                                       | `namespace folder +p is inside a class folder`, `class folder @I is inside a class folder`                                                                                    |
| 2   | a namespace or class folder whose name is no identifier, or is a keyword and the folder is a class folder or the first of its run      | `folder name '<name>' <problem>`                                                                                                                                              |
| 3   | another folder, other than the private folder of the class folder, when the last namespace or class folder before it is a class folder | for a class: `classes in subfolders of a class folder are not callable`; for another file, from R2026a: `files in subfolders of a class folder are not callable since R2026a` |
| 4   | a class in a class folder whose stem is not the folder's name                                                                          | `a class in @C must be named C`                                                                                                                                               |
| 5   | a stem that is no identifier, or is a keyword and the file's folder is no class folder                                                 | `its name '<stem>' <problem>`                                                                                                                                                 |
| 6   | anything else                                                                                                                          | `MATLAB cannot form a name for it`                                                                                                                                            |

`<problem>` is the first of: `is not a valid MATLAB identifier` (the characters are wrong), `is longer than <name_length_max> characters`, `is a MATLAB keyword`. A name is quoted as Python's `repr` does.

Rule 6 is reached only by a file in a private folder, in three cases: the file defines a class; the private folder is in a private folder; before R2026a, the private folder is below a subfolder of a class folder. On `big-update` no warning shows these reasons, because a file below a private folder gets no `mat.not_callable`; the text is kept so that every file without a name has a reason.

## Scenarios

| Scenario                    | What it shows of this module                                                                                                            | Status                                                                                                                                                                                                                                                    |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-NAMES-01                 | Files at the root: the MATLAB name is the stem and the path reference is the file's name.                                               | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-02, CH-NSPACE-07   | Namespace folders, also nested and with class folders in them: `nmpkg.sub.sub_fn`, `a.b.Cls`.                                           | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-04, CH-CLASS-06    | Class folders: the class has the folder's name, and another file is the class's name, `.` and its stem.                                 | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-05                 | Private folders, also in a class folder: the name is the stem, the file is private, and it is seen from the folder above.               | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-06                 | Namespace, class, plain, private and keyword-named folders and a folder with a space, on one page.                                      | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-07                 | The forms of a path reference in roles: files, folders, members; a backslash is no separator.                                           | Changes with CHF-09 (ready): a text may start with `./` and `../`, so `./alpha/f.m` is found from the project root and `../beta/f.m` from the current folder `alpha/`.                                                                                    |
| CH-NAMES-08                 | The reasons of `bad-name.m`, `+for/nm_kw.m`, `@Bad/Other.m` and `@NmBox/sub/nm_legacy.m`.                                               | As pinned.                                                                                                                                                                                                                                                |
| CH-NAMES-08, CH-FAULT-01    | An `@` folder without a `classdef`: `@OldStyle/display.m` is `OldStyle.display` and the function `@OldStyle/OldStyle.m` is `OldStyle`.  | Open (CHF-11): pinned behaviour as stated, because the name comes from the layout alone; recommendation: document the `@` folder as a class with those files as its methods, which leaves these names as they are.                                        |
| CH-NAMES-10                 | `name_length_max` 63 against 2048 for a file and a namespace folder, and a file in a subfolder of a class folder, at R2024a and R2026a. | As pinned.                                                                                                                                                                                                                                                |
| CH-CONFIG-06                | The two messages for a bad `matlab_version`.                                                                                            | As pinned.                                                                                                                                                                                                                                                |
| CH-FAULT-01                 | `@NestedClassFolder/folder1/func.m` is not callable since R2026a.                                                                       | As pinned.                                                                                                                                                                                                                                                |
| CH-FAULT-08                 | A reference written in NFD is the one written in NFC.                                                                                   | As pinned.                                                                                                                                                                                                                                                |
| CH-NSPACE-08, CH-ANCHORS-01 | A namespace reference (`+shapes`, `+package/+subpkg`) and its anchor; the anchors of files, folders and members.                        | As pinned.                                                                                                                                                                                                                                                |
| CH-ANCHORS-07               | `~20` for a space; a character that is not ASCII is kept in the anchor.                                                                 | Stays (CHF-21, wontfix).                                                                                                                                                                                                                                  |
| CH-ANCHORS-08               | The file `Odd.m.m` and the method `m` of `Odd.m` have one text and one anchor.                                                          | Open (CHF-19): pinned behaviour `parse_reference` reads `Odd.m.m` as the member, so the file is never found by its text and only its `mat.not_callable` (stem `Odd.m`) shows; recommendation: keep the format, let `index` detect the collision and warn. |

No scenario covers a quoted reference, a separator other than `.`, a key with `/`, a `../` above the project root, the rows of private folders that give no name, `is_keyword` and `visible_from` on their own, or the escape of every ASCII character. Unit tests do, from the tables of this spec (the table of `written_reference` holds finding 6 of the agent review of #380, and the two tables of quoted references finding 5), the layouts checked against MATLAB, and the made-up file type of the test suite (module-map notes, "The proof"), whose separator is `/`.
