# `domain`

## Purpose

`domain` is the Sphinx domain `mat`. Sphinx calls its directives while it reads a page, its roles' resolution while it writes one, three of its callbacks around the reading and one for each reference it cannot resolve; every module above calls `of(env)` for the project of the build. It promises four things:

- **One holder of a build's state.** The project index and the **page records** are in `env.domaindata["mat"]`, the parsed objects and what is made from the records are on the domain instance, and nothing is in a module-level variable.
- **Every object type gets its role, and every object type with an object class its directive**, from the **object types** of the file types and of the core; no word shown for a type is typed in here.
- **A role finds what MATLAB finds**, and links to it when a page describes it. It is resolved when its page is written; which **inherited member** it finds is noted when the page is read, since only the code says what a class inherits. A directive or a role that asks the project index or the code notes what it asked, so its page is read again when the answer can change.
- **A name written almost right is told what to write.** A path that names nothing, a **near miss** and a member its file does not have are refused with `mat.not_found`; a refused description leaves no anchor, no index entry and no entry in the inventory.
- **Warnings come once in every build**: those of the index stage at its start, `mat.duplicate` and the parse-stage warnings when the reading ends (`env-updated`), the same in a serial and a `-j` build, also for a page that was not read again.

It hides how a signature is shown, where a text stands when it is looked up, what the text of a role becomes, how the warnings about the **search path** are worded, and which Sphinx callback does what. The lookup order is `resolution`'s and the rules on the records are `page_records`'; this module calls them and words nothing of theirs.

## Layer and imports

Layer 9.

- Imports: `config`, `page_records`, `objects`, `index`, `walk`, `resolution`, `reporting`, `filetype`, `model`, `naming`; also Sphinx and docutils.
- The project settings are a `walk.ProjectSettings`, which `domain` gets from `config.project_settings`. Of `walk` it uses `Disk` and `is_within`, to tell a file that is on disk and not in the project, and the names of the settings that the messages have.
- Called by Sphinx: `builder-inited`, `env-get-outdated`, `env-updated`, `warn-missing-reference`, the domain's methods (`clear_doc`, `merge_domaindata`, `process_doc`, `resolve_xref`, `resolve_any_xref`, `get_objects`), the directives and the roles. `process_doc` finds the pages with links, also those that no role of this module made, and looks up the inherited members they link to; `warn-missing-reference` is how CHF-05 (ready) is met. There is no `env-before-read-docs` callback: nothing needs the pages a build reads, since `page_records.parse_warnings` takes none.
- Called by: `extension` (`domain_class`, the four callbacks), and every module above for `of(env)`: `embedded`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `external`, `html_output`, `api_check.builder` and a file type's page module. They also call the functions of the last part of the interface.
- Calls at run time what it does not import: the walk and the file types' `classify` and `name`, through `index.build`; the builder, for the address of a page. It calls no documenter, not `sidecars` and not `html_output`.

## Public interface

`extension` registers the class that `domain_class` makes and connects the four callbacks. The class carries the directives, the roles and the folder index. The modules above reach a build's project through `of(env)` and use the helpers under "For the modules above".

### The domain class and what is stored

```python
DATA_VERSION: int = 46
OWN_DIRECTIVES: tuple[str, ...] = ("folder", "namespace", "currentfolder")
OWN_ROLES: tuple[str, ...] = (ANY_ROLE, "const", "enum")


def domain_class(file_types: FileTypes) -> type[Domain]: ...
```

`OWN_DIRECTIVES` and `OWN_ROLES` are the directives and roles of the domain that no object type brings; `extension.setup_with` refuses an object type whose name or role would take one of them.

`domain_class` returns a new class for one `setup()` call, with the name `mat`, the label `MATLAB` and `data_version = DATA_VERSION`. The class carries the file types; two calls give two classes that share nothing. Its object types are `file_types.object_types()` followed by `model.FOLDER`, `model.NAMESPACE` and `model.SIDECAR` where no file type declares them.

What lives where:

| Where                   | What                                                                                                                                                                                                                                                                                                                                    | For how long                                                                          |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `env.domaindata["mat"]` | `index`: the `ProjectIndex` of the last build Sphinx saved (`None` in a new environment); `members`: the members of each class beside a namespace of its name, those it inherits included, each a `resolution.MemberKeys`; `records`: the `PageRecords`                                                                                 | between builds, pickled with the environment; merged from the workers of a `-j` build |
| the domain instance     | the `ObjectStore`; the name table of the described objects, the one the roles search, the chosen description at each path, and what each MATLAB name finds, made on the first lookup after reading; the `Changes` of the index stage, kept from `builder-inited` to `env-get-outdated`, because the stored index is replaced in between | one build, one process                                                                |

`DATA_VERSION` rises by one with every change to a stored class. It starts above 36, the last number `big-update` used, so no environment of an earlier version is read; Sphinx discards an environment of another version and reads every page. A test keeps, beside `DATA_VERSION`, the fields of every dataclass reachable through the fields of `ProjectIndex` and `PageRecords`, and fails when the fields change and the number does not.

### `of(env)`

```python
@dataclass(frozen=True)
class Project:
    file_types: FileTypes
    settings: ProjectSettings
    index: ProjectIndex
    objects: ObjectStore
    records: PageRecords


def of(env: BuildEnvironment) -> Project: ...
```

Exactly these five things, read from the domain instance of `env`. `settings` is `config.project_settings(env.config, env.srcdir, file_types)`, which equals `index.settings`. It is valid from the end of the index stage on, in the main process and in a worker. `records` is the stored object itself: a caller notes into it and never replaces it.

### Object types, directives and roles

Every object type `T` with an object class gets the directive `mat:<T.name>`, an `ObjectDirective`; `extension.setup_with` puts a documenter's subclass in its place when the documenter brings one. `model.FOLDER` and `model.NAMESPACE` get `mat:folder` and `mat:namespace`, below. `model.SIDECAR` has no hand-written directive: `sidecars` describes it. `mat:currentfolder` is a directive without an object type.

Every object type gets the role `:mat:<T.role>:`; two types may share one, and the role then finds objects of either. The domain's own roles are `obj` (`resolution.ANY_ROLE`), which finds every type, and `const` and `enum`, which have no object type. `resolution.role_accepts` gives `const` the types of `attr`, so of a property and a method of one name it finds the property. It gives `enum` the empty set: an enumeration class is a `class` and its members are `attribute`s, and MATLAB refuses a class with an enumeration member and a method, property or event of one name (`tests/matlab_runs/matlab-checks-25.md`). Both link whatever the name finds, as the lenient rule below says.

Which field of an object type gives which word:

| What is shown                                                                       | From                                                |
| ----------------------------------------------------------------------------------- | --------------------------------------------------- |
| the directive `mat:<name>`, the type of an inventory entry, `Described.object_type` | `name`                                              |
| the role                                                                            | `role`                                              |
| the type's word in Sphinx's search and in `Domain.object_types`                     | `label`, translated                                 |
| the entry in the general index                                                      | `index_text`, translated; no entry when it is empty |
| `()` after the name in a signature without arguments, and in the text of a link     | `parentheses`                                       |
| the word before the name in a signature (`class `, `static `)                       | `prefix` and a space, when it is not empty          |
| that the content of a description holds **members**                                 | `has_members`                                       |

`section`, `noun` and `plural` are not used here. Whether an object type's objects are members is `ObjectType.member`, so a hand-written member directive outside its owner still gets a member's index text.

### `ObjectDirective`

```python
class ObjectDirective(ObjectDescription[tuple[PathReference, str]]):
    flags: ClassVar[tuple[str, ...]] = ()
```

