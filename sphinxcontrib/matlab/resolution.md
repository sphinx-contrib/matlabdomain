# `resolution`

## Purpose

Decides which **object** a text means. The text stands in a role, in the argument of a directive, in **help text** or after `<` in a `classdef` line. The caller gives a table of names, the text and where the text stands, and gets back one object or none. Where files share a name, MATLAB's **search path** chooses one. It is the lookup order of ADR 0006, written once, and it searches the project's files and another project's inventory alike.

It hides the order of the steps, which files a **current folder** has, which of two files of one name comes first, how a name is split into a **MATLAB name** and a member key, which files the chosen one **shadows**, which **off-path files** have a name, when a MATLAB name stands for a path, and what a text that finds nothing almost names. It is pure: no Sphinx, no file access, no state.

## Layer and imports

Layer 5.

- Imports: `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`, `functools`, `itertools`, `typing`, `unicodedata`).
- Imports no Sphinx and no docutils, and names no file type and no extension.
- Called by: `index` (makes the table of the project in `names`), `objects` (`find_file`, for the superclasses, and `MemberKeys`), `page_records` (makes the table of the objects the pages describe), `domain` (roles, and the argument of every directive), `documenters`, `class_documenters` and `help_text` ("See also" and auto-link), `external` (makes one table for each inventory), `apidoc.pages` (`name_first`, for the directives it writes) and `quickstart.detect` (`folder_order`).
- Calls at run time: `naming.is_path`, `naming.parse_reference`, `naming.resolve_relative`, `naming.placement`, `naming.bringing_folder` and `naming.is_member_key`.

## Public interface

A caller makes a `NameTable` once and calls `resolve(table, text, context, members)` for each text. The `Context` says where the text stands and which object types the caller takes. `resolve` returns `Found` for the object when the caller takes its type. Otherwise it returns `NotFound`, whose `other` is the object that the text means and the caller does not take, and whose `lacking` is the member that the text names of a file that does not have it. `find_file` finds the file of a superclass. `shadowed`, `off_path` and `off_path_class` give what the two warnings about the search path name. `near_miss` and `near_folder` say what a text that finds nothing almost names, and word that. No function reads a file, logs or raises for any text.

### The table

```python
@dataclass(frozen=True)
class Entry:
    reference: PathReference
    matlab_name: str | None
    object_type: ObjectType | None
    member_separator: str = ""
    precedence: int = 0
    by_hand: bool = False

    @property
    def folder(self) -> PathReference: ...
    @property
    def private(self) -> bool: ...
    @property
    def is_folder(self) -> bool: ...
```

One row of a name table: something a lookup can find.

- `reference`: the row's **path reference**.
- `matlab_name`: its MATLAB name, or `None` for a row that is found by its reference only. A folder's row has the MATLAB name of the **namespace** it is a folder of, or `None`; a name finds the **namespace object**, not the folder.
- `object_type`: `None` when the type is not known: a file without a **classification**, or an object type of another project that this project does not have.
- `member_separator`: the separator of the row's file type when the row's **members** are not rows themselves, so a lookup may go on into the row. Empty when the members are rows of their own, or when there are none.
- `precedence`: `FileType.precedence` of the row's file type. Of two files of one MATLAB name in one folder, the higher one comes first.
- `by_hand`: no file of the project is behind the row: an **object without a file**, or one that a page describes with the reference of a file that the project does not have. Its name is found after every other.
- `folder`: `naming.bringing_folder(reference)`, the plain folder that brings the row, which the search path lists or not.
- `private`: whether the row lies in the private folder of the folder that brings it. A plain folder below a private folder is an ordinary folder when a list names it, so `/private/x/f.m` is not private (`matlab-checks-19.md`, section 3b).
- `is_folder`: the reference is the project root or a folder.

```python
class NameTable:
    def __init__(
        self,
        entries: Iterable[Entry],
        syntax: ReferenceSyntax,
        methods: Mapping[PathReference, PathReference] | None = None,
        search_path: Sequence[PathReference] | None = None,
        beside: Mapping[PathReference, PathReference] | None = None,
    ) -> None: ...
    @property
    def syntax(self) -> ReferenceSyntax: ...
    def __iter__(self) -> Iterator[Entry]: ...
    def __len__(self) -> int: ...
    def by_reference(self, reference: PathReference) -> Entry | None: ...
    def meant(self, reference: PathReference) -> PathReference: ...
    def method_beside(self, reference: PathReference) -> PathReference | None: ...
    def as_member(self, reference: PathReference) -> PathReference: ...
    def by_text(self, text: str) -> tuple[Entry, ...]: ...
    def named(self, matlab_name: str) -> tuple[Entry, ...]: ...
    def folded(self, matlab_name: str) -> tuple[Entry, ...]: ...
    def place(self, entry: Entry, context: Context) -> tuple[int, int] | None: ...
    def ending(self, name: str) -> tuple[Entry, ...]: ...
```

