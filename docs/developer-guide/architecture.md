# Architecture

sphinxcontrib-matlabdomain documents a MATLAB project with Sphinx. It reads the project's files, names each object, writes its description into a page and links the pages. It also ships the `matlab-api-check` builder and `scmd`, with the commands `apidoc`, `quickstart` and `skills`.

This page shows how the package's modules fit together: what a build does, which module may import which, how a file type plugs in, and which checks hold these rules. The spec beside each module, `sphinxcontrib/matlab/<module>.md`, is the authority for its interface. "Module" and "package" mean Python ones; MATLAB things keep their `GLOSSARY.md` names. The ADRs in `.agents/adr/` give the reasons for the hard decisions.

Where a change usually goes:

- **How a kind of file is read, classified, named or parsed:** its file type, in `filetypes/`.
- **A new kind of file:** a new file type; see "Adding a file type".
- **What a page shows for an object:** the documenters (`documenters`, `class_documenters`, `folder_documenters`) and the domain `mat` (`domain`).
- **A config value:** the `matlab_*` table in `config`, or a file type's own `settings`.
- **A naming rule:** `naming`. **The lookup order of a name:** `resolution`.
- **A `scmd` command:** `cli`, `command` and the command's own package (layers 14 to 17).

Then read the spec of that module, and the rules under "Layers" for what it may import.

## What a build does

`setup()` registers the package once. Then a build handles the project's files in two stages, the index stage and the parse stage, and the pages use what they give:

1. **Setup.** Sphinx calls the package root's `setup(app)`, which calls `extension.setup`. That passes the shipped file types (`file_type_list.file_types()`) and page parts (`extension.pages()`) to `extension.setup_with`. `setup_with` registers the config table, the domain `mat`, every directive and the builder, and connects every callback. Nothing is registered later.
2. **The index stage** runs once, at `builder-inited`. `domain.index_stage` calls `index.build`, which walks the project. Each file's file type classifies the file (`classify`) and names it (`name`) without parsing it. An unchanged file keeps its classification. The result is the `ProjectIndex`.
3. **The parse stage** runs while Sphinx reads pages. A documenter asks `objects.ObjectStore` for a file's object, and the store asks the file type to parse the file (`parse`) on that first request. The store keeps the object for the rest of the build, in this process only, so a file is parsed at most once.
4. **The pages.** An auto directive such as `mat:autofunction` (`documenters`) finds its object through `domain.of(env)`, writes the reST a person would write by hand, and parses it once into the page. Around the reading, `domain.outdated` names the pages to read again, at `env-get-outdated`, and `domain.updated` reports the duplicate and parse-stage warnings, at `env-updated`.

### One file, from the walk to its page

Take the function file `+pkg/area.m`, and a page that holds `.. mat:autofunction:: pkg.area`.

1. **It is classified.** `walk` finds the file. The `.m` file type looks for the first line of code; it starts with `function`, so the object type is `function`.
2. **It is named.** `+pkg` is a namespace folder, so the MATLAB name is `pkg.area`. The path reference, which identifies the file, is `+pkg/area.m`. The index stage ends here, and the file is not parsed yet.
3. **It is parsed.** Sphinx reads the page. The documenter looks `pkg.area` up in the index, finds the file and asks `objects` for its object. Now the file type parses the file. The object is kept for the rest of this build, and not for the next one.
4. **It is described.** The documenter writes a `mat:function` directive with the help text as its content, and `embedded` parses that into the page. The page records note which page describes the file.
5. **It is linked.** A role on another page, such as ``:mat:func:`pkg.area` ``, finds the description in the page records. An HTML build also writes the stable address `mat/name/pkg.area`.

In the next build an unchanged `area.m` keeps its classification. If it was edited, `domain` has Sphinx read the page again, and the file is parsed again.

### The steps of a build

Each step names the Sphinx event and what the package does at it, in the order it runs; "What Sphinx calls" below lists every module connected to an event.

