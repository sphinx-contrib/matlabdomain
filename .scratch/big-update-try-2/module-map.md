# big-update-try-2: module map

Draft for PR 0. Its permanent home is the architecture page of the developer docs (decision 10). It follows `decisions.md`, ADRs 0001 to 0004 and `GLOSSARY.md`. Where it departs from a decision, section 8 says so and why.

Words. "Module" and "package" here mean Python modules and packages. MATLAB things keep their glossary names. The map needs one word the glossary lacks, **object type**: `function`, `class`, `script`, `application`, `method`, `folder` and so on, as in Sphinx's `mat:function`. A file's classification is the object type its file type gives it (flag F6). Names of functions and types are proposals; the module specs fix them.

Line counts are estimates from the matching code on `big-update` (about 13,900 package lines there, about 13,400 here).

## 1. Layers

Three rules hold for every layer.

- **Imports go down.** A module imports only modules in lower layers, never one in its own layer. Imports inside functions and under `TYPE_CHECKING` count.
- **Calls go down.** A function calls only its own module and modules it imports. Nothing is looked up in a registry and then called, and no callback is passed down. So the call graph lies inside the import graph, and the import-linter contract checks both. The file types are called through the file-type contract by modules above them (section 3). The exceptions are in flag F4.
- **Sphinx comes in through `setup()` only.** Sphinx and docutils call the package only through what `setup()` gave them: event callbacks, the domain, directives, roles, a post-transform and the builder. Each of these is defined in the lowest module that can hold it; only `extension.setup()` connects it.

Bottom to top:

| Layer | Modules | Lines | What the layer is |
|---|---|---|---|
| 1 | `naming`, `package_version` | 615 | Every naming rule; the package's version. Standard library only. |
| 2 | `output_names`, `owned_files`, `file_text`, `container` | 515 | Small helpers about files: names of files the package writes, files it owns, reading a project file as text, reading a zip container. |
| 3 | `model` | 300 | The data that crosses module boundaries: object types, warnings, parsed objects. |
| 4 | `filetype` | 180 | The file-type contract. |
| 5 | `filetypes`, `resolution`, `reporting`, `walk` | 2,220 | The file types (`.m`, `.mlapp`); the lookup order; the one place that gives a warning to Sphinx; the walk over the project. |
| 6 | `index` | 420 | The index stage: every file read, classified and named, without parsing. |
| 7 | `objects` | 300 | The parse stage: a file's parsed object, on first request. |
| 8 | `page_records`, `help_text`, `config` | 1,160 | What the pages hold; help text as reST; the `matlab_*` table. |
| 9 | `domain` | 850 | The Sphinx domain `mat`. |
| 10 | `embedded` | 200 | Project text rendered into a page. |
| 11 | `documenters` | 550 | Auto directives for files: functions, scripts, plain files. |
| 12 | `class_documenters` | 800 | Auto directives for classes and their members. |
| 13 | `folder_documenters`, `sidecars`, `external`, `html_output` | 1,690 | Folder and namespace pages; sidecar docs; other projects; what an HTML build writes besides pages. |
| 14 | `command` | 130 | What the `scmd` commands share. |
| 15 | `api_check`, `apidoc`, `skills` | 1,760 | Tools. |
| 16 | `extension`, `quickstart` | 1,700 | `setup()`; the quickstart tool. |
| 17 | `cli` | 40 | `scmd`. |

Layers 1 to 7, `page_records` and `help_text` do not import Sphinx or docutils, except `reporting`. A contract checks it (section 5). So the project can be indexed and parsed without a Sphinx application, and those modules return warnings as data.

The core is layers 1 to 13. The tools are above it: `command`, `api_check`, `apidoc`, `skills` and `quickstart`. So the layers contract itself keeps the core from importing a tool. `extension` and `cli` are where the parts are put together: `extension` gives Sphinx the core and the API check's builder, `cli` gives `scmd` its commands.

## 2. Modules

Unless a block says otherwise, a module calls only what it imports and is called directly by the modules above that import it. "Imports" lists the package's own modules; other imports are named after "also".

### Layer 1

**`naming`** (600). Every naming rule, written once: path-reference syntax, MATLAB names, anchors, the folder layout (`+`, `@`, `private`), identifier rules and what changes with the MATLAB version. Pure functions and frozen dataclasses.

- Imports: none.
- Interface: `MatlabVersion` (parse, order, the oldest and default version, the rules that depend on it); `PathReference`, `parse_reference(text, extensions)`, `resolve_relative(text, current_folder)`; `FolderKind`, `Placement` (the namespace, class folder and private folder a file is in), `placement(folder)`; `matlab_name(placement, stem)`, `is_identifier(name, version)`, `not_callable_reason(placement, stem, version)`; `anchor(reference)`.
- The extensions are an argument of `parse_reference`, so `naming` names no file type.

**`package_version`** (15). `version()`: the installed distribution's version, for `setup()`'s return value, `scmd --version` and the files the package writes. Imports: none.

### Layer 2

**`output_names`** (160). Names of what the package writes: API page names (escaped folder and namespace names, ranged pages) and stable addresses (`mat/ref/…`, `mat/name/…`) with their escape rule. Pure.

- Imports: `naming`.
- Interface: `api_page_name(...)`, `ref_address(reference)`, `name_address(matlab_name)`, `is_name_address(uri)`.
- It is low because `domain` links to chooser pages, `html_output` writes them, `apidoc` names API pages and `external` reads addresses from inventories. They need the names and not each other.

**`owned_files`** (150). Files the package writes into folders people also write in: the marker line that says a file is the package's, writing only when the text changed, renaming when only the case differs, removing only what carries the marker.

- Imports: none.
- Interface: `is_owned(path)`, `write_if_changed(path, text, marker)`, `rename_case(folder, name)`, `remove_owned(paths)`.

