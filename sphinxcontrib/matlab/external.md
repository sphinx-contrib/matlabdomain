# `external`

## Purpose

`external` links a `mat` reference to an object of another project when no **described object** of this project answers it. It looks the text up in the inventories that `sphinx.ext.intersphinx` loaded, by the same lookup order as in the project: `resolution.resolve`, on one name table for each inventory. The link goes to the other project's object. A name that several of its objects have warns `mat.ambiguous`, or, with `matlab_link_shadowed_files_to_chooser_pages` and a chooser item in its inventory, links to its **chooser page**.

It also keeps a build with `-n` quiet about two kinds of names that nothing resolved: names that match `matlab_external_names`, such as `handle`, and types written in a field.

It hides what an inventory holds and how its items become rows, the forms that name one inventory, and the rule for a chooser page of another project.

## Layer and imports

Layer 13.

- Imports: `domain`, `resolution`, `output_names`, `reporting`, `model`, `naming`; also `sphinx.ext.intersphinx`.
- Of intersphinx it uses `InventoryAdapter(env).named_inventory`: each inventory by the name it has in `intersphinx_mapping`. Of that setting, as intersphinx leaves it, `(name, (target URI, locations))`, it reads the target URI. Of Sphinx it uses `SphinxPostTransform` and `pending_xref`.
- It reads `matlab_external_names` and `matlab_link_shadowed_files_to_chooser_pages` from `env.config`, which `config` has checked. It calls no function of `config` and does not import it. Of intersphinx's settings it reads `intersphinx_mapping` and `intersphinx_disabled_reftypes`.
- Called by: `extension.setup_with`, which calls `resolvers()` once, connects `resolve_missing` to `missing-reference` with priority 400, before intersphinx's own callback (500), connects `keep_quiet` to the same event with priority 900, after it, and adds `role_resolver` as a post-transform.
- Calls at run time what it does not import: the object types, the reference syntax and the MATLAB version of this project, through `domain.of(env)`; the lookup of a node, through `domain.lookup_of`.

Without intersphinx among the extensions there are no inventories, and only `keep_quiet` has an effect.

## Public interface

`resolvers()` gives the three things Sphinx calls. Two of them link: `resolve_missing` for a plain `mat` role that the domain could not resolve, and `role_resolver` for intersphinx's `:external:` roles. Both look a text up in the inventories by the steps of [the lookup](#the-lookup), and give [the link](#the-link), the role's text after a `mat.ambiguous` warning, or nothing. The third, `keep_quiet`, links nothing: it keeps `-n` quiet.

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

| Field             | Sphinx calls it                                 | It returns                                                                                                                                                      |
| ----------------- | ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `resolve_missing` | at `missing-reference`, priority 400            | for a `mat` reference that the domain did not resolve: the link, the text after a `mat.ambiguous` warning, or `None`                                            |
| `keep_quiet`      | at `missing-reference`, priority 900            | for a `mat` reference that nothing resolved: the text without a warning when the reference is quiet or matches `matlab_external_names`, else `None`             |
| `role_resolver`   | as a post-transform with `default_priority = 8` | nothing; it replaces the `mat` references of the `:external:` roles that it finds, before intersphinx's own resolver (9) sees them, and leaves the others to it |

The three share the name tables of the inventories. A table is made when its inventory is first searched, and is kept by this one `Resolvers` result, not by the module.

An `:any:` reference is not handled here. Intersphinx looks it up as written, which finds a **path reference**.

### The two callers

`resolve_missing` handles a node with `refdomain == "mat"` that is no `:external:` role. It runs when the domain returned `None`: nothing in this project has the name. So an object of this project always wins, and a name that is ambiguous in this project never reaches an inventory.

`role_resolver` handles each `pending_xref` with `refdomain == "mat"` that intersphinx's `:external:` role made (`:external:mat:func:`scale``, `:external+lib:mat:func:`scale``). Such a node never asks the domain, so an object of this project is never found. A link replaces the node; after a `mat.ambiguous` warning the node's content replaces it. A node with no candidate is left to intersphinx's own resolver, which looks the target up as written; when that finds nothing either, it warns `external mat:<role> reference target not found: <target>`.

`keep_quiet` returns the node's content, so Sphinx makes no link and gives no warning, for a `mat` node that nothing resolved when:

- the lookup is quiet (`Lookup.quiet`, a type in a field), or
- its text, as a role reads it and without a final `()`, matches one of the regular expressions of `matlab_external_names` as a whole (`re.fullmatch`).

It runs after intersphinx, so a name that an inventory has is linked even if it matches.

### What an inventory holds