The directive that describes one object, written by a person or by a documenter. Options: `:no-index:` (and `:noindex:`), `:annotation:`, `:reference:`, and one flag option for each name in `flags`. A subclass names its flags (`abstract`, `sealed`, `constant`, `dependent`, `read-only` are `class_documenters`'); each flag given is shown as `<flag> ` before the type's own word, in the order of `flags`.

A worked example. The project has `/tools/scale.m`, the class `/+geom/Circle.m`, and `/alpha/f.m` beside `/beta/f.m`, with `/alpha/` before `/beta/` on the search path:

| Written on the page                                                      | The object                                                                | The signature shows           |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------- | ----------------------------- |
| `.. mat:function:: scale(x, [y])`                                        | `/tools/scale.m`, `scale`                                                 | `scale(x, [y])`               |
| `.. mat:class:: geom.Circle`, then `.. mat:method:: area` in its content | `/+geom/Circle.m` and `/+geom/Circle.m.area`                              | `class geom.Circle`, `area()` |
| `.. mat:function:: f`                                                    | `/alpha/f.m`, the first on the search path; `mat.shadowed` when asked for | `f()`                         |
| `.. mat:function:: /tools/written.m`                                     | `mat.not_found`; nothing                                                  | `/tools/written.m`            |
| `.. mat:function:: tools/scale.m`                                        | `mat.not_found` with `write /tools/scale.m`; nothing                      | `tools/scale.m`               |
| `.. mat:function:: Manual(x)`                                            | `Manual`, without a file                                                  | `Manual(x)`                   |
| `.. mat:method:: geom.Circle.nosuch`                                     | `mat.not_found`; nothing                                                  | `geom.Circle.nosuch`          |
| the same in the content of `geom.Circle`                                 | `/+geom/Circle.m.nosuch`                                                  | `nosuch()`                    |
| `.. mat:function:: f(]`                                                  | `mat.directive`; nothing                                                  | `f(]`                         |

**The signature.** It is written as a `function` line has it: optionally the outputs and `=`, then a MATLAB name or a path, then optionally `(arguments)`, whose parentheses pair up, such as `f(A(:))`; a parenthesis inside a MATLAB text, `"..."` or `'...'`, is part of the text, such as `f(delimiter="(")`, and a `'` after a name, a closing bracket, `.`, `'` or the closing quote of a text is the transpose, such as `f(s = "x"')`. A path ends where `naming.split_path` says: after the extension of its file, or after a member key. The name keeps the white space inside it, as every `mat` directive takes its whole argument line; only the two ends are stripped. A folder takes no arguments, so the parentheses of `/tools (old)/` are part of its name. A comma splits the arguments, and `[...]` around one or more of them marks them as optional, as in `f(x[, y])`. Inside a MATLAB text and inside the `()`, `{}` or `[]` of a value a comma or a bracket is part of the argument, so `f(delimiter=",", x={1,2}, y='a[1]')` has three arguments, each shown as written. A `[` starts a value where the argument before it needs one, as in `x=[1,2]`. The code is shown with its quotes as written. Without arguments, `()` is shown when the type has `parentheses`.

The outputs are a name, or names in `[...]` with commas or white space between them; `~` and `...` may stand between the brackets too, though no `function` line has them; `~` alone is no output in MATLAB either (`tests/matlab_runs/matlab-checks-26.md`, sections 4 and 5). They are shown before the name, after the flags and the type's word, as MATLAB's `help` shows them: `[a b]=f(x)` is `[a, b] = f(x)`, `[r] = f(x)` keeps its brackets, and `[] = f(x)` is `f(x)`. They are no part of the name, so the object, its anchor and its **stable address** are those of `f`. A path is never read as outputs, so the `=` in `/x = 1/f.m` is part of the path. The text of `:annotation:` follows the signature.

Only a type with `parentheses` has outputs. `level = 1` for another type, or `[] = level`, gives a `mat.directive` warning and describes nothing, also when a `->` follows. A `->` is no MATLAB (decided by the user on 2026-12-25): the text after it is left out with a `mat.directive` warning, which writes the signature as MATLAB has it when that text is outputs.

**The object.** The directive decides the **path reference** and the **MATLAB name**, by the first of these that applies:

1. **`:reference:` is given.** Every auto directive writes it. The reference is that text, read with `naming.parse_reference` and the file types' syntax, or else with `naming.name_reference`, which reads the name of an object without a file. A text that neither reads gives `mat.directive`, and the directive describes nothing. The name in the signature is the MATLAB name; a path there means the object has none.
2. **The directive stands in the content of an object whose type has `has_members`.** It describes a member of that owner. The name loses the owner's MATLAB name and separator at its start, also when they are written without the current namespace; the rest is the member key. A key that a page could not write after its owner, such as `two words` in `/tools/Thing.m`, gives `mat.directive`, and nothing is described; so does a text with the extension of a file, such as `run.m` or `tools/f.m`, unless the file has a member of that key. A path, read from where the text stands, must name a member of the owner, by the owner's path or by that of a method file; any other gives `mat.directive`, and nothing is described. The message says what to write only when that finds something: a member of the owner, or else what to write outside the content, with a path from the root. The owner's file need not have the member: so a page documents what no `.m` file declares, such as a method in a MEX file or one inherited from `handle`. An owner with a file is read with `load`. The reference is `owner.with_member(key, separator)`, and the MATLAB name is `naming.member_name`. When the owner has a property and a method of that name, declared or inherited, `mat:attribute` describes the property and any other directive the method. A method file's method has the reference of its file. Where one of the two is inherited and the path under the owner is the other's (`resolution.InheritedMember.beside`), it is described without an address: with the signature, and no anchor, no index entry and no record, and no warning. A path gives the member it names. The separator is the owner's file type's, and `.` for an owner without a file.
3. **Otherwise the name is looked up in the project index** with `look_up`, from where the text stands, with the object types of the file types as `accepts`, for `mat:attribute` without the two of a method, so that it finds the property beside a method file of its name. The page is noted with `note_lookup`, found or not.
   - A file, one whose object type is not known included: its reference and MATLAB name. Of several files of one name it is the one that the search path chooses. `shadowed_message` gives the `mat.shadowed` warning, when there is one.
   - A member that its file has, that a method file defines, or that the class inherits from a class of the project, whatever `matlab_inherited_members` is: its reference and MATLAB name. An inherited one is described under the class that inherits it: `Boiler.drain` is `/Boiler.m.drain`, as a **full description** has it. Of a property and a method of one name `mat:attribute` describes the property and any other directive the method, and the inherited one whose path is the other's has no address, as in step 2.
   - A member that the file does not have (`NotFound.lacking`): `mat.not_found` with the text of `undeclared`, and nothing is described. A MATLAB name instead goes on as one that finds nothing (below) when the file shares its MATLAB name with a namespace, and the name starts with the current namespace or an object of the file's type has no members: with `/geom.m` and `/+geom/`, `geom.mex` is a function of the namespace.
   - Nothing: `refusal`. A path, and a near miss of `resolution.near_miss`, give `mat.not_found`, and nothing is described. A text that is no name, such as `.tool`, gives `mat.directive`, also with a current namespace. So does one that holds `=`, `[` or `]`, such as `[a, b] f` or `obj.x = f`: it is a signature that cannot be read, and in the content of a class it is no member unless the class has one of that name. Any other text is an **object without a file**, also one that no MATLAB name could be, such as `my-tool`: `naming.name_reference` of the name, with the current namespace in front when there is one, but not in front of a name with a `.` that is written in full (`resolution.in_full`). A current folder adds nothing. The name is its MATLAB name and its identity, so `Manual` has the anchor `mat-Manual`.
   - A signature that cannot be read (`f(]`, or no name before `(`) gives `mat.directive`, and the directive describes nothing.

**The shown name** (CHF-08, ready) is the MATLAB name or the path reference, never a mix. The first row that fits decides:

| The object                               | Before the name                                 | The name                          |
| ---------------------------------------- | ----------------------------------------------- | --------------------------------- |
| has a MATLAB name, and is no member      | the name up to and with its last `.`            | the rest                          |
| is a member, in its owner's content      | nothing                                         | the member key                    |
| is a member, outside its owner's content | the owner's MATLAB name and the separator       | the member key                    |
| has no MATLAB name                       | the text of `reference.folder`; `/` at the root | the last segment of the reference |

So a member in its owner's content shows its key also when it has no MATLAB name, and the function `/bad-name.m` shows `/bad-name.m()`. With `matlab_add_namespace_names = False` nothing stands before the name.

**Anchor, record and index entry.** Unless `:no-index:` is given, the directive notes a `Described` with `naming.anchor(reference)`, the page and where the description is written (`written_at`, below).

- When `note_described` returns `True`, it writes the anchor and the general index entry: `index_text % (name, owner)`. The name is the member key, or the MATLAB name, or for an object without one its path reference. The owner is the path reference of the object's folder, or for a member the owner's MATLAB name, or its path reference when it has none. An object without a file has no folder: its entry is `<name> (<label>)`, such as `Manual() (function)`.
- When it returns `False`, it writes neither; `page_records.reconcile` reports the duplicate (CHF-18, ready).

**Content.** The content is text of the object's file, as its help text is, and for a method with a method file it is text of that file. The content of an object without a file stands where its directive does, and that of a folder object or a namespace object is text of the page. The content of an object whose type has `has_members` also stands in that object as the current class, and so does the content of a description in it, such as a method's. Both end with the directive. In the content of an object with `has_members` that was refused, a directive without `:reference:` describes nothing and gives no warning of its own: the refused class has the one warning, and its members would stand under names of their own. With `:reference:` the same holds for a member, by its reference or by the directive's object type, that is written by hand, and for one that `has_member` does not find. A member that an auto directive found, and an object that is no member, are described.

**Fields.** Parameters (`param`, `parameter`, `arg`, `argument`, `keyword`, `kwarg`, `kwparam`, with `type` or `paramtype`), variables (`var`, `ivar`, `cvar`, with `vartype`), exceptions (`raises`, `raise`, `exception`, `except`), the return value (`returns`, `return`) and its type (`rtype`). A type named in a field is an `obj` lookup that is marked as quiet: when it finds nothing, nothing warns. A type that is a name alone finds no member, so a member of the current class never hides the class that is its type. A path, or a name with a member separator such as `Tank.level`, is looked up as any other text. Before Sphinx's field transform, which moves the inline nodes of each field into nodes it makes without a line, every node of a field that has no source or line gets the field's (`transform_content`). So a problem docutils finds later in a field, such as an unknown target, is reported at the line of its own entry (CHF-29, ready).

### Folders, namespaces and where a text stands

`mat:folder`, `mat:namespace` and `mat:currentfolder` each take one argument.

| Directive                       | What it describes                                                                                                                                                                    | What it sets for the text after it                                            |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `mat:folder:: <folder>`         | a **folder object**. A **class folder** gives `mat.not_found`, no object, and changes nothing. Options `:synopsis:`, `:platform:`, `:deprecated:`, `:no-index:`.                     | the current folder                                                            |
| `mat:namespace:: <MATLAB name>` | the **namespace object**, with the reference `naming.namespace_reference(name)`. A name that `index.namespaces` does not have gives `mat.not_found` and no object. The same options. | the current namespace; none after a wrong name                                |
| `mat:currentfolder:: <folder>`  | nothing                                                                                                                                                                              | the current folder, which may be a class folder; `None` as argument clears it |

**A folder argument** is a path, read with `naming.resolve_relative` from the folder where the text stands, as a role reads it; the **project root** is `/`. The page is noted with `note_lookup`. It names a folder of the project: one with a row in `index.names`, so a folder without a file of a known file type or a sidecar doc in or below it is none, unless it cannot be read. Any other text gives `mat.not_found`, and the directive describes nothing and changes nothing: the current folder and namespace stay. The message is the first of these that applies:

1. Without a project root: that the project has no files.
2. A text that is no path of a folder (`tools`, `/tools`, `geom`, `/tools/scale.m`, `.`): `resolution.near_folder`, with the folder to write where there is one. The MATLAB name of a **namespace** gives the paths of its folders, such as `/+geom/`.
3. The path of a folder that the project does not have, or a path above the root that ends in `/`: that it has none of this path.
4. A class folder, for every directive but `mat:currentfolder`: its class.

**How they are shown.** A folder object is shown as `folder <path reference>`, or as `namespace <MATLAB name>` when it is the only folder of its namespace; a namespace object as `namespace <MATLAB name>`. The general index entry of a folder object is always `<path reference> (folder)`, such as `/+geo/ (folder)`, and that of a namespace object `<MATLAB name> (namespace)` (CHF-37, ready), so the two can be told apart. A folder object's `Described.matlab_name` is its namespace's name, or `None`.

The **shown name** of a described object, in a link's title, the folder index and the inventory, is its MATLAB name, or its path reference when it has none. For a folder object it is the namespace's name only when the folder is the only one of its namespace, and its path reference otherwise.

**Where a text stands.** A **current folder** and a current namespace are never both set: each of the three directives replaces what the last one set. They hold to the end of the page and are kept in `env.ref_context`, so Sphinx's `:any:` role carries them too (CHF-20, ready). The `resolution.Context` of a text is made like this:

1. `current_class`: the object with `has_members` whose content the text stands in.
2. The text of a file is its help text, which the source of the line tells (`help_source`), or the content of its description. Its context is `index.text_context(file)`: the file's own folder, which `./`, `../` and the private folder are read from, the namespace of the file, and the folders that its entry in `matlab_src_search_path_changes` gives. The current folder and namespace of the page play no part. A file on the search path has no current folder, as in MATLAB, where the folder of the code is not searched; an **off-path file** has its own.
3. Every other text is text of the page: `current_folder` is the current folder, and `namespace` the current namespace, which is set only without a folder.

For example, after `.. mat:currentfolder:: /alpha/` the role `` :mat:func:`f` `` finds `/alpha/f.m`, and so does `` :any:`f` ``, while without a current folder `f` is the one that the search path has first. In the help text of `/beta/f.m`, which is on the search path, `f` is the first on the path too. In the help text of `/c/private/g.m`, `h` is `/c/private/h.m` before any other `h`.

### Roles

A role is read as Sphinx's `XRefRole` reads it: `!` in front makes no link, `Text <target>` gives an explicit text, and `~` in front shortens the shown text.

**White space.** A role keeps the white space inside its target: its `process_link` takes the target before `XRefRole`'s own, which makes each run of white space one space (Sphinx 8.0 to 9.2 alike). So `/two  spaces/f.m` and `/two spaces/f.m` are two files. Sphinx's own `:any:` squeezes it.

**While a page is read** the role stores the context on its node, and nothing is linked: that is done when the page is written, also in a build that reads no page, and `page_records.pages_to_write` names the page when what it links to moved. At the end `process_doc` looks at each `mat` reference node but those of `:mat:sidecar:` and the types that find no member (`Lookup.no_member`), and at each `:any:` node, whoever made it:

1. It notes the page with `records.note_link`.
2. It looks the text up in the project index with the members that the code gives (`objects.ObjectStore.member_keys`), and notes on the node which inherited member the text finds, and where it is declared (`Lookup.inherited`).
3. When the text could name a member, it notes the page with `records.note_lookup`, since it can start to name an inherited one when the project gets or loses a file. That is any text but the path of a file or a folder, and a name without a member separator outside a class and a namespace.
4. For each class whose members the lookup asked for, found or not, it notes the files of the class and of its superclasses with `note_read`.

**What is read again.** The code can change what a page shows or finds without a change of the page. A page is read again

- when a file changes whose object it shows, or whose members a directive on it asked for (`load`);
- when a superclass, direct or not, changes of a class whose inherited members it shows, in the inherited list or in full, or of a class that a directive or a role on it names a member of (`load_superclasses`, step 4 above);
- when that class changes itself, also for a role in the content of a class, whose text could be a member of it;
- when the project gets, loses or renames an object, for a page that looked a name up (`note_lookup`), so also when a superclass gets a file or another file of the class's name comes first on the search path.

A page that only links to functions, whole classes, folders and namespaces is not read again for them.

| The text                                                         | Looked up as                                                                                                             | Shown, without an explicit text                                            |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| `scale`, `geom.Circle.area`: a MATLAB name                       | as written                                                                                                               | as written                                                                 |
| `/util/scale.m`, `/util/`, `./alpha/f.m`, `../beta/f.m`: a path  | as written; `resolution` reads `/` from the root, and `./` and `../` from the current folder                             | the shown name of the object it links to; as written when there is no link |
| `.area`: a dot that is not the start of `./` or `../`            | nothing: the role gives `mat.not_found` with advice and stays text (CHF-71, ready); `:any:` finds nothing in this domain | as written                                                                 |
| `~/alpha/f.m`, `~/EdgeCls.m.grow`, `~/lib/`, `~geom.Circle.area` | the text without `~`                                                                                                     | the last part of the shown name: `f`, `grow`, `lib`, `area`                |
| `/two  spaces/f.m`, `/ lead/f.m`, `x </a  b.m>`                  | the path, exactly                                                                                                        | the shown name; `x`                                                        |

A role with `~` shows the last part of the text it would show, and of a path when there is no link: for a path the member key, the file's name, or the last folder's name without `/`; for a MATLAB name, what follows its member separator `/` or its last `.`. `/`, `./` and `../` are shown whole.

A role that names an object by its path shows the object's **shown name**, so `` :mat:func:`/util/scale.m` `` reads `scale()`, and `` :mat:func:`/bad-name.m` `` reads `/bad-name.m()`. A role written as a MATLAB name shows it as written. A link into another project follows the same rule (`role_text`, which `external` calls).

**Parentheses** (CHF-12, ready). With `add_function_parentheses`, a shown text without an explicit text ends in `()` when the link's target has an object type with `parentheses`. A text that gets no link ends in `()` when one of the role's own object types has it. `obj` and `:any:` add none. So `` :mat:func:`geom.Circle` `` shows `geom.Circle` and `` :mat:class:`scale` `` shows `scale()`: the target decides, not the role.

**`:mat:sidecar:`** names a **sidecar doc** by its path, which starts with `/`, `./` or `../` and is read as `mat:autosidecar` reads its argument (`sidecars.md`). It links to the chosen description of the sidecar doc with exactly that path: on that page to the id the node carries (`reftargetid`, which `embedded` sets for a link with a fragment), and on the sidecar doc's own page to its section. A fragment that is a heading slug of MyST becomes the heading's id: a slug of that sidecar doc's own file (`env.metadata[page][SIDECAR_SLUGS]`, by the file's path, which `sidecars.merge_slugs` writes), else one of the page (`env.metadata[page]["myst_slugs"]`). Without an explicit text it shows `Described.title`. The text is an `inline` node in both cases (CHF-17, ready).