**`file_text`** (110). Decodes a project file's bytes the way MATLAB reads them: a BOM, then the configured encoding, then a fallback.

- Imports: none.
- Interface: `decode(data, encoding) -> Decoded(text, fallback, replaced)`. It reports what happened; the caller words the warning.

**`container`** (95). Reads one part of a zip container (`.mlapp`, later `.slx`) with size limits, and reads XML text without recursion.

- Imports: none.
- Interface: `read_part(path, name)`, `xml_texts(data, tags)`, `ContainerError`.

### Layer 3

**`model`** (300). The data about objects that crosses module boundaries. Frozen, picklable dataclasses; no method reaches the index, the domain or Sphinx.

- Imports: `naming`.
- Interface:
  - `ObjectType(name, shape, label, role, section, noun, plural, index_text)`. Every word shown for an object type is a field here.
  - `Shape`: `FUNCTION`, `CLASS`, `SCRIPT`, `FILE`. It says which fields a parsed object has, and so which documenter renders it.
  - The core object types: `FUNCTION`, `CLASS`, `SCRIPT`, and those of members, folder objects, namespace objects and sidecar docs.
  - The parsed objects: `FunctionObject`, `ClassObject`, `ScriptObject`, `FileObject`, with `Argument`, `Method`, `Property`, `Event`, `EnumerationMember`.
  - `ProjectWarning(subtype, message, path, line)`.
  - `empty(object_type)`: the placeholder for a file that could not be read or parsed.

### Layer 4

**`filetype`** (180). The file-type contract and its data. See section 3.

- Imports: `model`, `naming`.
- Interface: `FileType`, `FileTypes`, `ProjectFile`, `ReadSettings`, `Classified`, `FileName`, `ParsedFile`; `classify_file`, `name_file`, `parse_file` (the guarded calls).

### Layer 5

**`filetypes`** (1,370). One module or package per file type; nothing else. `filetypes/__init__.py` is empty.

- **`filetypes.m`** is a package of two modules.
  - `filetypes.m.parser` (850): MATLAB text in, model objects and warnings out. The only module that imports tree-sitter; no tree-sitter object leaves it. Queries are compiled on first use. It walks the tree with the cursor and query API, not by recursion. Imports: `model`, `naming`; also `tree_sitter`, `tree_sitter_matlab`.
  - `filetypes.m.file_type` (420): the `.m` file type. Classification from the first line of code, help-only files, the MEX rule, the files left out of folder listings (`Contents.m` and others), the `.m` naming rule, and the comparison of the parse with the classification (`mat.invalid_matlab`). Imports: `filetypes.m.parser`, `filetype`, `model`, `naming`, `file_text`.
- **`filetypes.mlapp`** (100): the `.mlapp` file type, with its own object type `application` of shape `FILE`. Imports: `filetype`, `model`, `naming`, `container`.
- Called by `index` and `objects`, only through the guarded calls of `filetype`. A file type never calls up and keeps no state.

**`resolution`** (300). The lookup order of ADR 0004, written once: path reference, then the current folder with its private folder, then a unique MATLAB name of an object that is not private, then a folder path. A path written without its extension matches every file type's extension. Pure.

- Imports: `model`, `naming`.
- Interface: `Entry`, `NameTable`, `Context(current_folder, namespace, role)`, `resolve(table, text, context) -> Found | Ambiguous | NotFound`, `advice(ambiguous)`.
- The same code resolves against the project index (auto directives, auto-link), against the objects the pages describe (roles) and against another project's inventory. On `big-update` the order was written three times.

**`reporting`** (70). The one place a `mat.*` warning is given to Sphinx's logger, with its subtype and its location.

- Imports: `model`; also `sphinx.util.logging`.
- Interface: `warn(warning)`, `warn_all(warnings)`.

**`walk`** (480). The walk over the project: which folders and files are in it. `os.walk` with pruning of excluded folders; link cycles and links that leave the project root are not followed. Pure.

- Imports: `filetype`, `model`, `naming`.
- Interface: `ProjectSettings` (project root, include and exclude patterns, sidecar suffixes, encoding, MATLAB version), `Selection`, `walk(settings, file_types) -> Walked(folders, files, sidecars, warnings)`.

### Layer 6

**`index`** (420). The index stage. For each file of the walk it asks the file type for the classification and the MATLAB name and keeps a record. A file whose stamp (mtime, size) did not change keeps its record from the last build.

- Imports: `walk`, `resolution`, `filetype`, `model`, `naming`.
- Interface: `Stamp`, `FileRecord`, `FolderRecord`, `NamespaceRecord`, `SidecarRecord`, `ProjectIndex` (records by path reference, the files of a folder, the folders of a namespace, a `NameTable`), `build(settings, file_types, previous=None) -> ProjectIndex`.
- Calls: `walk.walk`; `classify` and `name` of each file type, through the contract.
- Picklable. It holds no text and no parsed object.

### Layer 7

**`objects`** (300). The parse stage. It gives a file's parsed object on first request and keeps it for the build, puts the method files of a class folder into its class, finds a member by path reference, and walks base classes with an explicit stack (depth-first, first owner wins).

- Imports: `index`, `filetype`, `model`, `naming`.
- Interface: `ObjectStore(index, file_types, settings)`, `get(reference) -> Loaded(object, warnings)`, `member(reference)`, `inherited(class_reference)`.
- Calls: `parse` of the file type, through the contract.

### Layer 8

**`page_records`** (380). What the pages hold, as plain data for `env.domaindata["mat"]`: the objects each page describes (path reference, MATLAB name, object type, page, anchor), the files and sidecar docs each page rendered with their stamps, the pages that link to MATLAB objects, and the outputs that are in step with the doctrees. Pure.

