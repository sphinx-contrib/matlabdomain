# `resolution`

## Purpose

Decides which **object** a text means. The text stands in a role, in the argument of a directive, in **help text** or in the base list of a class. The caller gives a table of names, the text and where the text stands, and gets back one object, several, or none. It is the lookup order of ADR 0004, written once, and it searches the project's files, the objects the pages describe and another project's inventory alike.

It hides the order of the steps, which names a **current folder** sees, how a name is split into a **MATLAB name** and a member key, how the **object types** a caller accepts narrow the candidates, the words of the advice for an **ambiguous name**, and what a text that finds nothing almost names. It is pure: no Sphinx, no file access, no state.

## Layer and imports

Layer 5.

- Imports: `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`, `unicodedata`).
- Imports no Sphinx and no docutils, and names no file type and no extension.
- Called by: `index` (makes the table of the project in `names`, calls `resolve` in `find_file`), `page_records` (makes the table of the objects the pages describe), `domain` (roles), `documenters` (the argument of an auto directive), `help_text` ("See also" and auto-link) and `external` (makes one table for each inventory).
- Calls at run time: `naming.is_path`, `naming.parse_reference`, `naming.resolve_relative`, `naming.placement`, `naming.visible_from` and `naming.is_member_key`.

## Public interface

A caller makes a `NameTable` once and calls `resolve(table, text, context)` for each text. The `Context` says where the text stands and which object types it may find. `resolve` is strict: it returns `Found` for one object and `Ambiguous` for several, and both hold only what the context accepts. When nothing acceptable matches, it returns `NotFound`, whose `other` is what the same lookup finds with `accepts=None`, which takes every row, rows without an object type included; the caller decides what that is worth. `advice` words the `mat.ambiguous` warning for an `Ambiguous`. `near_miss` and `near_folder` say what a text that finds nothing almost names, and word that. No function reads a file, logs or raises for any text.

### The table

```python
@dataclass(frozen=True)
class Entry:
    reference: PathReference
    matlab_name: str | None
    object_type: ObjectType | None
    member_separator: str = ""

    @property
    def private(self) -> bool: ...
    @property
    def is_folder(self) -> bool: ...
```

One row of a name table: something a lookup can find.

- `reference`: the row's **path reference**.
- `matlab_name`: its MATLAB name, or `None` for a row that is found by its reference only. A folder's row has the MATLAB name of the **namespace** it is a folder of, or `None`.
- `object_type`: `None` when the type is not known: a file without a **classification**, or an object type of another project that this project does not have.
- `member_separator`: the separator of the row's file type when the row's **members** are not rows themselves, so a lookup may go on into the row. Empty when the members are rows of their own, or when there are none.
- `private`: `naming.placement(reference).private`. It is a property, not a field, so it cannot disagree with the reference.
- `is_folder`: the reference is the project root or a folder.

```python
class NameTable:
    def __init__(
        self,
        entries: Iterable[Entry],
        syntax: ReferenceSyntax,
        methods: Mapping[PathReference, PathReference] | None = None,
    ) -> None: ...
    @property
    def syntax(self) -> ReferenceSyntax: ...
    def __iter__(self) -> Iterator[Entry]: ...
    def __len__(self) -> int: ...
    def by_reference(self, reference: PathReference) -> Entry | None: ...
    def meant(self, reference: PathReference) -> PathReference: ...
    def by_text(self, text: str) -> tuple[Entry, ...]: ...
    def named(self, matlab_name: str) -> tuple[Entry, ...]: ...
    def ending(self, name: str) -> tuple[Entry, ...]: ...
```

The rows a lookup searches, in the order given, with the reference syntax of the project's file types. It is made once and never changed. `by_text` gives the rows whose reference has that text, and `named` the rows with that MATLAB name, both in table order. `ending` gives the rows of files with that name or stem and of folders with that name, worked out at the first call. `methods` has, for each **method file**, the reference of its method, a member of the class's file; `meant` gives that method for the path of a method file, and any other reference as it is. A table of another project's inventory has none.

The same `resolve` works on three tables:

| Table                          | Made by        | Rows                                                               | `member_separator` |
| ------------------------------ | -------------- | ------------------------------------------------------------------ | ------------------ |
| the project                    | `index`        | every file and every folder                                        | the file type's    |
| the objects the pages describe | `page_records` | every described object, members and **namespace objects** included | empty              |
| another project's inventory    | `external`     | every `mat` item of the inventory                                  | empty              |

