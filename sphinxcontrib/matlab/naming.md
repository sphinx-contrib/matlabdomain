# `naming`

## Purpose

`naming` holds every naming rule of the package, each written once. Given a text, it says which **path reference** the text is, and where a path ends in a signature; given a file's folders and stem, it says which **MATLAB name** the file has, or why it is not **callable**. It also holds identifiers and keywords, the rules that change with the **MATLAB version**, and the **anchor** of a reference.

It is pure functions and frozen dataclasses over text. It reads no file, knows no project and imports only the standard library. It names no file type and holds no extension: the extensions and their member separators arrive as a `ReferenceSyntax`, which `filetype` builds from the file types (ADR 0003). No other module splits the text of a reference, looks at the first character of a folder's name or escapes an anchor.

Its main callers: `resolution` reads the text that a page writes; `walk` and `index` place each file and folder; the file types name each file; `domain` makes anchors and the references of hand-written objects; `config` reads `matlab_version`.

## Layer and imports

Layer 1.

- Imports: none; also only the standard library (`dataclasses`, `enum`, `re`, `typing`, `unicodedata`).
- Imports no Sphinx and no docutils.
- Called by: `output_names`, `model`, `filetype`, the file types, `resolution`, `walk`, `index`, `config`, and every module above them whose spec lists `naming` among its imports.
- Calls at run time: nothing it does not import.

## Public interface

A path reference is the identity of every object: its path from the project root, such as `/target/+package/ClassBar.m.myMethod`. The module turns such a text into a `PathReference` and back, and derives the rest from that reference. Take that text, with `.m` and its separator `.`:

1. **It is parsed.** `parse_reference` finds the file `ClassBar.m`, the folders `target` and `+package` before it, and the member key `myMethod` after the separator.
2. **It is placed.** `placement` says that `target` is a plain folder and `+package` a namespace folder.
3. **It is named.** The name takes the unbroken row of namespace folders right above the file, here `+package`; the plain folder `target` ends that row (its **run**, see Names). So `matlab_name` gives the file `package.ClassBar`, and `member_name` gives the member `package.ClassBar.myMethod`.
4. **It is anchored.** `anchor` gives `mat-/target/+package/ClassBar.m.myMethod`: every character of this text is kept.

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
    name: str | None = None

    def __str__(self) -> str: ...
    @property
    def is_folder(self) -> bool: ...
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


ROOT: PathReference  # "/"