1. **`setup()`.** `extension.setup_with(app, file_types, pages)` checks the parts, then registers and connects everything (see "File types" for the checks).
2. **`config-inited`.** `config` refuses unknown and removed `matlab_*` names and checks the values every build uses. Then `sidecars` adds the sidecar docs below the Sphinx source folder to `exclude_patterns`, and `class_documenters` checks `matlab_inherited_members` against `autodoc_default_options`. This must happen here: Sphinx compares the stored config with the new one before `builder-inited`, so a later change would make every build read every page.
3. **`builder-inited`.** `config` checks the builder's values: a bad one is an error when this builder uses it, a `mat.config` warning when not. Then `domain.index_stage` runs the index stage, reports its warnings, stores the new index and makes a new `ObjectStore`. Then `html_output` checks the paths it writes, and `api_check.builder` checks its own values.
4. **`env-get-outdated`.** `domain.outdated` names the pages to read again. A page is read again if it rendered a project file that changed or cannot be read. A page that looked a name up is also read again when a file, folder or sidecar doc was added or removed, or a file changed its object type. A page with only roles is written again, not read again. `html_output` remembers what it compares after reading.
5. **Reading.** A documenter notes in the `PageRecords` each project file it rendered, with its stamp and parse-stage warnings. A `-j` worker has its own `ObjectStore`; its `PageRecords` come back through `merge_domaindata`.
6. **`env-updated`**, in the main process. `domain.updated` reconciles the page records and reports `mat.duplicate` and the parse-stage warnings, each once per file, in every build.
7. **Writing and `build-finished`.** Roles resolve against the page records, and `external` against other projects. `html_output` writes the stable address files and the inventory; `api_check.builder` sets the exit status.

The characterization suite in `tests/characterization/` runs these mechanisms end to end, one scenario for each thing a user sees.

### What is kept between builds

What the domain keeps is `env.domaindata["mat"]`, pickled with Sphinx's environment. It holds the `ProjectIndex` and the `PageRecords`, and nothing else. The index holds an object type by its name, never as an `ObjectType`; no parsed object, node or callable is stored. So the stored data loads whatever the file types are. Sphinx purges a page's records before it reads the page again.

Everything else is made again in every build:

- The parsed objects (`ObjectStore`), the `Changes` of the index stage and the name table live on the domain instance, for one build in one process. They are never stored, and never merged from `-j` workers.
- Every name: `name` is called for every classified file in every build. It reads no file.

A file keeps its classification, and is not read for it again, while all of these are unchanged:

- its stamp: the modification time in nanoseconds, and the size;
- the names of the other files in its folder with the same stem, such as `area.mexa64` beside `area.m`;
- its read settings (`ReadSettings`): the encoding, the MATLAB version and the file type's own settings.

A file that could not be read is always read again.

`domain.DATA_VERSION` is the domain's `data_version`. It rises by one with every change to a stored class. Sphinx then discards the old environment and reads every page. A test fails when the fields of the stored classes change and the number does not.

Sphinx saves the environment only in a build that reads a page or writes one again. A build that does neither keeps the index of the last saved build, so a file that changed since then is classified again in every build until one is saved. The pages are the same either way: the comparison with the older index only finds more changes.

### Where a warning goes

Every `mat.*` warning goes through `reporting` to Sphinx's logger. A module that does not import Sphinx returns its warnings as data (`model.ProjectWarning`), and a module above it gives them to `reporting`.

The table shows where the warnings about the project, its pages and the config are reported. Each is reported once at that point, also with `-j`. `html_output`, `api_check.builder` and the `scmd` commands report their own.