A 1.0 project writes one item for each described object that is no **sidecar doc**, and one for each **MATLAB name** that several objects have:

| Item                                                            | Name                                | Type            | Priority | Address                                                                          | Shown name         |
| --------------------------------------------------------------- | ----------------------------------- | --------------- | -------- | -------------------------------------------------------------------------------- | ------------------ |
| a file's object                                                 | its path reference, `/util/scale.m` | `mat:function`  | 1        | `mat/ref/util/scale.m.html`                                                      | `scale`            |
| a **member**                                                    | `/+geom/Circle.m.area`              | `mat:method`    | 1        | `mat/ref/%2Bgeom/Circle.m.area.html`                                             | `geom.Circle.area` |
| a **folder object**                                             | `/util/`                            | `mat:folder`    | 0        | `mat/ref/util/index.html`                                                        | `-`                |
| a **namespace object**                                          | `/+geom`                            | `mat:namespace` | 0        | `mat/ref/%2Bgeom.html`                                                           | `geom`             |
| an **object without a file**                                    | its MATLAB name, `Manual`           | `mat:class`     | 1        | `mat/name/Manual.html`; the page and the anchor when another object has the name | `-`                |
| a name of several objects, once for each object type among them | `helper`                            | `mat:function`  | -1       | `mat/name/helper.html`                                                           | `-`                |

- The type is `mat:` and the name of the **object type**. `-` stands for a shown name that equals the name: the shown name of an object without a MATLAB name is its path reference. The only folder of a namespace has the namespace's name as its shown name (`/+geom/` shows `geom`); any other folder shows its path.
- With `matlab_stable_urls = False` in that project the address is the page and the anchor, `api/util.html#mat-/util/scale.m`, and there is no item of the last row.
- A 0.x project names each item by its MATLAB name (`geom.Circle`, `geom.Circle.area`), with the types `function`, `class`, `method`, `classmethod`, `staticmethod`, `attribute`, `script`, `application`, `data`, `exception` and `module`, the address `<page>.html#<name>` and the shown name `-`.
- Intersphinx gives an item as the project's name, its version, the address made absolute and the shown name. Both forms it has had are read: the object of Sphinx 8.2 and later, and the 4-tuple before.

### The name table of an inventory

Each inventory gets one `resolution.NameTable`, with the reference syntax of this project's file types. Only items whose type starts with `mat:` are read, in the order of the type names and then of the item names:

- An item at a name address is a **chooser item** when a row of an object that is not private has its name as MATLAB name, and an **object without a file** otherwise, with a row of its own. At a name address means `output_names.is_name_address` of its address as the other project's `objects.inv` holds it. Intersphinx joins that address to the target URI of `intersphinx_mapping` with `posixpath.join`; the module takes the URI and the `/` after it off again, so a target URI such as `https://example.org/mat/name/lib/` or `.../mat/ref/lib/` changes nothing. A chooser item is no object and has no row; it is kept by its name and type for [the chooser rule](#the-lookup).
- Every other item is one row, with these fields:

| Field of the row   | Value                                                                                                                                                                                                                                                                                        |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `reference`        | `naming.parse_reference(name, syntax)`. When that is `None` (a name of a 0.x project, or a file of a file type this project does not have), `naming.name_reference(name)`, which a lookup finds by its text. An item for which that is `None` too, such as `a//b`, is left out of the table. |
| `matlab_name`      | for a folder, `naming.folder_namespace(naming.placement(reference), version)` with this project's MATLAB version; for every other row the shown name, or the name where the shown name is `-`.                                                                                               |
| `object_type`      | the object type of this project with the item's type name, among the file types' object types, `model.FOLDER` and `model.NAMESPACE`; `None` when this project has none of that name (`module`, or `application` without the file type).                                                      |
| `member_separator` | empty: a member is a row of its own.                                                                                                                                                                                                                                                         |

A second item with a reference that a row already has is left out, so a table is never refused.

The namespace name of a folder follows MATLAB's rules, as it does in the project (G4-u, ready): `z/@C/+p/` is no folder of the namespace `p`. The other project's MATLAB version is not in its inventory. The version changes only the longest name that is an identifier, so this project's version is used.

### The lookup

`resolve_missing` and `role_resolver` look a node up in the same way.