### What a lookup is given

```python
ANY_ROLE = "obj"


def role_accepts(
    role: str, object_types: Iterable[ObjectType]
) -> frozenset[ObjectType] | None: ...
```

`role_accepts` gives the object types a role may find: those whose `role` is this name. `ANY_ROLE` gives `None`, which accepts everything. A role that no object type has (`const`, `enum`) gives the empty set.

```python
@dataclass(frozen=True, kw_only=True)
class Context:
    current_folder: PathReference | None = None
    namespace: str | None = None
    current_class: PathReference | None = None
    role: str | None = None
    accepts: frozenset[ObjectType] | None = None
```

- `current_folder`: the current folder, the project root included. `None` means there is none, which is not the root: a path that starts with `./` or `../` is read from the root, and the step that needs a current folder does not run.
- `namespace`: the MATLAB name of the namespace that `mat:namespace` made current.
- `current_class`: the file of the class whose content the text stands in, or the class itself when it is an **object without a file**.
- `role`: the role that was written, or `None` for a directive and for help text. `resolve` copies it into an `Ambiguous`; only `advice` reads it.
- `accepts`: the object types the lookup may return. `None` accepts every row.

There is no lookup by the end of a name: a role's text with a leading dot that does not start with `./` or `../` (`.area`, `.`, `..`) is an error that `domain` reports (CHF-71, ready). `domain` does not pass it here.

### The result

```python
@dataclass(frozen=True)
class Found:
    entry: Entry
    member: str | None = None

    @property
    def reference(self) -> PathReference: ...


@dataclass(frozen=True)
class Ambiguous:
    text: str
    candidates: tuple[Found, ...]
    matlab_name: str | None = None
    role: str | None = None
    namespace_listed: bool = False


@dataclass(frozen=True)
class NotFound:
    other: Found | Ambiguous | None = None
```

- `Found`: one object. `member` is the member key when the object is a member of the row and no row itself. `reference` is then the member's reference, made with the row's separator.
- `Ambiguous`: two or more objects, sorted by the text of their references.
  - `text`: the text after cleaning (stripped, in NFC, one `()` removed; see below).
  - `matlab_name`: the name the candidates share, which the **chooser page** has. `None` for objects found by a path.
  - `namespace_listed`: every candidate is a folder, and the table has a namespace object of their name.
- `NotFound`: nothing that `accepts` allows. `other` is what the same lookup finds with `accepts=None`. It is `None` when that finds nothing too, or when `accepts` was `None`.

```python
def resolve(
    table: NameTable, text: str, context: Context
) -> Found | Ambiguous | NotFound: ...
def advice(ambiguous: Ambiguous) -> str: ...
```

`advice` gives the message of the `mat.ambiguous` warning (see "Errors and warnings"). `resolve` follows the lookup order below.

### The lookup order

`resolve` cleans the text, then runs the steps in order. The first step that has a candidate decides: one candidate is `Found`, more are `Ambiguous`.

The text is cleaned like this:

1. It is stripped of white space at both ends. White space inside it stays: it belongs to a name.
2. It loses one `()` at its end.
3. It is put in Unicode NFC.
4. An empty text is `NotFound()`.

A text that starts with `/`, `./` or `../` is a **path** (`naming.is_path`). It has one step: "the row for" `naming.resolve_relative(text, folder)`, where `folder` is the current folder, or the project root when there is none. No other step runs, so a path that names nothing is `NotFound`, whatever has its last name as a MATLAB name. For a text that starts with `/` the current folder plays no part.

Every other text is a **MATLAB name**. The steps:

1. **Where the text stands.** Each part runs only when the context has what it needs.
   1. The row that is the member of `current_class` with the text as its key, made with the separator of the class's file type, or `.` for a class without a file. A table whose members are no rows has none.
   2. The MATLAB name `<namespace>.<text>`, among the rows that are not private and are no folders. When the text and the namespace have the same first part (`in_full`), the MATLAB name `text` comes before it, among the same rows: MATLAB code in the namespace `Cls` writes `Cls.f` and never `f`. So with a class `/Cls.m` beside `/+Cls/`, `Cls` is the class there and not its constructor `Cls.Cls`, nor a class `/+Cls/Cls.m`. When a file, or a member of one, has the MATLAB name `text`, `<namespace>.<text>` is not looked up at all, also when `accepts` rejects that row: `Cls.f` for a method role is `NotFound(other=/+Cls/f.m)` there as elsewhere. Otherwise it is: with a class `/+geom/geom.m` and the namespace `geom`, `geom` for a class role is that class.
   3. The MATLAB name `text`, among the files, and members of files, that the current folder sees: those with `naming.visible_from(reference) == current_folder`, which includes the files of its private folder, and, when the current folder is itself a **private folder**, the files directly in it (CHF-20, ready). A folder, a namespace object and an object without a file are not seen: from the root, `p` is the file `/private/p.m` and not the namespace object `p`.