def is_member_key(key: str) -> bool: ...
```

A reference has one of six forms. `str` gives its text, the identity of the object.

| Form                         | `folders`      | `file`  | `member` | `namespace` | `name`     | Text          |
| ---------------------------- | -------------- | ------- | -------- | ----------- | ---------- | ------------- |
| the project root             | `()`           | `None`  | `None`   | `False`     | `None`     | `/`           |
| a folder                     | `("a", "+b")`  | `None`  | `None`   | `False`     | `None`     | `/a/+b/`      |
| a file                       | `("a",)`       | `"F.m"` | `None`   | `False`     | `None`     | `/a/F.m`      |
| a member                     | `("a",)`       | `"F.m"` | `"area"` | `False`     | `None`     | `/a/F.m.area` |
| a **namespace**              | `("+a", "+b")` | `None`  | `None`   | `True`      | `None`     | `/+a/+b`      |
| an **object without a file** | `()`           | `None`  | `None`   | `False`     | `"Manual"` | `Manual`      |

- `folders`: the folder names from the project root, as they are on disk. `separator` is the member separator of a member reference and empty otherwise.
- A namespace reference is the `+` folder names of the namespace's MATLAB name, with a `/` before each, without a `/` at the end. It names the namespace whatever folders hold it; no file or folder has this form. It is an identity and an address: a page writes a namespace object by its MATLAB name only (resolution.md).
- An object without a file has no path, so its text is its MATLAB name. It is the one text that does not start with `/`.
- `is_folder`: whether it is the root or a folder.
- `folder`: the folder of a file or member. Every other reference gives itself.
- `parent`: one step up: the file of a member, the folder of a file, the folder above a folder. `None` for the root, for a namespace reference and for an object without a file.
- `stem`, `extension`: the file's name before and from its last dot (`Odd.m.m` gives `Odd.m` and `.m`); `None` without a file. A file name without a dot, which `with_file` can make (`README`), is its own stem and has no extension (`None`). An extension holds one dot, so this needs no syntax.
- `with_folder`, `with_file`: the folder or file of that name in this folder. `with_member`: the member of this file. `walk`, `index` and `objects` use them to make a reference from names they already hold. They parse nothing and check no extension, so a sidecar doc gets a reference too. A name holds no `/`. A member of an object without a file has no file either: `with_member` gives the reference whose name is the object's name, the separator and the key.

`is_member_key` is the rule of a **member** key, written once. A key is:

- one line and not empty;
- without white space at either end;
- without `/` at its end, because a text that ends with `/` is a folder.

It takes the key as given. Its NFC form gives the same answer, so `with_member`, which checks the key after NFC, and `model`, which keeps a key as the file type wrote it, agree. `parse_reference` gives `None` for a text whose member key it refuses.

| Key                                                                         | `is_member_key` |
| --------------------------------------------------------------------------- | --------------- |
| `myMethod`, `Inner.prop`, `Group/Gain`, `a b`, `/x`, `é`                    | yes             |
| empty; ` x`, `x\t`, `x\n` (white space at an end); `a\nb`, `a\u2028b`; `x/` | no              |

All text in a reference is Unicode NFC. Other modules make a reference with `parse_reference`, `namespace_reference`, `name_reference`, `ROOT` and the `with_` methods, which normalize, and never with the constructor. Otherwise a name is used as given: case and white space are kept. Only `/` separates names, so a backslash is an ordinary character (CH-NAMES-07). A page writes a name with white space as it is on disk: a path has no quotes. A name that holds a tab, a line break or another control character cannot be written on a page at all, since docutils turns a tab into spaces first; `walk` leaves such a file or folder out.

```python
def parse_reference(text: str, syntax: ReferenceSyntax) -> PathReference | None: ...
```

`parse_reference` gives the reference that `text` is as a whole, or `None`. It is a rule about the text alone: it does not know which files exist. It puts the text in NFC. A text that does not start with `/` is no path reference. For any other, the first of these steps that applies decides:

1. A text that ends with `/` is a folder. `/` is the root.
2. The file is the shortest start of the text that ends in an extension, after at least one character of the file's name, and that is followed by the end of the text, or by the extension's separator and a member key to the end. The key holds no `/`, no `(` and no white space. After a separator that starts with `/`, a key is whatever `is_member_key` takes. At one place the extensions are tried in the syntax's order.
3. A text whose names between `/` each start with `+`, are longer than one character and hold no `.` is a namespace reference.

The result is `None` when no step applies, and when the name of a folder is empty, `.` or `..`.

| Text (`.m` and `.mlapp` with `.`)                                                                                                             | Result                                             |
| --------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| `/target/+package/ClassBar.m.myMethod`                                                                                                        | file `/target/+package/ClassBar.m`, key `myMethod` |
| `/Cls.m.Inner.prop`                                                                                                                           | file `/Cls.m`, key `Inner.prop`                    |
| `/apps/My App.mlapp`                                                                                                                          | a file                                             |
| `/a.m/b/F.m.x`                                                                                                                                | folders `a.m`, `b`; file `F.m`; key `x`            |
| `/a.m.x/b/F.m`                                                                                                                                | folders `a.m.x`, `b`; file `F.m`                   |
| `/a.m old/F.m`, `/v.m(2)/F.m`                                                                                                                 | one folder; file `F.m`                             |
| `/Odd.m.m`, `/App.mlapp.m`                                                                                                                    | files `Odd.m` and `App.mlapp`, key `m`             |
| `/x/Cls.m/`, `/target/+package/`                                                                                                              | a folder                                           |
| `/+a/+b`                                                                                                                                      | a namespace                                        |
| `target/F.m`, `./a/f.m`, `/target/x.mat`, `package.ClassBar`, `/target/+package`, `/Cls.m.`, `/.m`, `/F.M`, `/F.m(x)`, `/a//f.m`, `/a/../f.m` | `None`                                             |
| `/lib.slx/Group/Gain`, when `.slx` has `/`                                                                                                    | file `/lib.slx`, key `Group/Gain`                  |
| `/lib.slx/x/`, when `.slx` has `/`                                                                                                            | folders `lib.slx`, `x`                             |

The accepted costs of the shortest start: a file named `Odd.m.m` has the text of the member `m` of `Odd.m`, and a file `App.mlapp.m` that of the member `m` of `App.mlapp`. MATLAB can call neither file, and neither can be named on a page.

```python
def is_path(text: str) -> bool: ...
def split_path(text: str, syntax: ReferenceSyntax) -> tuple[str, str] | None: ...
```

`is_path` says whether a page writes a path with the text: it starts with `/`, `./` or `../`. Every other text is a MATLAB name; no MATLAB name starts with one of the three.

`split_path` finds the end of a path in a signature, the argument of a directive: `/tools/f.m(x)` gives `/tools/f.m` and `(x)`. The text is one for which `is_path` is true. The path is the shortest start that ends in an extension, after at least one character of the file's name, or in the extension's separator and a member key, and that is followed by one of:

- the end of the text;
- `(`;
- white space and then `(` or `->`. A `->` is no MATLAB, and `domain` warns about it; the path must end before it for that.

Other white space belongs to a name, so `/a.m old/f.m` is one path. The key runs to the first `(`, `/` or white space, or for a separator that starts with `/` to the first place that one of the three follows. The result is `None` when the text has no such start: a folder, a namespace and a text that is no path. Those take no arguments; `domain` says so.

| Text                                        | `split_path`                            |
| ------------------------------------------- | --------------------------------------- |
| `/tools/f.m`, `/a.m old/f.m`                | the text and an empty rest              |
| `/old (copy)/f.m(x)`                        | `/old (copy)/f.m` and `(x)`             |
| `./Cls.m.area (x)`                          | `./Cls.m.area` and ` (x)`               |
| `/v.m(2)/f.m`                               | `/v.m` and `(2)/f.m`, the accepted cost |
| `/tools/`, `/tools/(x)`, `/+a/+b`, `/x.mat` | `None`                                  |

The last cost: a folder or file name that holds an extension and then `(`, such as the folder `v.m(2)`, cannot be written in the argument of a directive that takes a signature. A role, `:reference:` and an inventory give a text without arguments, which `parse_reference` reads as a whole, so there the name works.

```python
def resolve_relative(text: str, current_folder: PathReference) -> str | None: ...
```

`resolve_relative` gives the path from the project root that a page means with `text` when it is read from `current_folder`, which is the root or a folder:

- A text that starts with `/` is returned as it is.
- For one that starts with `./` or `../`, each `./` at the start is dropped, each `../` at the start drops the last folder of `current_folder`, and the rest is appended as it is. So a `./` or `../` later in the text is not read (`./a/./f.m` gives `/a/./f.m`, which does not parse).

The result is `None` for a text that is no path (`is_path`), and when a `../` goes above the project root.

| Text          | From      | Result       |
| ------------- | --------- | ------------ |
| `/f.m`        | `/alpha/` | `/f.m`       |
| `./f.m`       | `/alpha/` | `/alpha/f.m` |
| `./alpha/f.m` | `/`       | `/alpha/f.m` |
| `../beta/f.m` | `/alpha/` | `/beta/f.m`  |
| `../beta/f.m` | `/`       | `None`       |
| `./`          | `/alpha/` | `/alpha/`    |
| `../`         | `/alpha/` | `/`          |
| `f.m`, `.`    | `/alpha/` | `None`       |

```python
def namespace_reference(matlab_name: str) -> PathReference | None: ...
def namespace_name(reference: PathReference) -> str | None: ...
```

`a.b` gives `/+a/+b`, and back. `namespace_reference` gives `None` when a part of the name is empty or holds `/`. `namespace_name` gives `None` for a reference that is no namespace reference. Neither checks identifiers.

```python
def name_reference(matlab_name: str) -> PathReference | None: ...
```

`name_reference` gives the reference of an **object without a file**: one that a person describes on a page and the project does not have, or an item of a 0.x project's inventory. It is `None` for a text that is empty, starts with `.`, holds `/` or a line break, or has white space at either end. It checks no identifiers.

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
def bringing_folder(reference: PathReference) -> PathReference: ...
```

- `placement`: the folders of a reference, from the project root to the folder of its file, each with its kind. The kind comes from the name, compared exactly:
  - a name that starts with `+` is a **namespace folder**;
  - one that starts with `@` is a **class folder**;
  - the name `private` is a **private folder**, and `Private` is not;
  - any other name is a **plain folder**. The project root is a plain folder and is not in the tuple.
- `PlacedFolder.name` is the name without its `+` or `@`; `text` is the name as it is on disk.
- `last`: the file's own folder; `None` at the root. `private`: one of the folders is a private folder.
- `folder_namespace`: the MATLAB name of the namespace that the last folder is a folder of (`a.b` for `/x/+a/+b/`). `None` when it is no namespace folder or gives no names (below).
- `bringing_folder`: the plain folder that brings the files of the reference's folder when it is on the **search path**, or is the current folder. It is the folder without the namespace, class and private folders at its end: MATLAB's search path holds plain folders only, and each brings what is in the `+`, `@` and `private` folders below it.

| Folder                                                           | `bringing_folder` |
| ---------------------------------------------------------------- | ----------------- |
| `/a/`, `/a/private/`, `/a/+p/+q/`, `/a/+p/@C/`, `/a/@C/private/` | `/a/`             |
| `/a/@C/sub/`                                                     | `/a/@C/sub/`      |
| `/+p/`, `/private/`                                              | `/`               |
| `/private/mcode/`, `/private/mcode/+q/`                          | `/private/mcode/` |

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

The **row** of a namespace or class folder is the unbroken row of namespace and class folders that ends with it. A plain or private folder ends a row, as it ends a run.

A folder **gives names** when it is:

- a plain folder (the root is one) with no class folder above it, or with one when `version.class_subfolders_callable`;
- a namespace folder with a valid run and no class folder before it in its row, whose row is not directly in a private folder;
- a class folder whose name is an identifier and no keyword, with a valid run or none, and no class folder before it in its row, whose row is not directly in a private folder.

Only the file's own folder, its row, the folder that holds the row and, for a plain folder, the class folders above it count. A plain folder ends a run, so `/+a/x/f.m` is `f`. It ends a row too, so below a subfolder of a class folder, `/@C/sub/`, a namespace folder and a class folder give names at every release, as at the root: MATLAB calls their code with `/@C/sub/` on the path, from R2026a too, when it calls none of the files directly in `/@C/sub/` (CHF-72, `tests/matlab_runs/matlab-checks-30.md`).

A file has a name only when `valid_stem` is true for it. The table gives what else it takes:

| The file's folder                                         | The file has a name when                                                         | MATLAB name                                                                                               |
| --------------------------------------------------------- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| a plain folder that gives names, no class folder above    | always                                                                           | `<stem>`                                                                                                  |
| a plain folder that gives names, below a class folder     | the file defines no class                                                        | `<stem>`                                                                                                  |
| a namespace folder that gives names                       | the file defines no class, or no class folder is above                           | `<run>.<stem>`                                                                                            |
| a class folder that gives names; the file defines a class | the stem is the folder's name                                                    | `<run>.<Class>`, or `<Class>`                                                                             |
| the same; another file                                    | always                                                                           | the class's name, `.` and the stem; `<stem>` alone when the stem is the folder's name and there is no run |
| a private folder                                          | the file defines no class; the folder above is no private folder and gives names | `<stem>`                                                                                                  |

Examples at R2026a:

- With a name: `/+pkg/+sub/demo.m` is `pkg.sub.demo`; `/@C/sub/+ns/x10.m` is `ns.x10` and `/@C/sub/@K2/K2.m` is `K2`, at every release; `/+pkg/@Class/Class.m` is `pkg.Class` and `/+pkg/@Class/helper.m` is `pkg.Class.helper`; `/@Class/end.m` is `Class.end` and `/@Class/for.m` is `Class.for`; `/+pkg/+for/demo.m` is `pkg.for.demo`; `/+pkg/while.m` (a script) is `pkg.while`; `/+pkg/if.m` (a function) is `pkg.if`; `/+pkg/private/pf.m` is `pf`; `/@C/private/cp.m` is `cp`; `/private/mcode/tut.m` is `tut`; `/private/x/+q/f.m` is `q.f`.
- Without a name: `/+for/f.m`, `/+1bad/f.m`, `/@Bad/Other.m` (a class), `/@Outer/@Inner/Inner.m`, `/@C/+p/f.m`, `/@C/sub/@D/+p/f.m`, `/@C/sub/+ns/F.m` (a class), `/@C/sub/f.m`, `/private/PrivCls.m` (a class), `/private/private/z.m`, `/private/@Y/Y.m`, `/private/+q/f.m`, `end.m`, `bad-name.m`, `/+pkg/end.m` (a class), `/private/for.m`, `/@C/sub/private/y.m`.

Before R2026a `/@C/sub/f.m` is `f` and `/@C/sub/private/y.m` is `y`.

### Anchors

```python
ANCHOR_PREFIX = "mat-"


def anchor(reference: PathReference) -> str: ...
def sidecar_anchor(reference: PathReference) -> str: ...
```

`anchor` gives the anchor of an object: `mat-` and the text of the reference, in which every ASCII character other than letters, digits and `- . _ ! $ & ' ( ) * + , ; = : @ /` is written as `~` and two upper-case hex digits. Characters that are not ASCII are kept. `~` itself becomes `~7E`, so the text can be read back. `/my folder/f.m` gives `mat-/my~20folder/f.m`; `/café/f.m` gives `mat-/café/f.m`; the object without a file `Manual` gives `mat-Manual`.

`sidecar_anchor` gives the anchor of a **sidecar doc**: `mat-sidecar-` and the text of its reference, escaped by the same rule (`mat-sidecar-/util/notes.md`). It differs from `anchor` because one text can be both: `/Cls.m.md` is a sidecar doc and the member `md` of `/Cls.m`. No object has an anchor of this form: a path starts with `/`, and an object without a file whose name starts with `sidecar-/` cannot be written.

## Invariants

- Every function gives the same result for the same arguments. The module reads no file, no environment and no clock, and holds only constants.
- The rules of `anchor` and `sidecar_anchor`, with `ANCHOR_PREFIX`, cannot change after 1.0.0. A link with a fragment, `api/util.html#mat-/util/scale.m`, is published as a stable address is, and the script finds its object through `mat/refs.js` by the anchor, so a changed rule would break such links without a warning; a change needs a major release, as for the rules of a stable address in output_names.md.
- Every dataclass is frozen, hashable, picklable and compares by value.
- The module names no file type and holds no extension.
- Nothing here is recursive.
- For a reference `r` that `parse_reference` returned, `parse_reference(str(r), syntax) == r`. Two parsed references are equal exactly when their texts are.
- A reference made by `with_file`, and a member of it, can have the text of another reference: the file `/Odd.m.m` has the text of the member `m` of `/Odd.m` (CHF-19). `parse_reference(str(r), syntax) != r` tells such a file; `index` checks it. A reference made by `with_folder` reads back: its text ends with `/`, and a member key never does.
- The text of a reference is NFC and has no empty folder name.
- `resolve_relative(str(r), ROOT) == str(r)` for every reference `r` with a path.
- `split_path(str(r), syntax) == (str(r), "")` for every file and member reference `r` that `parse_reference` returned, unless a name in it holds an extension followed by `(`, or by white space and then `(` or `->`.
- Two references have the same `anchor` exactly when they have the same text. An anchor holds no ASCII white space.
- `matlab_name(...)` is `None` exactly when `not_callable_reason(...)` with the same arguments is not.
- `matlab_name` looks at the layout and at what the file defines. It does not know whether a class folder holds a `classdef`; the names are the same either way. MATLAB's old-style classes are not supported (CHF-11, wontfix). Below a subfolder of a class folder, MATLAB R2026b takes no class folder without a `classdef` as a class and calls none of its files (`/@C/x/@Old/Old.m` is a method of `C` to `which`), yet `naming` names them `Old` and `Old.value`; the differences page says so.
- A name that is an identifier at one version is one at every later version.
- `MatlabVersion.parse(str(v)) == v`, and no parsed version is older than `OLDEST_VERSION` or newer than `NEWEST_VERSION`.
- A page writes every text of a reference as it is, with one exception, which reST makes and not this package. In a role, docutils takes a backslash as an escape and a backquote as the role's end, so each is written with a backslash before it (`a\\b.m` for the file `a\b.m`); a directive's argument takes both as they are, while Sphinx's `strip_signature_backslash` is off, as it is by default.
- `matlab_name` agrees with the layouts that were checked against MATLAB R2026a (`tests/naming_oracle_edge_cases.json` on `big-update`: 45 rows; two of them, the files of the class folder `/@Outer/@Inner/`, were set aside there, and here they have no name) on which files have a name and on the name, with two exceptions. A method file of a class folder gets its class's name in front, as the table above says: `/@Class/helper.m` is `Class.helper` where MATLAB calls it `helper`. And `/+pkg/@Old2/Old2.m`, a function named like its class folder in a namespace, is `pkg.Old2.Old2` here and has no name in MATLAB.
- `matlab_name` agrees with the layouts checked in MATLAB R2026b Update 3 (2026-12-14):
  - with `/+nm1/+for/scooby.m`, `nm1.for.scooby()` runs, so a keyword is allowed after the first name of a run;
  - with `/+for/scooby.m`, `for.scooby()` is a syntax error ("Illegal use of reserved keyword") though `feval("for.scooby")` runs, so a run that starts with a keyword gives no callable name;
  - `/+nm1/+end/@obj/obj.m` gives the class `nm1.end.obj`;
  - a class `/@while/while.m` fails to load;
  - with `+for/x` on the path, `fx()` in `/+for/x/fx.m` runs.
- The keyword rules of `valid_stem`, and who can call a file of a private folder or below it, are recorded runs of R2024b and R2026b (`tests/matlab_runs/matlab-checks-19.md`). Private folders below a subfolder of a class folder are `matlab-checks-18.md` there; the code of namespace and class folders below such a subfolder is `matlab-checks-30.md`, run in R2024a, R2024b, R2025b, R2026a and R2026b (R2025a was not run); and the names of apps and of classes in a private folder `matlab-checks-9.md`.

## Errors and warnings

The module gives no warning. `mat.not_callable` is worded by the file type that reports it, around the reason from here; the `.m` and `.mlapp` file types do.

The `ValueError`s:

| Condition                                                                                                                            | Type         | Message                                                         |
| ------------------------------------------------------------------------------------------------------------------------------------ | ------------ | --------------------------------------------------------------- |
| `MatlabVersion.parse`: not a `str`, or not `R`, four digits and `a` or `b`                                                           | `ValueError` | `must look like 'R2026a' or 'R2025b'; got <repr of the value>.` |
| `MatlabVersion.parse`: older than R2024a                                                                                             | `ValueError` | `<version> is older than the oldest supported release R2024a.`  |
| `MatlabVersion.parse`: newer than R2026b                                                                                             | `ValueError` | `<version> is newer than the newest supported release R2026b.`  |
| `with_folder`, `with_file`: not called on a folder or the root, or a name that is empty, `.`, `..` or holds `/`                      | `ValueError` | names the method and the value                                  |
| `with_member`: not called on a file or an object without a file, an empty separator, or a key that `is_member_key` refuses after NFC | `ValueError` | names the method and the value                                  |
| `resolve_relative`: `current_folder` is no folder                                                                                    | `ValueError` | names the method and the value                                  |

The caller of `parse` puts the setting's name and a space in front: `matlab_version must look like …` and `matlab_version R2023b is older than …`.

`not_callable_reason` gives one reason for each file that has no name. A class whose own folder is a private folder gets `MATLAB allows no class in a private folder`, whatever else is wrong. Then come the folders that MATLAB does not find because they are in a private folder, not even from a private function. A file of a private folder in a private folder (`/private/private/z.m`) gets `MATLAB finds no private folder in a private folder`. A file of a namespace or class folder there gets `<kind> folder <text> is in a private folder, where MATLAB finds none`, such as `namespace folder +q is in a private folder, where MATLAB finds none`. The folder is there directly (`/private/+q/`) or in another such folder (`/private/+q/@C/`); a plain folder in between ends the row, so `/private/x/+q/` is not. A file of the private folder of such a folder (`/private/+q/private/f.m`) gets the same reason. Every other file gets the first rule below that applies. So a wrong folder is the reason before a wrong name of the file's own: another name would not make the file callable. The reason names one thing that is wrong, and another may be left: the class `/@C/sub/+for/F.m` gets rule 2 for `+for`, and with a right name there it gets rule 3. Rules 1 and 2 look only at the file's row: the row of its own folder, or for a file of a private folder the row of the folder above; a file directly in a plain folder has none. They are tried on each folder of the row in turn. Rule 3 looks at the class folders above the row, then rules 4 and 5 at the file. The folders above the row play no other part in the file's name (see Names). For example:

- `/+for/x/f.m` has the name `f`, so it gets no reason;
- `/+for/x/bad-name.m` gets rule 5, not rule 2;
- `/x/+for/f.m`, `/private/x/+for/f.m`, `/+for/private/f.m` and `/+for/private/bad-name.m` get rule 2;
- `/@for/sub/f.m` and `/@C/@D/sub/f.m` are `f` before R2026a, and get rule 3 from it: another name of `@for` or `@D` would not make them callable;
- `/@C/@D/sub/+for/f.m` gets rule 2 for `+for`, not rule 1 for `@D`.

| #   | Applies to                                                                                                                                  | Reason                                                                                                                                                                                                                                                                                      |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | a namespace or class folder of the file's row with a class folder before it in the row                                                      | `namespace folder +p is inside a class folder`, `class folder @I is inside a class folder`                                                                                                                                                                                                  |
| 2   | a namespace or class folder of the file's row whose name is no identifier, or is a keyword and it is a class folder or the first of the row | `folder name '<name>' <problem>`                                                                                                                                                                                                                                                            |
| 3   | a file with a class folder above its row, or above its own plain folder when it has no row                                                  | for a class that is in no class folder of its own: `below a subfolder of a class folder, a class needs a class folder of its own`; for another file directly in a plain folder or in its private folder, from R2026a: `files in subfolders of a class folder are not callable since R2026a` |
| 4   | a class in a class folder whose stem is not the folder's name                                                                               | `a class in @C must be named C`                                                                                                                                                                                                                                                             |
| 5   | any other file: `valid_stem` is false                                                                                                       | `its name '<stem>' <problem>`                                                                                                                                                                                                                                                               |

`<problem>` is the first of: `is not a valid MATLAB identifier` (the characters are wrong), `is longer than <name_length_max> characters`, `is a MATLAB keyword`. A name is quoted as Python's `repr` does.

## Scenarios

| Scenario                    | What it shows of this module                                                                                                             | Status                                                                                                                                                                                |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-NAMES-01                 | Files at the root: the MATLAB name is the stem and the path reference is the file's name.                                                | As pinned.                                                                                                                                                                            |
| CH-NAMES-02, CH-NSPACE-07   | Namespace folders, also nested and with class folders in them: `nmpkg.sub.sub_fn`, `a.b.Cls`.                                            | As pinned.                                                                                                                                                                            |
| CH-NAMES-04, CH-CLASS-06    | Class folders: the class has the folder's name, and another file is the class's name, `.` and its stem.                                  | As pinned.                                                                                                                                                                            |
| CH-NAMES-05                 | Private folders, also in a class folder: the name is the stem, and the file is private.                                                  | As pinned.                                                                                                                                                                            |
| CH-NAMES-06                 | Namespace, class, plain, private and keyword-named folders and a folder with a space, on one page.                                       | As pinned.                                                                                                                                                                            |
| CH-NAMES-07                 | The forms of a path in roles: files, folders, members, from the root and from the current folder; a backslash is no separator.           | As pinned.                                                                                                                                                                            |
| CH-NAMES-08                 | The reasons of `bad-name.m`, `/+for/nm_kw.m`, `/@Bad/Other.m` and `/@NmBox/sub/nm_legacy.m`.                                             | As pinned.                                                                                                                                                                            |
| CH-NAMES-08, CH-FAULT-01    | An `@` folder without a `classdef`: `/@OldStyle/display.m` is `OldStyle.display` and the function `/@OldStyle/OldStyle.m` is `OldStyle`. | Stays (CHF-11, wontfix): the name comes from the layout alone, and old-style classes are not supported.                                                                               |
| CH-NAMES-10                 | `name_length_max` 63 against 2048 for a file and a namespace folder, and a file in a subfolder of a class folder, at R2024a and R2026a.  | As pinned.                                                                                                                                                                            |
| CH-CONFIG-06                | The messages for a `matlab_version` of another form and for one older than R2024a.                                                       | As pinned.                                                                                                                                                                            |
| CH-FAULT-01                 | `/@NestedClassFolder/folder1/func.m` is not callable since R2026a.                                                                       | As pinned.                                                                                                                                                                            |
| CH-FAULT-08                 | A reference written in NFD is the one written in NFC.                                                                                    | As pinned.                                                                                                                                                                            |
| CH-NSPACE-08, CH-ANCHORS-01 | A namespace reference (`/+shapes`, `/+package/+subpkg`) and its anchor; the anchors of files, folders and members.                       | As pinned.                                                                                                                                                                            |
| CH-ANCHORS-07               | `~20` for a space; a character that is not ASCII is kept in the anchor.                                                                  | Stays (CHF-21, wontfix).                                                                                                                                                              |
| CH-ANCHORS-08               | The file `/Odd.m.m` and the method `m` of `/Odd.m` have one text and one anchor.                                                         | As pinned (CHF-19): an accepted cost of the shortest start. The file is never found by its text and only its `mat.not_callable` (stem `Odd.m`) shows. MATLAB cannot call such a file. |

No scenario covers `split_path` on its own, a separator other than `.`, a key with `/`, a `../` above the project root, the rows of private folders that give no name, the keyword rules but for a keyword folder, `is_keyword` and `bringing_folder` on their own, or the escape of every ASCII character. Unit tests do, from the tables of this spec, the layouts checked against MATLAB, and the made-up file type of the test suite (module-map notes, "The proof"), whose separator is `/`.