- Imports: `index`, `model`, `naming`.
- Interface: `PageRecords`, `Described`, `note(...)`, `purge(page)`, `merge(pages, other)`, `reconcile() -> list[ProjectWarning]` (`mat.duplicate`), `outdated(index) -> set[page]`, `pages_to_write(...)`, `names() -> NameTable`, `DATA_VERSION` (decision 27).

**`help_text`** (450). Help text to reST lines: the "See also" line, auto-link (`matlab_auto_link`), and for each line written the line of the file it came from. Pure.

- Imports: `resolution`, `model`, `naming`.
- Interface: `render(help, options, names, context) -> Rendered(lines, line_of)`.
- The role of a linked name comes from its `ObjectType`; no role name is typed in.

**`config`** (330). The one table of `matlab_*` values: name, default, rebuild, types, the runs that use it (pages, html, api-check, apidoc) and a check of the value alone. Also the removed names with their replacements.

- Imports: `walk`, `reporting`, `model`, `naming`; also `sphinx.errors`.
- Interface: `TABLE`, `REMOVED`, `register(app)`, `check_names(names)` (an unknown or removed name raises `ConfigError`, in every run), `check_values(config, runs) -> list[ProjectWarning]` (a bad value that one of `runs` uses raises; the others come back as `mat.config` warnings), `project_settings(config, folder) -> ProjectSettings`.
- Called by Sphinx: `config-inited` (names), `builder-inited` (values, once the run is known).
- It imports no tool. A check that needs a tool's own vocabulary stays in the tool (flag F5).

### Layer 9

**`domain`** (850). The Sphinx domain `mat`: the hand-written directives (one per object type, and `mat:folder`, `mat:namespace`, `mat:currentfolder`), the roles, the folder index, the resolution of roles, and the callbacks of the index stage and of incremental and parallel builds.

- Imports: `config`, `page_records`, `objects`, `index`, `resolution`, `reporting`, `filetype`, `model`, `output_names`, `naming`; also Sphinx and docutils.
- Interface: `domain_class(file_types)` returns the domain class for one `setup()` call. The class carries the file types, and its directives and roles are derived from their object types. The domain instance holds the build's `ProjectIndex` and `ObjectStore`; `env.domaindata["mat"]` holds the `PageRecords`. `of(env)` gives the instance to the modules above.
- Called by Sphinx: `builder-inited` (index stage), `env-get-outdated`, `env-before-read-docs`, the domain methods (`clear_doc`, `merge_domaindata`, `resolve_xref`, `resolve_any_xref`, `check_consistency`, `get_objects`), the directives and the roles.
- A role to an ambiguous name links to its chooser page through `output_names`. The domain does not call `html_output`.

### Layer 10

**`embedded`** (200). Renders text from a project file (help text, a sidecar doc) into the page that asks for it. Relative paths in the text (images, includes, downloads, links) resolve from the file's own folder, and warnings name the file and its line.

- Imports: `domain`, `reporting`, `naming`; also docutils.
- Interface: `Origin(path, line_of)`, `parse_into(state, lines, origin) -> list[Node]`.
- A file already being rendered is refused, so nesting is bounded.

### Layer 11

**`documenters`** (550). The base of the auto directives, and the documenters of files of shape `FUNCTION`, `SCRIPT` and `FILE`. Finds the object for a directive's argument (path reference or MATLAB name, by `resolution` on the index), checks that the file's classification is the directive's object type, writes the signature and the help text, and filters members.

- Imports: `embedded`, `domain`, `help_text`, `config`, `objects`, `index`, `resolution`, `reporting`, `model`, `naming`; also `sphinx.ext.autodoc`.
- Interface: `MatDocumenter`, `FunctionDocumenter`, `ScriptDocumenter`, `FileDocumenter`; the directives `AutoFunction`, `AutoScript`, `AutoFile`; the functions the documenters above call: `find_object(...)`, `select_members(...)`, and the two halves of an auto directive's `run()` (read the options; parse the lines the documenter wrote).
- Called by Sphinx: the directives `mat:auto<object type>` for object types of these shapes.
- A documenter accepts only objects of its shape. Another shape is a warning, not a crash.

### Layer 12

**`class_documenters`** (800). The class documenter and the member documenters: methods, properties, events, enumeration members; attributes as flags, the summaries, inherited members, the class signature.

- Imports: `documenters` and the modules it imports.
- Interface: `ClassDocumenter`, the member documenters, `AutoClass` and the member directives.
- Members are keyed by path reference.

### Layer 13

**`folder_documenters`** (250). `mat:autofolder` and `mat:autonamespace`: lists the files of one folder, or of all folders of a namespace, and renders each with the documenter of its shape.

- Imports: `class_documenters`, `documenters` and the modules they import.
- Interface: `FolderDocumenter`, `NamespaceDocumenter`, `AutoFolder`, `AutoNamespace`.
- It picks a file's documenter by the object's shape from the classes it imports, not from Sphinx's documenter registry.

**`sidecars`** (480). `mat:autosidecar`: renders a sidecar doc (reST, or Markdown through MyST when it is installed) into a page, records it for `:mat:sidecar:`, and keeps sidecar docs out of Sphinx's own documents.

- Imports: `embedded`, `domain`, `config`, `index`, `reporting`, `file_text`, `naming`; also docutils, and `myst_parser` on first use.
- Called by Sphinx: the directive; `builder-inited`, after the index stage.

**`external`** (230). Other projects: resolves a name against intersphinx inventories with the same lookup order, and keeps `-n` quiet for names that match `matlab_external_names`.

- Imports: `domain`, `config`, `resolution`, `output_names`, `reporting`, `model`, `naming`; also `sphinx.ext.intersphinx`.
- Called by Sphinx: `missing-reference`; a post-transform.

