# `resolution`

## Purpose

The lookup order of ADR 0004, written once: which **object** a text means that stands in a role, in the argument of a directive, in **help text** or in the base list of a class. A caller gives a table of names, the text and where the text stands, and gets one object, several, or none.

It hides the order of the steps, which names a **current folder** sees, how a name is split into a **MATLAB name** and a member key, how the **object types** a caller accepts narrow the candidates, and the words of the advice for an **ambiguous name**. It is pure: no Sphinx, no file access, no state.

## Layer and imports

Layer 5.

- Imports: `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`, `unicodedata`).
- Imports no Sphinx and no docutils, and names no file type and no extension.
- Called by: `index` (makes the table of the project in `names`, calls `resolve` in `find_file`), `page_records` (makes the table of the objects the pages describe), `domain` (roles), `documenters` (the argument of an auto directive), `help_text` ("See also" and auto-link) and `external` (makes one table for each inventory).
- Calls at run time: `naming.parse_reference`, `naming.resolve_relative`, `naming.placement`, `naming.visible_from`, `naming.is_member_key` and `naming.read_quoted`.

## Public interface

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

- `reference`: the row's **path reference**. `matlab_name`: its MATLAB name, or `None` for a row that is found by its reference only. A folder's row has the MATLAB name of the **namespace** it is a folder of, or `None`.
- `object_type`: `None` when the type is not known: a file without a **classification**, or an object type of another project that this project does not have.
- `member_separator`: not empty when the row's **members** are not rows themselves, so a lookup may go on into the row. It is the separator of the row's file type. Empty when the members are rows of their own, or when there are none.
- `private`: `naming.placement(reference).private`. `is_folder`: the reference is the project root or a folder.

The signed-off outline lists "private or not" as a field. It is a property, because it follows from the reference and so cannot disagree with it.

```python
class NameTable:
    def __init__(self, entries: Iterable[Entry], syntax: ReferenceSyntax) -> None: ...
    @property
    def syntax(self) -> ReferenceSyntax: ...
    def __iter__(self) -> Iterator[Entry]: ...
    def __len__(self) -> int: ...
    def by_reference(self, reference: PathReference) -> Entry | None: ...
    def by_text(self, text: str) -> tuple[Entry, ...]: ...
    def named(self, matlab_name: str) -> tuple[Entry, ...]: ...
```

The rows a lookup searches, in the order given, with the reference syntax of the project's file types. It is made once and never changed. `by_text` gives the rows whose reference has that text and `named` the rows with that MATLAB name, both in table order.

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

The object types a role may find: those whose `role` is this name. `ANY_ROLE` gives `None`, which accepts everything. A role that no object type has (`const`, `enum`) gives the empty set.

```python
@dataclass(frozen=True, kw_only=True)
class Context:
    current_folder: PathReference | None = None
    namespace: str | None = None
    current_class: PathReference | None = None
    role: str | None = None
    accepts: frozenset[ObjectType] | None = None
    by_suffix: bool = False
```

- `current_folder`: the current folder, the project root included. `None` means there is none, which is not the root: no step that needs it runs.
- `namespace`: the MATLAB name of the namespace that `mat:namespace` made current.
- `current_class`: the file of the class whose content the text stands in.
- `role`: the role that was written, or `None` for a directive and for help text. `resolve` copies it into an `Ambiguous`; only `advice` reads it.
- `accepts`: the object types the lookup may return. `None` accepts every row.
- `by_suffix`: the role's text started with a dot (`.area`). The caller gives the text without the dot.

`current_class` and `by_suffix` are not in the signed-off outline. Both change what a text finds (CH-REFS-02), so they belong to the one rule.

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

- `Found`: one object. `member` is the member key when the object is a member of the row and no row itself; `reference` is then the member's reference, made with the row's separator.
- `Ambiguous`: two or more objects, sorted by the text of their references. `text` is the text after cleaning (below: stripped, in NFC, one `()` removed), with the leading `.` of a suffix lookup (`by_suffix`) put back, so the advice shows what the user wrote: `.area()` gives `'.area' matches several objects…`. `matlab_name` is the name they share, which the **chooser page** has; `None` for objects found by suffix. `namespace_listed`: every candidate is a folder and the table has a namespace object of their name.
- `NotFound`: nothing that `accepts` allows. `other` is what the same lookup finds with `accepts=None`; `None` when that finds nothing too or `accepts` was `None`.