1. **What is asked.** `domain.lookup_of(env, node)` gives the text and the role. Of its context only the role is used: a lookup in another project has no **current folder**, no current namespace and no current class. A text in the suffix form (`.area`), also after the prefix of step 2 (`lib:.area`), is not looked up at all.
2. **Which inventories.** The one that an `:external+lib:` role names. Otherwise, when the text before the first `:` of the text is the name of an inventory, that inventory, with the rest as the text (`lib:util/scale.m`). Otherwise every inventory, in the order of their names.
3. **The opt-out of intersphinx.** For `resolve_missing`, when no prefix of step 2 names an inventory, `intersphinx_disabled_reftypes` holds as intersphinx holds it for an implicit link, by the type of the inventory's items: `*` or `mat:*` searches nothing, so the outcome is `None`, and `mat:<type>` leaves the items of that type out of the name tables searched. What the role accepts is not changed: an item of another type is found as without the setting, also when this project has no object type of its name (a 0.x `mat:module`, a `mat:widget`), and `mat:folder` leaves out the folder of step 5 too. A prefix and the `:external:` roles name their inventories, and the setting does not hold for them, as in intersphinx.
4. **In each of them,** `resolution.resolve(table, text, Context(role=role, accepts=accepts))`, with `accepts` as `resolution.role_accepts(role, object types)`. `NotFound.other` is ignored: a role finds an object of its own object types only, and `:mat:obj:` finds any. A row without an object type is found by `:mat:obj:` only.
5. **A namespace without a namespace object.** When the role accepts `model.NAMESPACE` and step 4 found nothing in any inventory, the rows of `table.named(name)` that are folders and not private are taken, with the name as `resolution` cleans the text (without a final `()`, in NFC), over all searched inventories. Folders with one address count once, as in step 6, so two inventories of one site give one folder. Exactly one links; none or several is not found (CH-REFS-07).
6. **The outcome,** by the next table. The candidates are every `Found` and every candidate of an `Ambiguous`, over all searched inventories. Two candidates with one address count once, so two inventories of one site do not make a name ambiguous.