**`html_output`** (730). Everything an HTML build writes or removes besides Sphinx's own pages: the stable address files, the chooser pages, `mat/refs.js`, the 404 page, the inventory with stable addresses, the "¶" links, the pages to write again when what they link to moved, and the pages of API documents that are gone.

- Imports: `domain`, `page_records`, `config`, `output_names`, `owned_files`, `reporting`, `naming`, `package_version`; also Sphinx's HTML builder.
- Called by Sphinx: `builder-inited`, `env-get-updated`, `html-page-context`, `html-collect-pages`, `build-finished`.
- On `big-update` this was `mat_urls`, which imported the apidoc command's modules and was called by the domain. Both edges are gone: the shared names are in `output_names` and the marker is in `owned_files`.

### Layer 14

**`command`** (130). What the `scmd` commands share: exit codes, the error line, `-V`, reading `conf.py`, sending Sphinx's logger to stderr and counting warnings.

- Imports: `config`, `reporting`, `package_version`; also `sphinx.config`.
- Interface: `EXIT_OK`, `EXIT_PROBLEMS`, `EXIT_USAGE`, `fail(message)`, `add_version_flag(parser)`, `read_conf(folder)`, `count_warnings()`.

### Layer 15

**`api_check`** (830). The API check.

- `api_check.rules` (380): the rules, `Finding`, the checks on parsed objects by shape, the report as text and JSON, and `config_messages(config)` for the values that need the rule names. Pure. Imports: `help_text`, `model`, `naming`.
- `api_check.builder` (450): the `matlab-api-check` builder, which writes the reports and sets the exit status. Imports: `api_check.rules`, `sidecars`, `embedded`, `domain`, `objects`, `index`, `config`, `reporting`, `model`, `naming`; also Sphinx's builders.
- Called by Sphinx: the builder; `builder-inited` (its config check, in every build).

**`apidoc`** (770). `scmd apidoc`.

- `apidoc.pages` (420): the page model, from a `ProjectIndex` and `ApidocOptions` to a list of `Page`. Pure. Imports: `index`, `filetype`, `output_names`, `model`, `naming`.
- `apidoc.command` (350, and the templates): reads `conf.py`, builds the index, renders and writes the API pages. Imports: `apidoc.pages`, `command`, `config`, `index`, `walk`, `filetype`, `owned_files`, `output_names`, `reporting`, `model`, `naming`; also `jinja2`.
- Interface: `main(argv, file_types) -> int`, `generate(...) -> Result`.
- It imports nothing of layers 9 to 13 and no other tool: no domain, no documenter, no API check.

**`skills`** (160, and the skill folders as package data). `scmd skills list` and `install`. `skills.command` imports `command`.

### Layer 16

**`extension`** (150). Where everything is put together for Sphinx.

- Imports: `filetypes.m.file_type`, `filetypes.mlapp`, `filetype`, `config`, `domain`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `external`, `html_output`, `api_check.builder`, `package_version`.
- Interface: `file_types() -> FileTypes` (the one list of the file types the package ships), `setup(app)` (calls `setup_with(app, file_types())`), `setup_with(app, file_types)` (registers the config values, the domain class, one auto directive per object type, the builder, and connects every event callback).
- A test builds with exactly the file types it wants through a small extension of its own that calls `setup_with`.

**`quickstart`** (1,550). `scmd quickstart`.

- `quickstart.detect` (480): what is in the folder: git, MATLAB versions used, submodules, copyright blocks, help headings. Reads only. Imports: `index`, `model`, `naming`.
- `quickstart.report` (230): the report text; its nouns come from `ObjectType`. Imports: `quickstart.detect`, `index`, `filetype`, `model`.
- `quickstart.write` (240): writes the docs folder. The only module in the package that runs other programs (`git`, `uv`). Imports: `quickstart.detect`, `owned_files`.
- `quickstart.command` (600): the questions and the run. Imports: the three above, `apidoc.command`, `apidoc.pages`, `api_check.rules`, `command`, `config`, `index`, `walk`, `filetype`, `reporting`.
- Interface: `main(argv, file_types) -> int`.

### Layer 17

**`cli`** (40). `scmd`: reads the command name and calls `apidoc.command.main`, `quickstart.command.main` or `skills.command.main`, and passes `extension.file_types()` to the first two. Imports: `extension`, `apidoc.command`, `quickstart.command`, `skills.command`, `command`, `package_version`.

### The package root

`sphinxcontrib/matlab/__init__.py` (15) holds `__version__` and a `setup(app)` that imports `extension` inside the function and calls its `setup`. It is above every layer and no module imports it (a contract checks that). Importing a low module therefore loads only the version lookup.

### What Sphinx calls

