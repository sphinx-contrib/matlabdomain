# Architecture: the module map

The layers and modules of sphinxcontrib-matlabdomain 1.0, how a file type fits in, the diagram and the import contract. This page is the module map's permanent home (decision 10). It follows `.scratch/big-update-try-2/decisions.md`, the ADRs 0001 to 0004 in `.agents/adr/` and `GLOSSARY.md`. Where it departs from a decision, section 8 says so and why.

Words. "Module" and "package" here mean Python modules and packages. MATLAB things keep their glossary names; **object type**, **project part** and **page part** are now among them. Two more words are the map's own. An **object class** is the Python class of a parsed object, such as `FunctionObject`. A **part** is something `setup()` passes in: the project part or the page part of a file type (section 3). Names of functions and types are proposals; the module specs fix them.

Line counts are `big-update`'s lines for the matching code: about 13,900 package lines there, about 13,450 here, both without the skill scripts. The new code will be longer than that (flag F9).

## 1. Layers

Three rules hold for every layer.

- **Imports go down.** A module imports only modules in lower layers, never one in its own layer. Imports inside functions and under `TYPE_CHECKING` count.
- **Calls go down.** A function calls its own module and the modules it imports. It also calls the parts that `setup()` gave its module, and those lie in lower layers too: the file types (layer 5) are called by `index` and `objects`, and the documenters (layers 11 and 12) by `folder_documenters`. A part is called only through a contract that is defined at or below its caller. Nothing is looked up in a module-level registry. So every call follows an import or a contract, and both go down. The exceptions are in flag F4.
- **Sphinx comes in through `setup()` only.** Sphinx and docutils call the package only through what `setup()` gave them: event callbacks, the domain, directives, roles, a post-transform and the builder. Each of these is defined in the lowest module that can hold it; only `extension.setup_with()` connects it.

A module that needs parts has one function that takes them and returns what Sphinx will call: `domain.domain_class(file_types)`, `config.checks(file_types)`, `sidecars.exclusion(file_types)`, `folder_documenters.directives(documenters)`. `setup_with()` calls each once. No part is kept in a module-level variable.

Bottom to top:

| Layer | Modules                                                 | Lines | What the layer is                                                                                                                     |
| ----- | ------------------------------------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | `naming`, `package_version`                             | 615   | Every naming rule; the package's version. Standard library only.                                                                      |
| 2     | `output_names`, `owned_files`, `file_text`, `container` | 515   | Small helpers about files: names of files the package writes, files it owns, reading a project file as text, reading a zip container. |
| 3     | `model`                                                 | 300   | The data that crosses module boundaries: object types, warnings, parsed objects.                                                      |
| 4     | `filetype`                                              | 180   | The project part of the file-type contract.                                                                                           |
| 5     | `filetypes`, `resolution`, `reporting`, `walk`          | 2,220 | The file types (`.m`, `.mlapp`); the lookup order; the one place that gives a warning to Sphinx; the walk over the project.           |
| 6     | `index`, `file_type_list`                               | 435   | The index stage: every file classified and named, without parsing. The list of the file types the package ships.                      |
| 7     | `objects`                                               | 300   | The parse stage: a file's parsed object, on first request.                                                                            |
| 8     | `page_records`, `help_text`, `config`                   | 1,160 | What the pages hold; help text as reST; the `matlab_*` table.                                                                         |
| 9     | `domain`                                                | 850   | The Sphinx domain `mat`.                                                                                                              |
| 10    | `embedded`                                              | 200   | Project text rendered into a page.                                                                                                    |
| 11    | `documenters`, `sidecars`                               | 1,030 | Auto directives for files (functions, scripts, plain files) and the page part of the contract; sidecar docs.                          |
| 12    | `class_documenters`                                     | 800   | Auto directives for classes and their members. A file type's own page module goes in this layer.                                      |
| 13    | `folder_documenters`, `external`, `html_output`         | 1,210 | Folder and namespace pages; other projects; what an HTML build writes besides pages.                                                  |
| 14    | `command`                                               | 130   | What the `scmd` commands share.                                                                                                       |
| 15    | `api_check`, `apidoc`, `skills`                         | 1,760 | Tools. The skill folders also hold 637 lines of scripts.                                                                              |
| 16    | `quickstart`                                            | 1,550 | The quickstart tool.                                                                                                                  |
| 17    | `cli`, `extension`                                      | 190   | `scmd`; `setup()`.                                                                                                                    |

Layers 1 to 7, `page_records` and `help_text` do not import Sphinx or docutils, except `reporting`. A contract checks it (section 5). So the project can be indexed and parsed without a Sphinx application, and those modules return warnings as data.

The core is layers 1 to 13. The tools are above it: `command`, `api_check`, `apidoc`, `skills` and `quickstart`. So the layers contract itself keeps the core from importing a tool. `extension` and `cli` are side by side on top, and neither imports the other: `extension` gives Sphinx the core and the API check's builder, `cli` gives `scmd` its commands. A second contract keeps the commands from importing page code.

## 2. Modules

Unless a block says otherwise, a module calls only what it imports and is called directly by the modules above that import it. "Imports" lists the package's own modules; other imports are named after "also". A test checks each list (section 4).

Each module has a spec beside its planned file, `sphinxcontrib/matlab/<module>.md`. The spec is the authority for the module's interface: the "Interface" lines of the modules built so far (PR 1: layers 1 to 6 but `filetypes.mlapp`, then `config` and `extension`) name what their specs make public; those of the modules still to come are the outline that was signed off, and "Changed by the specs" in section 8 lists where a spec decided otherwise. The "Imports" lines below and in the specs are equal; a script compared them.

### Layer 1

**`naming`** (600). Every naming rule, written once: path-reference syntax, MATLAB names, anchors, the folder layout (`+`, `@`, `private`), identifier rules and what changes with the MATLAB version. Pure functions and frozen dataclasses.

