# `external`

## Purpose

`external` links a `mat` reference to an object of another project when no **described object** of this project answers it. It looks the text up in the inventories that `sphinx.ext.intersphinx` loaded, by the same lookup order as in the project: `resolution.resolve`, on one name table for each inventory. The link goes to the other project's object. Within one project a name finds one object, the one that the project's own **search path** chose. A name that objects of several projects have warns `mat.ambiguous`.

It also keeps a build with `-n` quiet about two kinds of names that nothing resolved: names that match `matlab_external_names`, such as `handle`, and types written in a field. And it gives `mat.off_path` for a role in help text that no project answers and whose name an **off-path file** has.

It hides what an inventory holds, how its items become rows, and the forms that name one inventory.

## Layer and imports

Layer 13.

- Imports: `domain`, `resolution`, `reporting`, `model`, `naming`; also `sphinx.ext.intersphinx`.
- Of intersphinx it uses `InventoryAdapter(env).named_inventory`: each inventory by the name it has in `intersphinx_mapping`. It uses no address but as the inventory gives it. Of Sphinx it uses `SphinxPostTransform` and `pending_xref`.
- It reads `matlab_external_names` from `env.config`, which `config` has checked. It calls no function of `config` and does not import it. Of intersphinx's settings it reads `intersphinx_disabled_reftypes`.
- Called by: `extension.setup_with`, which calls `resolvers()` once, connects `resolve_missing` to `missing-reference` with priority 400, before intersphinx's own callback (500), connects `keep_quiet` to the same event with priority 900, after it, and adds `role_resolver` as a post-transform.
- Calls at run time what it does not import: the object types, the reference syntax and the MATLAB version of this project, through `domain.of(env)`; the lookup of a node, through `domain.lookup_of`; the off-path files of a name, through `domain.off_path_warning`.

Without intersphinx among the extensions there are no inventories: `resolve_missing` gives only the link to a member of this project that the role does not take, `role_resolver` gives nothing, and `keep_quiet` works as with it.

## Public interface

`resolvers()` gives the three things Sphinx calls. Two of them link: `resolve_missing` for a plain `mat` role that the domain could not resolve, and `role_resolver` for intersphinx's `:external:` roles. Both look a text up in the inventories by the steps of [the lookup](#the-lookup), and give [the link](#the-link), the role's text after a `mat.ambiguous` warning, or nothing. The third, `keep_quiet`, links nothing: it keeps `-n` quiet, and gives `mat.off_path`.

```python
MissingReference = Callable[
    [Sphinx, BuildEnvironment, pending_xref, TextElement], Element | None
]


@dataclass(frozen=True)
class Resolvers:
    resolve_missing: MissingReference
    keep_quiet: MissingReference
    role_resolver: type[SphinxPostTransform]


def resolvers() -> Resolvers: ...
```

| Field             | Sphinx calls it                                 | It returns                                                                                                                                                                                                                                                                                                                                           |
| ----------------- | ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `resolve_missing` | at `missing-reference`, priority 400            | for a `mat` reference that the domain did not resolve: the link, into another project or to a member of this one; the text, after a `mat.ambiguous` warning, or without one for a `memberless` lookup (a type in a field, or a name of `matlab_external_names` in a role that takes no members) that another project has only as a member; or `None` |
| `keep_quiet`      | at `missing-reference`, priority 900            | for a `mat` reference that nothing resolved: the text without a warning when the reference is quiet or matches `matlab_external_names`, and after a `mat.off_path` warning, else `None`                                                                                                                                                              |
| `role_resolver`   | as a post-transform with `default_priority = 8` | nothing; it replaces the `mat` references of the `:external:` roles that it finds, before intersphinx's own resolver (9) sees them, and leaves the others to it                                                                                                                                                                                      |

The three share the name tables of the inventories. A table is made when its inventory is first searched, and is kept by this one `Resolvers` result, not by the module.