| Sphinx calls | Defined in |
|---|---|
| `setup(app)` | the package root, then `extension` |
| `config-inited` | `config` |
| `builder-inited` | `config`, `domain`, `sidecars`, `html_output`, `api_check.builder` (in this order, by priority) |
| `env-get-outdated`, `env-before-read-docs`, the domain's methods | `domain` |
| directives and roles | `domain`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars` |
| `missing-reference`, a post-transform | `external` |
| `env-get-updated`, `html-page-context`, `html-collect-pages`, `build-finished` | `html_output` |
| the builder `matlab-api-check` | `api_check.builder` |

A callback reaches the file types, the index and the parsed objects through the domain instance, never through a module-level variable.

## 3. The file-type contract

A file type is one object. `extension.file_types()` builds the list and `setup()` passes it in. There is no registry, and importing a file type's module registers nothing.

```python
class FileType(ABC):
    extensions: tuple[str, ...]  # (".m",): lower case, with the dot
    object_types: tuple[ObjectType, ...]  # every classification it can give

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified: ...
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName: ...
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile: ...
```

**What a file type provides**

- `extensions`: the file names it takes.
- `object_types`: the classifications it can give. It may use the core object types (`function`, `class`, `script`) or declare its own (`application`). An object type carries every word shown for it, and its shape.
- `classify`: the cheap stage. It reads the file as far as it must and returns `Classified`: the object type, whether folder listings show the file, whether the file is its folder's help (`Contents.m`), whether it is a help-only file, and warnings. It does not parse.
- `name`: the file's MATLAB name, whether it is callable at the MATLAB version and if not why, and whether it is a member of its class folder's class. The shared rules are functions of `naming`, so this is a few lines.
- `parse`: the full stage. It returns `ParsedFile`: one object of the shape of the classification's object type, and warnings.

**What the core gives a file type**

- `ProjectFile`: the absolute path, the path reference, the `Placement` of its folder, and the names of the other entries of its folder (the `.m` file type needs them for the MEX rule).
- `ReadSettings`: the encoding and the MATLAB version.
- The helpers below it: `naming`, `model`, `file_text`, `container`.
- A guard. The core calls a file type only through `classify_file`, `name_file` and `parse_file` of `filetype`. A file that cannot be read, an exception in the file type, or an object of the wrong shape gives one `mat.parse_error` warning and the placeholder `model.empty(...)`. The build goes on.

**What the core derives from the list**

- which files the walk takes, and the rule that a folder may not be named like one (`mat.folder_name`);
- how a path reference splits into file and members;
- the directive `mat:<name>`, the auto directive `mat:auto<name>` and the role of each object type;
- the sections of API pages, the counts of the API check and the nouns of the quickstart report.

`FileTypes(...)` refuses, when `setup()` runs, an extension given twice, two different object types of one name, and a role or directive name that is taken.

**Who calls it.** `index` calls `classify` and `name`; `objects` calls `parse`. Both are above `filetypes`, so these calls go down. A file type imports only layers 1 to 4 and its own parser library, keeps no state, and imports no other file type.

**Adding `.slx`.** One new module `filetypes/slx.py` (or a package, as for `.m`) and one line in `extension.file_types()`. This holds while its objects fit one of the four shapes (flag F3).

## 4. The diagram

One row per layer, top to bottom as in the contract. A module may import any module in a row below it, and none in its own row or above. Dashed arrows are calls through the file-type contract.

```mermaid
flowchart TB
    sphinx(["Sphinx"])
    scmd(["scmd"])

    subgraph L17["17"]
        cli
    end
    subgraph L16["16"]
        extension
        quickstart
    end
    subgraph L15["15"]
        api_check
        apidoc
        skills
    end
    subgraph L14["14"]
        command
    end
    subgraph L13["13"]
        folder_documenters
        sidecars
        external
        html_output
    end
    subgraph L12["12"]
        class_documenters
    end
    subgraph L11["11"]
        documenters
    end
    subgraph L10["10"]
        embedded
    end
    subgraph L09["9"]
        domain
    end
    subgraph L08["8"]
        page_records
        help_text
        config
    end
    subgraph L07["7"]
        objects
    end
    subgraph L06["6"]
        index
    end
    subgraph L05["5"]
        filetypes
        resolution
        reporting
        walk
    end
    subgraph L04["4"]
        filetype
    end
    subgraph L03["3"]
        model
    end
    subgraph L02["2"]
        output_names
        owned_files
        file_text
        container
    end
    subgraph L01["1"]
        naming
        package_version
    end

    L17 --> L16 --> L15 --> L14 --> L13 --> L12 --> L11 --> L10 --> L09
    L09 --> L08 --> L07 --> L06 --> L05 --> L04 --> L03 --> L02 --> L01

    scmd --> cli
    sphinx --> extension
    index -. "classify, name" .-> filetypes
    objects -. "parse" .-> filetypes
```

**How to render it.** I recommend a Markdown page, `docs/developer-guide/architecture.md`, with the diagram in a fenced `mermaid` block. GitHub renders that as it is, so a reviewer of PR 0 sees the diagram without building anything. The docs build renders the same block with `sphinxcontrib-mermaid` and `myst-parser` (`myst_fence_as_directive = ["mermaid"]`); `big-update`'s docs group already has both. The other choice is a reST page with `.. mermaid::`, as on `big-update`: GitHub shows that as source text.

**The test checks; it does not generate.** `tests/test_architecture.py` reads the layers contract from `pyproject.toml` and the diagram from the page, and asserts:

1. the rows of the diagram, top to bottom, hold the modules of the contract's layers, layer by layer (parentheses of optional layers ignored);
2. the row arrows link each row to the next one and nothing else;
3. an outside caller points only to `cli` or `extension`, and a dashed arrow goes from a higher row to `filetypes`.

On failure it prints the rows the contract implies, ready to paste. A generated diagram would need a step that people forget, and could not carry the dashed arrows and the callers. The check needs two text files and no code, so it works in PR 0.

## 5. The import-linter contract

For `pyproject.toml`. It starts from the two contracts of `b8bf8fb`: the layers contract and "only `mat_tree_sitter_parser` imports tree-sitter". What changes:

- The root is `sphinxcontrib.matlab`, not `sphinxcontrib`, so only this package is analysed. This needs the one-package layout (section 6).
- The layers contract uses `containers` and `exhaustive`: a module that is in no layer fails the check.
- It has no `ignore_imports`. `b8bf8fb` needed them for upward imports that exist on `big-update`.
- Four more contracts state rules of sections 1 and 3, and four state the order inside the packages.

```toml
[tool.importlinter]
root_packages = ["sphinxcontrib.matlab"]
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Layers: a module imports only from the layers below it"
type = "layers"
containers = ["sphinxcontrib.matlab"]
exhaustive = true
layers = [
    "cli",
    "extension | quickstart",
    "api_check | apidoc | skills",
    "command",
    "folder_documenters | sidecars | external | html_output",
    "class_documenters",
    "documenters",
    "embedded",
    "domain",
    "page_records | help_text | config",
    "objects",
    "index",
    "filetypes | resolution | reporting | walk",
    "filetype",
    "model",
    "output_names | owned_files | file_text | container",
    "naming | package_version"
]