| A warning from                                               | Is kept in                                | Is reported                                                         |
| ------------------------------------------------------------ | ----------------------------------------- | ------------------------------------------------------------------- |
| the walk, the naming                                         | nothing; it is found again in every build | at `builder-inited`, in every build                                 |
| `classify`                                                   | the file's record                         | at `builder-inited`, in every build                                 |
| `parse`                                                      | the page records, by file                 | at `env-updated`, once per file, in every build                     |
| a page (an argument that finds nothing, a wrong object type) | nothing                                   | where it happens, with page and line; Sphinx replays a worker's log |
| the page records (`mat.duplicate`)                           | nothing; it is found again in every build | at `env-updated`, in every build                                    |
| the config                                                   | nothing                                   | at `config-inited` and `builder-inited`                             |

## Layers

The modules form 17 layers. They are numbered from the bottom: layer 1 is `naming` and `package_version`, layer 17 is `cli` and `extension`. The layers contract in `pyproject.toml` lists them top first, one layer per line, with the modules of one layer separated by `|`.

From top to bottom they fall into five groups:

- **Layers 14 to 17, the tools and the entry points:** the `scmd` commands, the API check, and `setup()` in `extension`.
- **Layers 10 to 13, the pages:** the auto directives, sidecar docs, links to other projects and the extra HTML files.
- **Layers 8 and 9, the domain:** the Sphinx domain `mat`, with the page records, help text and config it and the pages use.
- **Layers 5 to 7, the project:** the file types, the walk, the index and the parsed objects.
- **Layers 1 to 4, the base:** naming rules, file helpers, the data classes and the file-type contract.

Three rules hold for every layer.

- **Imports go down.** A module imports only modules in lower layers, never one in its own layer. Every import counts, also one inside a function or under `if TYPE_CHECKING:`. A type that a lower module needs moves down to a layer both sides can import; it is not imported upward. import-linter checks this rule against the layers contract (see "The import contract" below).
- **Calls go down.** A function calls its own module, the modules it imports, and the parts `setup()` gave its module. Those parts lie lower too: `index` and `objects` call the file types (layer 5), and `folder_documenters` calls the documenters (layers 11 and 12). A file type never calls back. A part is called only through a contract defined at or below its caller, never looked up in a registry.
- **Sphinx comes in through `setup()` only.** Sphinx and docutils call the package only through what `setup()` gave them: event callbacks, the domain, directives, roles, a post-transform and the builder. The lowest module that can hold each one defines it, and only `extension.setup_with()` connects it. One exception: while `embedded` parses help text or a sidecar doc, it lends Sphinx its own `env.relfn2path`, so that `include` and `literalinclude` find a path relative to the file the text is in; it puts Sphinx's back when the parse ends (`embedded.md`).

Code does not recurse: loops use an explicit stack, `os.walk` with pruning, or the tree-sitter cursor and query API. Four things hold these rules by convention, because the linter cannot see them:

- A part that `setup()` passed in is called only through the methods of its contract. The linter sees that the caller imports the contract, not the part.
- Sphinx's `Documenter` is a template class: its `generate()` calls the methods our documenters override. That counts as Sphinx calling in. Between the package's own modules there is no such template: shared code is a function that the higher module calls.
- A folder documenter runs class documenters, which run member documenters. Each enters Sphinx's `generate()` again on another object, at most three deep. That is how class-based autodoc works.
- Help text and sidecar docs are reST, so docutils parses them inside the page being parsed, and a directive in them runs the package again. `embedded` refuses a file that is already being rendered, so this ends.

**Parts are passed in, never stored.** A module that needs parts has one function that takes them: `domain.domain_class(file_types)`, `config.checks(file_types)`, `sidecars.exclusion(file_types)`, `folder_documenters.directives(documenters)`. `setup_with()` calls each once. A callback reaches the file types, the index and the parsed objects through `domain.of(env)`, never through a module-level variable. The `config-inited` callbacks run before a domain instance exists; they get the file types from `setup_with()`.