### Resolving

`resolve_xref` and `resolve_any_xref` call `resolution.resolve` with the node's text and context. The table has the rows of the project (`index.names`), described or not, and of the pages the rows `by_hand`: objects without a file, and descriptions with the reference of a file that the project does not have. So a role finds what MATLAB finds, and never a file that MATLAB would not take only because a page describes that one. The table has no rows of sidecar docs; so `:mat:obj:` never finds one (CH-SIDECAR-01). The members of a file are those that the pages describe, and the inherited member that the node has from the reading (`Lookup.inherited`); of a class beside a namespace of its name they are all its members, which the index stage reads (`members` above). So a name finds an inherited member before a function of the same name, also when no page describes the member; but not for a role that takes no members, such as `:mat:class:` and `:mat:func:`. When such a role finds a member, inherited or the class's own, the text is looked up again without members and without the current class, and a class or a function that this finds is the result, whatever the pages describe; so is an object that a page describes as a type that the role takes, since no file is `data`, A member that no page describes is no link, and hides nothing: for such a role the text is looked up again without it, each time it finds one, so the name finds what it finds in a class without those members (the member of an outer class beside its namespace, or a file that no page describes, with its `mat.undescribed` and `mat.shadowed`). `:mat:enum:` is no such role: it is for an enumeration class and its members. When it finds none and the text is a name alone, `resolve_xref` gives `None`, since another project may have one; `external` asks `member_xref` for the link to the member when no project has. A type in a field that is a name alone finds no member, one written by hand or one of another project included; nor does a name alone of `matlab_external_names` in a role that takes no members, which MATLAB has as a class (`Lookup.listed`), so it finds what it finds in a class without the member. A page that is read notes the inherited member of a listed name too, since the setting changes no page that is read. A directive does not look again: in the content of a class it describes a member. A role's `accepts` is `resolution.role_accepts(role, object types)`; for `:any:` it is `None`.