[[tool.importlinter.contracts]]
name = "Only the extension names a file type"
type = "forbidden"
source_modules = ["sphinxcontrib.matlab.*"]
forbidden_modules = ["sphinxcontrib.matlab.filetypes"]
ignore_imports = ["sphinxcontrib.matlab.extension -> sphinxcontrib.matlab.filetypes.**"]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "File types do not import each other"
type = "independence"
modules = ["sphinxcontrib.matlab.filetypes.*"]

[[tool.importlinter.contracts]]
name = "Only the .m parser imports tree-sitter"
type = "forbidden"
source_modules = ["sphinxcontrib.matlab"]
forbidden_modules = ["tree_sitter", "tree_sitter_matlab"]
ignore_imports = [
    "sphinxcontrib.matlab.filetypes.m.parser -> tree_sitter",
    "sphinxcontrib.matlab.filetypes.m.parser -> tree_sitter_matlab"
]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "The project model does not import Sphinx or docutils"
type = "forbidden"
source_modules = [
    "sphinxcontrib.matlab.naming",
    "sphinxcontrib.matlab.package_version",
    "sphinxcontrib.matlab.output_names",
    "sphinxcontrib.matlab.owned_files",
    "sphinxcontrib.matlab.file_text",
    "sphinxcontrib.matlab.container",
    "sphinxcontrib.matlab.model",
    "sphinxcontrib.matlab.filetype",
    "sphinxcontrib.matlab.filetypes",
    "sphinxcontrib.matlab.resolution",
    "sphinxcontrib.matlab.walk",
    "sphinxcontrib.matlab.index",
    "sphinxcontrib.matlab.objects",
    "sphinxcontrib.matlab.page_records",
    "sphinxcontrib.matlab.help_text",
    "sphinxcontrib.matlab.apidoc.pages",
    "sphinxcontrib.matlab.api_check.rules",
    "sphinxcontrib.matlab.quickstart.detect",
    "sphinxcontrib.matlab.quickstart.report"
]
forbidden_modules = ["sphinx", "docutils"]

[[tool.importlinter.contracts]]
name = "No module imports the package root"
type = "forbidden"
source_modules = ["sphinxcontrib.matlab.**"]
forbidden_modules = ["sphinxcontrib.matlab"]
as_packages = false

[[tool.importlinter.contracts]]
name = "filetypes.m: the file type over its parser"
type = "layers"
containers = ["sphinxcontrib.matlab.filetypes.m"]
exhaustive = true
layers = ["file_type", "parser"]

[[tool.importlinter.contracts]]
name = "api_check: the builder over the rules"
type = "layers"
containers = ["sphinxcontrib.matlab.api_check"]
exhaustive = true
layers = ["builder", "rules"]

[[tool.importlinter.contracts]]
name = "apidoc: the command over the page model"
type = "layers"
containers = ["sphinxcontrib.matlab.apidoc"]
exhaustive = true
layers = ["command", "pages"]

[[tool.importlinter.contracts]]
name = "quickstart: the command over its parts"
type = "layers"
containers = ["sphinxcontrib.matlab.quickstart"]
exhaustive = true
layers = ["command", "write | report", "detect"]
```

**Checked.** I ran this with import-linter on a skeleton of the package in which each module holds only the imports section 2 lists: 10 contracts kept. Seven planted violations (an upward import inside a function, one under `TYPE_CHECKING`, `index` importing the `.m` file type, `.mlapp` importing the `.m` parser, `model` importing tree-sitter, `walk` importing Sphinx, `naming` importing the package root) were each reported by the contract meant for them.

**How it starts.** import-linter cannot run in PR 0: until PR 1, `sphinxcontrib.matlab` is a module, and a root must be a package. PR 0 puts the contract above in `pyproject.toml` for review. PR 1 turns the check on in pre-commit and CI, with every layer that does not exist yet in parentheses (import-linter's optional layers; run on a tree with only PR 1's modules: kept). Each PR removes the parentheses of its modules. A contract other than the layers contract cannot name a module that does not exist, so each arrives with the first module it names, and the list of the "project model" contract grows with each pure module. The ticket of each PR says which lines change.

`tests/test_import_directions.py` and the `archi` tox environment of `big-update` are not carried over; this contract and the test of section 4 replace them.

## 6. Package layout

**Option A (recommended): one package `sphinxcontrib/matlab/`.**

```text
sphinxcontrib/matlab/
    __init__.py            __version__, setup() that calls extension.setup
    naming.py  naming.md   one spec beside each module
    ...
    filetypes/m/file_type.py  filetypes/m/parser.py  filetypes/mlapp.py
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

I recommend A. Its cost is the three-line `setup()` in `__init__.py`. B and C lose the `exhaustive` check or analyse other people's packages.

Two details of A. In PR 0 the specs sit in `sphinxcontrib/matlab/` beside the 0.x `matlab.py`: a folder without `__init__.py` does not shadow the module, so 0.x still imports. The specs must stay out of the wheel (decision 14), and the skill folders hold `.md` files that must stay in. So the exclusion covers only the `.md` files directly beside modules, and a test of the built wheel checks both.

## 7. PR sequence

About 400 package lines each. The target is soft; no PR cuts a module. Tests and docs do not count. `extension` and `cli` grow by a few lines of wiring in later PRs; those lines count in the PR that adds them. A scenario "passes" against its snapshot from `big-update-characterize`, amended by the ready issues named in its row of `characterization.md`.