| Layer | Modules                                                 | What the layer is                                                                                                                     |
| ----- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 17    | `cli`, `extension`                                      | `scmd`; `setup()`.                                                                                                                    |
| 16    | `quickstart`                                            | The quickstart tool.                                                                                                                  |
| 15    | `api_check`, `apidoc`, `skills`                         | Tools.                                                                                                                                |
| 14    | `command`                                               | What the `scmd` commands share.                                                                                                       |
| 13    | `folder_documenters`, `external`, `html_output`         | Folder and namespace pages; other projects; what an HTML build writes besides pages.                                                  |
| 12    | `class_documenters`, `filetype_pages`                   | Auto directives for classes and their members. A file type's own page module, in `filetype_pages`.                                    |
| 11    | `documenters`, `sidecars`                               | Auto directives for files (functions, scripts, plain files) and the page part of the contract; sidecar docs.                          |
| 10    | `embedded`                                              | Project text rendered into a page.                                                                                                    |
| 9     | `domain`                                                | The Sphinx domain `mat`.                                                                                                              |
| 8     | `page_records`, `help_text`, `config`                   | What the pages hold; help text as reST; the `matlab_*` table.                                                                         |
| 7     | `objects`                                               | The parse stage: a file's parsed object, on first request.                                                                            |
| 6     | `index`, `file_type_list`                               | The index stage: every file classified and named, without parsing. The list of the file types the package ships.                      |
| 5     | `filetypes`, `resolution`, `reporting`, `walk`          | The file types (`.m`, `.mlapp`); the lookup order; the one place that gives a warning to Sphinx; the walk over the project.           |
| 4     | `filetype`                                              | The project part of the file-type contract.                                                                                           |
| 3     | `model`                                                 | The data that crosses module boundaries: object types, warnings, parsed objects.                                                      |
| 2     | `output_names`, `owned_files`, `file_text`, `container` | Small helpers about files: names of files the package writes, files it owns, reading a project file as text, reading a zip container. |
| 1     | `naming`, `package_version`                             | Every naming rule; the package's version. Standard library only.                                                                      |

**The project model runs without Sphinx.** Layers 1 to 7, except `reporting`, do not import Sphinx or docutils. Nor do `page_records`, `help_text`, `apidoc.pages`, `api_check.rules`, `quickstart.detect` and `quickstart.report`. So the `scmd` tools can index and parse a project without a Sphinx application.