The rows a lookup searches, in the order given, with the reference syntax of the project's file types. It is made once and never changed. `by_text` gives the rows whose reference has that text, and `named` the rows with that MATLAB name, both in table order; `folded` gives those with that MATLAB name in any letter case. `ending` gives the rows of files with that name or stem and of folders with that name, worked out at the first call. `methods` has, for each **method file**, the reference of its method, a member of the class's file; `meant` gives that method for the path of a method file, and any other reference as it is. A table of another project's inventory has none.

`beside` has the method file beside each property of its name (`index.ProjectIndex.beside_properties`): MATLAB has both members, and such a method keeps the reference of its file, `/@C/area.m`, which `meant` leaves as it is. `method_beside` gives the method file of such a property. `as_member` gives the class's file and the key in one reference, `/@C/C.m.area`, for the path of any method file; for such a method that is the reference of the property.

`search_path` has the folders of the search path in their order. `None` is for a table whose names are chosen already: there every file with a MATLAB name is found by it. `place` says where a name finds a row, and the smallest place comes first: the current folder, then `top`, the search path and `bottom`, each in its order. It is `None` for a row that none of these folders brings, and for one of a private folder.

The same `resolve` works on three tables:

| Table                          | Made by        | Rows                                                           | `member_separator` | `search_path`       |
| ------------------------------ | -------------- | -------------------------------------------------------------- | ------------------ | ------------------- |
| the project                    | `index`        | every file, every folder and every **namespace object**        | the file type's    | that of the project |
| the objects the pages describe | `page_records` | every described object, members and namespace objects included | empty              | `None`              |
| another project's inventory    | `external`     | every `mat` item of the inventory                              | empty              | `None`              |

`domain` adds the `by_hand` rows of the pages to the table of the project for the roles.

### What a lookup is given

```python
ANY_ROLE = "obj"


def role_accepts(
    role: str, object_types: Iterable[ObjectType]
) -> frozenset[ObjectType] | None: ...
```

`role_accepts` gives the object types a role may find: those whose `role` is this name. `ANY_ROLE` gives `None`, which accepts everything. `const` gives those whose `role` is that of `ATTRIBUTE`: a constant is a property, so beside a method of its name the role finds the property. Any other role that no object type has (`enum`) gives the empty set.

```python
def takes_property(accepts: frozenset[ObjectType] | None) -> bool: ...
def takes_no_member(accepts: frozenset[ObjectType] | None) -> bool: ...
def names_owner(text: str, syntax: ReferenceSyntax) -> bool: ...
```

`takes_property` says whether a caller with this `Context.accepts` finds the property by a name that a property and a method have: when it takes `ATTRIBUTE` and not `METHOD`. `takes_no_member` says whether it takes object types and none of a member, as the roles of classes and functions do; not a role that takes everything, and not `enum`, which has no object type and is for a class and its members. `names_owner` says whether a text can name a member with its owner: a path, or a name with a member separator of the syntax, such as `Tank.level`. A member key may have any other character, a colon too.

```python
@dataclass(frozen=True, kw_only=True)
class Context:
    current_folder: PathReference | None = None
    own_folder: PathReference | None = None
    top: tuple[PathReference, ...] = ()
    bottom: tuple[PathReference, ...] = ()
    namespace: str | None = None
    current_class: PathReference | None = None
    accepts: frozenset[ObjectType] | None = None
    no_member: bool = False

    @property
    def folder(self) -> PathReference | None: ...
    @property
    def searched_folder(self) -> PathReference | None: ...
```