2. **A MATLAB name.** The name `text` among the rows that are not private and are no folders; when there is none, among the folders that are not private.

A plain folder has no MATLAB name, so `alpha` finds nothing and `/alpha/` finds the folder.

**A worked example.** A project has the files `/alpha/f.m`, `/beta/f.m`, `/alpha/private/g.m` and the class `/+geom/Circle.m`. On its table:

| Text                | Context                      | Result                                                                          | Why                                                              |
| ------------------- | ---------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `f`                 | current folder `/alpha/`     | `Found`: `/alpha/f.m`                                                           | step 1.3: `/alpha/` sees its own files                           |
| `f`                 | current folder `/`           | `Ambiguous`: `/alpha/f.m`, `/beta/f.m`                                          | the root sees neither file, so step 2 finds both                 |
| `g`                 | current folder `/alpha/`     | `Found`: `/alpha/private/g.m`                                                   | step 1.3: a folder sees the files of its private folder          |
| `g`                 | current folder `/`           | `NotFound()`                                                                    | step 2 leaves private rows out                                   |
| `/beta/f.m`         | any                          | `Found`: `/beta/f.m`                                                            | a path from the root                                             |
| `../beta/f.m`       | current folder `/alpha/`     | `Found`: `/beta/f.m`                                                            | a path from the current folder                                   |
| `./f.m`             | none                         | `NotFound()`                                                                    | read from the root, which has no `f.m`                           |
| `Circle`            | namespace `geom`             | `Found`: `/+geom/Circle.m`                                                      | step 1.2 looks up `geom.Circle`                                  |
| `geom.Circle`       | namespace `geom`             | `Found`: `/+geom/Circle.m`                                                      | step 1.2: the text is written in full                            |
| `geom.Circle.area`  | none                         | `Found`: `/+geom/Circle.m` with member `area`, reference `/+geom/Circle.m.area` | step 2: no row has the name, so it is split                      |
| `geom.Circle`       | `accepts` of the role `func` | `NotFound(other=Found(/+geom/Circle.m))`                                        | the row is a class                                               |
| `/alpha/f`          | none                         | `NotFound()`                                                                    | a path names a file with its extension                           |
| `beta/f.m`, `alpha` | none                         | `NotFound()`                                                                    | neither starts as a path does, and no row has such a MATLAB name |

The advice for the ambiguous `f` is `'f' matches several objects: /alpha/f.m, /beta/f.m; use a path reference`.

**"The row for" a path** is the first of these that exists:

1. the row whose reference is `table.meant(naming.parse_reference(path, table.syntax))`. So `/@C/run.m` and `/@C/C.m.run` name the same method;
2. when that is a member reference, the row of its file, if that row's `member_separator` is the reference's separator: `Found(row, member=key)`;
3. the first row of `by_text(path)`. This finds a reference that was not made by parsing: a file of a file type that only the other project has, in the table of its inventory, or the file `/Odd.m.m` when no `/Odd.m` is in the table.

A path that parses as a namespace (`/+geom`) has no row: a **namespace object** is written by its MATLAB name only, and `/+geom/` is the folder. The text `/+geom` stays its identity: `objects.inv`, its anchor and its address have it.

**"The MATLAB name"** in the steps 1.2, 1.3 and 2 is every row with that name. When no row of the step has it, the name is split.

- The rows of the step are those its own filters leave (not private, seen from the current folder), before `accepts` narrows them. A name that a row of the step has is never split, also when `accepts` rejects that row. So with a class `/pkg.m` and a function `/+pkg/f.m`, `pkg.f` for a method role is `NotFound(other=/+pkg/f.m)`, not the member `f` of `/pkg.m`.
- The split: take each row of the step with a `member_separator` whose MATLAB name, followed by that separator and at least one more character, starts the name. It gives `Found(row, member=<the rest>)` when the rest is a member key that `PathReference.with_member` takes. The candidates with the longest MATLAB name count.
- Folders take part only in step 2, after everything else of that name, the members it splits into included. So a namespace object is found before its folders.