What is linked is `records.description(reference)` of the object found, its **chosen description**. For an inherited member it is the description of the member under the class that inherits it, `/Boiler.m.drain`, in full or by hand; when no page has that one, the description under the class that declares it, `/Tank.m.drain`. A description under a class in between is not looked for. This holds whatever `matlab_inherited_members` and the option are. A namespace whose namespace object no page describes links to its folder, when the pages describe one of its folders and no other.

| Result                                                                                                                  | What the role becomes                                                                                                                                                      |
| ----------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Found`, and a page describes it                                                                                        | a link to the page and anchor of the chosen description                                                                                                                    |
| `NotFound` with a `Found` in `other` that a page describes                                                              | the same link: the lenient rule. Its `()` follow the target (CHF-12).                                                                                                      |
| a file that no page describes, while a page describes a file of the same name that it **shadows**                       | text, with `mat.undescribed`: a link to the other file would show code that MATLAB does not run                                                                            |
| the same for a member (`lacking`): no page describes its class file, and a page describes a class that the file shadows | the same text, with `mat.undescribed`                                                                                                                                      |
| any other object that no page describes, any other member that the pages do not describe (`lacking`), and `NotFound()`  | `None`: Sphinx asks `missing-reference`, where `external` answers, and under `-n` `missing_hint` gives `mat.not_found` for a near miss, and else Sphinx warns `ref.<role>` |

With `matlab_warn_shadowed = True` every role whose name the search path chose among several files also warns `mat.shadowed`, whether or not it links.

Of a property and a method of one name in a class, `:mat:attr:` and `:mat:const:` find the property and every other role the method, whether the class declares or inherits them. The inherited one whose path under the class is the other's links to the description under the class that declares it, `/Tank.m.level`, and is text when no page has that; the name never links to the other one. A path finds the member that has it: `/Boiler.m.level`. No path names the class that declares a member, so `/Boiler.m.level@Tank` finds nothing.

From another project a name finds what the inventory has: an inherited member only when a page describes it under the class.

A link that `help_text` made is a path with the name as its text. `mat.undescribed` is then given for the name that the help text has.

`resolve_any_xref` returns `[]` for a name that stays text, because another domain or another project may have it. When none has, `missing_hint` gives the `mat.undescribed` of an `:any:`, with or without `-n`. A Markdown link of MyST (`[](f)`) asks the domains in the same way and warns by itself, `myst.xref_missing`, without the reason.

A title on the node, which a Markdown link of a sidecar doc gives (`sidecars`), is the title of the link, whatever it resolves to. Otherwise the title of a link is the target's shown name; for a folder object or namespace object it is followed by `: <synopsis>`, ` (deprecated)` and ` (<platform>)` where given. `resolve_any_xref` returns one result named `mat:<role of the target's type>`.

### The callbacks

`extension.setup_with` connects them. The order on one event is the order it connects in.

```python
def index_stage(app: Sphinx) -> None: ...
def outdated(
    app: Sphinx,
    env: BuildEnvironment,
    added: set[str],
    changed: set[str],
    removed: set[str],
) -> list[str]: ...
def updated(app: Sphinx, env: BuildEnvironment) -> None: ...
def missing_hint(
    app: Sphinx, domain: Domain | None, node: pending_xref
) -> bool | None: ...
```

| Event                    | Function       | What it does, in order                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Order on the event                                                                         |
| ------------------------ | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `builder-inited`         | `index_stage`  | `config.project_settings`; `index.build(settings, file_types, previous)` with the stored index as `previous`; `index.changes(previous, current)`, kept on the instance; `reporting.warn_all(current.warnings())`, in every build; stores the new index; a new `ObjectStore(current, file_types)`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | after `config`'s check of the builder values, before `html_output` and `api_check.builder` |
| `env-get-outdated`       | `outdated`     | returns `records.outdated(changes, index)`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | before `html_output`                                                                       |
| `env-updated`            | `updated`      | `reporting.warn_all(records.reconcile())`, then `reporting.warn_all(records.parse_warnings())`; returns nothing                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | alone                                                                                      |
| `warn-missing-reference` | `missing_hint` | a quiet `mat` node (a type in a field) never gets here: `external`'s `keep_quiet` answers it at `missing-reference`. For a `mat` node whose text is a near miss of a described object, or is the path of a file, read from the root or the current folder as the lookup reads it, that `index.excluded` names and that exists below the project root: `mat.not_found`, and `True`, so Sphinx's own warning is left out. For `:mat:sidecar:` it is a path without its start (`sidecar_path`). The path of a file that no listed folder brings gets the hint of `hint`. For an `:any:` it is `mat.undescribed`, when the name finds a file that no page describes and that shadows a described one. Otherwise `None`: a role to an object the project has and no page describes gets no hint. | alone                                                                                      |