- `current_folder`: the current folder, the project root included. `None` means there is none, which is not the root: the step that needs one does not run. For the text of a file it is only what `index.text_context` gives: the current folder of its entry in the changes, or the folder of an off-path file.
- `own_folder`: for the text of a file, the file's own folder. `None` on a page, where the current folder takes its place.
- `top`, `bottom`: the folders that the code of the file puts before and after the search path.
- `namespace`: the MATLAB name of the namespace of the file, or of the one that `mat:namespace` made current.
- `current_class`: the file of the class whose content the text stands in, or the class itself when it is an object without a file.
- `folder`: the folder that `./` and `../` are read from, and beside which the private folder is searched. `None` stands for the root.
- `searched_folder`: the plain folder whose files the current folder has. For a `+` or `@` folder it is the plain folder above its run. It is `None` for a private folder, which has only the files in it.
- `accepts`: the object types the caller takes. `None` takes every row. They do not choose between objects, with one exception: `model.NAMESPACE` alone finds the namespace object of a name first.
- `no_member`: the caller finds no member, as a name alone in a role of classes does (`domain.md`, "Resolving"): step 8 passes by a `by_hand` row of a member, such as `.. mat:attribute:: Engine` in the content of `.. mat:class:: pkg`. The members themselves come from the caller.

There is no lookup by the end of a name: a role's text with a leading dot that does not start with `./` or `../` (`.area`, `.`, `..`) is an error that `domain` reports (CHF-71, ready). `domain` does not pass it here.

### The result

```python
@dataclass(frozen=True)
class Found:
    entry: Entry
    member: str | None = None

    by_name: bool = False
    placed: PathReference | None = None
    inherited: InheritedMember | None = None

    @property
    def reference(self) -> PathReference: ...


@dataclass(frozen=True)
class NotFound:
    other: Found | None = None
    lacking: Found | None = None


class InheritedMember(NamedTuple):
    declared: PathReference
    beside: bool = False


@dataclass(frozen=True)
class MemberKeys(Collection[str]):
    own: frozenset[str] = frozenset()
    properties: Mapping[str, InheritedMember] = {}
    others: Mapping[str, InheritedMember] = {}

    @cached_property
    def keys(self) -> frozenset[str]: ...

    def inherited(self, key: str, *, method: bool) -> InheritedMember | None: ...


Members = Callable[[PathReference], Collection[str] | None]


def member_found(
    table: NameTable,
    entry: Entry,
    key: str,
    known: Collection[str] | None,
    *,
    method: bool,
    by_name: bool = False,
) -> Found: ...
```

- `Found`: one object. `member` is the member key when the object is a member of the row and no row itself, and `entry` is then the row of the class, for an inherited member too. `by_name` says that a folder which is searched for names gave the file, and not a path, the current class or a private folder. `placed` is the path of the method file beside a property of its name (`/@C/area.m`), and `inherited` says where the class gets a member that it does not declare. `reference` is the member's reference: `placed` when it is set; for an inherited member that is `beside` another, the one in the class that declares it (`/Tank.m.level`); else the row's with the key, made with the row's separator (`/Boiler.m.drain`).
- `NotFound.other`: the object that the text means, of a type that `accepts` does not have. `None` when there is no object, or when `accepts` is `None`.
- `NotFound.lacking`: when there is no object, the member that the text names of a chosen file that does not have it.
- `Members`: gives the member keys of a file, or `None` when nobody knows them. `MemberKeys` also tell what a class inherits; the members of any other collection are taken to be the file's own.
- `MemberKeys`: `own` has the keys of the members that the class declares itself, `properties` has the inherited properties, and `others` the inherited members of any other type. A key can be in two of them, for a property and a method. `keys` has every member key. `inherited` gives where the member that a key names comes from, and `None` for one that the class declares itself: of a property and a method of the key the method with `method`, else the property. `objects.ObjectStore.member_keys` makes it.
- `InheritedMember`: `declared` is the path of the member in the class that declares it, `/Tank.m.drain`. `beside` says that another member has the path under the class: of a property and a method of one name the class's own has it, else the property.
- `member_found`: the member that a key names in the class of a row, whether or not the class has it: of a property and a method of one key the method when `method` is true, else the property. The lookup, a directive in the content of a class and the lists of a help text all ask here.

```python
def resolve(
    table: NameTable,
    text: str,
    context: Context,
    members: Members | None = None,
    *,
    fold: bool = False,
) -> Found | NotFound: ...
def find_file(table: NameTable, name: str, context: Context) -> Found | None: ...
def folder_order(entry: Entry) -> tuple[bool, int, str]: ...
def shadowed(table: NameTable, found: Found, context: Context) -> tuple[Entry, ...]: ...
def off_path(
    table: NameTable,
    text: str,
    context: Context,
    members: Members | None = None,
    *,
    fold: bool = False,
) -> OffPath | None: ...
def off_path_class(table: NameTable, name: str, context: Context) -> OffPath | None: ...


@dataclass(frozen=True)
class OffPath:
    found: tuple[Found, ...]
    end: str


def row_for(table: NameTable, path: str) -> Found | None: ...
def in_full(name: str, namespace: str) -> bool: ...
```