**`accepts`.** In every step these rules decide which rows are candidates:

- A row whose object type is known and not in `accepts` is no candidate. So two files of one name and two object types are not ambiguous for a caller that accepts one of them.
- A row without an object type is a candidate only with `accepts=None`.
- A candidate with a member key is one when `accepts` is `None` or holds an object type that is a member (`ObjectType.member`). The table does not know a member's object type, so the caller checks it when it has the parsed object. So `:mat:class:`/f.m.x`` does not find a member `x` of the function `f`, on the project's table as on the pages' table. `resolve` does not know which members a file has.
- A parsed reference whose row, or whose file's row with its separator, exists ends "the row for" even when `accepts` rejects it, and the third way (`by_text`) is not tried. This keeps the text `/Odd.m.m` off the file `/Odd.m.m` (CHF-19).

**Strict and lenient.** `resolve` is strict: `Found` and `Ambiguous` hold only what `accepts` allows. When that is nothing, it runs the steps once more with `accepts=None` and returns `NotFound(other=...)`. The caller decides what `other` is worth:

| Caller                           | What it does with `other`                                                                                   |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `domain`, a role                 | links it, and writes the link text by the target's object type (CHF-12, ready); warns for an `Ambiguous`    |
| `documenters`, an auto directive | does not document it as the directive's type; warns that the file is of another object type (FT1-R8, ready) |
| `external`                       | ignores it: a wrong role to another project is not found                                                    |
| `index.find_file`                | ignores it: a base class must be a class                                                                    |

**A path without its extension** is not found: `/alpha/f` is no reference. CH-NAMES-07 and CH-FTYPE-03 pin "not found" for roles and auto directives. A name without its extension finds files in the `:members:` option of a folder listing, which is `folder_documenters`' rule.

### The near misses

```python
@dataclass(frozen=True)
class NearMiss:
    text: str
    reason: str
    instead: tuple[str, ...] = ()

    @property
    def message(self) -> str: ...


def near_miss(table: NameTable, text: str, context: Context) -> NearMiss | None: ...
def near_folder(
    table: NameTable, text: str, context: Context, *, class_folders: bool
) -> NearMiss: ...
```

A **near miss** is a text that finds nothing and is almost the text of a row. A caller asks after `resolve` found nothing. `instead` is what to write in its place, from where the text stands; it is empty when the table has nothing close. Each text in it finds a row of the table, or a member of the file of one: the table does not say which members a file has, so the caller checks that (`domain.hint`). `message` is `<text> finds nothing: <reason>`, and with an `instead` `; write <a> or <b>`.

`near_miss` gives the first of these that applies, and `None` for any other text, which may name an **object without a file**. The text is cleaned as `resolve` cleans it. The table has `/tools/f.m`, `/bad-name.m`, `/@C/C.m`, `/+a/+b/g.m`, `/tools/private/p.m` and `/Contents.m`, with a row for each folder:

| The text                                                                                          | Such as                                 | `instead`                                                                                                                                                                                                        | The reason                                                                                                                             |
| ------------------------------------------------------------------------------------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| a path of a file with a final `/`                                                                 | `/tools/f.m/`                           | `/tools/f.m`                                                                                                                                                                                                     | only the path of a folder ends in `/`                                                                                                  |
| a path of a class folder, with or without its `/`                                                 | `/@C/`, `/@C`                           | `/@C/C.m`                                                                                                                                                                                                        | a class folder is documented through its class; without a class file, `, and the project has no file of this one` and nothing to write |
| a path of a namespace folder that finds nothing                                                   | `/+a/+b`                                | `a.b`                                                                                                                                                                                                            | a namespace is written by its MATLAB name                                                                                              |
| a path of another folder without its `/`                                                          | `/tools`, `./tools`                     | `/tools/`                                                                                                                                                                                                        | a folder is written as a path that ends in `/`                                                                                         |
| no path, and with a `/` or the extension of a file type                                           | `tools/f.m`, `f.m`, `tools/f`, `tools/` | the path from the current folder (`./f.m`), else from the root (`/tools/f.m`), else every path that ends in the text; for a class folder (`@C/`) or a namespace folder (`+a/+b`) as above; none for `nosuch/f.m` | a MATLAB name holds no `/` and no file extension, and a path starts with `/`, `./` or `../`                                            |
| the stem of files that no MATLAB name finds from here: private, not **callable**, or read by name | `bad-name`, `p`, `Contents`             | the path of each                                                                                                                                                                                                 | MATLAB does not find such a file by its name from here                                                                                 |
| the name of a folder of the current folder or of the root                                         | `tools`                                 | `/tools/`; for a class folder or a namespace folder as above                                                                                                                                                     | as above                                                                                                                               |