| PR | Modules | Lines | Scenarios it makes pass |
|---|---|---|---|
| 0 | Design only: the agent-skills setup, the glossary, the ADRs, the architecture page, the module specs, the contract of section 5, the test of section 4, the tickets, the Markdown formatter | 0 | none |
| **Foundation** | | | |
| 1 | package root, `naming`, `package_version`; removes the 0.x modules and their tests | 630 | none |
| 2 | `model`, `filetype` | 480 | none |
| 3 | `filetypes.m.parser` | 850 | none |
| 4 | `file_text`, `filetypes.m.file_type` | 530 | none |
| 5 | `walk` | 480 | none |
| 6 | `resolution` | 300 | none |
| 7 | `index` | 420 | none |
| 8 | `reporting`, `config`, `extension` (a first `setup()`) | 450 | CH-CONFIG-01..06 |
| **Core** | | | |
| 9 | `objects` | 300 | none |
| 10 | `page_records` | 380 | none |
| 11 | `domain` | 850 | none |
| 12 | `owned_files`, `output_names` | 310 | none |
| 13 | `html_output` | 730 | none |
| 14 | `help_text`, `embedded` | 650 | none |
| 15 | `documenters` | 550 | CH-HELP-01, 02, 03, 06, 08, 09; CH-FTYPE-07; CH-NAMES-10; CH-REFS-03; CH-ANCHORS-04, 05, 06; CH-FAULT-03, 04 |
| 16 | `class_documenters` | 800 | CH-HELP-04, 05, 07, 11; CH-NAMES-02, 03; CH-ANCHORS-08; CH-REFS-10 |
| 17 | `folder_documenters` | 250 | CH-CLASS-01..11; CH-CLASSIFY-01..06; CH-NSPACE-01..08; CH-NAMES-01, 04, 05, 06, 07, 09, 11, 12; CH-CONFIG-07, 08, 09, 11; CH-FAULT-02, 05..09; CH-REFS-04 |
| 18 | `container`, `filetypes.mlapp` | 200 | CH-FTYPE-01..06; CH-NAMES-08; CH-FAULT-01; CH-REFS-09 |
| 19 | `external` | 230 | CH-REFS-06, 07, 08 |
| 20 | `sidecars` | 480 | CH-SIDECAR-01..07; CH-REFS-01, 02, 05; CH-ANCHORS-01, 02, 03, 07; CH-INCR-01..06 |
| **Tools** | | | |
| 21 | `command`, `apidoc.pages` | 550 | none |
| 22 | `apidoc.command`, `cli` | 390 | CH-APIDOC-01..10 |
| 23 | `api_check.rules` | 380 | none |
| 24 | `api_check.builder` | 450 | CH-APICHECK-01..06; CH-HELP-10; CH-SIDECAR-08; CH-INCR-07; CH-CONFIG-10 |
| 25 | `quickstart.detect` | 480 | none |
| 26 | `quickstart.report`, `quickstart.write` | 470 | none |
| 27 | `quickstart.command` | 600 | CH-QSTART-01..06 |
| 28 | `skills` | 160 | CH-SKILLS-01..06 |

All 136 scenarios are in the table once. The foundation is 4,140 lines, the core 5,730 and the tools 3,480.

Notes on the order.

- **PR 1** also brings the tooling: Python 3.11 and Sphinx 8.0 as the floor, Ruff's numpy convention, pyright in standard mode, import-linter in pre-commit and CI, the 100% gate, and the shared test setup (`NO_COLOR` for tests that compare `sphinx-build` or `scmd` output; `tempfile.tempdir` set to the test's own folder; `.gitignore`'s `build/` anchored as `/build/`, because it hides fixture folders). The 0.x modules go in this PR, and every TEMPORARY ignore of #377 goes with them. It also replaces the 0.x docs with the 1.0 docs skeleton, which builds the architecture page.
- **PR 3** pins tree-sitter and tree-sitter-matlab exactly.
- **PR 8** brings the characterization harness with its first scenarios. The config table gets the rows of the core here; the rows of `apidoc` and of the API check arrive with PR 21 and PR 23.
- **`html_output` (13) comes before the documenters.** Every `objects.inv` snapshot is from an HTML build with stable addresses on, so a documenter PR could not make its scenarios pass without it.
- **PR 17 makes 44 scenarios pass with 250 lines** because most fixtures document a folder with `mat:autofolder`.
- **The tools come last, API check before quickstart and skills,** so they can slip past 1.0.0 (decision 7). If the API check slips, CH-CONFIG-10 goes with it.
- Sphinx's own crash log is outside the rule that a build writes only to its output and doctree folders; CH-REFS-10 keeps it.

## 8. Flags and questions

### Flags

**F1. The foundation is eight PRs, not one.** Decisions 4 and 8 speak of "the foundation PR", which may be as large as it needs. As one PR it is about 4,100 package lines, ten times the target, with eight specs. Nothing in it can be seen end to end before `setup()` exists (PR 8), so nothing forces it to land at once, and each of PRs 1 to 8 is a whole module with its spec and unit tests. If you keep one foundation PR, PRs 1 to 8 become its commits and the map does not change.

**F2. `scmd` needs the file types too, and ADR 0003 names only `setup()`.** I put the list in `extension.file_types()`, which `setup()` and `cli` both call. So adding a file type is one line in that function, not in `setup()` itself. The cost is that `scmd` imports the modules `extension` imports, and with them Sphinx's autodoc, intersphinx, domains and HTML builder: about 0.1 s more on this machine (a process that imports Sphinx's config and jinja2 takes 0.05 s; with those, 0.16 s). E2E-F10 is therefore only partly gone: `config` no longer imports the tools and `apidoc` imports no page code, but `scmd` still loads it. If that 0.1 s matters, the list moves to a module of its own that only `extension` and `cli` may import.