- `resolve` follows the lookup order below. Without `members`, or where it gives `None`, a file with a member separator is taken to have every member. With `fold` a MATLAB name is looked up without regard to letter case, through the same steps. Two names that differ in case in the folder that comes first choose nothing, and the lookup ends there with `NotFound()`: no member, no later step and no other reading of the text is tried.
- `find_file` finds the file of a **superclass**, which is a full MATLAB name: steps 4 to 7 only. It gives a file of any type, and no member and no namespace object.
- `folder_order` is the sort key of the files of one name in one folder: `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m`.
- `shadowed` gives the other files of the found file's MATLAB name in the folders that are searched, in their order. It is empty for a `Found` that is not `by_name`.
- `off_path` gives, for a name that `resolve` does not find, the files that have it, or the members of such files, where no searched folder brings them. No file of a private folder and no `by_hand` row is among them.
  - Each file is tried: `OffPath.found` has only those that the name finds with their folder added to the path, sorted by the text of their reference. `OffPath.end` is where to add the folder of the first one, the first of these that works: `bottom` and `top`, each after the folders it has, and `start of top`.
  - The readings of the text are taken in the order of the lookup: the name in the current namespace before the name alone, and the whole name before a member. One without a file that works leaves the next ones.
  - It is `None` when no reading has such a file: the current folder, for one, comes before `top`. It is `None` too for a path, and when two files that differ in case end the lookup. `fold` is as for `resolve`.
- `off_path_class` is `off_path` for a superclass that `find_file` does not find. Each off-path class of the full name is tried with `find_file`, so the namespace and the private folder play no part, and `end` is always `bottom`. A file that is no class is left out: MATLAB refuses it as a superclass.
- `row_for` is "the row for" a path, and `in_full` the comparison of step 2, both below.

### The lookup order

`resolve` cleans the text, then runs the steps in order. The first step that has a match decides, and it has one object. The order is that of MATLAB (`tests/matlab_runs/`: `matlab-checks-5.md`, `-6`, `-9`, `-10`, `-20` and `-22`).

The text is cleaned like this:

1. It is stripped of white space at both ends. White space inside it stays: it belongs to a name.
2. It loses one `()` at its end.
3. It is put in Unicode NFC.
4. An empty text is `NotFound()`.

A text that starts with `/`, `./` or `../` is a **path** (`naming.is_path`). It has one step: "the row for" `naming.resolve_relative(text, folder)`, where `folder` is `Context.folder`, or the project root when there is none. No other step runs, so a path that names nothing is `NotFound`, whatever has its last name as a MATLAB name. A member that `members` says the file does not have is `NotFound.lacking`. For a text that starts with `/` the folder plays no part.

Every other text is a **MATLAB name**. The steps:

1. **The current class.** The member of `current_class` with the text as its key, an inherited one too, so it comes before a function of the same name; its reference is made with the separator of the class's file type, or `.` for a class without a file. The class's own name is its constructor, but not for a caller whose `accepts` has `model.CLASS`: for it the name goes on to the class.
2. **The current namespace.** The MATLAB name `<namespace>.<text>`, through steps 4 to 7. When the text and the namespace have the same first part (`in_full`), the MATLAB name `text` comes before it, through steps 4 to 8: MATLAB code in the namespace `Cls` writes `Cls.f` and never `f`. So with a class `/Cls.m` beside `/+Cls/`, `Cls` is the class there and not a class `/+Cls/Cls.m`. A whole name that a file or its member has is never read as `<namespace>.<text>`.
3. **The private folder beside the text**: the `private/` of `Context.folder`, or that folder itself when it is a private folder.
4. **The current folder** (`searched_folder`).
5. **`top`**, in its order.
6. **The search path**, in its order.
7. **`bottom`**, in its order.
8. **The namespace object** of that name, wherever its folders are. After it comes a `by_hand` row of that name, but for a member with `no_member`.

With `accepts` of `model.NAMESPACE` alone, as for `:mat:namespace:`, the namespace object comes before all of them: `Cls` is the class, and nothing else could write the namespace.

A plain folder has no MATLAB name, so `alpha` finds nothing and `/alpha/` finds the folder.

**What a folder has.** Steps 4 to 7 search a folder for its own files and for those of its `+` and `@` folders, by MATLAB name. A row without a MATLAB name (not **callable**) and a private row are not among them.

**One file of several.** The first folder that has a file of the name gives it. In one folder the order is `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m`: a file before one of its class folder, then the higher `precedence`. The object types play no part.