- With `accepts` of folders only, as for `:mat:folder:`, the last row comes before the stems.
- A file with a final `/` is one that the path without it finds, as `resolve` finds it: also a member, `/C.m.run/`, and the file of a method, `/@C/run.m/`.
- A `+` folder that is no folder of a namespace, such as `/tools/private/+pkg/`, is another folder: `/tools/private/+pkg` gives its path, and never the name of a namespace elsewhere. The MATLAB name of its row decides; a folder without a row is none when it is directly in a private folder, or in a class folder.
- A path that names nothing and is none of the first four rows gives `None`: what a caller does with it is its own rule.
- A member after its file is kept: `tools/C.m.run` gives `/tools/C.m.run`.
- A **method file** counts among the stems only when its class does: a page names its method.
- For a role, a namespace's name is the hint only when it finds that namespace or its folder. Where it finds another object, or several folders, the hint is the path of the folder.
- A dotted name whose last part is such a stem (`pkg.bad-name`) is no near miss.

`near_folder` is for a folder argument, which is always a path. It always gives a `NearMiss`: with the folder that the text names without its `/`, from the current folder, else from the root; with the folders of the namespace of that name (`geom` gives `/+geom/`); else with every folder whose path ends in the text. `.` and `..` give `./` and `../`, and `..` at the root nothing. With `class_folders` false, class folders give the class of each that has one, and nothing when the table has no class of any.

## Invariants

- `resolve`, `advice`, `near_miss` and `near_folder` are pure: the same table, text and context give the same result, and neither reads a file, logs or raises for any text.
- The text of the reference of a row with a path, but a namespace object's, finds that row, or the member it parses as, from every current folder and with every namespace, when `accepts` allows the row. A row without a path is found by its MATLAB name.
- A path never finds an object by its MATLAB name, and a text that is no path never finds one by its path.
- A row that is `private` is found by its reference, by its MATLAB name from the folder that sees it, or as a member of the current class, and by nothing else.
- A `Found` without a member key never holds a row whose known object type is outside `accepts`. One with a member key holds a row only when `accepts` is `None` or holds an object type that is a member. `NotFound.other` is `None` when `accepts` is `None`.
- `Ambiguous.candidates` has at least two members, no two with one reference, sorted by reference text. All come from one step.
- A step with a candidate ends the lookup: an ambiguous name in the current folder is not settled by a later step.
- `current_folder=None` and `current_folder=ROOT` differ for a MATLAB name: only the second sees the private folder of the root (CH-NAMES-05).
- Comparison is exact: letter case counts. The text is put in NFC; references and MATLAB names are NFC as their makers give them.
- Nothing here is recursive; a member key is not looked into.

## Errors and warnings

Both errors are faults of the caller, not of a project:

| Condition                                                                                                                 | Type         | Message                                                    |
| ------------------------------------------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------------- |
| two rows of a `NameTable` have equal references                                                                           | `ValueError` | `Two rows of a name table have the reference <reference>.` |
| `Context.current_folder` is no folder and not the root, or `current_class` is neither a file nor an object without a file | `ValueError` | names the field and the value                              |

The module returns no warning. It words one, which the caller reports as `mat.ambiguous` with the page and line of the text:

`'<text>' matches several objects: <references>; <hint>`

`<text>` is quoted as Python's `repr` does; `<references>` are the candidates' references, joined by `, `. The hint must not name what the user already wrote or did (E2E-F7 and CHF-16, ready). It is the first row of this table that holds:

| Candidates                                               | Hint                                                                                                                  |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| not all folders                                          | `use a path reference`                                                                                                |
| all folders, and `role` is the role of `model.NAMESPACE` | `use a path reference for one folder, or document the namespace with mat:namespace or mat:autonamespace`              |
| all folders, no role or another, and `namespace_listed`  | `use a path reference for one folder, or :mat:namespace: for the whole namespace`                                     |
| all folders                                              | `use a path reference for one folder, or mat:namespace, mat:autonamespace or :mat:namespace: for the whole namespace` |