**F3. "One module and one line" has a limit.** It holds for a file type whose objects fit the shapes `FUNCTION`, `CLASS`, `SCRIPT` or `FILE`. A file type with a new shape (a Simulink block diagram) also needs a documenter module in the page layers, a shape in `model` and a second line in `setup()`. Also, `function`, `class` and `script` are core object types that `.m` uses; they are not `.m`'s own. Members, folders and namespaces need them without naming `.m`.

**F4. Three places where "every call goes down" and "no recursion" hold by rule, not by the linter.**

- Sphinx's `Documenter` is a template class: its `generate()` calls methods our classes override. I count that as Sphinx calling in. Between our own modules there is no such template: shared code is a function the higher module calls, and each documenter module defines the directives of its own documenters.
- A folder documenter runs class documenters, which run member documenters. That re-enters Sphinx's `generate()` on another object, at most three deep. It is how class-based autodoc works (decision 26).
- Help text and sidecar docs are reST, so docutils parses them inside the page being parsed, and a directive in them runs our code again. `embedded` refuses a file that is already being rendered, so this is bounded.

**F5. One config table in the core also lists the tools' names.** Decision 22 makes an unknown `matlab_*` name an error everywhere, so every run must know every name. The table holds, for a tool's value, only what can be checked from the value alone. A check that needs the tool's vocabulary (the API check's rule names) stays in the tool. `setup()` connects it, so a build still reports it. `scmd apidoc` does not import the API check, so it no longer reports a wrong rule name; no scenario pins that.

**F6. A new glossary term: object type.** The glossary says to avoid "file kind" and `big-update` called it `Kind`. I use Sphinx's own term and the type name `ObjectType`. If you agree, PR 0 adds the term to `GLOSSARY.md`.

**F7. Seven open issues touch specs, not the map.** CHF-10, 11, 19 and 38 are `needs-triage`; CHF-23, 28 and 31 are `needs-info`. None moves a module or an edge. Each is decided in the spec that holds the behaviour: CHF-23, 28 and 31 (where help text is taken from) in `filetypes.m.parser`; CHF-10 (outputs in signatures) and CHF-38 (member order) in `documenters`; CHF-11 (an `@` folder without a classdef) in `filetypes.m.file_type` and `objects`; CHF-19 (a method and a file with one path reference) in `resolution`, which works on the index and so can detect the collision whatever you decide.

**F8. `1.0-rc` has no auto directive from PR 1 to PR 14.** The package folder replaces `matlab.py` in PR 1, so 0.x stops there. There is no `setup()` until PR 8, hand-written directives come with PR 11 and auto directives with PR 15. Until then the 100% gate rests on unit tests, though decision 17 puts end-to-end coverage first. Each ticket states this as its reason for what it leaves red.

**F9. Seven modules are over the target and stay whole:** `filetypes.m.parser` (850), `domain` (850), `class_documenters` (800), `html_output` (730), `naming` (600), `quickstart.command` (600), `documenters` (550).

**F10. Which PR a scenario lands in is read from its fixture,** from the directives its pages use and the index's description, not from a run. Each ticket confirms its list by running. Some snapshots change with a ready issue: CHF-03 turns the `-D` case of CH-CONFIG-01 into an error, and FT1-R9 turns the crash of CH-REFS-10 into a warning.

**F11. I could not render the diagram here** (no browser on this machine). The syntax is plain flowchart syntax; look at it once on GitHub or in the VS Code preview.

### Questions for you

1. **Layout.** Option A, one `sphinxcontrib/matlab/` package with `setup()` in `__init__.py` calling `extension.setup`?
2. **Foundation.** Eight PRs (F1), or one?
3. **File types for `scmd`.** `extension.file_types()` as the one list (F2)?
4. **Glossary.** Add "object type" (F6)?
5. **The seven open issues (F7).** Do you want to triage them before I write the specs, or should each spec state the issue's recommendation and mark it open?

## Appendix: how the known tangles go

| Item | On `big-update` | Here |
|---|---|---|
| IMP1 | Upward imports hidden inside functions and under `TYPE_CHECKING`; a cycle of five modules | The layers contract counts them. `config` imports no tool; shared names and markers are in layers 1 and 2; the domain is below everything that renders. |
| FT1-R1 | Whether `.mlapp` exists depends on what was imported first | The list is an argument. A test passes its own. |
| FT1-R2 | The registry keeps the function it got at import, so a test's patch is never reached | No registry. A test passes a `FileType` of its own. |
| FT1-R3 | A file type in one registry and not the other stops the build | A file type is one object; every call to it is guarded. |
| FT1-R4 | Tests spell out the file types and object types | Tests take them from the `FileTypes` they pass. |
| FT1-R5 | Registration checks only the extension | `FileTypes` refuses clashes of extensions, object types, roles and directives when `setup()` runs. |
| FT1-R6 | Role names and plurals typed in outside `Kind` | Every word is a field of `ObjectType`; documenters, API pages and reports read it. |
| FT1-R7 | An object class must have members the docs do not name | A file type returns one of four dataclass shapes. Nothing is subclassed. |
| FT1-R8 | A new file type gets `.m` naming; a directive takes any file | `FileType.name` names the file. A directive checks the classification. |
| FT1-R9 | `mat:autoclass` of a function crashes | A documenter accepts only its shape; another shape is a warning. |
| FT1-R10 | `thing.m` hides `thing.mlapp` in a folder listing | Files and members are keyed by path reference. |
| FT1-R11 | Auto-link knows only the roles `class` and `func` | The role comes from the `ObjectType`. |
| G4-u | The lookup order written three times, with different results | One `resolution`; naming rules only in `naming`. |
| E2E-F10 | `scmd apidoc` imports the API check through `mat_config` | `config` imports no tool. See F2 for what is left. |
| CT1 | String-keyed dicts and tuples at module boundaries | Named dataclasses, defined in the lowest module that needs them. |
| Private names | `_x` names imported across modules | What another module uses is public and has a spec section. No name starting with `_` is imported. |