An `:any:` reference is not handled here. Intersphinx looks it up as written, which finds a **path reference**.

### The two callers

`resolve_missing` handles a node with `refdomain == "mat"` that is no `:external:` role. It runs when the domain returned `None`: no page of this project describes what the name finds, and `mat.undescribed` was not given; or the role takes no members and a name alone finds only a member. So a described object of this project always wins, but for such a member: `:mat:class:`Engine`` in the text of `Car`, which has a property `Engine`, links to the class `Engine` of another project. Then `resolve_missing` looks for these, in this order: an item of a type that the role takes; the member of this project (`domain.member_xref`), also when the search of the inventories is off; an item of any type. A `memberless` lookup (`Lookup.memberless`: the type of a field that is a name alone, or a name of `matlab_external_names` in a role that takes no members) never finds a member: the domain resolved it as in a class without the member, `member_xref` gives `None`, and a member in an inventory counts as nothing. When an inventory has only a member of the name and no inventory has anything else, the outcome is the text without a warning, so that intersphinx does not link it; an object of another type in another inventory still comes in the last step, and several give `mat.ambiguous`. So a listed name gives what it gives in a class without the member: the object that a page of this project describes, else a link when an inventory has the name, else `None`, and `keep_quiet` gives the text.

`role_resolver` handles each `pending_xref` with `refdomain == "mat"` that intersphinx's `:external:` role made (`:external:mat:func:`scale``, `:external+lib:mat:func:`scale``). Such a node never asks the domain, so an object of this project is never found. A link replaces the node; after a `mat.ambiguous` warning the node's content replaces it. A node with no candidate, also a `memberless` one whose name an inventory has only as a member, is left to intersphinx's own resolver, which looks the target up as written; when that finds nothing either, it warns `external mat:<role> reference target not found: <target>`.

`keep_quiet` returns the node's content, so Sphinx makes no link and gives no warning, for a `mat` node that nothing resolved when:

- the lookup is quiet (`Lookup.quiet`, a type in a field), or
- its text, as a role reads it and without a final `()`, matches one of the regular expressions of `matlab_external_names` as a whole (`re.fullmatch`), or
- `domain.off_path_warning` gives a warning for it: the node is a role in help text, and an off-path file has the name. `keep_quiet` gives that warning, `mat.off_path`, also without `-n`.

It runs after intersphinx, so a name that an inventory has is linked even if it matches.

### What an inventory holds

A 1.0 project writes one item for each described object that is no **sidecar doc**:

| Item                         | Name                                | Type            | Priority | Address                                                                            | Shown name         |
| ---------------------------- | ----------------------------------- | --------------- | -------- | ---------------------------------------------------------------------------------- | ------------------ |
| a file's object              | its path reference, `/util/scale.m` | `mat:function`  | 1        | `mat/ref/util/scale.m.html`                                                        | `scale`            |
| a **member**                 | `/+geom/Circle.m.area`              | `mat:method`    | 1        | `mat/ref/%2Bgeom/Circle.m.area.html`                                               | `geom.Circle.area` |
| a **folder object**          | `/util/`                            | `mat:folder`    | 0        | `mat/ref/util/index.html`                                                          | `-`                |
| a **namespace object**       | `/+geom`                            | `mat:namespace` | 0        | `mat/ref/%2Bgeom.html`                                                             | `geom`             |
| an **object without a file** | its MATLAB name, `Manual`           | `mat:class`     | 1        | `mat/name/Manual.html`; the page and the anchor when the name finds another object | `-`                |