```python
def resolve(
    table: NameTable, text: str, context: Context
) -> Found | Ambiguous | NotFound: ...
def advice(ambiguous: Ambiguous) -> str: ...
```

`advice` gives the message of the `mat.ambiguous` warning (below). `resolve` follows.

### The lookup order

The text is stripped of white space at both ends. When it then starts with `"`, it is a **quoted reference**: `naming.read_quoted` gives the name, which is taken exactly as written between the quotes, and the text after the closing quote must be empty or `()`; otherwise, and when `read_quoted` gives `None`, the result is `NotFound()`. Any other text loses one `()` at its end. Then the text is put in Unicode NFC. An empty text is `NotFound()`. A quoted reference goes through the same steps; since no MATLAB name holds white space, it finds a path. The steps run in this order, and the first step that has a candidate decides: one candidate is `Found`, more are `Ambiguous`.

1. **A path reference from the project root.** The row for `naming.resolve_relative(text, ROOT)`.
2. **Where the text stands.** Each part runs only when the context has what it needs.
   1. The row that is the member of `current_class` with the text as its key. A table whose members are no rows has none.
   2. The row for `naming.resolve_relative(text, current_folder)`.
   3. The MATLAB name `<namespace>.<text>`, among the rows that are not private.
   4. The MATLAB name `text`, among the files, and members of files, that the current folder sees: those with `naming.visible_from(reference) == current_folder`, which includes the files of its private folder, and, when the current folder is itself a **private folder**, the files directly in it (CHF-20, ready). A folder or a namespace object is not seen: from the root, `p` is the file `private/p.m` and not the namespace object `+p`.
3. **A MATLAB name.** The name `text` among the rows that are not private and are no folders; when there is none, among the folders that are not private.
4. **A folder path.** For a text that does not end in `/`: the row for the text with `/` added, read from the root as in step 1, then from the current folder as in step 2.2.
5. **A suffix,** only with `by_suffix` (goes with CHF-71, ready, in PR 4): the rows whose MATLAB name ends in `.` and the text, with no private rows and no folders.

"The row for" a reference text is the first of these that exists:

1. the row whose reference is `naming.parse_reference(text, table.syntax)`;
2. when that is a member reference, the row of its file, if that row's `member_separator` is the reference's separator: `Found(row, member=key)`;
3. the first row of `by_text(text)`. This finds a reference that was not made by parsing: a hand-written object without a file (`tools/written`), or the file `Odd.m.m` when no `Odd.m` is in the table.

"The MATLAB name" in the steps 2.3, 2.4 and 3 is every row with that name. When no row of the step has it, the name is split. The rows of the step are those its own filters leave (not private, seen from the current folder), before `accepts` narrows them: a name that a row of the step has is never split, also when `accepts` rejects that row, so with a class `pkg.m` and a function `+pkg/f.m`, `pkg.f` for a method role is `NotFound(other=+pkg/f.m)`, not the member `f` of `pkg.m`. The split: each row of the step with a `member_separator` whose MATLAB name, followed by that separator and at least one more character, starts the name gives `Found(row, member=<the rest>)` when the rest is a member key that `PathReference.with_member` takes, and the candidates with the longest MATLAB name count. Folders take part only in step 3, after everything else of that name, the members it splits into included: so a namespace object is found before its folders.

**`accepts`.** In every step a row whose object type is known and not in `accepts` is no candidate, so two files of one name and two object types are not ambiguous for a caller that accepts one of them. A row without an object type is a candidate only with `accepts=None`. A candidate with a member key is one when `accepts` is `None` or holds an object type that is a member (`ObjectType.member`): the table does not know a member's object type, and the caller checks it when it has the parsed object. So `:mat:class:`f.m`` does not find a member `m` of the function `f`, on the project's table as on the pages' table. `resolve` does not know which members a file has. A parsed reference whose row, or whose file's row with its separator, exists ends "the row for" even when `accepts` rejects it, and the third way (`by_text`) is not tried: this keeps the text `Odd.m.m` off the file `Odd.m.m` (CHF-19). The later steps still run, so `f.m` for a method role finds the member `m` of `f.m` by the split of step 3 on the project's table; the caller checks the member.