- Imports: none.
- Interface: `MatlabVersion` (`parse`, order, `name_length_max`, `class_subfolders_callable`), `OLDEST_VERSION`, `DEFAULT_VERSION`; `ReferenceSyntax`, `PathReference` (folders, file, member key), `ROOT`, `is_member_key(key)`, `parse_reference(text, syntax)`, `resolve_relative(text, current_folder)`, `namespace_reference(matlab_name)`, `namespace_name(reference)`; `FolderKind`, `PlacedFolder`, `Placement` (the folders from the project root to the file's folder, each with its kind and name), `placement(reference)`, `folder_namespace(placement, version)`, `visible_from(reference)`; `matlab_name(placement, stem, version)`, `is_identifier(name, version)`, `is_keyword(name, version)`, `not_callable_reason(placement, stem, version)`, `member_name(matlab_name, key, separator)`; `anchor(reference)`, `ANCHOR_PREFIX`.
- `syntax`, a `ReferenceSyntax`, gives the extensions and, for each, the separator that a member follows the file with. So `naming` names no file type, and a path reference is split in one place.

**`package_version`** (15). `version()`: the installed distribution's version, for `setup()`'s return value, `scmd --version` and the files the package writes. Imports: none.

### Layer 2

**`output_names`** (160). Names of what the package writes: API page names (escaped folder and namespace names, ranged pages) and stable addresses (`mat/ref/…`, `mat/name/…`) with their escape rule. Pure.

- Imports: `naming`.
- Interface: `api_page_names(references, sidecars, tocfile) -> PageNames(names, collisions)`, `Collision`, `namespace_page_names(namespaces, tocfile, taken)`, `ranged_page_name(name, number)`, `ref_addresses(references)`, `name_addresses(names)`, `address_uri(address)`, `is_name_address(uri)`, `STABLE_FOLDER`. Those of files take a parsed `PathReference`, never text to split.
- It is low because `domain` links to chooser pages, `html_output` writes them, `apidoc` names API pages and `external` reads addresses from inventories. They need the names and not each other.

**`owned_files`** (150). Files the package writes into folders people also write in: the marker line that says a file is the package's, writing only when the text changed, renaming when only the case differs, removing only what carries the marker.

- Imports: none.
- Interface: `Marker`, `is_owned(path, marker)`, `Outcome`, `write_if_changed(path, text, marker)`, `CaseRenames`, `rename_case(root, paths, marker)`, `remove_owned(paths, marker, keep, root)`, `API_PAGE_MARKER`.

**`file_text`** (110). Decodes a project file's bytes the way MATLAB reads them: a BOM, then the configured encoding, then a fallback.

- Imports: none.
- Interface: `decode(data, encoding) -> Decoded(text, encoding, fallback, replaced, line, reason)`. It reports what happened; the caller words the warning.

**`container`** (95). Reads parts of a zip container, with limits on their size and number, and reads XML text without recursion. `.mlapp` uses it; any file type that is a zip container can.

- Imports: none.
- Interface: `Limits`, `read_parts(path, wanted, limits) -> dict[str, bytes]`, `xml_texts(data, tags, part)`, `ContainerError(reason, part)`.

### Layer 3

**`model`** (300). The data about objects that crosses module boundaries. Frozen, picklable dataclasses; no method reaches the index, the domain or Sphinx.

- Imports: `naming`.
- Interface:
  - `ObjectType(name, object_class, label, role, section, noun, plural, index_text, parentheses, has_members, member, prefix)`. Every word shown for an object type is a field here. `empty()` gives the object of the type without content.
  - `Object`: the base of every parsed object. It holds the object's type, help text, line and members. A member is an `Object` with a key, its part of the path reference. Every field has a default, so `object_class()` raises nothing, and `empty()` of its object type is the object without content: its type, every other field at its default.
  - The core object classes: `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject`, with `Attributes`, `Argument`, `Signature`, `MethodDeclaration`, `Method`, `AttributeMember`, `Property`, `EnumerationMember`, `Event`.
  - The core object types: `FUNCTION`, `CLASS`, `SCRIPT`, `DATA`, `METHOD`, `STATIC_METHOD`, `ATTRIBUTE`, `EVENT`, `FOLDER`, `NAMESPACE`, `SIDECAR`.
  - `Access`, `access(member)`: the one rule for who may use a member.
  - `ProjectWarning(subtype, message, path, line)`.
- A file type may bring object classes of its own, derived from `Object`. The fields of `Object` are all the core reads from them.

### Layer 4

**`filetype`** (180). The project part of the file-type contract and its data. See section 3.

- Imports: `model`, `naming`.
- Interface: `FileType` (`classify`, `name`, `parse`), `FileTypes`, `FileTypeError`, `Setting`, `ProjectFile`, `ReadSettings`, `Classified`, `FileName`, `ParsedFile`, `Failed`; `classify_file`, `name_file`, `parse_file` (the guarded calls).

### Layer 5

**`filetypes`** (1,370). One module or package per file type; nothing else. `filetypes/__init__.py` and `filetypes/m/__init__.py` hold a docstring and nothing else.

- **`filetypes.m`** is a package of two modules.
  - `filetypes.m.parser` (850): MATLAB text in, model objects and warnings out. The only module that imports tree-sitter; no tree-sitter object leaves it. Queries are compiled on first use. It walks the tree with the node and query API, not by recursion. Interface: `parse(text, object_type, reference, path) -> Parsed(object, found, syntax_error, error_line, warnings)`. Imports: `model`, `naming`; also `tree_sitter`, `tree_sitter_matlab`.
  - `filetypes.m.file_type` (420): the `.m` file type. Classification from the first line of code, help-only files, the MEX rule, the files left out of folder listings (`Contents.m` and others), the `.m` naming rule, and the comparison of the parse with the classification (`mat.invalid_matlab`). Interface: `MFileType` (`classify`, `name`, `parse`). Imports: `filetypes.m.parser`, `filetype`, `model`, `naming`, `file_text`.
- **`filetypes.mlapp`** (100): the `.mlapp` file type, with its own object type `application`, whose object class is `FileObject`. Imports: `filetype`, `model`, `naming`, `container`.
- Called by `index` and `objects`, only through the guarded calls of `filetype`. A file type never calls up and keeps no state.

**`resolution`** (300). The lookup order of ADR 0004, written once: path reference, then the current folder with its private folder, then a unique MATLAB name of an object that is not private, then a folder path. A path written without its extension is not found (CH-NAMES-07, CH-FTYPE-03). Pure.

- Imports: `model`, `naming`.
- Interface: `Entry` (path reference, MATLAB name, object type, member separator; `private`, `is_folder`), `NameTable`, `ANY_ROLE`, `role_accepts(role, object_types)`, `Context(current_folder, namespace, current_class, role, accepts, by_suffix)`, `Found`, `Ambiguous`, `NotFound`, `resolve(table, text, context) -> Found | Ambiguous | NotFound`, `advice(ambiguous)`.
- `accepts` is the set of object types a lookup may return. Candidates outside it are dropped before a name counts as ambiguous.
- A name that is no entry's name is split into an entry's name and a member key, at that entry's member separator.
- The same code resolves against the project index (auto directives, auto-link), against the objects the pages describe (roles) and against another project's inventory. On `big-update` the order was written three times.

**`reporting`** (70). The one place a `mat.*` warning is given to Sphinx's logger, with its subtype and its location.

- Imports: `model`; also `sphinx.util.logging`.
- Interface: `PREFIX`, `ERROR_SUBTYPES`, `warn(warning, prefix, error)`, `warn_all(warnings, prefix)`.
- A location is a project file's path and a line, `path:line`. Sphinx takes a location string without a colon for a page name and prints it with the page's suffix (found by the prototype, F8). So a warning about a whole file gets a location with a colon too; the spec takes the form the suite pins.

**`walk`** (480). The walk over the project: which folders, files and sidecar docs are in it. `os.walk` with pruning of excluded folders; link cycles and links that leave the project root are not followed. Pure.

- Imports: `filetype`, `model`, `naming`.
- Interface: `SIDECAR_SUFFIXES`, `DEFAULT_INCLUDE`, `DEFAULT_EXCLUDE`; `ProjectSettings` (project root, include and exclude patterns, sidecar suffixes, source folder, encoding, MATLAB version, the file types' own values; `read_settings`), `PatternError`, `normalize_pattern(pattern)`, `Selection`; `walk(settings, file_types) -> Walked(folders, files, sidecars, warnings)` of `WalkedFolder`, `WalkedFile` and `WalkedSidecar`; `is_within(path, folder)`.
- It reads only the file types' extensions; it calls no file type.
- It translates the include and exclude patterns itself, by Sphinx's rules, because it may not import Sphinx. A test compares the two on a table of patterns.

### Layer 6

**`index`** (420). The index stage. For each file of the walk it asks the file type for the classification and the MATLAB name and keeps a record. A file keeps its classification from the last build when nothing that `classify` was given has changed ("How a build runs", below).

- Imports: `walk`, `resolution`, `filetype`, `model`, `naming`.
- Interface: `Stamp`, `FileRecord`, `FolderRecord`, `NamespaceRecord`, `SidecarRecord`, `ProjectIndex` (records by path reference; `files_in`, `folders_in`, `sidecars_in`, `stamp`, `excluded`, `warnings`, `names`, a `NameTable`, and `find_file`), `build(settings, file_types, previous=None) -> ProjectIndex`, `Changes`, `changes(previous, current) -> Changes` (what was added, what was removed, which files changed their object type).
- Calls: `walk.walk`; `classify` and `name` of each file type, through the contract.
- Picklable. It holds no text and no parsed object, and a record holds its object type by name. So the stored index is made of core dataclasses only, whatever the file types are.

**`file_type_list`** (15). The one list of the file types the package ships: `file_types() -> FileTypes`. It is the only module that imports `filetypes`. `extension` and `cli` call it (flag F2).

- Imports: `filetypes.m.file_type`, `filetypes.mlapp`, `filetype`.

### Layer 7

**`objects`** (300). The parse stage. It gives a file's parsed object on first request and keeps it for the build, in this process. It puts the method files of a class folder into their class, finds a member by path reference in any object, and walks base classes with an explicit stack (depth-first, first owner wins). Nothing parsed is kept between builds (flag F12).

- Imports: `index`, `filetype`, `model`, `naming`.
- Interface: `ObjectStore(index, file_types, settings)`, `get(reference) -> Loaded(object, warnings)`, `member(reference)`, `inherited(class_reference)`.
- Calls: `parse` of the file type, through the contract.

### Layer 8

**`page_records`** (380). What the pages hold, as plain data for `env.domaindata["mat"]`: the objects each page describes (path reference, MATLAB name, object type, page, anchor), the project files each page rendered with their stamps and their parse-stage warnings, the pages that looked a name up, the pages that link to MATLAB objects, and the outputs that are in step with the doctrees. Pure.

- Imports: `index`, `resolution`, `model`, `naming`.
- Interface: `PageRecords`, `Described`, `note_described(...)`, `note_rendered(page, path, stamp, warnings)`, `note_lookup(page, ...)`, `purge(page)`, `merge(pages, other)`, `reconcile() -> list[ProjectWarning]` (`mat.duplicate`), `outdated(changes, index) -> set[page]`, `parse_warnings(pages_read) -> list[ProjectWarning]`, `pages_to_write(...)`, `names() -> NameTable`.
- `note_rendered` takes any project file, a sidecar doc included.
- `note_lookup(page)` is called while a page is read, by whatever asks the project index: a documenter for its argument and for the names its help text links, `mat:autosidecar`, a hand-written directive that finds its file or folder. It is what makes a page that names something missing be read again when it appears (shown by the prototype, F8). A role calls `note_link(page)` instead: its page is written again, not read again.

**`help_text`** (450). Help text to reST lines: the "See also" line, auto-link (`matlab_auto_link`), and for each line written the line of the file it came from. Pure.

- Imports: `resolution`, `model`, `naming`.
- Interface: `render(help, options, names, context) -> Rendered(lines, line_of)`.
- The role of a linked name comes from its `ObjectType`; no role name is typed in.

**`config`** (330). The one table of `matlab_*` values: name, default, rebuild, types, the runs that use it (pages, html, api-check, apidoc) and a check of the value alone. It is made of the core's rows, the tools' names and the rows the file types bring. Also the removed names with their replacements.

- Imports: `walk`, `reporting`, `filetype`, `model`, `naming`; also `sphinx.errors`.
- Interface: `Run`, `API_CHECK_BUILDER`, `runs_of(builder)`, `Row`, `Table`, `table(file_types)`, `Removed`, `REMOVED`, `register(add, table)`, `check_names(config, table)` (an unknown or removed name raises `ConfigError`, in every run), `check_start(config, table, runs)` (the values every build uses), `check_builder(config, table, runs)` (the values of the HTML output and of the API check), `bad_value(table, name, message, runs)`, `project_settings(config, folder, file_types) -> ProjectSettings`, `checks(file_types)` (the two callbacks).
- Called by Sphinx: `config-inited` (names, start values, project settings), `builder-inited` (builder values, once the run is known).
- It imports no tool. A check that needs a tool's own vocabulary stays in the tool (flag F5).
- Sphinx 8.0 and 8.1 print a `ConfigError` in two lines. Sphinx 9.2 prints it inside its crash report, as it does every raised error. That is kept and documented, as on `big-update` (CHF-01, `wontfix`); CH-CONFIG-01..06 pin it.

### Layer 9

**`domain`** (850). The Sphinx domain `mat`: the hand-written directive of an object type (`ObjectDirective`), `mat:folder`, `mat:namespace`, `mat:currentfolder`, the roles, the folder index, the resolution of roles, and the callbacks of the index stage and of incremental and parallel builds.

- Imports: `config`, `page_records`, `objects`, `index`, `walk`, `resolution`, `reporting`, `filetype`, `model`, `output_names`, `naming`; also Sphinx and docutils.
- Interface: `domain_class(file_types)` returns the domain class for one `setup()` call. The class carries the file types, and its roles are derived from their object types. `ObjectDirective`. `DATA_VERSION` (decision 27).
- `env.domaindata["mat"]` holds the `ProjectIndex` and the `PageRecords`. The domain instance holds the `ObjectStore`.
- `of(env)` gives the modules above exactly five things: the file types, the project settings, the `ProjectIndex`, the `ObjectStore` and the `PageRecords`.
- Called by Sphinx: `builder-inited` (index stage), `env-get-outdated`, `env-updated`, the domain methods (`clear_doc`, `merge_domaindata`, `resolve_xref`, `resolve_any_xref`, `get_objects`), the directives and the roles.
- A role to an ambiguous name links to its chooser page through `output_names`. The domain does not call `html_output`.
- A test keeps the fields of every stored dataclass beside `DATA_VERSION` and fails when one changes without the other.

### Layer 10

**`embedded`** (200). Renders text from a project file (help text, a sidecar doc) into the page that asks for it. Relative paths in the text (images, includes, downloads, links) resolve from the file's own folder, and warnings name the file and its line.

- Imports: `domain`, `reporting`, `naming`; also docutils.
- Interface: `Origin(path, line_of)`, `parse_into(state, lines, origin) -> list[Node]`.
- A file already being rendered is refused, so nesting is bounded.

### Layer 11

**`documenters`** (550). The base of the auto directives, the page part of the file-type contract, and the documenters of files whose object class is `FunctionObject`, `ScriptObject` or `FileObject`. Finds the object for a directive's argument (path reference or MATLAB name, by `resolution` on the index), checks that the file's classification is the directive's object type, writes the signature and the help text, and filters members.

- Imports: `embedded`, `domain`, `help_text`, `objects`, `index`, `resolution`, `reporting`, `model`, `naming`; also `sphinx.ext.autodoc`.
- Interface: `Pages`, `Callback` (section 3); `MatDocumenter`, `FunctionDocumenter`, `ScriptDocumenter`, `FileDocumenter`; the directives `AutoFunction`, `AutoScript`, `AutoFile`; `PAGES`; the functions the documenters above call: `find_object(...)`, `select_members(...)`, `run_inside(...)`, and the two halves of an auto directive's `run()` (read the options; parse the lines the documenter wrote).
- Called by Sphinx: the directives `mat:auto<object type>` for object types of these object classes.
- A documenter accepts only objects of its object class. Another class is a warning, not a crash.
- The core's documenters look a name up among the object types of the core's four object classes. A file type's documenters look among their own.
- The option half reads `autodoc_default_options` and `:no-<option>:` for every option of the documenter's option spec, so a documenter with new options needs no change here. It is the package's own code: Sphinx's `process_documenter_options` reads the defaults only for Sphinx's own option names.
- A documenter that runs inside another's output (a file in a folder listing, a member in a class) gets options of its own, with its defaults, and writes into the outer result: `run_inside(...)`. Sphinx's own way is not used: the base `document_members` takes the member documenters from Sphinx's registry and gives them the parent's options. No documenter of the package is in that registry.
- `setup_with()` still sets up `sphinx.ext.autodoc`, for its config values and events.
- Sphinx 9 keeps `Documenter` in a module it calls legacy and no longer uses it for its own directives. It is not deprecated, and the package needs no switch to use it, so decision 26 stands. The spec lists what the package uses of the base class, so the rework is known when Sphinx drops it.

**`sidecars`** (480). `mat:autosidecar`: renders a sidecar doc (reST, or Markdown through MyST when it is installed) into a page, records it for `:mat:sidecar:`, and keeps sidecar docs out of Sphinx's own documents.

- Imports: `embedded`, `domain`, `page_records`, `config`, `index`, `walk`, `reporting`, `filetype`, `file_text`, `model`, `naming`; also docutils, and `myst_parser` on first use.
- Interface: `AutoSidecar`, `render(...)` (a sidecar doc as nodes, for the directive and for a documenter that asks), `exclusion(file_types)` (the `config-inited` callback).
- Called by Sphinx: the directive; `config-inited`.
- It is in this layer, below the documenters of layer 12, so that a file type's documenter can render the sidecar doc that sits beside its file.

### Layer 12

**`class_documenters`** (800). The class documenter and the member documenters: methods, properties, events, enumeration members; attributes as flags, the summaries, inherited members, the class signature.

- Imports: `documenters` and the modules it imports.
- Interface: `ClassDocumenter`, the member documenters, `AutoClass` and the member directives, `PAGES`.
- Members are keyed by path reference.

### Layer 13

**`folder_documenters`** (250). `mat:autofolder` and `mat:autonamespace`: lists the files of one folder, or of all folders of a namespace, and renders each with the documenter of its object class.

- Imports: `documenters` and the modules it imports.
- Interface: `FolderDocumenter`, `NamespaceDocumenter`, `directives(documenters) -> (AutoFolder, AutoNamespace)`.
- It takes the documenters from `setup()`, not from an import and not from Sphinx's documenter registry. So a file type's documenter is used here without a change to this module.

**`external`** (230). Other projects: resolves a name against intersphinx inventories with the same lookup order, and keeps `-n` quiet for names that match `matlab_external_names`.

- Imports: `domain`, `resolution`, `output_names`, `reporting`, `model`, `naming`; also `sphinx.ext.intersphinx`.
- Called by Sphinx: `missing-reference`; a post-transform.

**`html_output`** (730). Everything an HTML build writes or removes besides Sphinx's own pages: the stable address files, the chooser pages, `mat/refs.js`, the 404 page, the inventory with stable addresses, the "¶" links, the pages to write again when what they link to moved, and the pages of API documents that are gone.

- Imports: `domain`, `page_records`, `config`, `output_names`, `owned_files`, `reporting`, `naming`, `package_version`; also Sphinx's HTML builder.
- Called by Sphinx: `builder-inited`, `env-get-outdated`, `env-get-updated`, `html-page-context`, `html-collect-pages`, `build-finished`.
- On `big-update` this was `mat_urls`, which imported the apidoc command's modules and was called by the domain. Both edges are gone: the shared names are in `output_names` and the marker is in `owned_files`.

### Layer 14

**`command`** (130). What the `scmd` commands share: exit codes, the error line, `-V`, reading `conf.py`, sending Sphinx's logger to stderr and counting warnings.

- Imports: `config`, `filetype`, `package_version`; also `sphinx.config`, `sphinx.errors`, `sphinx.util.tags`, `sphinx.util.logging`.
- Interface: `EXIT_OK`, `EXIT_PROBLEMS`, `EXIT_USAGE`, `fail(message)`, `add_version_flag(parser)`, `read_conf(folder, file_types)`, `count_warnings()`.

### Layer 15

**`api_check`** (830). The API check.

- `api_check.rules` (380): the rules, `Finding`, the checks on parsed objects by object class, the report as text and JSON, and `config_messages(config)` for the values that need the rule names. An object whose class has no rules is counted as not checked, under its object type's plural. Pure. Imports: `help_text`, `model`, `naming`.
- `api_check.builder` (450): the `matlab-api-check` builder, which writes the reports and sets the exit status. Imports: `api_check.rules`, `domain`, `objects`, `index`, `walk`, `config`, `reporting`, `model`, `naming`; also Sphinx's builders.
- Called by Sphinx: the builder; `builder-inited` (its config check, in every build); `build-finished` (the exit status).

**`apidoc`** (770). `scmd apidoc`.

- `apidoc.pages` (420): the page model, from a `ProjectIndex` and `ApidocOptions` to a list of `Page`. Pure. Imports: `index`, `filetype`, `output_names`, `model`, `naming`.
- `apidoc.command` (350, and the templates): reads `conf.py`, builds the index, renders and writes the API pages. Imports: `apidoc.pages`, `command`, `config`, `index`, `walk`, `filetype`, `owned_files`, `reporting`, `model`; also `jinja2`, `sphinx.errors`.
- Interface: `main(argv, file_types) -> int`, `generate(...) -> Result`.
- It imports nothing of layers 9 to 13 and no other tool: no domain, no documenter, no API check. A contract checks it.
- It does not parse. An object with members is written with `:members:`.

**`skills`** (160, and the skill folders as package data). `scmd skills list` and `install`. `skills.command` imports `command`.

- `install` copies a skill folder as it is. Nothing in the package imports or runs a skill's scripts.
- The skill folders hold five scripts, 637 lines. They ship, so the PR table counts them.
- Each skill can be installed alone, so `group_warnings.py` is in two skills as a copy. A test keeps the copies identical (flag F13).

### Layer 16

**`quickstart`** (1,550). `scmd quickstart`.

- `quickstart.detect` (480): what is in the folder: git, MATLAB versions used, submodules, copyright blocks, help headings. Reads only. Imports: `index`, `model`, `naming`.
- `quickstart.report` (230): the report text; its nouns come from `ObjectType`. Imports: `quickstart.detect`, `index`, `filetype`, `model`.
- `quickstart.write` (240): writes the docs folder. The only module in the package that runs other programs (`git`, `uv`); a contract checks it. Imports: `quickstart.detect`, `owned_files`.
- `quickstart.command` (600): the questions and the run. Imports: the three above, `apidoc.command`, `apidoc.pages`, `api_check.rules`, `command`, `config`, `index`, `walk`, `filetype`, `reporting`.
- Interface: `main(argv, file_types) -> int`.

### Layer 17

**`cli`** (40). `scmd`: reads the command name and calls `apidoc.command.main`, `quickstart.command.main` or `skills.command.main`, and passes `file_type_list.file_types()` to the first two. Imports: `file_type_list`, `apidoc.command`, `quickstart.command`, `skills.command`, `command`, `filetype`.

**`extension`** (150). Where everything is put together for Sphinx.

- Imports: `file_type_list`, `filetype`, `config`, `domain`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `external`, `html_output`, `api_check.builder`, `package_version`, and until `domain` arrives `index` and `reporting` ("Before the page modules" in its spec).
- Interface: `pages() -> tuple[Pages, ...]` (the one list of page parts), `setup(app)` (calls `setup_with(app, file_type_list.file_types(), pages())`), `setup_with(app, file_types, pages)` (registers the config table, the domain class, the two directives of each object type and the builder, and connects every callback). Until `documenters` arrives (PR 6) it is `setup_with(app, file_types)`, and there is no `pages()`.
- A test builds with exactly the file types and page parts it wants through a small extension of its own that calls `setup_with`.

### The package root

`sphinxcontrib/matlab/__init__.py` (15) holds `__version__` and a `setup(app)` that imports `extension` inside the function and calls its `setup`. It is above every layer and no module imports it (a contract checks that). Importing a low module therefore loads only the version lookup.

### What Sphinx calls

| Sphinx calls                                                                             | Defined in                                                                          |
| ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `setup(app)`                                                                             | the package root, then `extension`                                                  |
| `config-inited`                                                                          | `config`, then `sidecars`                                                           |
| `builder-inited`                                                                         | `config`, `domain`, `html_output`, `api_check.builder` (in this order, by priority) |
| `env-get-outdated`                                                                       | `domain`, `html_output`                                                             |
| `env-updated`, `warn-missing-reference`, the domain's methods (`process_doc` among them) | `domain`                                                                            |
| directives and roles                                                                     | `domain`, `documenters`, `sidecars`, `class_documenters`, `folder_documenters`      |
| `missing-reference`, a post-transform                                                    | `external`                                                                          |
| `doctree-read`                                                                           | `sidecars` (the heading slugs of Markdown sidecar docs)                             |
| `env-get-updated`, `html-page-context`, `html-collect-pages`                             | `html_output`                                                                       |
| `build-finished`                                                                         | `html_output`, `api_check.builder`                                                  |
| the builder `matlab-api-check`                                                           | `api_check.builder`                                                                 |
| the callbacks of a file type's page part                                                 | its page module                                                                     |

A callback reaches the file types, the index and the parsed objects through the domain instance, never through a module-level variable. The two `config-inited` callbacks run before a domain instance exists; they get the file types from `setup_with()` when it makes them.

### How a build runs

The mechanisms are `big-update`'s, which pass the characterization suite. What differs is named.

1. **`setup()`.** `extension.setup_with(app, file_types, pages)` registers and connects everything.
2. **`config-inited`.** `config` refuses unknown and removed `matlab_*` names and checks the values every build uses and the project settings. Then `sidecars` walks the project for sidecar docs and adds those below the Sphinx source folder to `exclude_patterns`. It must happen here: Sphinx compares the stored config with the new one before `builder-inited`, so a later change would make every build read every page. This walk reports nothing; the index stage reports the walk's warnings.
3. **Sphinx loads the environment.** `env.domaindata["mat"]` holds the last build's `ProjectIndex` and `PageRecords`. `DATA_VERSION` guards both.
4. **`builder-inited`.** `config` checks the values of the HTML output and of the API check. A bad one is an error when this builder uses it and one `mat.config` warning when it does not. `domain` runs the index stage, stores the new index and makes a new `ObjectStore`.
5. **`env-get-outdated`.** `domain` names the pages to read again: a page that rendered a project file whose stamp changed or that could not be read, and every page that looked a name up in the index when a file, a folder or a sidecar doc was added or removed or a file changed its object type. A page that only has roles is not read again: its roles are resolved when it is written, and `html_output` has it written again when what it links to changed (CH-INCR-02, CH-INCR-03).
6. **Reading.** A documenter asks `objects` for a file's object; the file is parsed on first request, in this process. The documenter notes in the `PageRecords` each project file it rendered, with its stamp and its parse-stage warnings. In a `-j` build each worker has its own `ObjectStore`, and its `PageRecords` come back through `merge_domaindata`.
7. **`env-updated`**, in the main process, in every build. `domain` reconciles the page records and reports `mat.duplicate` and the parse-stage warnings that the page records hold, each once per file. They are reported in every build, also for a page that was not read again, so a warning does not disappear in an incremental build; the index-stage warnings behave the same.
8. **Writing.** Roles resolve against the page records. `external` and `html_output` do their part.
9. **`build-finished`.** `html_output` writes the stable address files and the inventory; `api_check.builder` sets the exit status.

**What is kept between builds**

- **The index.** It is built again in every build: the walk runs, and every name is computed again, which reads no file. A file keeps its classification when what `classify` was given is the same as last time: its stamp (mtime in nanoseconds, and size), the entries of its folder that share its stem, and the read settings. A file that could not be read last time is always read again. This is `big-update`'s rule in a form that names no file type; there the MEX rule was a case in the core.
- **The page records,** per page. Sphinx purges a page's records before it reads the page again.
- **No parsed object** (flag F12).

**Where a warning goes.** The pure modules return warnings as data. Only the callbacks below give them to `reporting`, so each is reported once in a build, the same in a serial and a `-j` build.

| A warning from                                               | Is kept in                                | Is reported                                                         |
| ------------------------------------------------------------ | ----------------------------------------- | ------------------------------------------------------------------- |
| the walk, the naming                                         | nothing; it is found again in every build | at `builder-inited`, in every build                                 |
| `classify`                                                   | the file's record                         | at `builder-inited`, in every build                                 |
| `parse`                                                      | the page records, by file                 | at `env-updated`, once per file, in every build                     |
| a page (an argument that finds nothing, a wrong object type) | Sphinx's log                              | where it happens, with page and line; Sphinx replays a worker's log |
| the page records (`mat.duplicate`)                           | nothing; it is found again in every build | at `env-updated`, in every build                                    |
| the config                                                   | nothing                                   | at `config-inited` and `builder-inited`                             |

A rendered file is read twice, once by `classify` and once by `parse`. A decoding problem is reported by `classify` only.

## 3. The file-type contract

A file type has a project part and, when its objects are of a class the core does not render, a page part. The project part reads files and imports no Sphinx, so the tools use it too. The page part renders. `file_type_list.file_types()` lists the project parts and `extension.pages()` lists the page parts; `setup()` passes both in. There is no registry, and importing a file type's module registers nothing.

### The project part

```python
class FileType(ABC):
    extensions: tuple[str, ...]  # (".slx", ".mdl"): lower case, with the dot
    object_types: tuple[ObjectType, ...]  # of its files and of the objects inside them
    member_separator: str  # "." for .m: what a member follows the file with
    settings: tuple[Setting, ...] = ()  # its own matlab_* values

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified: ...
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName: ...
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile: ...
```

- `extensions`: the file names it takes. One file type may take several.
- `object_types`: every object type its files and their members can have. It may use the core object types (`function`, `class`, `script`) or declare its own (`application`). An object type carries every word shown for it, and its object class.
- `member_separator`: how a path reference and a MATLAB name go on after the file. The rest is one member key, a text that `naming.is_member_key` takes; the file type makes it so.
- `settings`: rows for the config table. A name starts with `matlab_`. `ReadSettings` gives the file type their values.
- `classify`: the cheap stage. It reads the file as far as it must and returns `Classified`: the object type, whether folder listings show the file, whether the file is its folder's help (`Contents.m`), whether it is a help-only file, and warnings. It returns no object type, with a warning, for a file that is not one of its type after all. It does not parse.
- `name`: `FileName`: the file's MATLAB name, whether it is callable at the MATLAB version and if not why, whether it is a member of its class folder's class, and warnings (`mat.not_callable`, when this file type gives it). The shared rules are functions of `naming`, so this is a few lines.
- `parse`: the full stage. It returns `ParsedFile`: one object of the object type's class, with its members, and warnings.

### The page part

```python
@dataclass(frozen=True)
class Pages:
    documenters: tuple[type[MatDocumenter], ...]
    callbacks: tuple[Callback, ...] = ()  # (event, function, priority)
```

- A documenter names three things: the object class it renders, its auto directives, and the hand-written directive its output uses (`domain.ObjectDirective`, or a subclass it brings).
- `callbacks`: what else Sphinx must call for these objects. `setup_with()` connects them; the page module connects nothing itself.
- The core's own documenters come the same way: `documenters.PAGES` and `class_documenters.PAGES`. So the path a file type's pages take is the path every page takes.

### What the core gives a file type

- `ProjectFile`: the absolute path, the path reference, the `Placement` of its folder, and the names of the other entries of its folder that share its stem (the `.m` file type needs them for the MEX rule).
- `ReadSettings`: the encoding, the MATLAB version and the values of the file type's own settings.
- The helpers below it: `naming`, `model`, `file_text`, `container`.
- To a page module: everything up to layer 11, with `documenters` (the base, `find_object`, `select_members`, the two halves of `run()`), `sidecars.render`, `embedded` and `domain.of(env)`.
- A guard. The core calls a file type only through `classify_file`, `name_file` and `parse_file` of `filetype`.
  - A file that cannot be read, or an exception in `classify` or `name`, gives one `mat.parse_error`, and the file has no classification. Folder listings and API pages leave it out. An auto directive that names it documents it without content, and its page is read again in every build. On `big-update` only a file that could not be read was caught; another exception at the index stage stopped the build.
  - An exception in `parse`, or a result that breaks the contract (`filetype.md` lists the checks), gives one `mat.parse_error` and the object without content, `classified.object_type.empty()`.

### What the core derives from the parts

- which files the walk takes, and the rule that a folder may not be named like one (`mat.folder_name`);
- how a path reference splits into file and member;
- the config table;
- the directive `mat:<name>` and the role `:mat:<role>:` of each object type; two object types may share a role (`method` and `staticmethod` share `meth`);
- the auto directives. Each object class has one documenter. By default it gets `mat:auto<name>` for each object type of its class; a documenter may name its own instead, with the object types each accepts and the type it writes (`mat:automethod` for methods and static methods, `mat:autoenum` beside `mat:autoattribute`, `mat:autodata`, which writes a script as `mat:data`);
- the documenter a folder listing uses for a file;
- the object types a lookup may return;
- the sections of API pages, the counts of the API check and the nouns of the quickstart report.

`setup_with()` refuses an extension given twice, two different object types of one name, a directive or setting name that is taken, a role that is one of the domain's own (`obj`), a setting that does not start with `matlab_`, two documenters for one object class, and an object type whose object class no documenter renders. The object types of folders, namespaces and sidecar docs have no object class; `folder_documenters` and `sidecars` render them. So a file type cannot be half there. A refusal is an `ExtensionError`; Sphinx 9.2 shows it inside its crash report.

**Who calls it.** `index` calls `classify` and `name`; `objects` calls `parse`; `folder_documenters` runs the documenters. Each caller is above what it calls. A project part imports only layers 1 to 4 and its own parser library, keeps no state, and imports no other file type. A page module imports its own file type and the core up to layer 11.

### Simulink against the contract

Simulink is not in 1.0 (decision 7). The contract must be ready for it: `.slx` and `.mdl`, added without a change to a core module. I checked the contract against the `simulink` branch (`b81df51`), where Simulink changed 16 modules outside its own package. Each thing it needed there has a place here.

| What Simulink needed                                                                    | Where it goes                                                                                                                                                               |
| --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `.slx` and `.mdl`, whose layout is told from the content                                | one file type with `extensions = (".slx", ".mdl")` and its own readers                                                                                                      |
| a model, a library, a subsystem file; a block of a library                              | four object types, and object classes of its own                                                                                                                            |
| a file that is no Simulink file (a Git LFS pointer)                                     | `Classified` without an object type, with one warning                                                                                                                       |
| its own naming rule; `mat.not_callable` directly in `private/`                          | `name`, with `Placement` and the warnings of `FileName`                                                                                                                     |
| library blocks as objects: `lib.slx/Group/Gain`, and by name `lib/Group/Gain`           | members; `member_separator = "/"`; the block path is the member key                                                                                                         |
| block names with dots, spaces and line breaks                                           | a key is one line; `output_names` and `anchor` take a parsed reference and escape every character                                                                           |
| `mat:autofunction:: same` finds `same.m` beside `same.slx`                              | `Context.accepts`                                                                                                                                                           |
| documenters with their own options, and a directive class of its own                    | its page part; the option half of `run()` handles any option                                                                                                                |
| a folder listing that shows models                                                      | `folder_documenters` takes the documenters from `setup()`                                                                                                                   |
| three `matlab_simulink_*` values                                                        | `settings`                                                                                                                                                                  |
| a file written at `build-finished`; a `missing-reference` rule for `simulink/...` names | `Pages.callbacks`                                                                                                                                                           |
| a documentation file beside the model                                                   | a sidecar doc with the file's stem. The walk, the index, the exclusion and incremental builds handle sidecar docs already; its documenter renders it with `sidecars.render` |
| that file's warnings once per file, also with `-j`                                      | `page_records.note_rendered` takes any project file                                                                                                                         |
| the API check counts Simulink files as not checked                                      | an object class without rules is counted so                                                                                                                                 |
| sections of API pages, nouns of the quickstart report                                   | `ObjectType`                                                                                                                                                                |
| a guarded zip reader                                                                    | `container`, or a reader of its own                                                                                                                                         |

**What adding Simulink costs.** Its project part (a package in `filetypes/`) and one line in `file_type_list.file_types()`. Its page module (`filetype_pages/simulink.py`, in layer 12) and one line in `extension.pages()`. The name `filetype_pages` in the layers contract. No other module changes. On the skeleton of section 5 this was two new packages, the two lists and `pyproject.toml`, with every contract kept.

**What the contract does not carry** is in flag F3: what the quickstart wrote for Simulink, and API-check rules for an object class of its own.

**The proof.** The test suite holds a made-up file type that is unlike `.m`: two extensions, an object class of its own with members, the separator `/`, a setting, and a page part with a documenter, a directive of its own and a `build-finished` callback. It lives in `tests/` and is built through `setup_with()` and `scmd`, from outside the package. Its project part arrives with the foundation PR and its page part with `folder_documenters` (PR 9). So "ready for Simulink" is a test that runs.

## 4. The diagram

One row per layer, top to bottom as in the contract. A module may import any module in a row below it, and none in its own row or above. Dashed arrows are calls to parts that `setup()` passed in. Every layer box says `direction TB`: without it mermaid draws a box as a column when none of its modules has an arrow, and as a row when one has.

```mermaid
flowchart TB
    sphinx(["Sphinx"])
    scmd(["scmd"])

    subgraph L17["17"]
        direction TB
        cli
        extension
    end
    subgraph L16["16"]
        direction TB
        quickstart
    end
    subgraph L15["15"]
        direction TB
        api_check
        apidoc
        skills
    end
    subgraph L14["14"]
        direction TB
        command
    end
    subgraph L13["13"]
        direction TB
        folder_documenters
        external
        html_output
    end
    subgraph L12["12"]
        direction TB
        class_documenters
    end
    subgraph L11["11"]
        direction TB
        documenters
        sidecars
    end
    subgraph L10["10"]
        direction TB
        embedded
    end
    subgraph L09["9"]
        direction TB
        domain
    end
    subgraph L08["8"]
        direction TB
        page_records
        help_text
        config
    end
    subgraph L07["7"]
        direction TB
        objects
    end
    subgraph L06["6"]
        direction TB
        index
        file_type_list
    end
    subgraph L05["5"]
        direction TB
        filetypes
        resolution
        reporting
        walk
    end
    subgraph L04["4"]
        direction TB
        filetype
    end
    subgraph L03["3"]
        direction TB
        model
    end
    subgraph L02["2"]
        direction TB
        output_names
        owned_files
        file_text
        container
    end
    subgraph L01["1"]
        direction TB
        naming
        package_version
    end

    L17 --> L16 --> L15 --> L14 --> L13 --> L12 --> L11 --> L10 --> L09
    L09 --> L08 --> L07 --> L06 --> L05 --> L04 --> L03 --> L02 --> L01

    scmd --> cli
    sphinx --> extension
    index -. "classify, name" .-> filetypes
    objects -. "parse" .-> filetypes
    folder_documenters -. "render" .-> class_documenters
    folder_documenters -. "render" .-> documenters
```

**How it renders.** This page is Markdown with the diagram in a fenced `mermaid` block. GitHub renders that as it is, so a reviewer sees the diagram without building anything. From the foundation PR on, the docs build renders the same block with `sphinxcontrib-mermaid` and `myst-parser` (`myst_fence_as_directive = ["mermaid"]`); `big-update`'s docs group already has both. A reST page with `.. mermaid::`, as on `big-update`, was the other choice: GitHub shows that as source text.

**The test checks; it does not generate.** `tests/test_architecture.py` reads the layers contract from `pyproject.toml`, the diagram from the page and the specs beside the modules, and asserts:

1. the rows of the diagram, top to bottom, hold the modules of the contract's layers, layer by layer (parentheses of optional layers ignored), and each row says `direction TB`;
2. the row arrows link each row to the next one and nothing else;
3. an outside caller points only to `cli` or `extension`, and a dashed arrow goes from a higher row to a lower one;
4. each module imports only the package modules that the Imports line of its spec lists. import-linter's own graph gives a module's direct imports.

On failure it prints the rows the contract implies, ready to paste. A generated diagram would need a step that people forget, and could not carry the dashed arrows and the callers. Checks 1 to 3 need two text files and no code, so they work in PR 0. Check 4 starts for a module in the PR that brings it.

## 5. The import-linter contract

The contract is `[tool.importlinter]` in `pyproject.toml`. It is not copied here, because each PR of the series changes it ("How it starts" below). It starts from the two contracts of `b8bf8fb`: the layers contract and "only `mat_tree_sitter_parser` imports tree-sitter". What changes:

- The root is `sphinxcontrib.matlab`, not `sphinxcontrib`, so only this package is analysed. This needs the one-package layout (section 6).
- The layers contract uses `containers` and `exhaustive`: a module that is in no layer fails the check.
- It has no `ignore_imports`. `b8bf8fb` needed them for upward imports that exist on `big-update`.
- Six more contracts state rules of sections 1 to 3, and four state the order inside the packages.

**Checked.** I ran this with import-linter 2.17 on a skeleton of the package in which each module holds only the imports section 2 lists.

- All 12 contracts are kept.
- Thirteen planted violations were each reported by a contract meant for them: an upward import inside a function; one under `TYPE_CHECKING`; `index` importing the `.m` file type; `extension` importing a file type; `.mlapp` importing the `.m` parser; `model` importing tree-sitter; `walk` importing Sphinx; `naming` importing the package root; `apidoc.command` importing the domain; `cli` importing `extension`; `documenters` importing `sidecars`; `quickstart.detect` importing `subprocess`; a module that is in no layer.
- Adding Simulink to the skeleton as section 3 says keeps every contract. Two contracts arrive with it: "only the extension names a file type's pages", and the order inside its package.
- The PR table of section 7, and the commits of the foundation PR, bring no module before a module it imports.

**How it starts.** import-linter cannot run in PR 0: until the foundation PR, `sphinxcontrib.matlab` is a module, and a root must be a package. PR 0 puts the contract in `pyproject.toml` for review, and the test of section 4 reads its layers from there. The foundation PR turns the check on in pre-commit and CI, with every layer that does not exist yet in parentheses (import-linter's optional layers; run on a tree with only the first module: kept). Each PR removes the parentheses of its modules. A contract other than the layers contract cannot name a module that does not exist, so each arrives with the first module it names, and the lists of the "project model" and "commands" contracts grow with their modules. Until then it waits below. A contract whose `ignore_imports` alone names a missing module runs from the foundation PR on without that line, which comes with the module. The ticket of each PR says which lines change.

**What waits.** What the contract in `pyproject.toml` gains as the modules arrive, as of foundation commit 10. A PR moves its lines into `pyproject.toml` and removes them here; the subsection goes when nothing waits.

- The "project model" contract's `source_modules` gains each of its modules with that module: `objects`, `page_records`, `help_text`, `apidoc.pages`, `api_check.rules`, `quickstart.detect`, `quickstart.report`.
- With `command` (PR 13), the commands contract, whose two lists grow with their modules.
- With `apidoc.command` (PR 14), `api_check.builder` (PR 16) and `quickstart.command` (PR 19), the order inside each package.
- With `quickstart.write` (PR 18), the `subprocess` contract gains `ignore_imports`.

```toml
# subprocess contract, PR 18
ignore_imports = ["sphinxcontrib.matlab.quickstart.write -> subprocess"]

# PR 13, each list with its modules
[[tool.importlinter.contracts]]
forbidden_modules = [
    "sphinxcontrib.matlab.extension",
    "sphinxcontrib.matlab.domain",
    "sphinxcontrib.matlab.embedded",
    "sphinxcontrib.matlab.documenters",
    "sphinxcontrib.matlab.sidecars",
    "sphinxcontrib.matlab.class_documenters",
    "sphinxcontrib.matlab.folder_documenters",
    "sphinxcontrib.matlab.external",
    "sphinxcontrib.matlab.html_output",
    "sphinxcontrib.matlab.api_check.builder"
]
name = "The commands import no page code"
source_modules = [
    "sphinxcontrib.matlab.cli",
    "sphinxcontrib.matlab.command",
    "sphinxcontrib.matlab.apidoc",
    "sphinxcontrib.matlab.quickstart",
    "sphinxcontrib.matlab.skills"
]
type = "forbidden"

# PR 16
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.api_check"]
exhaustive = true
layers = ["builder", "rules"]
name = "api_check: the builder over the rules"
type = "layers"

# PR 14
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.apidoc"]
exhaustive = true
layers = ["command", "pages"]
name = "apidoc: the command over the page model"
type = "layers"

# PR 19
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.quickstart"]
exhaustive = true
layers = ["command", "write | report", "detect"]
name = "quickstart: the command over its parts"
type = "layers"
```

`tests/test_import_directions.py` and the `archi` tox environment of `big-update` are not carried over; this contract and the test of section 4 replace them.

## 6. Package layout

**Option A (decided): one package `sphinxcontrib/matlab/`.**

```text
sphinxcontrib/matlab/
    __init__.py            __version__, setup() that calls extension.setup
    naming.py  naming.md   one spec beside each module
    ...
    filetypes/m/file_type.py  filetypes/m/parser.py  filetypes/mlapp.py
    file_type_list.py
    api_check/rules.py  api_check/builder.py
    apidoc/pages.py  apidoc/command.py  apidoc/templates/
    quickstart/detect.py  report.py  write.py  command.py  templates/
    skills/command.py  skills/<skill folders>
    extension.py  cli.py
```

- For: one name in the `sphinxcontrib` namespace that other distributions share. import-linter analyses only this package and can use `containers` with `exhaustive`. Module names need no `mat_` prefix. It is what LAY1 asked for.
- Against: `sphinxcontrib.matlab` becomes a package, so `setup()` is reached through three lines in `__init__.py`, and importing any module runs `__init__.py` (a version lookup, nothing else). Every 0.x import path changes (`sphinxcontrib.mat_types` and the others go). 0.x's `matlab.py` cannot stay beside the package.

**Option B: top-level `mat_*` modules in `sphinxcontrib/`, as on `big-update`.**

- For: `sphinxcontrib/matlab.py` stays a plain module that holds `setup()`. The contract of `b8bf8fb` carries over almost as it is.
- Against: about 35 names in the shared namespace. import-linter refuses a single module as a root ("root_packages should only contain packages"), so the root must be `sphinxcontrib`, which analyses every installed `sphinxcontrib.*` distribution, and `exhaustive` would have to list their modules too. A module that is in no layer is then not caught.

**Option C: `sphinxcontrib/matlab.py` with only `setup()`, and the code in a package `sphinxcontrib/matlabdomain/`.**

- For: `setup()` is in a real module at the top, and the code is one package.
- Against: two names for one thing. import-linter either takes the namespace root, as in B, or leaves `matlab.py` outside the contract. `scmd` lives under the other name.

A is decided. Its cost is the three-line `setup()` in `__init__.py`. B and C lose the `exhaustive` check or analyse other people's packages.

**The specs and the wheel.** In PR 0 the specs sit in `sphinxcontrib/matlab/` beside the 0.x `matlab.py`. A folder without `__init__.py` does not shadow the module, so 0.x still imports. The specs must stay out of the wheel (decision 14), and the skill folders hold `.md` files that must stay in. As `pyproject.toml` is now, a wheel built after PR 0 would hold the specs. I recommend leaving PR 0 as design only and doing both things in the foundation PR: the exclusion, which covers only the `.md` files directly beside modules, and a test of the built wheel that checks the specs are out and the skill files are in. Nothing is released from `1.0-rc` before 1.0, so the time in between harms no one (flag F14).

## 7. PR sequence

The foundation is one PR (decisions 4 and 8). After it, about 400 package lines each. The target is soft; no PR cuts a module. Tests and docs do not count. `extension`, `cli` and `file_type_list` grow by a few lines of wiring in later PRs; those lines count in the PR that adds them. A scenario "passes" against its snapshot from `big-update-characterize`, amended by the ready issues named in its row of `characterization.md`.

| PR             | Modules                                                                                                                                                                                     | Lines | Scenarios it makes pass                                                                                                                                   |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0              | Design only: the agent-skills setup, the glossary, the ADRs, the architecture page, the module specs, the contract of section 5, the test of section 4, the tickets, the Markdown formatter | 0     | none                                                                                                                                                      |
| **Foundation** |                                                                                                                                                                                             |       |                                                                                                                                                           |
| 1              | The foundation: ten commits, listed below                                                                                                                                                   | 4,660 | CH-CONFIG-01..06                                                                                                                                          |
| **Core**       |                                                                                                                                                                                             |       |                                                                                                                                                           |
| 2              | `objects`                                                                                                                                                                                   | 300   | none                                                                                                                                                      |
| 3              | `page_records`                                                                                                                                                                              | 380   | none                                                                                                                                                      |
| 4              | `domain`                                                                                                                                                                                    | 850   | none                                                                                                                                                      |
| 5              | `help_text`, `embedded`                                                                                                                                                                     | 650   | none                                                                                                                                                      |
| 6              | `documenters`                                                                                                                                                                               | 550   | CH-HELP-01, 02, 03, 06, 08, 09; CH-FTYPE-07                                                                                                               |
| 7              | `html_output`                                                                                                                                                                               | 730   | CH-NAMES-10; CH-REFS-03; CH-ANCHORS-04, 05, 06; CH-FAULT-03, 04                                                                                           |
| 8              | `class_documenters`                                                                                                                                                                         | 800   | CH-HELP-04, 05, 07, 11; CH-NAMES-02, 03; CH-ANCHORS-08; CH-REFS-10                                                                                        |
| 9              | `folder_documenters`                                                                                                                                                                        | 250   | CH-CLASS-01..11; CH-CLASSIFY-01..06; CH-NSPACE-01..08; CH-NAMES-01, 04, 05, 06, 07, 09, 11, 12; CH-CONFIG-07, 08, 09, 11; CH-FAULT-02, 05..09; CH-REFS-04 |
| 10             | `sidecars`                                                                                                                                                                                  | 480   | CH-SIDECAR-01..07; CH-REFS-01, 02, 05; CH-ANCHORS-01, 02, 03, 07; CH-INCR-01..06                                                                          |
| 11             | `filetypes.mlapp`                                                                                                                                                                           | 100   | CH-FTYPE-01..06; CH-NAMES-08; CH-FAULT-01; CH-REFS-09                                                                                                     |
| 12             | `external`                                                                                                                                                                                  | 230   | CH-REFS-06, 07, 08                                                                                                                                        |
| **Tools**      |                                                                                                                                                                                             |       |                                                                                                                                                           |
| 13             | `command`, `apidoc.pages`                                                                                                                                                                   | 550   | none                                                                                                                                                      |
| 14             | `apidoc.command`, `cli`                                                                                                                                                                     | 390   | CH-APIDOC-01..10                                                                                                                                          |
| 15             | `api_check.rules`                                                                                                                                                                           | 380   | none                                                                                                                                                      |
| 16             | `api_check.builder`                                                                                                                                                                         | 450   | CH-APICHECK-01..06; CH-HELP-10; CH-SIDECAR-08; CH-INCR-07; CH-CONFIG-10                                                                                   |
| 17             | `quickstart.detect`                                                                                                                                                                         | 480   | none                                                                                                                                                      |
| 18             | `quickstart.report`, `quickstart.write`                                                                                                                                                     | 470   | none                                                                                                                                                      |
| 19             | `quickstart.command`                                                                                                                                                                        | 600   | CH-QSTART-01..06                                                                                                                                          |
| 20             | `skills.command`, the skill `setting-up-a-project`                                                                                                                                          | 220   | none                                                                                                                                                      |
| 21             | the skill `migrating-from-0x`                                                                                                                                                               | 577   | CH-SKILLS-01..06                                                                                                                                          |

All 136 scenarios are in the table once. The foundation is 4,660 lines, the core 5,320 and the tools 4,117, of which 637 are the skill scripts. That is 21 code PRs.

The commits of the foundation PR. Each is whole modules with their specs and unit tests, in the order a reviewer reads them.

| Commit | Modules                                                                                                      | Lines |
| ------ | ------------------------------------------------------------------------------------------------------------ | ----- |
| 1      | The tooling; removes the 0.x modules and their tests; the package root with `__version__`, `package_version` | 30    |
| 2      | `naming`                                                                                                     | 600   |
| 3      | `output_names`, `owned_files`, `file_text`, `container`                                                      | 515   |
| 4      | `model`, `filetype`                                                                                          | 480   |
| 5      | `filetypes.m.parser`                                                                                         | 850   |
| 6      | `filetypes.m.file_type`                                                                                      | 420   |
| 7      | `walk`                                                                                                       | 480   |
| 8      | `resolution`                                                                                                 | 300   |
| 9      | `index`                                                                                                      | 420   |
| 10     | `reporting`, `config`, `file_type_list`, `extension` (a first `setup()`)                                     | 565   |

Notes on the order.

- **The foundation PR is read commit by commit.** Commit 1 is the tooling alone: Python 3.11 and Sphinx 8.0 as the floor, Ruff's numpy convention, pyright in standard mode, import-linter in pre-commit and CI, the 100% gate, the wheel test, and the shared test setup (`NO_COLOR` for tests that compare `sphinx-build` or `scmd` output; `tempfile.tempdir` set to the test's own folder; `.gitignore`'s `build/` anchored as `/build/`, because it hides fixture folders). The 0.x modules go in this commit, and every TEMPORARY ignore of #377 goes with them. It also replaces the 0.x docs with the 1.0 docs skeleton, which builds the architecture page. Its diff is thousands of removed lines, so `naming`, the first new code a reviewer reads, is a commit of its own. The root's `setup()` arrives with `extension` in commit 10.
- **Commit 3 is layer 2:** four small modules without a connection between them, each with its spec.
- **Commit 5** pins tree-sitter and tree-sitter-matlab exactly.
- **Commit 10** brings the characterization harness with its first scenarios. The config table gets the rows of the core here; the rows of `apidoc` and of the API check arrive with PR 13 and PR 15.
- **`documenters` (6) comes before `html_output` (7),** so the first page scenario passes as early as the layers allow. Its seven scenarios snapshot a page and its warnings. A scenario that snapshots `objects.inv` waits for PR 7, because `html_output` writes the stable addresses into the inventory.
- **PR 9 makes 44 scenarios pass with 250 lines** because most fixtures document a folder with `mat:autofolder`. It also measures the cost of flag F12.
- **`sidecars` (10) comes right after,** so the incremental and `-j` scenarios (CH-INCR) pass one PR after the pages do. Their fixture has a sidecar page. By then 92 scenarios pass.
- **The tools come last, API check before quickstart and skills,** so they can slip past 1.0.0 (decision 7). If the API check slips, CH-CONFIG-10 goes with it.
- Sphinx's own crash log is outside the rule that a build writes only to its output and doctree folders; CH-REFS-10 keeps it.

**Reviews.** Decision 5 stands as it is: while a PR is under review, its successor is open as a draft stacked on it, and no more than that one. So the next PR has used an interface before the review of that interface ends. A later PR may change a merged module and its spec; its ticket says so.

## 8. Decisions and flags

### Decided

The maintainer's answers to the questions of the first two drafts.

1. **Layout:** option A, one `sphinxcontrib/matlab/` package (section 6). Decision 15 now says so.
2. **Foundation:** one PR, as decisions 4 and 8 say (F1).
3. **The list of file types** is in `file_type_list`, a module of its own (F2).
4. **Reviews:** decision 5 stands. One draft is open ahead of the PR under review, and no more.
5. **Open issues:** their triage waits. No open issue has to be decided before the specs (F7).
6. **A file type may have two parts** (F3). ADR 0003 and decision 13 now say so.
7. **A prototype was built before the specs** (F8). Its seven checks pass on Sphinx 9.2 and 8.0. It changed no layer, import or contract.
8. **The cost of not keeping parsed objects is measured in PR 9** (F12).
9. **Sphinx's class-based `Documenter`:** decision 26 stands. The rework comes when Sphinx changes it, not before, and nothing is posted on Sphinx's tracking issue.
10. **The MATLAB code parser stays in the `.m` file type** (2026-12-13). Live scripts and the code of an app may need it some day; the design is adjusted then. MATLAB Function blocks of Simulink are never read for help text.
11. **The pages `scmd apidoc` writes get nested toctrees** (2026-12-13, CHF-66). The pattern is settled before PR 13.
12. **The quickstart suggests a theme by the project's size** (2026-12-13): `furo`, and `shibuya` above 1,000 files (`quickstart.detect`).
13. **Two docs tickets follow the series** (2026-12-13): a page for large projects (23) and one on publishing a site (24).

### Changed by the specs

What the module specs decided differently from the outline above, or added to it. Each is stated in the spec named.

1. **Roles are not lookups** (`page_records`). A page that only has roles is written again, not read again, when what it links to changes (CH-INCR-02, CH-INCR-03). Roles call `note_link`; `note_lookup` is for what asks the project index.
2. **Parse-stage warnings and `mat.duplicate` are reported in every build** (`page_records`, `domain`), each once, also for a page that was not read again. So `domain` has no `env-before-read-docs` callback.
3. **A path written without its extension is not found** (`resolution`; CH-NAMES-07, CH-FTYPE-03). Only the names of a `:members:` option of a folder listing match without it (`folder_documenters`).
4. **One strict lookup** (`resolution`). `resolve` returns only what the caller accepts and puts the any-type result in `NotFound.other`: a role links it (CHF-12), an auto directive warns (FT1-R8).
5. **`ObjectType` has four more fields** (`model`): `parentheses`, `has_members`, `member`, `prefix`. `model.access(member)` is the one rule for who may use a member.
6. **The guard returns `Failed`** (`filetype`), and its message ends by stage: `it is left out of folder listings and API pages.` after `classify` or `name`, `it is documented without content.` after `parse`. `scmd apidoc` reports the index stage's warnings as they are.
7. **A file is always documented as its classification** (`filetypes.m.file_type`). `function = 1;` is a function without content, with `mat.invalid_matlab`, not a script.
8. **Help text positions follow MATLAB R2026b** where an issue asked (`filetypes.m.parser`): a block between two members belongs to the member below (CHF-28); a script that starts with `%{ ... %}` gets `{` (CHF-23); a script's help has no code before it (CHF-67); a comment on the line of a member over several lines is no help (CHF-68); a method file takes the block before `function` (CHF-31, as pinned).
9. **Control characters are removed in `help_text`**, for every file type (CHF-26).
10. **A documenter declares its auto directives** (`documenters`): `autos: tuple[Auto, ...]`, each with the object types it accepts and the one it writes. `AutoDirective` and `auto_directives(...)` take the place of one directive class per object type. An inner documenter gets the options the outer one hands on.
11. **A listing shows no sidecar doc** (`folder_documenters`; CH-SIDECAR-01), and a documenter that wants one writes a `mat:autosidecar` line.
12. **Warnings carry a prefix and a location that `reporting` words**: the absolute path with `/`, then `:<line>`, and `:1` for a whole file. A `mat.*` warning in help text has that form too.
13. **`walk` holds `ProjectSettings`, the pattern rules and the sidecar suffixes**; `config` makes the settings from a checked config.
14. **`config`**: `register(add, table)`, `runs_of(builder)`, `bad_value(...)`; the two check functions return `mat.config` warnings as data.
15. **`command`**: `fail(prog, message, code)`, `count_warnings(suppress)`, `counted(number, noun)`; it does not import `reporting`.
16. **Imports changed**: `sidecars` adds `page_records` and `model`; `domain` adds `walk`, for the type of the project settings; `api_check.builder` adds `walk` and drops `sidecars` and `embedded`; `external` and the three documenter modules drop `config`, whose values they read from Sphinx's config; `apidoc.command` drops `output_names` and `naming`; `cli` takes `filetype` for `package_version`. No layer changed.
17. **Sphinx calls not in the table before**: `warn-missing-reference` and `process_doc` (`domain`), `doctree-read` (`sidecars`).

### Flags

**F1. The foundation PR is large.** It is one PR of about 4,700 package lines with seventeen specs, and more once docstrings and types are in (F9). Its ten commits are whole modules in layer order, each with its spec and unit tests, so it can be read commit by commit. Nothing in it can be seen end to end before commit 10, where `setup()` arrives.

**F2. The file types are listed in a module of their own, not in `setup()`.** Decided; ADR 0003 and decision 13 now say so. `scmd` needs the list too. My first draft put it in `extension`, which made `scmd apidoc` load the domain, the documenters and the HTML output. Now `file_type_list` holds it, and `extension` and `cli` both call it. `setup()` still passes the list in; the one line for a new file type is in `file_type_list`. With the contract "the commands import no page code", E2E-F10 is gone from what is imported and from what runs.

**F3. A file type has two parts.** Decided. ADR 0003 spoke of one object and one line. On the `simulink` branch, Simulink needed four things that a reader of files cannot give: objects inside a file, a documentation file beside each file, Sphinx parts that are not documenters (a directive class, two callbacks, config values), and lookups that depend on the directive. The contract of section 3 has a place for each, in a project part and a page part.

- ADR 0003 now reads: "Adding a file type is its own modules and one line in the list of file types; a file type whose objects need pages of their own adds one line in the list of page parts. No other module changes."
- `setup_with()` refuses a file type whose object class has no documenter, so the two parts cannot be half there.
- `function`, `class` and `script` are core object types that `.m` uses; they are not `.m`'s own. Members, folders and namespaces need them without naming `.m`.
- Nothing below is decided for Simulink; these are notes for when it returns. Two things Simulink had on the branch have no place in the contract. Both are in tools.
  - **The quickstart.** There it wrote Simulink's MATLAB function and its settings into the project, asked for the site's address, and added lines to `conf.py` and the make files. When Simulink returns, either the quickstart gets a slot for a file type's own steps, or those steps move to the docs.
  - **API-check rules for an object class of its own.** The branch had none. Here such objects are counted as not checked. Rules for them would be a change to `api_check.rules`.
- Two things change for Simulink against the branch, so that it fits.
  - Its documentation file is a sidecar doc with the file's stem. The setting `matlab_simulink_doc_suffixes` goes; it was the only thing that reached the walk.
  - A library is one object with its blocks as members. apidoc writes it with `:members:`, as it writes a class, and does not parse.

**F4. Four places where "every call goes down" and "no recursion" hold by rule, not by the linter.**

- A part that `setup()` passed in is called through its contract. The linter sees that the caller imports the contract and not the part. That the part lies lower is checked by the layers contract; that only contract methods are called is a rule for the reviewer.
- Sphinx's `Documenter` is a template class: its `generate()` calls methods our classes override. I count that as Sphinx calling in. Between our own modules there is no such template: shared code is a function the higher module calls, and each documenter module defines the directives of its own documenters.
- A folder documenter runs class documenters, which run member documenters. That re-enters Sphinx's `generate()` on another object, at most three deep. It is how class-based autodoc works (decision 26).
- Help text and sidecar docs are reST, so docutils parses them inside the page being parsed, and a directive in them runs our code again. `embedded` refuses a file that is already being rendered, so this is bounded.

**F5. One config table in the core also lists the tools' names.** Decision 22 makes an unknown `matlab_*` name an error everywhere, so every run must know every name. The table holds, for a tool's value, only what can be checked from the value alone. A check that needs the tool's vocabulary (the API check's rule names) stays in the tool. `setup()` connects it, so a build still reports it. `scmd apidoc` does not import the API check, so it no longer reports a wrong rule name; no scenario pins that. A file type's values come with the file type, so `scmd` knows them too.

**F6. The glossary changed with this map.** As you asked, I added what the map needs.

- New: **object type**. The glossary said to avoid "file kind" and `big-update` called it `Kind`.
- **File type:** known by its extensions, and Simulink is `.slx` and `.mdl`.
- **Classification:** the object type a file's file type gives it; a file that cannot be read, or is not what its extension says, has none.
- **Member:** an object inside the object a file defines, not only of a class.
- Not changed yet: "Members follow after `.`" under **Path reference**. It is true for `.m`; Simulink's blocks would follow after `/`.

**F7. Eight open issues touch specs, and none has to be triaged first.** CHF-10, 11, 19, 38 and 66 are `needs-triage`; CHF-23, 28 and 31 are `needs-info`. (On 2026-12-13, after the design, the maintainer made 23 and 28 `ready-for-agent` and 31 `wontfix`.) None moves a module or an edge. Each spec states the behaviour the suite pins and the issue's recommendation, and marks the issue open. Two of them reach the foundation PR, so its specs keep the later choice inside a module:

- **CHF-19** (a method and a file with one path reference, `Odd.m.m`). `parse_reference` stays a rule about the text alone. The index knows the files, so a collision is detected there, whatever is decided about it.
- **CHF-11** (an `@` folder without a classdef). The index keeps a record for every class folder, with or without a classdef. If such a folder becomes a class later, that is a change in the `.m` file type, `index` and `objects`, not in the contract.
- CHF-66 (nested toctrees in `scmd apidoc`) came after the sign-off. Its direction is decided, its pattern is settled before PR 13, and it stays inside `apidoc.pages` and the templates of `apidoc.command`.
- The other five stay inside one module: CHF-23, 28 and 31 (where help text is taken from) in `filetypes.m.parser`; CHF-10 (outputs in signatures) and CHF-38 (member order) in `documenters`.

**F8. The first page scenario passes at PR 6.** The package folder replaces `matlab.py` in the foundation PR, so 0.x stops there. Hand-written directives come with PR 4 and auto directives with PR 6. So the foundation PR and PRs 2 to 5 are reviewed before a page has gone through their interfaces; whole modules in layer order allow nothing earlier. Until PR 6 the 100% gate rests on unit tests, though decision 17 puts end-to-end coverage first, and PR 0 holds every spec before any of the code has run. Two things limit the cost: the draft of the next PR has used an interface before its review ends (decision 5), and a later PR may change a merged module and its spec. A third is done: a throwaway prototype, run before the specs.

**The prototype.** About 1,250 lines of Python on the local branch `prototype/big-update-try-2` (commit `fb46e2a`; never merged, not pushed), in `.scratch/big-update-try-2/prototype/`. `run.py` there runs all of it. A small package with this map's module names, and a made-up file type in two parts kept outside it, build a project of nine pages: clean, again without a change, after an edit, after a file is added, and with `-j 2`. It ran on Sphinx 9.2.0 (Python 3.15) and Sphinx 8.0.2 (Python 3.12) with the same result.

| What this map states                                                                  | Result                                                                                                                                                             |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Parts passed in by `setup()` work under Sphinx, without module-level state            | Yes. Seven builds, each a new process on the stored environment, two of them with `-j 2`.                                                                          |
| The stored index is reused                                                            | Yes. A build without a change classifies no file; after an edit, one. The names are computed in every build. The stored data loads without the file type's module. |
| A parse warning is reported once, also with `-j 2`; a classify warning in every build | Yes. The warnings and the page text of a `-j 2` build equal those of a serial build.                                                                               |
| A folder listing uses the documenters it was handed, a file type's included           | Yes.                                                                                                                                                               |
| The sidecar exclusion belongs at `config-inited`                                      | Yes. A build without a change reads no page. Moved to `builder-inited`, it reads all nine.                                                                         |
| The project part runs without Sphinx                                                  | Yes. Neither Sphinx nor docutils is imported.                                                                                                                      |
| `setup_with()` refuses a file type without its page part                              | Yes.                                                                                                                                                               |

It changed no layer, import or contract. It found six things this map did not say; each is now written where it belongs: the location of a warning (`reporting`), the note of a lookup (`page_records`), how an error looks on Sphinx 9.2 (`config` and section 3), the options of a documenter and a documenter inside another (`documenters`), where the pages read in a build are noted (step 5 of "How a build runs"), and numbers for F12.

It did not cover: the rendering of a sidecar doc, `mat.duplicate`, the lookup order, the HTML output, a change of `DATA_VERSION` or of the read settings, a file that cannot be read, Windows.

**F9. Line counts are low, and seven modules are over the target.** The counts are `big-update`'s. There, 243 of 691 functions have no docstring and 85 of 1,157 parameters have a type; decision 16 asks for numpy docstrings and pyright in standard mode, and the map puts named dataclasses where tuples and dicts were. Expect a quarter to a third more lines, and so more PRs over 400 than the table shows. The modules that are over the target on their own stay whole: `filetypes.m.parser` (850), `domain` (850), `class_documenters` (800), `html_output` (730), `naming` (600), `quickstart.command` (600), `documenters` (550).

**F10. Which PR a scenario lands in is read from its fixture and its snapshots,** not from a run. Each ticket confirms its list by running. Some snapshots change with a ready issue: CHF-03 turns the `-D` case of CH-CONFIG-01 into an error, and FT1-R9 turns the crash of CH-REFS-10 into a warning. The suite does not pin everything this map states: no scenario gives a `mat.*` warning in a second build, and CH-INCR never runs the sidecar exclusion, because its docs and code folders are siblings. On `big-update` unit tests pin both; the tickets of the PRs that hold the behaviour bring those tests over.

**F11. The diagram is rendered and checked.** With mermaid 11.17.2 in a headless Chromium it parses and draws 35 nodes, 17 layer boxes in the order 17 to 1, and 22 arrows, and every label can be read. The first render drew four layers (15, 8, 2 and 1) as columns; `direction TB` in every box makes each layer a row. It is not yet rendered through `sphinxcontrib-mermaid`; the docs build of the foundation PR does that.

**F12. Parsed objects are not kept between builds.** `big-update` kept them in the domain data and collected them from `-j` workers. Here a page that is read again parses its files again, and each worker parses what it needs. The prototype shows the cost: after an edit to one of four files, the folder page was read again and all four were parsed; a clean `-j 2` build parsed three of the four twice, once in each worker. PR 9, the first PR with folder pages, measures it: the build after an edit to one file of a slow fixture, against `big-update`. If the difference matters, keeping parsed objects is a change in `objects` and `domain` only.

- For: nothing a file type defines is pickled. The stored data is made of core dataclasses and names only, so it loads whatever the list of file types is, and `merge_domaindata` carries page records only.
- Against: a folder page that is read again parses every file it lists.
- No scenario pins the cache. Decision 27 names "the cached objects"; with this, `DATA_VERSION` covers the index and the page records.

**F13. The duplicate skill script stays a copy.** The open item says only "duplicate `group_warnings.py`". A skill folder is copied as it is and must work alone, so the two skills each keep the file, and a test keeps the two identical, as on `big-update`.

**F14. The wheel exclusion is in the foundation PR, not PR 0.** See section 6.

## Appendix: how the known tangles go

| Item          | On `big-update`                                                                           | Here                                                                                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| IMP1          | Upward imports hidden inside functions and under `TYPE_CHECKING`; a cycle of five modules | The layers contract counts them. `config` imports no tool; shared names and markers are in layers 1 and 2; the domain is below everything that renders. |
| FT1-R1        | Whether `.mlapp` exists depends on what was imported first                                | The list is an argument. A test passes its own.                                                                                                         |
| FT1-R2        | The registry keeps the function it got at import, so a test's patch is never reached      | No registry. A test passes a `FileType` of its own.                                                                                                     |
| FT1-R3        | A file type in one registry and not the other stops the build                             | `setup_with()` refuses a file type without a documenter for its object class; every call to a file type is guarded.                                     |
| FT1-R4        | Tests spell out the file types and object types                                           | Tests take them from the `FileTypes` they pass.                                                                                                         |
| FT1-R5        | Registration checks only the extension                                                    | `setup_with()` refuses clashes of extensions, object types, roles, directives and settings.                                                             |
| FT1-R6        | Role names and plurals typed in outside `Kind`                                            | Every word is a field of `ObjectType`; documenters, API pages and reports read it.                                                                      |
| FT1-R7        | An object class must have members the docs do not name                                    | Every parsed object derives from `model.Object`, and its fields are all the core reads. They are in the spec.                                           |
| FT1-R8        | A new file type gets `.m` naming; a directive takes any file                              | `FileType.name` names the file. A directive checks the classification.                                                                                  |
| FT1-R9        | `mat:autoclass` of a function crashes                                                     | A documenter accepts only its object class; another class is a warning.                                                                                 |
| FT1-R10       | `thing.m` hides `thing.mlapp` in a folder listing                                         | Files and members are keyed by path reference.                                                                                                          |
| FT1-R11       | Auto-link knows only the roles `class` and `func`                                         | The role comes from the `ObjectType`.                                                                                                                   |
| G4-u          | The lookup order written three times, with different results                              | One `resolution`; naming rules only in `naming`.                                                                                                        |
| E2E-F10       | `scmd apidoc` imports the API check through `mat_config`                                  | `config` imports no tool, `cli` does not import `extension`, and a contract keeps page code out of the commands.                                        |
| CT1           | String-keyed dicts and tuples at module boundaries                                        | Named dataclasses, defined in the lowest module that needs them.                                                                                        |
| Private names | `_x` names imported across modules                                                        | What another module uses is public and has a spec section. No name starting with `_` is imported.                                                       |