**A file, then its member.** A file that has the whole name comes before every member, whichever folder each lies in. When no file has it, the name is split at each separator, the longest start first. The first start that is the MATLAB name of a file chooses that file, and the rest is the key of its member. When the file does not have the member, the lookup of this name through steps 4 to 7 ends there, and the member is what `NotFound.lacking` has. No file further down the path is tried. With `fold`, a start may be the name of two files that differ in case: the lookup ends with `NotFound()` when one of them has the member, and goes on as for one file without the member when none has it.

**A class and a namespace of one name**, `/Cls.m` beside `/+Cls/`, follow from these rules (`matlab-checks-20.md`, sections 1 and 2):

| The text                            | Finds                                                                                                              |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `Cls`                               | the class; the namespace object with `accepts` of `model.NAMESPACE` alone                                          |
| `Cls.f`                             | the function or class `f` of the namespace, also when the class has a member `f`; the member is written `/Cls.m.f` |
| `Cls.sub`, a member and a namespace | the member                                                                                                         |
| `Cls.sub.x`                         | what is in the inner namespace                                                                                     |

**A worked example.** The search path is `/`, `/tools/`, `/lib/`, and `/examples/` is off the path. The files are the class `/+geom/Circle.m` with the method `scale`, `/+geom/scale.m`, `/tools/scale.m`, `/lib/scale.m`, `/tools/private/fit.m`, `/examples/scale.m` and `/examples/demo.m`. On the project's table:

| Text                | Where                         | Result                                         | Why                                                          |
| ------------------- | ----------------------------- | ---------------------------------------------- | ------------------------------------------------------------ |
| `scale`             | in the content of `Circle`    | `Found`: `/+geom/Circle.m` with member `scale` | step 1                                                       |
| `scale`             | namespace `geom`              | `Found`: `/+geom/scale.m`                      | step 2 looks up `geom.scale`                                 |
| `scale`             | current folder `/lib/`        | `Found`: `/lib/scale.m`                        | step 4                                                       |
| `scale`             | help text of `/lib/scale.m`   | `Found`: `/tools/scale.m`                      | step 6: a file on the path has no current folder             |
| `scale`             | help text of an off-path file | `Found`: `/examples/scale.m`                   | step 4: its own folder is the current folder                 |
| `scale`             | anywhere else                 | `Found`: `/tools/scale.m`                      | step 6; `shadowed` gives `/lib/scale.m`                      |
| `fit`               | current folder `/tools/`      | `Found`: `/tools/private/fit.m`                | step 3                                                       |
| `fit`               | anywhere else                 | `NotFound()`                                   | no step looks into another private folder                    |
| `demo`              | anywhere else                 | `NotFound()`                                   | `off_path` gives `/examples/demo.m`                          |
| `geom`              | anywhere                      | `Found`: the namespace object `geom`           | step 8                                                       |
| `geom.Circle.scale` | anywhere                      | `Found`: `/+geom/Circle.m` with member `scale` | step 6: no file has the name, so it is split                 |
| `geom.Circle`       | `accepts` of the role `func`  | `NotFound(other=Found(/+geom/Circle.m))`       | the object is a class                                        |
| `./f.m`             | no folder                     | `NotFound()`                                   | read from the root, which has no `f.m`                       |
| `/lib/scale`        | anywhere                      | `NotFound()`                                   | a path names a file with its extension                       |
| `lib/scale.m`       | anywhere                      | `NotFound()`                                   | it does not start as a path does, and no row has such a name |

**"The row for" a path** is the first of these that exists:

1. the row whose reference is `table.meant(naming.parse_reference(path, table.syntax))`. So `/@C/run.m` and `/@C/C.m.run` name the same method. For a method file beside a property of its name it is the class's row with the key as `member` and the file as `placed`;
2. when that is a member reference, the row of its file, if that row's `member_separator` is the reference's separator: `Found(row, member=key)`. A path of a member that the class inherits, `/Boiler.m.drain`, finds it like one of its own. No path names the class that declares it;
3. the first row of `by_text(path)`. This finds a reference that was not made by parsing: a file of a file type that only the other project has, in the table of its inventory, or the file `/Odd.m.m` when no `/Odd.m` is in the table.

A path that parses as a namespace (`/+geom`) has no row: a **namespace object** is written by its MATLAB name only, and `/+geom/` is the folder. The text `/+geom` stays its identity: `objects.inv`, its anchor and its address have it.

**`accepts`.** The object types do not choose between objects. The steps find one object, and `accepts` decides whether it is `Found` or `NotFound.other`:

- A row whose object type is not in `accepts` is `other`. So with `/v1/thing.m` a class and `/v2/thing.m` a function, `thing` for the role `func` is `NotFound(other=/v1/thing.m)`.
- A row without an object type is `Found` only with `accepts=None`.
- For a caller that takes no members, such as a directive of classes, and a name alone, an inherited member that is `other` leaves the text to what it finds without the members that the class only inherits: in the text of `Car`, which inherits the property `Engine`, a directive that takes classes finds the class `Engine`. It is `other` when that finds nothing. When `Car` declares the property `Engine` itself, that one is `other`, also when `Car` inherits a method `Engine` too: for such a caller a class's own member hides the class as it does without a superclass. A name with its owner, such as `Boiler.level`, and a caller that takes members or nothing (`enum`) keep the member that the text finds. A role with a name alone finds no member at all (`domain.md`, "Resolving").
- A member key is `Found` when `accepts` is `None` or holds an object type that is a member (`ObjectType.member`). The table does not know a member's object type, so the caller checks it when it has the parsed object.
- Of a property and a method of one name in a class, a name or a key finds the method, as MATLAB's `help` does, whether the class declares or inherits them. It finds the property when `accepts` holds `ATTRIBUTE` and not `METHOD`: this one choice is by the object types, since the name means both. A function of the namespace with the same name comes before both. A path always finds the member that has it, whatever `accepts` holds: `/Boiler.m.level` is the class's own `level`, else the inherited property.
- A parsed reference whose row, or whose file's row with its separator, exists ends "the row for" even when `accepts` rejects it, and the third way (`by_text`) is not tried. This keeps the text `/Odd.m.m` off the file `/Odd.m.m` (CHF-19).

The caller decides what `other` is worth:

| Caller                           | What it does with `other`                                                                            |
| -------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `domain`, a role                 | links it, and writes the link text by the target's object type (CHF-12)                              |
| `documenters`, an auto directive | does not document it as the directive's type; warns that the file is of another object type (FT1-R8) |
| `external`                       | links it                                                                                             |

**A path without its extension** is not found: `/alpha/f` is no reference. CH-NAMES-07 pins "not found" for roles and auto directives. A name without its extension finds files in the `:members:` option of a folder listing, which is `folder_documenters`' rule.

### A MATLAB name first

```python
def name_first(
    table: NameTable, path: str, context: Context, members: Members | None = None
) -> str: ...
```

What a page or an advice text writes for the object of a path, `context` being where that text stands: its **MATLAB name** where the name finds the object, else `path` as it is. With `/tools/f.m` first on the search path, `/other/f.m` after it and `/tools/private/p.m`, the path `/tools/f.m` gives `f`, and `/other/f.m` and `/tools/private/p.m` stay.

- The name must find the object by the search path, from `Context()` with the `accepts` of `context`, and from `context` too. So a private file stays a path in the folder that sees it, and a file stays one where a private file or the current namespace has another object of its name.
- A member goes with its file: `/C.m.area` gives `C.area`.
- A folder, an object without a MATLAB name and a path that finds nothing stay as they are. So does a MATLAB name that finds nothing.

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

A **near miss** is a text that finds nothing and is almost the text of a row. A caller asks after `resolve` found nothing. `instead` is what to write in its place, from where the text stands; it is empty when the table has nothing close. Each text in it finds a row of the table, or a member of the file of one: the table does not say which members a file has, so the caller checks that (`domain.hint`). It has the paths of files; the caller puts the MATLAB name first, with `name_first`. `message` is `<text> finds nothing: <reason>`, and with an `instead` `; write <a> or <b>`.

`near_miss` gives the first of these that applies, and `None` for any other text, which may name an **object without a file**. The text is cleaned as `resolve` cleans it. The table has `/tools/f.m`, `/bad-name.m`, `/@C/C.m`, `/+a/+b/g.m`, `/tools/private/p.m` and `/Contents.m`, with a row for each folder:

| The text                                                                                                                           | Such as                                 | `instead`                                                                                                                                                                                                        | The reason                                                                                                                             |
| ---------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| a path of a file with a final `/`                                                                                                  | `/tools/f.m/`                           | `/tools/f.m`                                                                                                                                                                                                     | only the path of a folder ends in `/`                                                                                                  |
| a path of a class folder, with or without its `/`                                                                                  | `/@C/`, `/@C`                           | `/@C/C.m`                                                                                                                                                                                                        | a class folder is documented through its class; without a class file, `, and the project has no file of this one` and nothing to write |
| a path of a namespace folder that finds nothing                                                                                    | `/+a/+b`                                | `a.b`                                                                                                                                                                                                            | a namespace is written by its MATLAB name                                                                                              |
| a path of another folder without its `/`                                                                                           | `/tools`, `./tools`                     | `/tools/`                                                                                                                                                                                                        | a folder is written as a path that ends in `/`                                                                                         |
| no path, and with a `/` or the extension of a file type                                                                            | `tools/f.m`, `f.m`, `tools/f`, `tools/` | the path from the current folder (`./f.m`), else from the root (`/tools/f.m`), else every path that ends in the text; for a class folder (`@C/`) or a namespace folder (`+a/+b`) as above; none for `nosuch/f.m` | a MATLAB name holds no `/` and no file extension, and a path starts with `/`, `./` or `../`                                            |
| the MATLAB name or the stem of files that no name finds from here: private, off the search path, not **callable**, or read by name | `bad-name`, `p`, `Contents`             | the path of each                                                                                                                                                                                                 | MATLAB does not find such a file by its name from here                                                                                 |
| the name of a folder of the current folder or of the root                                                                          | `tools`                                 | `/tools/`; for a class folder or a namespace folder as above                                                                                                                                                     | as above                                                                                                                               |

- With `accepts` of folders only, as for `:mat:folder:`, the last row comes before the stems.
- A file with a final `/` is one that the path without it finds, as `resolve` finds it: also a member, `/C.m.run/`, and the file of a method, `/@C/run.m/`.
- A `+` folder that is no folder of a namespace, such as `/tools/private/+pkg/`, is another folder: `/tools/private/+pkg` gives its path, and never the name of a namespace elsewhere. The MATLAB name of its row decides; a folder without a row is none when it is directly in a private folder, or in a class folder.
- A path that names nothing and is none of the first four rows gives `None`: what a caller does with it is its own rule.
- A member after its file is kept: `tools/C.m.run` gives `/tools/C.m.run`.
- A **method file** counts among the stems only when its class does: a page names its method.
- A namespace's name is the hint only when it finds that namespace. Where it finds another object, such as a class of the same name, the hint is the path of the folder.
- A dotted name whose last part is such a stem (`pkg.bad-name`) is no near miss.

`near_folder` is for a folder argument, which is always a path. It always gives a `NearMiss`: with the folder that the text names without its `/`, from the current folder, else from the root; with the folders of the namespace of that name (`geom` gives `/+geom/`); else with every folder whose path ends in the text. `.` and `..` give `./` and `../`, and `..` at the root nothing. With `class_folders` false, class folders give the class of each that has one, and nothing when the table has no class of any.

## Invariants

- Every function is pure: the same table, text and context give the same result, and none reads a file, logs or raises for any text.
- The text of the reference of a row with a path, but a namespace object's, finds that row, or the member it parses as, from every folder and with every namespace, when `accepts` allows the row. A row without a path is found by its MATLAB name.
- A path never finds an object by its MATLAB name, and a text that is no path never finds one by its path.
- A row that is `private` is found by its reference, by its MATLAB name from the folder that has the private folder or from that folder itself, or as a member of the current class, and by nothing else.
- No name finds an off-path file, but from its own folder, or where an entry of the changes adds that folder.
- A `Found` without a member key never holds a row whose known object type is outside `accepts`. One with a member key holds a row only when `accepts` is `None` or holds an object type that is a member. `NotFound.other` is `None` when `accepts` is `None`.
- A step with a match ends the lookup, whatever the object types.
- `current_folder=None` and `current_folder=ROOT` differ for a MATLAB name: only the second has the private folder of the root (CH-NAMES-05).
- Comparison is exact: letter case counts, but with `fold`. The text is put in NFC; references and MATLAB names are NFC as their makers give them.
- Nothing here is recursive; a member key is not looked into.

## Errors and warnings

Both errors are faults of the caller, not of a project:

| Condition                                                                                                                                 | Type         | Message                                                    |
| ----------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------------- |
| two rows of a `NameTable` have equal references                                                                                           | `ValueError` | `Two rows of a name table have the reference <reference>.` |
| `Context.current_folder` or `own_folder` is no folder and not the root, or `current_class` is neither a file nor an object without a file | `ValueError` | names the field and the value                              |

The module returns no warning. `domain` words `mat.shadowed`, `mat.off_path` and `mat.undescribed` from what `shadowed`, `off_path` and `off_path_class` give. The texts for a near miss are `NearMiss.message`'s; every other text for a name that finds nothing is the caller's.