- The type is `mat:` and the name of the **object type**. `-` stands for a shown name that equals the name: the shown name is the MATLAB name only when that name finds the object in that project. So a **shadowed file**, an off-path file, a private file and an object without a MATLAB name have their path reference, and two items have one shown name only in two cases: a property and a method of one name when both are described, and an object without a file that has the name of a namespace there. The only folder of a namespace has the namespace's name as its shown name (`/+geom/` shows `geom`); any other folder shows its path.
- With `matlab_stable_urls = False` in that project the address is the page and the anchor, `api/util.html#mat-/util/scale.m`.
- A 0.x project names each item by its MATLAB name (`geom.Circle`, `geom.Circle.area`), with the types `function`, `class`, `method`, `classmethod`, `staticmethod`, `attribute`, `script`, `application`, `data`, `exception` and `module`, the address `<page>.html#<name>` and the shown name `-`.
- Intersphinx gives an item as the project's name, its version, the address made absolute and the shown name. Both forms it has had are read: the object of Sphinx 8.2 and later, and the 4-tuple before.

### The name table of an inventory

Each inventory gets a `resolution.NameTable`, with the reference syntax of this project's file types. Only items whose type starts with `mat:` are read, in the order of the type names and then of the item names:

- Each is one row, with these fields:

| Field of the row   | Value                                                                                                                                                                                                                                                                                                          |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `reference`        | `naming.parse_reference(name, syntax)`. When that is `None` (a name of a 0.x project, or a file of a file type this project does not have), `naming.name_reference(name)`, which a lookup finds by its text. An item for which that is `None` too, such as `a//b`, is left out of the table.                   |
| `matlab_name`      | for a folder, `naming.folder_namespace(naming.placement(reference), version)` with this project's MATLAB version; for a namespace object the names of its reference (`a.b` for `/+a/+b`); for every other row the shown name, and where that is `-` the name of an item that is no path, or `None` for a path. |
| `object_type`      | the object type of this project with the item's type name, among the file types' object types, `model.FOLDER` and `model.NAMESPACE`; `None` when this project has none of that name (`module`, or `application` without the file type).                                                                        |
| `member_separator` | empty: a member is a row of its own.                                                                                                                                                                                                                                                                           |
| `by_hand`          | true for an item whose name is no path: an object without a file, or any item of a 0.x project. Its name is found after that of a file.                                                                                                                                                                        |

**A property and a method of one name** (`/@Tank/Tank.m.level` and `/@Tank/level.m`, both shown as `Tank.level`) are two rows of one `matlab_name`, and a lookup would take the first. So an inventory has a second table: in it such a name is the property's, and the method's row has no `matlab_name`; in the first table it is the other way round. Only a method takes the name from a property: beside a namespace of its name (`Circle.util`) a constant keeps it in both. When `intersphinx_disabled_reftypes` leaves out one of the two, the name stays shared, so no role finds the other in its place. A lookup whose role takes properties and no methods (`resolution.takes_property`: `attr` and `const`) searches the second table, and every other lookup the first. So the name finds what it finds in that project, and each row is found by its path in both.

A second item with a reference that a row already has is left out, so a table is never refused. The table has no search path: the other project's names are chosen already, so each file with a MATLAB name is found by it. A shadowed, off-path or private file has none here, and is found by its path only.

The namespace name of a folder follows MATLAB's rules, as it does in the project (G4-u, ready): `z/@C/+p/` is no folder of the namespace `p`. The other project's MATLAB version is not in its inventory. The version changes only the longest name that is an identifier, so this project's version is used.

### The lookup

`resolve_missing` and `role_resolver` look a node up in the same way.