| The candidates                                                                                                                                                                                     | Outcome                                                                                                                           |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| none                                                                                                                                                                                               | `None`. Sphinx goes on, and under `-n` warns `ref.<role>`; for an `:external:` role intersphinx gives its own warning.            |
| one                                                                                                                                                                                                | a link to its item                                                                                                                |
| several, all from one `Ambiguous` with a `matlab_name`, when `matlab_link_shadowed_files_to_chooser_pages` is true and the inventory has a chooser item of that name whose type the lookup accepts | a link to the chooser item, without a warning                                                                                     |
| several, in one inventory, otherwise                                                                                                                                                               | the text, with `mat.ambiguous` and the advice of `resolution.advice`; see [Errors and warnings](#errors-and-warnings) for folders |
| several, in more than one inventory                                                                                                                                                                | the text, with `mat.ambiguous` that lists `<inventory>:<reference>`                                                               |

A quiet lookup (`Lookup.quiet`) gets the text without the warning in the last two rows.

Since the steps are `resolution`'s, a lookup in another project differs from a local one only where this page says so. For example, a file in a **private folder** is found by its path reference only, a path that starts with `./` or `../` is never looked up in another project, as it is read from a folder of this one, and a role of the wrong object type finds nothing.

### The link

The link is a `reference` node with `internal=False`, the item's address and the title `(in <project> v<version>)`, or `(in <project>)` when the inventory has no version. A version that does not start with a digit gets no `v`. An address without `://`, of an inventory mapped to a local folder, is taken from the folder of the page: one `../` is put in front of it for each `/` in the page's name, so on the page `a/b/page` the address `../lib/mat/ref/x.html` becomes `../../../lib/mat/ref/x.html`.

What the link shows:

| The role                                          | The link shows                                                                                                                                                                                                                                                                                                            |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| has its own text                                  | that text, as the role made it                                                                                                                                                                                                                                                                                            |
| has none, written by a person as a role           | `domain.role_text`, as for a local link: for a path the item's shown name (its path reference when that is `-`), for a MATLAB name the name as written; `~` shows the last part, and `()` follows for an object type that has them. The node has the same class and classes as the role's content (`xref mat mat-<role>`) |
| has none, and the link goes to a chooser item     | the role's content as it is (`helper()`), without a leading `<inventory>:`                                                                                                                                                                                                                                                |
| comes from no role: a type in a field, `See also` | the content as it is, without a leading `<inventory>:`                                                                                                                                                                                                                                                                    |

The classes of the second row are those of a local link of the same role (CHF-14, ready).

## Invariants

- A text finds in an inventory what `resolution.resolve` finds on that inventory's table with the role's object types; the module has no lookup order of its own beyond step 5.
- A reference that a described object of this project answers never reaches this module, and an `:external:` role never finds a local object.
- A link goes to an address that the inventory holds. The module makes no address; of `output_names` it uses `is_name_address` alone.
- A reference that is ambiguous in another project is linked or warned about, never silent, unless the lookup is quiet (E2E-F8, ready).
- A chooser item is never a candidate and never a row.
- `keep_quiet` never stops a link: it answers only what the domain, this module's lookup and intersphinx left unresolved.
- The tables are kept by one `Resolvers` and are made again when intersphinx holds another inventory under a name. Two `setup()` calls share nothing, nothing is in a module-level variable, and nothing of this module is stored in the environment.
- With and without kept tables the outcome is the same, in a serial and a `-j` build.
- The module names no file type and no extension: the object types and the syntax come from `domain.of(env)`.
- No function recurses, and the module reads and writes no file.

## Errors and warnings

The module raises no exception. A regular expression of `matlab_external_names` that does not compile is `config`'s error.

Each warning is made with `domain.warning_at` at the role's file and line and given to `reporting.warn`.

| Condition                                                          | Subtype         | Message                                                                                                                                                                                                      | Location |
| ------------------------------------------------------------------ | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- |
| several candidates in one inventory, and no link to a chooser item | `mat.ambiguous` | `resolution.advice(ambiguous)`: `'<text>' matches several objects: <references>; <hint>`; for folders of a namespace that the inventory does not describe, the hint is `use a path reference for one folder` | the role |
| candidates in more than one inventory                              | `mat.ambiguous` | `'<text>' matches several objects: <inventory>:<reference>, ...; write one of them`                                                                                                                          | the role |

- In the second row the labels are sorted, and each can be written as it is, by the prefix form of step 2.
- In the first row the references have no `<inventory>:`: only one inventory has the objects, so a reference alone finds each of them.
- In the first row, for folders of a namespace that the inventory does not describe, the hint of `resolution.advice` offers `mat:namespace`, `mat:autonamespace` and `:mat:namespace:`, which document or find a namespace of this project. None of them reaches the other project, so the hint is only `use a path reference for one folder`. When the inventory has a namespace object of the name, `:mat:namespace:` links to it, and the hint of `resolution.advice` stays.
- In the second row the text is the name the role gives, without a final `()`.
- `ref.<role>` for a name that is not found, and intersphinx's warning for an `:external:` role, are Sphinx's, not this module's.

## Scenarios

| Scenario                     | What it shows of this module                                                                                                                                                                                                               | Status                                                                                                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-06                   | Links into a library by MATLAB name, by path reference, with text, to a class, members, a namespace and folders; `lib:` and `:external:` forms; a wrong role and an unknown name are not found; a name of two files warns `mat.ambiguous`. | `:mat:folder:`/util/`` links to the folder; `util` is a MATLAB name and finds nothing. Changes with CHF-14 (ready): a link without its own text keeps `xref mat mat-<role>`.    |
| CH-REFS-07                   | The folders of a namespace name in an inventory; `:mat:namespace:` with several folders is `ref.namespace`.                                                                                                                                | Changes with G4-u (ready): `mat.ambiguous` for `:mat:folder:` and `:mat:obj:` lists `x/+p/` and `y/+p/`, not `z/@C/+p/`, and its hint is `use a path reference for one folder`. |
| CH-REFS-08                   | With `matlab_link_shadowed_files_to_chooser_pages`: a link to the library's chooser page when the inventory has the chooser item.                                                                                                          | As pinned with the chooser item. Changes with E2E-F8 (ready) without it: the plain role and both `:external:` roles warn `mat.ambiguous`; pinned is text without a warning.     |
| CH-REFS-05                   | Under `-n`, a name that matches `matlab_external_names` gives no warning; `sin` and a name outside a custom list still warn.                                                                                                               | As pinned.                                                                                                                                                                      |
| CH-ANCHORS-04, CH-ANCHORS-05 | The chooser item `mat:function helper -1 mat/name/helper.html -` that another project reads.                                                                                                                                               | As pinned; `html_output` writes it.                                                                                                                                             |
| CH-ANCHORS-03, CH-ANCHORS-07 | Item addresses with `matlab_stable_urls = False`, and with `%2B` and `%40`.                                                                                                                                                                | As pinned; the addresses are used as the inventory gives them.                                                                                                                  |

No scenario has two inventories, an inventory of a 0.x project, a file type that this project does not have, a namespace with exactly one folder and no namespace object, an inventory with a version, or a type in a field that only an inventory has. Unit tests cover them with inventories built by hand as intersphinx holds them, in both forms of an item: one test for each row of the outcome table and of the link table, and one that compares a lookup on a table with `resolution.resolve` on the same rows.