**Strict and lenient.** `resolve` is strict: `Found` and `Ambiguous` hold only what `accepts` allows. When that is nothing it runs the steps once more with `accepts=None` and returns `NotFound(other=...)`. The caller decides what `other` is worth:

| Caller                           | What it does with `other`                                                                                   |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `domain`, a role                 | links it, and writes the link text by the target's object type (CHF-12, ready); warns for an `Ambiguous`    |
| `documenters`, an auto directive | does not document it as the directive's type; warns that the file is of another object type (FT1-R8, ready) |
| `external`                       | ignores it: a wrong role to another project is not found                                                    |
| `index.find_file`                | ignores it: a base class must be a class                                                                    |

A path written without its extension is not found: `alpha/f` is no reference and no MATLAB name. The signed-off outline says it matches every file type's extension; `big-update` does that only for the names of a `:members:` option of a folder listing, which is `folder_documenters`' rule, and CH-NAMES-07 and CH-FTYPE-03 pin "not found" for roles and auto directives.

On `big-update` the order was written three times. Roles tried the role's object types and then any; auto directives took any file and never narrowed by type; the lookup in an inventory narrowed by type only, had no folder-path step (CHF-13) and made a folder's namespace name by a rule of its own (G4-u). Here they are one rule on three tables.

## Invariants

- `resolve` and `advice` are pure: the same table, text and context give the same result, and neither reads a file, logs or raises for any text.
- A text that is the text of a row's reference finds that row, or the member it parses as, from every current folder and with every namespace, when `accepts` allows the row. So does `naming.quote` of it, also when the reference has white space that the plain text loses (`naming` says which).
- A row that is `private` is found by its reference, by its MATLAB name from the folder that sees it, or as a member of the current class, and by nothing else.
- A `Found` without a member key never holds a row whose known object type is outside `accepts`; one with a member key only when `accepts` is `None` or holds an object type that is a member. `NotFound.other` is `None` when `accepts` is `None`.
- `Ambiguous.candidates` has at least two members, no two with one reference, sorted by reference text. All come from one step.
- A step with a candidate ends the lookup: an ambiguous name in the current folder is not settled by a later step.
- `current_folder=None` and `current_folder=ROOT` differ: only the second sees the private folder of the root (CH-NAMES-05).
- Comparison is exact: letter case counts. The text is put in NFC; references and MATLAB names are NFC as their makers give them.
- Nothing here is recursive; a member key is not looked into.

## Errors and warnings

| Condition                                                                             | Type         | Message                                                    |
| ------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------------------- |
| two rows of a `NameTable` have equal references                                       | `ValueError` | `Two rows of a name table have the reference <reference>.` |
| `Context.current_folder` is no folder and not the root, or `current_class` is no file | `ValueError` | names the field and the value                              |

Both are faults of the caller, not of a project.

The module returns no warning. It words one, which the caller reports as `mat.ambiguous` with the page and line of the text:

`'<text>' matches several objects: <references>; <hint>`

`<text>` is quoted as Python's `repr` does; `<references>` are the candidates' references, joined by `, `.

| Candidates                                               | Hint                                                                                                                  |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| not all folders                                          | `use a path reference`                                                                                                |
| all folders                                              | `use a path reference for one folder, or mat:namespace, mat:autonamespace or :mat:namespace: for the whole namespace` |
| all folders, and `role` is the role of `model.NAMESPACE` | `use a path reference for one folder, or document the namespace with mat:namespace or mat:autonamespace`              |
| all folders, no role or another, and `namespace_listed`  | `use a path reference for one folder, or :mat:namespace: for the whole namespace`                                     |

The role of `model.NAMESPACE` decides before `namespace_listed`, and `role=None` (a directive or help text) with `namespace_listed` gets the last hint: mat:namespace is already on a page. The first two are `big-update`'s. The last two are new: E2E-F7 and CHF-16 (ready) say the advice must not name what the user already wrote or did. The texts for a name that finds nothing are the callers'.

## Scenarios