The role of `model.NAMESPACE` decides before `namespace_listed`, and `role=None` (a directive or help text) with `namespace_listed` gets the third hint: mat:namespace is already on a page. The texts for a near miss are `NearMiss.message`'s; every other text for a name that finds nothing is the caller's.

## Scenarios

| Scenario                                 | What it shows of this module                                                                                                                                                                                                                                              | Status                                                                                                                                                                               |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CH-REFS-01                               | Every role by MATLAB name and by path reference; a role with no object type of its own (`const`, `enum`).                                                                                                                                                                 | Changes with CHF-12 (ready): a target of another object type is `NotFound.other`, which the domain links with the target's own link text.                                            |
| CH-REFS-02                               | The steps of a MATLAB name: names from a plain folder with its private folder, nothing from a namespace folder but a path, names in a namespace, and members of the current class. A leading dot that is not `./` or `../` is an error with advice, which `domain` gives. | As pinned.                                                                                                                                                                           |
| CH-REFS-03                               | Two files of one MATLAB name are `Ambiguous`; the advice.                                                                                                                                                                                                                 | As pinned.                                                                                                                                                                           |
| CH-REFS-04                               | A namespace of two folders: the folders are ambiguous; a namespace object is found before them.                                                                                                                                                                           | Changes with E2E-F7 and CHF-16 (ready): the two new hints, for the role of `model.NAMESPACE` and for `namespace_listed`.                                                             |
| CH-REFS-05                               | A name no row has is `NotFound()`.                                                                                                                                                                                                                                        | As pinned.                                                                                                                                                                           |
| CH-REFS-06                               | The same order on an inventory; a wrong role is not found; `/util/` finds the folder and `util` nothing.                                                                                                                                                                  | As pinned.                                                                                                                                                                           |
| CH-REFS-07                               | Folders of a namespace name in an inventory.                                                                                                                                                                                                                              | Changes with G4-u (ready): `/z/@C/+p/` has no MATLAB name, so two folders are listed.                                                                                                |
| CH-NAMES-05                              | A file of `private/` is seen from its folder, also from the root as current folder; one of `/@EdgeBox/private/` is not seen from the root.                                                                                                                                | As pinned.                                                                                                                                                                           |
| CH-NAMES-07                              | Paths in roles: files, folders, members, from the root and from a current folder, and a path without `.m`.                                                                                                                                                                | As pinned.                                                                                                                                                                           |
| CH-NSPACE-02, CH-NSPACE-04, CH-NSPACE-08 | Names of a namespace in two folders, the name of a namespace given where a folder is wanted, and short names after `mat:namespace` and `mat:currentfolder`.                                                                                                               | As pinned.                                                                                                                                                                           |
| CH-FTYPE-01, CH-FTYPE-04                 | A role and a directive of one object type given a file of another.                                                                                                                                                                                                        | Changes with CHF-12 and FT1-R8 (ready): the file is `NotFound.other`; the role links it, the directive warns.                                                                        |
| CH-FTYPE-03                              | `thing.m` and `thing.mlapp`.                                                                                                                                                                                                                                              | Changes with FT1-R8 (ready): `mat:autofunction:: thing` finds the function and `mat:autoapplication:: thing` the app. `:mat:obj:` stays ambiguous and `/twin/thing` stays not found. |
| CH-FTYPE-06                              | `pkg.App` and `App`, by name, by path and in a namespace.                                                                                                                                                                                                                 | As pinned.                                                                                                                                                                           |
| CH-ANCHORS-06                            | A public and a private `g.m` seen from one folder; names in the help text of a private file.                                                                                                                                                                              | Changes with CHF-20 and E2E-F1 (ready): from `/c/private/` the name `g` is the private file; from `/c/` it is `Ambiguous`, which the caller always reports.                          |
| CH-ANCHORS-08                            | The text `/Odd.m.m`.                                                                                                                                                                                                                                                      | Stays (CHF-19), an accepted cost: the text finds the method `m` of `/Odd.m` and never the file `/Odd.m.m`, which MATLAB cannot call. Its `mat.not_callable` is the only warning.     |

No scenario has a member separator other than `.`, a row without an object type next to a file of the same name, or a current folder together with a namespace. Unit tests cover them on small tables made in the test, with the made-up file type of the test suite, and run one list of texts against a project table and a page table of the same project. For names with white space the list holds `/ leading space/test.m`, `/two  spaces/test.m`, the same with U+00A0 for its space, `/leading space/test.m`, `/two spaces/test.m`, `/say "hi".m` and `/old (copy)/f.m`, each finding its own row.