1. **What is asked.** `domain.lookup_of(env, node)` gives the text, and the node the role. Of its context nothing is used: a lookup in another project has no **current folder**, no current namespace and no current class. A text that starts with `.` (`./f.m`, `.area`), also after the prefix of step 2 (`lib:.area`), and the role `:mat:sidecar:` are not looked up at all.
2. **Which inventories.** The one that an `:external+lib:` role names. Otherwise, when the text before the first `:` of the text is the name of an inventory, that inventory, with the rest as the text (`lib:util/scale.m`). Otherwise every inventory, in the order of their names.
3. **The opt-out of intersphinx.** For `resolve_missing`, when no prefix of step 2 names an inventory, `intersphinx_disabled_reftypes` holds as intersphinx holds it for an implicit link, by the type of the inventory's items: `*` or `mat:*` searches nothing, so the outcome is `None`, and `mat:<type>` leaves the items of that type out of the name tables searched. What the role accepts is not changed: an item of another type is found as without the setting, also when this project has no object type of its name (a 0.x `mat:module`, a `mat:widget`), and `mat:folder` leaves out the folder that step 5 finds. A prefix and the `:external:` roles name their inventories, and the setting does not hold for them, as in intersphinx.
4. **In each of them,** `resolution.resolve(table, text, Context(accepts=accepts))`, with the table of the role (above) and with `accepts` as `resolution.role_accepts(role, object types)`. As in the project, the type does not choose among the objects of one inventory: `NotFound.other`, an object that the role does not accept, is linked too. It chooses between projects only: when an inventory has a `Found`, no `other` of any inventory counts. The folder of step 5 comes between the two.
5. **A namespace without a namespace object.** Where an inventory has no namespace object of a name, `resolve` finds the namespace's folder when the inventory has one that is not private and no more. For a role that takes a namespace this folder is what the role takes: it counts before an object of another type in another inventory and before a member of this project, and after a namespace object. With several folders the name finds nothing, and no warning is given (CH-REFS-07): it is the namespace, which no page of that project describes.
6. **A namespace whose name finds something else.** A namespace object with `-` as its shown name shares its name with a class there that no page describes. Only `:mat:namespace:` finds it by name; for any other role the name finds nothing. For a namespace that only has a folder object there, the inventory does not tell a class of its name from a namespace of several folders, since both write `-`; so the name finds the folder in both cases (step 5).
7. **The outcome,** by the next table. The candidates are the `Found` of every searched inventory, or without any the folders of step 5, or without any the `other` of each. Two candidates with one address count once, so two inventories of one site do not make a name ambiguous.

| The candidates                     | Outcome                                                                                                                |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| none                               | `None`. Sphinx goes on, and under `-n` warns `ref.<role>`; for an `:external:` role intersphinx gives its own warning. |
| one                                | a link to its item                                                                                                     |
| several, so in several inventories | the text, with `mat.ambiguous` that lists `<inventory>:<reference>`                                                    |

A quiet lookup (`Lookup.quiet`) gets the text without the warning in the last row.

Since the steps are `resolution`'s, a lookup in another project differs from a local one only where this page says so. For example, a file in a **private folder** is found by its path reference only, a path that starts with `./` or `../` is never looked up in another project, as it is read from a folder of this one.

### The link

The link is a `reference` node with `internal=False`, the item's address and the title `(in <project> v<version>)`, or `(in <project>)` when the inventory has no version. A version that does not start with a digit gets no `v`. An address without `://`, of an inventory mapped to a local folder, is taken from the folder of the page: one `../` is put in front of it for each `/` in the page's name, so on the page `a/b/page` the address `../lib/mat/ref/x.html` becomes `../../../lib/mat/ref/x.html`.

What the link shows:

| The role                                          | The link shows                                                                                                                                                                                                                                                                                                                                                                        |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| has its own text                                  | that text, as the role made it                                                                                                                                                                                                                                                                                                                                                        |
| has none, written by a person as a role           | `domain.role_text`, as for a local link: for a path the item's shown name (its path reference when that is `-`), for a MATLAB name the name as written; `~` shows the last part, and `()` follows for an object type that has them, so a shadowed file by its path shows `/toolbox/helper.m()`. The node has the same class and classes as the role's content (`xref mat mat-<role>`) |
| comes from no role: a type in a field, `See also` | the content as it is, without a leading `<inventory>:`                                                                                                                                                                                                                                                                                                                                |

The classes of the second row are those of a local link of the same role (CHF-14, ready).

## Invariants