## Scenarios

| Scenario                                 | What it shows of this module                                                                                                                                                                                                                        | Status                                                                                                                                                                           |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-01                               | Every role by MATLAB name and by path reference; a role with no object type of its own (`const`, `enum`).                                                                                                                                           | A target of another object type is `NotFound.other`, which the domain links with the target's own link text (CHF-12).                                                            |
| CH-REFS-02                               | The steps of a MATLAB name: names from a plain folder with its private folder, from a namespace folder and in a namespace, and members of the current class. A leading dot that is not `./` or `../` is an error with advice, which `domain` gives. | As pinned.                                                                                                                                                                       |
| CH-REFS-03                               | Two files of one MATLAB name: the first on the search path is found.                                                                                                                                                                                | As pinned.                                                                                                                                                                       |
| CH-REFS-04                               | A namespace of two folders: the name finds the namespace object, never one of the folders.                                                                                                                                                          | As pinned; `domain` links the described folder when there is only one.                                                                                                           |
| CH-REFS-05                               | A name no row has is `NotFound()`.                                                                                                                                                                                                                  | As pinned.                                                                                                                                                                       |
| CH-REFS-06                               | The same order on an inventory; the object type of the role does not choose; `/util/` finds the folder and `util` nothing.                                                                                                                          | As pinned.                                                                                                                                                                       |
| CH-REFS-07                               | A namespace that no page describes, but its folders in an inventory: the name finds none of several folders. `/z/@C/+p/` has no MATLAB name (G4-u).                                                                                                 | As pinned.                                                                                                                                                                       |
| CH-REFS-08                               | A shared name in an inventory finds the one file that has it as its shown name.                                                                                                                                                                     | As pinned.                                                                                                                                                                       |
| CH-NAMES-05                              | A file of `private/` is seen from its folder, also from the root as current folder; one of `/@EdgeBox/private/` is not seen from the root.                                                                                                          | As pinned.                                                                                                                                                                       |
| CH-NAMES-07                              | Paths in roles: files, folders, members, from the root and from a current folder, and a path without `.m`.                                                                                                                                          | As pinned.                                                                                                                                                                       |
| CH-NSPACE-02, CH-NSPACE-04, CH-NSPACE-08 | A name that two folders of a namespace have, the name of a namespace given where a folder is wanted, and short names after `mat:namespace` and `mat:currentfolder`.                                                                                 | As pinned.                                                                                                                                                                       |
| CH-FTYPE-01, CH-FTYPE-04                 | A role and a directive of one object type given a file of another.                                                                                                                                                                                  | The file is `NotFound.other`; the role links it, the directive warns (CHF-12, FT1-R8).                                                                                           |
| CH-FTYPE-03                              | `thing.m` and `thing.mlapp` in one folder.                                                                                                                                                                                                          | `thing` is the app for every role and directive, by the precedence of the file types; `mat:autofunction:: thing` warns that it is an app. `/twin/thing` is not found.            |
| CH-FTYPE-06                              | `pkg.App` and `App`, by name, by path and in a namespace.                                                                                                                                                                                           | As pinned.                                                                                                                                                                       |
| CH-ANCHORS-05                            | Two files of one name: the role, `:any:` and "See also" find the first on the search path.                                                                                                                                                          | As pinned; with `matlab_warn_shadowed` (CH-ANCHORS-04) `shadowed` gives the other.                                                                                               |
| CH-ANCHORS-06                            | A public and a private `g.m` seen from one folder; names in the help text of a private file.                                                                                                                                                        | From `/c/` and from `/c/private/` the name `g` is the private file, from elsewhere the public one (CHF-20).                                                                      |
| CH-ANCHORS-08                            | The text `/Odd.m.m`.                                                                                                                                                                                                                                | Stays (CHF-19), an accepted cost: the text finds the method `m` of `/Odd.m` and never the file `/Odd.m.m`, which MATLAB cannot call. Its `mat.not_callable` is the only warning. |

No scenario has a member separator other than `.`, a row without an object type next to a file of the same name, or an entry of the changes together with a namespace. Unit tests cover them on small tables made in the test, with the made-up file type of the test suite, and run one list of texts against a project table and an inventory table of the same project. `tests/test_search_path.py` builds a project for each row of the worked example, for the class and the namespace of one name, and for each warning. For names with white space the list holds `/ leading space/test.m`, `/two  spaces/test.m`, the same with U+00A0 for its space, `/leading space/test.m`, `/two spaces/test.m`, `/say "hi".m` and `/old (copy)/f.m`, each finding its own row.