A build that reads no page and writes none saves no environment. The next build then gets the index of the last saved build as `previous`, and classifies again every file that changed since (finding 7 of the agent review of #380).

The domain's methods:

| Method                             | What it does                                                                                                                                                                                                                                                                    |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `clear_doc(page)`                  | `records.purge(page)`                                                                                                                                                                                                                                                           |
| `merge_domaindata(pages, other)`   | `records.merge(pages, other["records"])`. The index is the same in every process and no parsed object comes back (module-map notes, flag F12).                                                                                                                                  |
| `process_doc(env, page, document)` | "While a page is read" above: `records.note_link(page)` when the document has a `mat` reference node or an `:any:` node, which Sphinx's role makes, also one that no role of this module made (`embedded` wrote it); then the inherited members, and the files that decide them |
| `resolve_xref`, `resolve_any_xref` | above                                                                                                                                                                                                                                                                           |
| `get_objects()`                    | below                                                                                                                                                                                                                                                                           |

The domain has no `check_consistency`: a duplicate between two workers is found by `reconcile`. It has no `get_full_qualified_name`: names of other projects are `external`'s.

### The folder index, the inventory and the search

The index `mat-folderindex` ("MATLAB Folder Index", short "folder index") lists every described folder object and namespace object: its shown name, linked to its anchor, with its synopsis, its platform and the word "Deprecated" where given. The rows are sorted by the lower-case text of the reference and grouped by the first letter of the shown name.

`get_objects()` gives one entry for each of `records.described_objects()` that is no sidecar doc: the text of the path reference as its name, the shown name, `Described.object_type`, the page, the anchor, and the priority 0 for a folder object or namespace object and 1 for every other. The shown name is the object's MATLAB name only when that name finds it (`name_objects`), and its path reference otherwise, which the inventory writes as `-`. A property beside a method of its name has the MATLAB name too, when a page describes that method and the roles that take properties and no methods find the property by the name: `external` gives each role the right one of the two. Without a description of the method the property has its path reference, since `external` could not tell that the name finds another object in the other roles. An inherited method that has no address, since the path is the property's, is on no page under the class, so the property keeps the name: `Boiler.level` in the inventory is `/Boiler.m.level`. So a shadowed file, an off-path file and a private file show their path reference. An **object without a file** that has the name of a namespace is found by no name either, and its reference is that name, so another entry has its shown name too. Sphinx writes the inventory and the search index from these; `html_output` then replaces the addresses in the inventory by stable ones.

### For the modules above

```python
@dataclass(frozen=True)
class Lookup:
    text: str
    context: Context
    quiet: bool
    file: PathReference | None = None
    in_help: bool = False
    inherited: tuple[PathReference, str, InheritedMember] | None = None
    no_member: bool = False
    listed: bool = False

    @property
    def memberless(self) -> bool: ...


def context(env: BuildEnvironment) -> tuple[Context, PathReference | None]: ...
def lookup_of(env: BuildEnvironment, node: pending_xref) -> Lookup: ...
def help_source(path: Path, reference: PathReference) -> str: ...
def source_file(source: str | None) -> Path | None: ...
def warning_at(
    subtype: str, message: str, source: str | None, line: int | None
) -> ProjectWarning: ...
def written_at(
    env: BuildEnvironment, source: str | None, line: int | None
) -> AbstractContextManager[None]: ...
def links_moved(env: BuildEnvironment) -> bool: ...
def writes_stable_addresses(builder: Builder) -> bool: ...
def name_objects(env: BuildEnvironment) -> dict[str, Described]: ...
def descriptions(env: BuildEnvironment) -> dict[str, Described]: ...


@dataclass(frozen=True)
class SplitSignature:
    name: str
    arguments: str | None = None
    outputs: str | None = None
    arrow: str | None = None


def read_outputs(text: str) -> str | None: ...
def split_signature(sig: str, syntax: ReferenceSyntax) -> SplitSignature | None: ...
def signature_problem(split: SplitSignature, object_type: ObjectType) -> str | None: ...
def load(env: BuildEnvironment, reference: PathReference) -> Loaded: ...
def note_read(env: BuildEnvironment, reference: PathReference) -> None: ...
def load_superclasses(
    env: BuildEnvironment, reference: PathReference
) -> Inheritance: ...
def find_member(env: BuildEnvironment, reference: PathReference) -> Object | None: ...
def has_member(env: BuildEnvironment, reference: PathReference) -> bool: ...
def members_of(env: BuildEnvironment) -> Members: ...
def look_up(env: BuildEnvironment, text: str, here: Context) -> Found | NotFound: ...
def shadowed_message(
    env: BuildEnvironment,
    text: str,
    found: Found,
    here: Context,
    file: PathReference | None = None,
) -> str | None: ...
def off_path_message(
    env: BuildEnvironment,
    text: str,
    here: Context,
    file: PathReference,
    members: Members | None = None,
    readings: Iterable[tuple[str, bool]] | None = None,
    *,
    superclass: bool = False,
) -> str | None: ...
def note_text_warning(
    env: BuildEnvironment,
    subtype: str,
    message: str,
    file: PathReference,
    line: int | None,
) -> None: ...
def member_xref(
    env: BuildEnvironment, builder: Builder, node: pending_xref, contnode: Element
) -> Element | None: ...
def off_path_warning(
    env: BuildEnvironment, node: pending_xref
) -> ProjectWarning | None: ...
def name_of_declared(env: BuildEnvironment, found: Found, here: Context) -> str: ...
def hint(
    env: BuildEnvironment, text: str, here: Context, *, declared: bool = False
) -> str | None: ...
def refusal(env: BuildEnvironment, text: str, here: Context) -> str | None: ...
def undeclared(
    env: BuildEnvironment, text: str, here: Context, found: Found
) -> str: ...
def sidecar_path(
    text: str, current_folder: PathReference, paths: Collection[str]
) -> str | None: ...
def role_text(
    env: BuildEnvironment,
    node: pending_xref,
    text: str,
    shown: str,
    object_type: ObjectType | None,
) -> str | None: ...
def no_namespace(env: BuildEnvironment, name: str) -> str: ...
def folder_argument(
    env: BuildEnvironment,
    text: str,
    location: tuple[str | None, int | None],
    *,
    class_folders: bool = False,
) -> PathReference | None: ...


def is_readable(name: str, syntax: ReferenceSyntax) -> bool: ...
def no_path(name: str, object_types: Collection[ObjectType]) -> str: ...
```

- `SplitSignature`: a signature as "The signature" above reads it: `name` as written, `arguments` or `None`, `outputs` as they are shown, `""` for `[]`, or `None` without an `=`, and `arrow`, the text after a `->`, or `None`.
- `split_signature`: a text in these parts; `None` for a text of another form. `documenters.split_argument` reads an auto directive's argument with it.
- `read_outputs`: outputs as they are shown, `""` for `[]`; several names without brackets get them, as an event handler may give them; `~` and `...` count only between brackets; `None` for a text that is no outputs.
- `signature_problem`: the message of the `mat.directive` warning for a `->`, or for the outputs of a type without `parentheses`; `None` without either. For both it is that of the outputs, since nothing is described then.
- `load`: `objects.get(reference)` of `of(env)`, and for each of `Loaded.files` one `records.note_rendered(env.docname, file, index.stamp(file), warnings)` with the warnings of `Loaded.warnings` whose `path` is that file. Every documenter, and a directive that describes a member by hand, reads a file through it, so the page is read again when the file changes. When one of these files could not be read, it calls `env.note_reread()`, so the page is read again in the next build: a file that is only locked for a while keeps its stamp, and no rule of `page_records` sees it. The warnings are not reported here; the build reports them once (`page_records.parse_warnings`).
- `note_read`: notes the same files as `load`, without their warnings, for a page that links to a member and shows nothing of the file. So the parse-stage warnings of a file come from the pages that show it only.
- `load_superclasses`: what the class inherits, `objects.inherited`, with each of its superclasses read with `load`. `class_documenters` gets the inherited members through it.
- `find_member`: `load` of the member's file, then what `objects.member` gives. When that is nothing, the member that the class inherits (`load_superclasses`) and that has the path under it: not the one of a property and a method whose path is the other's. `None` for a reference whose file is not in the index. `documenters` asks it for the members that help text names.
- `has_member`: whether `find_member` gives a member.
- `members_of`: gives a lookup the member keys of a file, as `resolution.resolve` takes them: `objects.member_keys`, those that its class inherits included. It is `None` for a file without an object, so nobody knows its members. Each file and its superclasses are read with `load`, once for each call of `members_of`.
- `look_up`: what the argument of a directive finds: `resolution.resolve` on `index.names(file_types)`, with `members_of`. A namespace object is described by its own directives only. So where a text finds the current namespace itself, and the caller does not take a namespace, the name is looked up once more inside it: after `mat:namespace:: geom` the argument `geom` is `/+geom/geom.m`, when there is one.
- `shadowed_message`: the text of `mat.shadowed` for a name and what it finds; `None` unless `matlab_warn_shadowed` is true and `resolution.shadowed` gives other files. `file` is the file in whose text the name stands. It is `None` too for the text of a file that an entry of `matlab_src_search_path_changes` has: the person who wrote the entry knows the order.
- `off_path_message`: the text of `mat.off_path` for a name that finds nothing in the text of `file`; `None` when `resolution.off_path` gives none: no off-path file has the name, or no entry would make the name find it. The message has the entry of `matlab_src_search_path_changes` to write: the one that `file` has already, else one for `file`. It names the place that `OffPath.end` gives: `'bottom'`, `'top'` or `the start of 'top'`. `readings` are the names an entry of "See also" was looked up as (`help_text.Used.readings`); the first for which `off_path` gives a file counts. With `superclass` the name is one after `<`: `resolution.off_path_class` is asked, and `members` and `readings` play no part.
- `note_text_warning`: notes a warning about the text of a project file with the page and that file, by `records.note_rendered`. `updated` reports it with the parse-stage warnings, so it is given once in a build, however many descriptions show the text, and in every build until its cause is gone.
- `off_path_warning`: the `mat.off_path` warning of a role in help text that nothing resolved, in no project; `None` for a role on a page, which gets `missing_hint`. It counts the same members as `members_of`, but none for a name alone in a role that takes no members, since a member that a page describes would have been linked, and notes nothing, since no page is read then. `external` asks it last.
- `hint`: what to write for a directive's name that `resolve` does not find: the message of `resolution.near_miss` when it has something to write, else that of a file that the patterns leave out or that no listed folder brings; `None` when there is neither. A member that its file does not have is nothing to write, since a directive refuses it; when the near miss has nothing else, the message is that the file has no such member (`/@C/C.m.phantom/` and `C.m.phantom` give `/@C/C.m has no member phantom`). It reads the files of such members with `load`. `documenters` asks it for an auto directive's name, with `declared`: an auto directive refuses an inherited member, so the message has `name_of_declared` in its place.
- `member_xref`: the link of a role to a member that the role does not take, such as `:mat:class:` to a property, for a text that is a name alone; `None` when the text means no such member, or no page describes it. `external` calls it when no project has what the role takes, before it looks for an item of another type. It is `None` for a `memberless` lookup.
- `name_of_declared`: how a page names an inherited member by the class that declares it: the MATLAB name (`Tank.drain`) when `look_up` finds the member by it from `here`, else its path.
- `refusal`: the message that refuses such a name: `hint`, else for every path that the project has no such file, else the near miss without something to write. `None` for the name of an object without a file.
- `undeclared`: the message for a name whose file does not have the member, which `NotFound.lacking` gives. A text that is also the name of a file with its extension (`f.m`, the member `m` of `f`) gets that hint.
- `sidecar_path`: the path to write for the text of a **sidecar doc** without its start, `docs/notes.md`: from the current folder (`./`), else from the root, when it is one of `paths`. `sidecars` calls it for `mat:autosidecar`.
- `role_text`: the text of a role's link to an object; `None` for a role with an explicit text.
- `no_namespace`: the message for the argument of `mat:namespace` or `mat:autonamespace` that is no namespace ("Errors and warnings").
- `folder_argument`: a folder argument read as "A folder argument" above reads it, with its warning at `location`: a folder of the project, or `None` after a `mat.not_found`. `class_folders` lets it be a class folder, for `mat:currentfolder`. `mat:autofolder` reads its argument with it.
- `no_path`: the `mat.directive` warning of a signature, a `:reference:` or a member key that cannot be read; where what stands before an `=` or a name is what cannot be read, it says how outputs are written when one of the directive's object types has `parentheses`, and for `ATTRIBUTE` that `:annotation:` gives a value. An auto directive gives it for a name that `is_readable` refuses, as a hand-written directive does.
- `is_readable`: whether a name can be a name or a path: `False` for a signature that cannot be read (`f(x`) and for outputs that cannot (`[a, b] f`, `~ = f`).
- `context`: where a directive's argument stands at this point of the page, with `accepts=None`, and the file in whose description it stands, if any. An auto directive looks its argument up with it.
- `lookup_of`: what a `mat` reference node or an `:any:` node asks: its text without `~`, its context with the object types the role accepts (`None` for `:any:`), whether it is quiet, the file in whose text it stands, whether that text is help text, and the inherited member that the text finds: the class that inherits it, its key, and the `resolution.InheritedMember`, or `None`. The last is there only when `process_doc` noted it on the node. `no_member` says that the text is a type in a field that is a name alone, and `listed` that it is a name alone of `matlab_external_names` in a role that takes no members; `memberless` is either. `external` resolves the same lookup against an inventory.
- `help_source`: the docutils source of a line of **help text**: `<path with />:docstring of <reference>`. It is the form the suite pins for a warning of docutils in help text (CH-HELP-11); the word in it is Python's, kept because users' tools read it. `embedded` writes it and a role reads it.
- `source_file`: the file a docutils source names: the path itself, or the path part of a help-text source. A relative one, as docutils gives for a file that an `include` reads, is read from the working folder, as docutils does. `None` for no source and for a relative one that names no file there.
- `warning_at`: a `ProjectWarning` with the file of `source` and the line. A module that may not import `model` makes its page warnings with it.
- `written_at`: until it ends, a description is recorded as written at this place and not at its own line. It takes effect when none is in force, or when `source` is a sidecar doc of the index; otherwise the outer one stays. An auto directive wraps what its documenter wrote in it, so a `mat.duplicate` names the directive a person wrote.
- `links_moved`: whether the index stage found a change of what a role finds or shows although no description changed: the methods that the method files give and their references (`index.methods()`), the namespaces with one folder only, whose folder shows the namespace's name, or the files that share their MATLAB name with another file, with a namespace or with a member that a class could have, or the members of a class beside a namespace of its name. An edit of the search path changes the index, and Sphinx reads every page again then. `html_output` passes it to `page_records.pages_to_write`.
- `writes_stable_addresses`: whether a build writes stable addresses. It is true when all of these hold:
  - `matlab_stable_urls` is true;
  - the build is an HTML run (`config.runs_of`);
  - the builder's name is `html` or `dirhtml`;
  - its `out_suffix` **can name an address file**: at most 20 bytes, of the characters an address may hold (`A-Z a-z 0-9 _ . + @ - ~`), and not ending in `.`, so that an address file stays within 255 bytes, in its folder, and one file on every system (Windows drops a final `.` and reads `:` as the start of a data stream).

  The `link_suffix` is in no file name and has no limit. `html_output` warns once when only the `out_suffix` stands in the way. These two builders write each page to a file of its own on a web server, where a stable address leads to the page an object is on now. Any `html_file_suffix` and `html_link_suffix` will do: the address files take the builder's `out_suffix`, and links to them its `link_suffix`. Every other builder writes none, also one that derives from the `html` builder:
  - `singlehtml` puts every page in one file, so no object moves, and its `get_target_uri` is `#document-<page>` without a file (Sphinx 8.0 to 9.1 alike), so an address would point to the output folder;
  - the help builders `applehelp`, `devhelp`, `htmlhelp` and `qthelp` pack the pages for a help viewer and not for a web server;
  - EPUB and the builders of other formats have no URLs;
  - a builder of another extension under another name writes none either: the test is by name, so it does not change when Sphinx adds a builder.

- `descriptions`: the chosen description at each path that a page describes, by the text of the path reference, without the sidecar docs. It is one object until a page is read or removed, so a caller can keep what it makes from it: `class_documenters` finds the links of an inherited list in it.
- `name_objects`: for each MATLAB name of a described object, the chosen description of what the name finds outside every file, class, namespace and folder. A name that finds an object which no page describes, or whose description has another name, is left out. An inherited member counts when a page describes it under the class. The object is the file that the search path chooses, a namespace, a member or an object without a file. Of a class beside a namespace of its name every member counts, described or not: `Cls.sub` is the static method before the namespace `+Cls/+sub/`, and the address does not move when the method gets help text. It has the stable address of the name, `mat/name/<name>`, and no other object has one: a shadowed file, an off-path file and a private file have the address of their path reference only. The addressed objects are every one of `records.described_objects()` that is no **sidecar doc**, which is what `get_objects()` lists; those with a path reference are the set for `output_names.ref_addresses`, and an **object without a file** has the address of its name only (CH-ANCHORS-02 pins no address file for a sidecar doc).

## Invariants

- Nothing is kept in a module-level variable. Two domain classes of two `setup()` calls, and two environments, share no state.
- `env.domaindata["mat"]` holds a `ProjectIndex`, a `PageRecords` and the `MemberKeys` of `members`, and nothing else; no `ObjectType`, parsed object, node or callable is stored. The `ObjectStore`, the `Changes` and the name tables are never stored and never merged.
- The index stage runs once in every build, in the main process, before any page is read, and it alone gives the warnings of the index stage to `reporting`.
- `mat.duplicate` and the parse-stage warnings are given once in a build, at `env-updated`, in the main process; a serial and a `-j` build give the same ones.
- No directive and no role gives `mat.duplicate`; a directive writes an anchor exactly when `note_described` returns `True`, so no page has one id twice.
- Every anchor is `naming.anchor(reference)`; a sidecar doc's is `naming.sidecar_anchor(reference)`.
- No role parses a file while its page is written: it resolves against the names of the project, the described objects and the inherited member on its node. Only `off_path_warning` reads one then, for a name in help text that found nothing. While a page is read, `process_doc` parses the classes that a text could name a member of, with their superclasses. The index stage reads each class beside a namespace of its name, with its superclasses. What its link to an object depends on in the index is what `links_moved` compares, so its page is written again when that changes. A directive that asks the index notes a lookup, so its page is read again when what it finds can change; one that describes a member of a file reads that file with `load`, so its page is also read again when the file or a superclass changes. A page that describes only the file is not: it shows nothing of the file's content.
- One name at one place finds one object. No warning says that a name is ambiguous within the project, and a role never links to a file that MATLAB would not take.
- A role and a directive at one place of a page get the same current folder, namespace and current class, and `:any:` gets what a role gets.
- A text that is the path reference of a described object links to it from every place.
- What a hint says to write finds the object from where the text stands: in a directive an object of the project, in a role a described object. Where a class or a member of one has the name of the described namespace, the hint of a role is the role to write, `` :mat:namespace:`Cls.sub` ``. The directive must be one for that object: a folder or namespace that `mat:function` is given is told its name and still needs `mat:folder` or `mat:namespace`. A hint names a member only when its file has it or nobody knows the members of the file, and in the content of a class also a member of that class that the file does not have, which can be described there.
- A refused name leaves nothing: no anchor, no index entry, no inventory entry, no record of a description, and a refused folder argument no change of where the text after it stands.
- The shown text of a role without an explicit text is the shown name of the object for a path, and what was written for a MATLAB name, less the parts `~` drops, plus `()`.
- The shown name of an entry in the inventory is a MATLAB name only for the object that has the address of that name, as both read `name_objects`, and for a property beside a described method that has it.
- A warning of this module has the file and line of the role or directive, made by `warning_at`; one that `note_text_warning` notes has the project file and the line of its text.
- No function recurses.

## Errors and warnings

| Condition                                     | Type           | Message                                                                                  |
| --------------------------------------------- | -------------- | ---------------------------------------------------------------------------------------- |
| `of(env)` before the index stage of the build | `RuntimeError` | `The MATLAB project is not indexed yet; domain.of(env) is valid from builder-inited on.` |

This is a fault of the caller. A `ConfigError` of `config.project_settings` cannot reach the index stage, because `config` raised it at `config-inited`.

Warnings, each given to `reporting.warn`:

| Condition                                                                                                                                                                                           | Subtype           | Message                                                                                                                                                                                                                                                                                                                                                                            | Location                  |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- |
| with `matlab_warn_shadowed = True`, the file that a role, `:any:` or a directive finds by its name shadows another one; not in the text of a file with an entry in `matlab_src_search_path_changes` | `mat.shadowed`    | `'<name>' is <chosen> here, which shadows <others>; write the path reference to name another one`                                                                                                                                                                                                                                                                                  | the role or the directive |
| the file that a role or `:any:` finds by its name has no description, and a file that it shadows has one                                                                                            | `mat.undescribed` | `'<name>' is <chosen> here, which no page describes, and stays text; a page describes <others>, which it shadows: describe <chosen>, or write the path reference of the other`                                                                                                                                                                                                     | the role                  |
| a role that a person wrote in help text has a name that finds nothing, in no project, and an off-path file has the name                                                                             | `mat.off_path`    | `'<name>' finds nothing from <file>, but <found>, which is not on the search path, has the name; if the code of <key> puts its folder on the path, add '<folder>' to <end> of the entry '<key>' in matlab_src_search_path_changes`                                                                                                                                                 | the role                  |
| a `->` in a signature                                                                                                                                                                               | `mat.directive`   | `<signature> has a '->', which is no MATLAB; the text after it is left out.`, then for outputs, when none stand before the name, ` Write the outputs as the function line has them: <signature>`                                                                                                                                                                                   |
| outputs for a type without `parentheses`, such as `level = 1` for `mat:attribute`; nothing is described                                                                                             | `mat.directive`   | `<signature>: only a function or a method has outputs; write the name alone`, and for `mat:attribute` `, and a value with :annotation:`                                                                                                                                                                                                                                            |
| a signature that cannot be read; a `:reference:` that does not read; a name that is none, such as `.tool`                                                                                           | `mat.directive`   | `<name> names no object of the project and cannot be the path of one; write a MATLAB name or a path such as /tools/f.m`, and after outputs that cannot be read `, with outputs as in r = f(x) or [a, b] = f(x)`                                                                                                                                                                    | the directive             |
| in the content of a class, a path that names no member of it, or a text that is no member key                                                                                                       | `mat.directive`   | `<name> is no member of <owner>, in whose content it stands; write one of its members`, and where something is found `, such as <member>` or `, or write <it> outside the content`                                                                                                                                                                                                 | the directive             |
| the name of a hand-written object directive, is a near miss, or under `-n` that of a role is one with something to write                                                                            | `mat.not_found`   | `resolution.NearMiss.message`                                                                                                                                                                                                                                                                                                                                                      | the directive or the role |
| the name of a hand-written object directive is another path that names nothing                                                                                                                      | `mat.not_found`   | `<name> finds nothing: it is a path, and the project has no such file; write the path of a file of the project, or a MATLAB name for an object without a file`                                                                                                                                                                                                                     | the directive             |
| a hand-written member, outside the content of its class, that its file does not have, also written as a near miss, there or in an auto directive                                                    | `mat.not_found`   | `<name> finds nothing: <file> has no member <key>`, and for a class `; to describe a member that the file does not declare, write <key> in the content of its class`; for the MATLAB name of a file whose type has no members, such as a function that returns a structure, `; to describe it as an object without a file, give the directive :reference: <its whole MATLAB name>` | the directive             |
| `mat:folder` or `mat:autofolder` is given a class folder                                                                                                                                            | `mat.not_found`   | the class, from `resolution.NearMiss.message`; for a class folder without its class file, `<text> finds nothing: a class folder is documented through its class, and the project has no file of this one`                                                                                                                                                                          | the directive             |
| `mat:namespace` is given a name that is no namespace                                                                                                                                                | `mat.not_found`   | `no_namespace`: for the path of a folder of a namespace, with or without its final `/`, `'<name>' finds nothing: a namespace is written by its MATLAB name; write <MATLAB name>`; else `'<name>' is not a namespace of the project; write the MATLAB name of a namespace (a.b for /+a/+b/)`                                                                                        | the directive             |
| a folder argument is no path of a folder                                                                                                                                                            | `mat.not_found`   | the message of `resolution.near_folder`                                                                                                                                                                                                                                                                                                                                            | the directive             |
| a folder argument is the path of a folder that the project does not have                                                                                                                            | `mat.not_found`   | `<text> finds nothing: the project has no folder of this path with a file or a sidecar doc in or below it`                                                                                                                                                                                                                                                                         | the directive             |
| a path or a folder argument, without a project root                                                                                                                                                 | `mat.not_found`   | `<text> finds nothing: matlab_src_code_project_root is not set, so the project has no files`                                                                                                                                                                                                                                                                                       | the directive             |
| a role's text starts with a dot that is not `./` or `../` (CHF-71, ready)                                                                                                                           | `mat.not_found`   | `<text> is no reference: a leading dot is not supported; write the MATLAB name, or a path from the current folder that starts with ./`                                                                                                                                                                                                                                             | the role                  |
| a hand-written, auto or folder directive, or under `-n` a role, names a file, or a folder with a project file, that exists and that an exclude pattern matches                                      | `mat.not_found`   | `'<text>' names <reference>, which matlab_src_exclude_patterns leaves out of the project`                                                                                                                                                                                                                                                                                          | the directive or the role |
| the same, and no listed folder brings it; no message when listing the folder would not help: it is outside the root, below a link cycle, or has a name the walk refuses                             | `mat.not_found`   | `'<text>' names <reference>, which no listed folder brings; add '<folder>' to matlab_src_search_path or matlab_src_off_path_folders`                                                                                                                                                                                                                                               | the directive or the role |
| under `-n`, `:mat:sidecar:` names a described sidecar doc without the start of its path                                                                                                             | `mat.not_found`   | `<text> finds nothing: a path starts with /, ./ or ../; write <path>`                                                                                                                                                                                                                                                                                                              | the role                  |

`<name>` and `<text>` are quoted as Python's `repr` does. The row of a leading dot is new (CHF-71, ready); its issue gives no text, so this one is proposed.

A role or directive in help text has the path of the file and the line in the file. `reporting` words that as `<file>:<line>`. **Decided:** a `mat.*` warning in help text reads `<file>:<line>`, the one form `reporting` words, like every other `mat.*` warning (CHF-22, ready); only docutils' and Sphinx's own warnings keep `docstring of <reference>`.

`documenters` and `class_documenters` give `mat.shadowed` and `mat.off_path` for the names they look up, with the words of this module. `matlab_warn_shadowed` is off by default; the other two are always on.

The domain also passes on, unchanged: the warnings of the index stage (`index.warnings()`), `mat.duplicate` and the parse-stage warnings (`page_records`). A target that is not found and gets no hint is Sphinx's `ref.<role>` warning under `-n`; without `-n` it is silent, hint or not.

## Scenarios

| Scenario                                             | What it shows of this module                                                                                                                                                                                                               | Status                                                                                                                                                                                                                                                                                                                                             |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-REFS-01                                           | Every role, by MATLAB name and by path reference: address and text of each link; `const` and `enum`; `:mat:sidecar:` with and without text.                                                                                                | Changes with CHF-12 (ready): `:mat:func:` to a class shows no `()` and `:mat:class:` to a function shows them. Changes with CHF-17 (ready): the sidecar role's text is `inline` both times.                                                                                                                                                        |
| CH-REFS-02                                           | Short names after `mat:currentfolder` and `mat:namespace`, the suffix form, and roles in the content of a class; a hint for a private file's name.                                                                                         | Changes with CHF-71 (ready): a leading dot that is not `./` or `../` is an error with advice, so the suffix form goes.                                                                                                                                                                                                                             |
| CH-REFS-03, CH-ANCHORS-05                            | A role and `:any:` to a name of two files link the one that the search path has first, without a warning; by path a link to each.                                                                                                          | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-REFS-04                                           | A namespace in two folders: a role by name is the namespace, so without `mat:namespace` it finds no description, and it links once `mat:namespace` describes it. `:mat:folder:` finds a folder by its path.                                | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-REFS-05                                           | A target no page describes: `None`, so silent, or `ref.*` under `-n`.                                                                                                                                                                      | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-ANCHORS-01                                        | The anchors of every object type, the roles to them, the inventory entries.                                                                                                                                                                | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-ANCHORS-04                                        | With `matlab_warn_shadowed = True` a role and `:any:` link the file that the search path chooses, each with `mat.shadowed`.                                                                                                                | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-ANCHORS-06                                        | A public and a private `g.m` in one folder: only the public one has the name in the inventory; `g` from `/c/` links the private one.                                                                                                       | As pinned. `:any:` gets the current folder (CHF-20, ready).                                                                                                                                                                                                                                                                                        |
| CH-ANCHORS-08, CH-CLASS-11                           | A second description on one page.                                                                                                                                                                                                          | Changes with CHF-18 (ready): it writes no anchor and no index entry, and `reconcile` gives `mat.duplicate`. The text `/Odd.m.m` names the method `m` of `/Odd.m`, never the file `/Odd.m.m`, an accepted cost (CHF-19).                                                                                                                            |
| CH-NAMES-01, CH-NAMES-03 to CH-NAMES-06, CH-NAMES-11 | Signatures, index entries, inventory entries and links of files, members and folders; `matlab_add_namespace_names = False`.                                                                                                                | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-NAMES-02                                          | The same in a namespace; a hand-written object without a file; the only folder of `nmpkg.sub`.                                                                                                                                             | Changes with CHF-37 (ready): the folder's index entry is `/+nmpkg/+sub/ (folder)`.                                                                                                                                                                                                                                                                 |
| CH-NAMES-07                                          | Path references in roles: `~`, explicit texts, `./`, `../`, from a current folder.                                                                                                                                                         | `./alpha/f.m` and `../beta/f.m` link and show the shown name of the file they link to.                                                                                                                                                                                                                                                             |
| CH-NAMES-08, CH-NAMES-10                             | The signature of a file MATLAB cannot call.                                                                                                                                                                                                | Changes with CHF-08 (ready): the name is the whole path reference (`/bad-name.m`); on `big-update` the text was split at its last `/`, or else its last `.`, which cut `bad-name.m` into `bad-name.` and `m`.                                                                                                                                      |
| CH-NSPACE-01, CH-NSPACE-02, CH-NSPACE-07             | The namespace object: signature, inventory entry, roles to it and to its members.                                                                                                                                                          | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-NSPACE-04                                         | `mat:folder` of a folder of a namespace, of the name of a namespace and of a class folder.                                                                                                                                                 | `mat:folder` takes a path only: the name of a namespace and a class folder give `mat.not_found` with what to write. Changes with CHF-36 (ready): the name of several folders describes nothing; `big-update` went on to describe a folder that does not exist. Changes with CHF-18 (ready): the second description of `/x/+multi/` is a duplicate. |
| CH-NSPACE-06                                         | A namespace and its only folder in the general index.                                                                                                                                                                                      | Changes with CHF-37 (ready): `geo (namespace)` and `/+geo/ (folder)`; `big-update` gave both the same entry.                                                                                                                                                                                                                                       |
| CH-NSPACE-08                                         | Hand-written `mat:namespace` and `mat:currentfolder`, a wrong namespace name; `mat:currentfolder` of a namespace's name and of `/nosuch/`, which change nothing.                                                                           | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-CONFIG-08                                         | Without a project root, hand-written `mat:function` and `mat:class` describe objects without a file, and roles link to them.                                                                                                               | As pinned. CHF-04 (ready) changes a text of the documenters.                                                                                                                                                                                                                                                                                       |
| CH-CONFIG-09                                         | A role to a file the patterns leave out.                                                                                                                                                                                                   | Changes with CHF-05 (ready): `mat.not_found` with the text above, in place of `ref.func`.                                                                                                                                                                                                                                                          |
| CH-FTYPE-01, CH-FTYPE-04                             | `:mat:func:` and `:mat:class:` to an app.                                                                                                                                                                                                  | Changes with CHF-12 (ready): the link stays and shows no `()`; on `big-update` the role alone decided.                                                                                                                                                                                                                                             |
| CH-FTYPE-03, CH-FTYPE-06                             | `thing.m` and `thing.mlapp` in one folder: `:mat:func:`, `:mat:app:` and `:mat:obj:` each link the app, which comes first in a folder; an app in a namespace.                                                                              | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-SIDECAR-01, CH-SIDECAR-02                         | `:mat:sidecar:` by path reference, by file name alone, to its own page; `:mat:obj:` to a sidecar doc; no inventory entry.                                                                                                                  | Changes with CHF-17 (ready), as CH-REFS-01.                                                                                                                                                                                                                                                                                                        |
| CH-INCR-01 to CH-INCR-03                             | The index stage gives `Changes`, and `outdated` passes on what `page_records` names. The roles page names a member of a class (`Shape.Width`), so it is read again when the project gets or loses a file.                                  | As pinned. CHF-34 (ready) changes a note that `sidecars` makes.                                                                                                                                                                                                                                                                                    |
| CH-INCR-06                                           | `-j 2` against a serial build: `merge_domaindata`, and the warnings of `env-updated` in the main process.                                                                                                                                  | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-INCR-08                                           | A page describes two members by hand, one that the class file does not have; an edit adds that one and removes the other: the page is read again, and so is the roles page, which names a member of the class; both equal a clean build's. | As pinned.                                                                                                                                                                                                                                                                                                                                         |
| CH-NAMES-13                                          | A class that inherits a property and a method of one name: the roles to each, and the inventory, which has the property under the class.                                                                                                   | As pinned.                                                                                                                                                                                                                                                                                                                                         |

No scenario has a file type with another member separator, an environment of another `DATA_VERSION`, `const` or `enum` to a function, or two domain classes in one process. The unit tests of inherited members show what each way to name one finds, with `matlab_inherited_members` on and off, and the member described under the class, under the class that declares it, or nowhere; that a page which only links follows each change of the code and of the descriptions, as a clean build does; and that it gives no parse-stage warning of the files it asked. Unit tests build small projects with the made-up file type of the test suite for these, and for each row of the tables of signatures, role texts and results, for a name that finds nothing: the objects without a file (`Manual`, `nmpkg.sub.written`, `my-tool`), each refusal and each near miss, as a directive and as a role, where the text of the hint is then put in its place and finds the object, for a role, a directive's signature, a folder argument and `:reference:` with the paths `/two  sp/g2.m` and `/ lead/f.m` beside `/two sp/g2.m` and `/lead/f.m`, each linking or describing its own file (finding 5 of the agent review of #380), for a build that reads no page and writes none again after a file changed that no page rendered: the stored index stays that of the build before, the next build classifies the file again, and the pages equal a clean build's (finding 7 of the agent review of #380), and for `writes_stable_addresses` with the builders `html`, `dirhtml`, `singlehtml`, `htmlhelp`, `qthelp`, `epub`, `latex`, and a subclass of the `html` builder registered under another name (finding 2 of the agent review of #380 and its second round: only `html` and `dirhtml` write addresses), and `html` with `html_file_suffix = ".htm"`, which writes them, and with a suffix of 21 bytes or one holding `/`, which does not (third round), nor one holding `:` or ending in `.` (fourth round); they compare `of(env)` in a worker and in the main process, and hold the list of stored fields beside `DATA_VERSION`.