- A text finds in an inventory what `resolution.resolve` finds on that inventory's table with the role's object types; the module has no lookup order of its own.
- A reference that a described object of this project answers never reaches this module, but for a member that the role does not take ("The two callers"), and an `:external:` role never finds a local object.
- A link goes to an address that the inventory holds. The module makes no address.
- A name that finds objects in several other projects is warned about, never silent, unless the lookup is quiet. Within one project no name is ambiguous.
- `keep_quiet` never stops a link: it answers only what the domain, this module's lookup and intersphinx left unresolved.
- The tables are kept by one `Resolvers` and are made again when intersphinx holds another inventory under a name. Two `setup()` calls share nothing, nothing is in a module-level variable, and nothing of this module is stored in the environment.
- With and without kept tables the outcome is the same, in a serial and a `-j` build.
- The module names no file type and no extension: the object types and the syntax come from `domain.of(env)`.
- No function recurses, and the module reads and writes no file.

## Errors and warnings

The module raises no exception. A regular expression of `matlab_external_names` that does not compile is `config`'s error.

Each warning is made with `domain.warning_at` at the role's file and line and given to `reporting.warn`.

| Condition                                                                                  | Subtype         | Message                                                                             | Location |
| ------------------------------------------------------------------------------------------ | --------------- | ----------------------------------------------------------------------------------- | -------- |
| candidates in more than one inventory                                                      | `mat.ambiguous` | `'<text>' matches several objects: <inventory>:<reference>, ...; write one of them` | the role |
| a role in help text whose name no project answers and an off-path file of this project has | `mat.off_path`  | `domain.off_path_message`                                                           | the role |

- In the first row the labels are sorted, and each can be written as it is, by the prefix form of step 2.
- There the text is the name the role gives, without a final `()`.
- `ref.<role>` for a name that is not found, and intersphinx's warning for an `:external:` role, are Sphinx's, not this module's.

## Scenarios

| Scenario                     | What it shows of this module                                                                                                                                                                                                                                                                             | Status                                                                                                                                                                       |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-06                   | Links into a library by MATLAB name, by path reference, with text, to a class, members, a namespace and folders; `lib:` and `:external:` forms; a wrong role links too; an unknown name is not found; a name of two files links the one that the library's search path chose, and the other by its path. | `:mat:folder:`/util/`` links to the folder; `util` is a MATLAB name and finds nothing. Changes with CHF-14 (ready): a link without its own text keeps `xref mat mat-<role>`. |
| CH-REFS-07                   | A namespace of several folders that no page of the library describes: each role by its name is `ref.<role>`, and links nothing.                                                                                                                                                                          | As pinned.                                                                                                                                                                   |
| CH-REFS-08                   | A name of two files of the library: the plain role and both `:external:` roles link the file that the library's search path chooses, and a file off that path is linked by its path alone, with and without stable addresses.                                                                            | As pinned.                                                                                                                                                                   |
| CH-REFS-05                   | Under `-n`, a name that matches `matlab_external_names` gives no warning; `sin` and a name outside a custom list still warn.                                                                                                                                                                             | As pinned.                                                                                                                                                                   |
| CH-ANCHORS-04, CH-ANCHORS-05 | The items of a chosen file, with the shown name `helper`, and of the file it shadows, with `-`, that another project reads.                                                                                                                                                                              | As pinned; `domain` gives the shown names.                                                                                                                                   |
| CH-ANCHORS-03, CH-ANCHORS-07 | Item addresses with `matlab_stable_urls = False`, and with `%2B` and `%40`.                                                                                                                                                                                                                              | As pinned; the addresses are used as the inventory gives them.                                                                                                               |

No scenario has two inventories, an inventory of a 0.x project, a file type that this project does not have, a namespace with exactly one folder and no namespace object, an inventory with a version, or a type in a field that only an inventory has. Unit tests cover them with inventories built by hand as intersphinx holds them, in both forms of an item: one test for each row of the outcome table and of the link table, and one that compares a lookup on a table with `resolution.resolve` on the same rows.