**The core and the tools.** The core, the file types, their page modules and their list `file_type_list` are layers 1 to 13, and the tools sit above them, so none of these can import a tool. The core is those layers without the file types, their page modules and `file_type_list` (the glossary's **Core**). `extension` gives Sphinx the core and the API check's builder; `cli` gives `scmd` its commands; neither imports the other. `config` imports no tool, though its table lists the tools' `matlab_*` names too, so every run must know every name.

**The package root.** `sphinxcontrib/matlab/__init__.py` holds `__version__` and a `setup(app)` that imports `extension` only when Sphinx calls it. So importing a low module loads only the version lookup.

### What Sphinx calls

| Sphinx calls                                                                             | Defined in                                                                     |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `setup(app)`                                                                             | the package root, then `extension`                                             |
| `config-inited`                                                                          | `config`, then `sidecars`, then `class_documenters`                            |
| `builder-inited`                                                                         | `config`, `domain`, `html_output`, `api_check.builder` (in this order)         |
| `env-get-outdated`                                                                       | `domain`, `html_output`                                                        |
| `env-updated`, `warn-missing-reference`, the domain's methods (`process_doc` among them) | `domain`                                                                       |
| directives and roles                                                                     | `domain`, `documenters`, `sidecars`, `class_documenters`, `folder_documenters` |
| `missing-reference`, a post-transform                                                    | `external`                                                                     |
| `doctree-read`                                                                           | `sidecars` (the heading slugs of Markdown sidecar docs)                        |
| `env-get-updated`, `html-page-context`, `html-collect-pages`                             | `html_output`                                                                  |
| `build-finished`                                                                         | `html_output`, `api_check.builder`                                             |
| the builder `matlab-api-check`                                                           | `api_check.builder`                                                            |
| the callbacks of a file type's page part                                                 | its page module                                                                |

## File types

Every file type, `.m` included, plugs in through one contract, and the core never names one. `file_type_list.file_types()` lists the project parts as one `FileTypes` value, `extension.pages()` lists the page parts, and `setup()` passes both in. There is no registry, and importing a file type's module registers nothing.

**The project part** subclasses `filetype.FileType` (layer 4). It reads files and imports no Sphinx, so `scmd` uses it too. It declares:

- `extensions`: the file names it takes, such as `(".slx", ".mdl")`;
- `object_types`: every object type its files and their members can have;
- `member_separator`: what comes between a file's name and a member, `.` for `.m`;
- `settings`: its own config values, whose names start with `matlab_`.

It implements three methods. `classify` reads as little as it must and gives the object type. `name` gives the MATLAB name and reads no file. `parse` gives the object with its members. A project part keeps no state between calls, imports only layers 1 to 4 and its own parser library, and imports no other file type.

**The page part** is needed when a file type's objects are of a class the core does not render. It is a `Pages` value (`documenters`): the documenters, and the callbacks Sphinx must call for these objects. The core's own documenters come the same way, as `documenters.PAGES` and `class_documenters.PAGES`. A page module is `filetype_pages/<file type>.py`, in layer 12. It imports its own file type and the core up to layer 11, and no other file type or page module; the Imports line of its spec says so, and check 4 of the diagram test holds it.

**The guard.** The core calls a file type only through the three functions `filetype.classify_file`, `name_file` and `parse_file`. Each returns the method's result after checking it, or a `Failed` that holds one `mat.parse_error`; none raises an `Exception`. So a broken file type or a bad file does not stop the build:

- A file that cannot be read, or an exception or wrong value from `classify` or `name`, gives one `mat.parse_error`, and the file has no classification. Folder listings and API pages leave it out.
- An exception in `parse`, or a result that breaks the contract (`filetype.md` lists the checks), gives one `mat.parse_error`, and the object is documented without content.

**What the core derives** from the parts:

- which files the walk takes, and how a path reference splits;
- the config table;
- the directive `mat:<name>` and role `:mat:<role>:` of each object type, and the auto directives (`mat:auto<name>` unless a documenter declares its own);
- the documenter a folder listing uses;
- the words of API pages, the API check and the quickstart report.

**Parts that do not fit are refused before the build starts**, so a file type cannot be half there. The refusals come in two places:

- `FileTypes(...)` raises `FileTypeError` where the set of file types is built, before `setup_with` gets it, for what the project parts alone show. For example: an extension given twice, two different object types of one name, a setting not starting with `matlab_` or declared twice, a bad member separator. `filetype.md` lists them all.
- `setup_with` raises `sphinx.errors.ExtensionError` for what needs the page parts or the domain's own names, before it registers anything. For example: two documenters for one object class, an object type whose object class no documenter renders, an object type or role that takes a name the domain already has, a setting the package's own table already has. `extension.md`, "The checks of the parts", lists them all.

### Adding a file type

Adding a file type is its own modules and one line in a list. No other module changes:

1. Write its project part as its own module or package in `filetypes/`.
2. Add one entry to `file_type_list.file_types()`.
3. When no documenter renders its object class, it also needs a page part: write it in `filetype_pages/<file type>.py`, and add one line to `extension.pages()`. The page part also carries the callbacks the file type needs.
4. The first page module also turns on its package in `pyproject.toml`: the layer `(filetype_pages)` loses its parentheses, and the package joins "The commands import no page code". import-linter refuses a package that does not exist, so both wait for the first page module.

Its directives and roles, `mat:<name>`, `:mat:<role>:` and `mat:auto<name>`, come from its object types and its documenters; no line names them.

The proof is `tests/toy_file_type.py` and `tests/toy_pages.py`: a made-up file type unlike `.m`, with two extensions, an object class of its own with members, the separator `/`, a setting, and a page part with two documenters, a directive of its own and a `source-read` callback. The tests build it through `setup_with()` and `scmd`, from outside the package.

### Ready for Simulink

Simulink is not in 1.0, but the contract is ready for it. A Simulink file type written for an earlier version changed 16 modules outside its own package. Each thing it needed has a place in a file type here:

| What Simulink needs                                                           | Where it goes                                                                                       |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `.slx` and `.mdl`, whose layout is told from the content                      | one file type with `extensions = (".slx", ".mdl")` and its own readers                              |
| a model, a library, a subsystem file; a block of a library                    | object types and object classes of its own                                                          |
| a file that is no Simulink file (a Git LFS pointer)                           | `Classified` without an object type, with one warning                                               |
| its own naming rule                                                           | `name`, with `Placement` and the warnings of `FileName`                                             |
| library blocks as objects: `lib.slx/Group/Gain`, and by name `lib/Group/Gain` | members; `member_separator = "/"`; the block path is the member key                                 |
| block names with dots, spaces and line breaks                                 | a key is one line; `output_names` and the anchor take a parsed reference and escape every character |
| `mat:autofunction:: same` finds `same.m` beside `same.slx`                    | `Context.accepts`                                                                                   |
| documenters with their own options, and a directive class of its own          | its page part                                                                                       |
| a folder listing that shows models                                            | `folder_documenters` takes the documenters from `setup()`                                           |
| settings of its own                                                           | `settings`                                                                                          |
| a file written at `build-finished`; a `missing-reference` rule for its names  | `Pages.callbacks`                                                                                   |
| a documentation file beside the model                                         | a sidecar doc with the file's stem, rendered with `sidecars.render`                                 |
| its warnings once per file, also with `-j`                                    | `page_records.note_rendered` takes any project file                                                 |
| the API check counts its files as not checked                                 | an object class without rules is counted so                                                         |
| sections of API pages, nouns of the quickstart report                         | `ObjectType`                                                                                        |
| a guarded zip reader                                                          | `container`, or a reader of its own                                                                 |

What the contract does not carry: steps of the quickstart for a file type, and API-check rules for an object class of its own. The MATLAB code parser stays in the `.m` file type; if a live script (`.mlx`) or the code of an app needs it, it moves to the core then.

## When a rule is broken

Two tools check the import rules: import-linter, with every contract listed under "The import contract", and `tests/test_architecture.py`, with the four checks listed under "The diagram". The four conventions under "Layers" are held by review. A broken rule that a machine can see fails in one of these places:

| What is broken                                                                          | What fails                                                                                        | Where                                                    |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| an import goes up or sideways, or breaks another contract                               | import-linter                                                                                     | the `lint-imports` hook, in pre-commit and CI            |
| the diagram and the layers contract disagree; a module imports outside its Imports line | `tests/test_architecture.py`                                                                      | the test suite                                           |
| file types that cannot work together                                                    | `FileTypes(...)` raises `FileTypeError`                                                           | where the set is built; `cli` prints it and exits with 2 |
| a half-added file type, or a name the domain already has                                | `setup_with` raises `sphinx.errors.ExtensionError`, its message starting `sphinxcontrib.matlab: ` | at setup, before anything is registered                  |
| a file type raises or returns a wrong value while the build runs                        | the guard returns `Failed`, with one `mat.parse_error`                                            | the build goes on                                        |

The guard's `mat.parse_error` tells reading from parsing:

- an `OSError` gives `<reference> cannot be read (<strerror>); ...`; at the index stage it also marks the file unreadable, so it is read again in the next build;
- any other exception gives `<reference> cannot be parsed (<ExceptionType>: <message>); ...`;
- a wrong value gives `<reference> cannot be parsed (<what was wrong>); ...`, naming the method and what it returned.

After the index stage the text ends `it is left out of folder listings and API pages.`, after the parse stage `it is documented without content.`

## The diagram

One row per layer, top to bottom as in the contract. A module may import any module in a row below it, and none in its own row or above. Dashed arrows are calls to parts that `setup()` passed in. Two settings make mermaid draw each layer as a row: `"layout": "dagre"` in the first line, and `direction TB` in every layer box. Without them, mermaid's default layout draws some layers as columns. They are an `%%{init}%%` line and not a `---` block, because MyST reads a `---` block as the options of the directive.

```mermaid
%%{init: {"layout": "dagre", "flowchart": {"nodeSpacing": 20, "rankSpacing": 40}}}%%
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
        filetype_pages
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

GitHub renders the `mermaid` block as it is, and the docs build renders it with `sphinxcontrib-mermaid` and `myst-parser`.

**The test checks the diagram; it does not generate it.** `tests/test_architecture.py` reads the layers contract in `pyproject.toml` and this diagram, and asserts:

1. the rows of the diagram have unique ids, and top to bottom hold the modules of the contract's layers; each row says `direction TB`, and the first line sets the `dagre` layout;
2. the row arrows link each row to the next one and nothing else;
3. an outside caller points only to `cli` or `extension`, and a dashed arrow goes from a higher row to a lower one;
4. each module imports only the package modules that the Imports line of its spec lists; import-linter's own graph gives its direct imports.

On failure it prints the rows to paste.

## The import contract

The contract is `[tool.importlinter]` in `pyproject.toml`, rooted at `sphinxcontrib.matlab`. import-linter runs it as the `lint-imports` hook in pre-commit and CI; `uv run lint-imports` runs it alone.

The layers contract, "Layers: a module imports only from the layers below it", uses `containers` and `exhaustive`, so a module in no layer fails, and it has no `ignored_imports`. A layer in parentheses is optional: no module of it exists. Only `(filetype_pages)` is, because no page module ships; the first page module removes its parentheses.

Seven other contracts state these rules:

- Only the list of file types names a file type. The one other module that may is a file type's page module, which imports its own; import-linter cannot tell which file type is its own, so check 4 of `tests/test_architecture.py` holds that. 1.0 ships no page module, so that exception matches nothing yet and does not count as unused.
- File types do not import each other.
- Only the `.m` parser imports tree-sitter (`filetypes.m.parser`).
- The project model does not import Sphinx or docutils: the modules listed under "The project model runs without Sphinx", such as `filetype`, `index`, `walk` and `model`.
- The commands import no page code: `cli`, `command`, `apidoc`, `quickstart` and `skills` import none of `extension`, `domain`, `embedded`, the documenters, `sidecars`, `external`, `html_output` and `api_check.builder`.
- Only `quickstart.write` runs other programs.
- No module imports the package root.

Four more set the order inside the packages `apidoc`, `api_check`, `quickstart` and `filetypes.m`.

## Package layout

The code is one package, `sphinxcontrib/matlab/`, so import-linter analyses only this package: with the namespace `sphinxcontrib` as its root, it would analyse other distributions too and could not check that every module is in a layer. Its `__init__.py` holds `setup()`, which imports `extension` only when Sphinx calls it; the extension's name stays `sphinxcontrib.matlab`. The specs are for maintainers and stay out of the wheel, and the skill folders' `.md` files are for users and go in; `tests/test_wheel.py` checks both.

Each module `x.py` has a spec `x.md` beside it, for a maintainer who knows Sphinx and Python but not the module. A spec has six sections, in this order: purpose; layer and allowed imports, whose `- Imports:` line the diagram test reads; public interface; invariants; errors and warnings; the scenarios of the characterization suite that cover it. What has a spec section is public; a helper starts with `_` and has none. Big files are fine: what matters is how modules connect, and splitting a file is not a goal.

A tool writes only where the user pointed it. A build writes only to its output and doctree folders; `scmd apidoc` and `scmd quickstart` are commands that write into the project.