| Scenario                                 | What it shows of this module                                                                                                                                                    | Status                                                                                                                                                                              |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-01                               | Every role by MATLAB name and by path reference; a role with no object type of its own (`const`, `enum`).                                                                       | Changes with CHF-12 (ready): a target of another object type is `NotFound.other`, which the domain links with the target's own link text.                                           |
| CH-REFS-02                               | Step 2: names from a plain folder with its private folder, nothing from a namespace folder but a path, names in a namespace, the suffix step, and members of the current class. | Changes with CHF-71 (ready): a leading dot that is not `./` or `../` is an error with advice, so the suffix form goes.                                                              |
| CH-REFS-03                               | Two files of one MATLAB name are `Ambiguous`; the advice.                                                                                                                       | As pinned.                                                                                                                                                                          |
| CH-REFS-04                               | A namespace of two folders: the folders are ambiguous; a namespace object is found before them.                                                                                 | Changes with E2E-F7 and CHF-16 (ready): the two new hints.                                                                                                                          |
| CH-REFS-05                               | A name no row has is `NotFound()`.                                                                                                                                              | As pinned.                                                                                                                                                                          |
| CH-REFS-06                               | The same order on an inventory; a wrong role is not found.                                                                                                                      | Changes with CHF-13 (ready): `util` finds the folder `util/` by step 4.                                                                                                             |
| CH-REFS-07                               | Folders of a namespace name in an inventory.                                                                                                                                    | Changes with G4-u (ready): `z/@C/+p/` has no MATLAB name, so two folders are listed.                                                                                                |
| CH-NAMES-05                              | A file of `private/` is seen from its folder, also from the root as current folder; one of `@EdgeBox/private/` is not seen from the root.                                       | As pinned.                                                                                                                                                                          |
| CH-NAMES-07                              | Path references in roles: files, folders, members, from a current folder, and a path without `.m`.                                                                              | Changes with CHF-09 (ready): `./alpha/f.m` and `../beta/f.m` are found. `alpha/f` stays not found.                                                                                  |
| CH-NSPACE-02, CH-NSPACE-04, CH-NSPACE-08 | Names of a namespace in two folders, the name of a namespace given where a folder is wanted, and short names after `mat:namespace` and `mat:currentfolder`.                     | As pinned.                                                                                                                                                                          |
| CH-FTYPE-01, CH-FTYPE-04                 | A role and a directive of one object type given a file of another.                                                                                                              | Changes with CHF-12 and FT1-R8 (ready): the file is `NotFound.other`; the role links it, the directive warns.                                                                       |
| CH-FTYPE-03                              | `thing.m` and `thing.mlapp`.                                                                                                                                                    | Changes with FT1-R8 (ready): `mat:autofunction:: thing` finds the function and `mat:autoapplication:: thing` the app. `:mat:obj:` stays ambiguous and `twin/thing` stays not found. |
| CH-FTYPE-06                              | `pkg.App` and `App`, by name, by path and in a namespace.                                                                                                                       | As pinned.                                                                                                                                                                          |
| CH-ANCHORS-06                            | A public and a private `g.m` seen from one folder; names in the help text of a private file.                                                                                    | Changes with CHF-20 and E2E-F1 (ready): from `c/private/` the name `g` is the private file; from `c/` it is `Ambiguous`, which the caller always reports.                           |
| CH-ANCHORS-08                            | The text `Odd.m.m`.                                                                                                                                                             | Open (CHF-19): pinned behaviour is that the text finds the method `m` of `Odd.m` and never the file `Odd.m.m`; recommendation is to keep that and let `index` warn about the file.  |

No scenario has a member separator other than `.`, an ambiguous suffix, a row without an object type next to a file of the same name, or a current folder together with a namespace. Unit tests cover them on small tables made in the test, with the made-up file type of the test suite, and run one list of texts against a project table and a page table of the same project. For quoted references (finding 5 of the agent review of #380) the list holds `" leading space/test.m"`, `"two  spaces/test.m"` and `two spaces/test.m` in quotes with U+00A0 for its space, beside `leading space/test.m` and `two spaces/test.m`, each finding its own row, `"say ""hi"".m"`, a quoted text followed by `()`, and a quote that is not closed, which is `NotFound()`.
