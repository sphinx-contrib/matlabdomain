# Architecture

sphinxcontrib-matlabdomain documents a MATLAB project with Sphinx. It reads the project's files, names each object, writes its description into a page and links the pages. It also ships the `matlab-api-check` builder and `scmd`, with the commands `apidoc`, `quickstart`, `skills` and `unlisted-folders`.

The spec beside each module, `sphinxcontrib/matlab/<module>.md`, is the authority for its interface. "Module" and "package" mean Python ones; MATLAB things keep their `GLOSSARY.md` names. The ADRs in `.agents/adr/` give the reasons for the hard decisions.

## What a build does

A build handles the project's files in two stages.

- **The index stage** runs once, at `builder-inited`. It walks the project, and each file's file type classifies and names the file; an unchanged file keeps its classification. The class file of a class folder with method files is parsed here too: only its code says whether a property has the name of a method file. The result is the `ProjectIndex`.
- **The parse stage** runs while Sphinx reads pages. A documenter, or a directive that describes a member by hand, asks `objects` for a file's object, and the file type parses the file on that first request. The object is kept for the rest of the build, in this process only.

### One file, from the walk to its page

Take the function file `+pkg/area.m`, and a page that holds `.. mat:autofunction:: pkg.area`.

1. **It is classified.** `walk` finds the file. The `.m` file type looks for the first line of code; it starts with `function`, and no code follows the function, so the object type is `function`.
2. **It is named.** `+pkg` is a namespace folder, so the MATLAB name is `pkg.area`. The path reference, which identifies the file, is `/+pkg/area.m`. The index stage ends here, and the file is not parsed yet.
3. **It is parsed.** Sphinx reads the page. The documenter looks `pkg.area` up in the index, finds the file and asks `objects` for its object. Now the file type parses the file. The object is kept for the rest of this build, and not for the next one.
4. **It is described.** The documenter writes a `mat:function` directive with the help text as its content, and `embedded` parses that into the page. The page records note which page describes the file.
5. **It is linked.** A role on another page, such as ``:mat:func:`pkg.area` ``, finds the description in the page records. An HTML build also writes the stable address `mat/name/pkg.area`.

In the next build an unchanged `area.m` keeps its classification. If it was edited, `domain` has Sphinx read the page again, and the file is parsed again.

### The steps of a build

1. **`setup()`.** `extension.setup_with(app, file_types, pages)` registers and connects everything.
2. **`config-inited`.** `config` refuses unknown and removed `matlab_*` names and checks the values every build uses. Then `sidecars` adds the sidecar docs below the Sphinx source directory to `exclude_patterns`. It must happen here: Sphinx compares the stored config with the new one before `builder-inited`, so a later change would make every build read every page.
3. **`builder-inited`.** `config` checks the builder's values: a bad one is an error when this builder uses it, a `mat.config` warning when not. `domain` runs the index stage and makes a new `ObjectStore`.
4. **`env-get-outdated`.** `domain` names the pages to read again. A page is read again if it rendered a project file that changed or cannot be read, or describes a member of that file by hand. A page that looked a name up is also read again when a file, folder or sidecar doc was added or removed, or a file changed its object type. A page with only roles is written again, not read again.
5. **Reading.** A documenter notes in the `PageRecords` each project file it rendered, with its stamp and parse-stage warnings. A `-j` worker has its own `ObjectStore`; its `PageRecords` come back through `merge_domaindata`.
6. **`env-updated`**, in the main process. `domain` reconciles the page records and reports `mat.duplicate` and the parse-stage warnings, each once per file, in every build.
7. **Writing and `build-finished`.** Roles resolve against the page records, and `external` against other projects. `html_output` writes the stable address files and the inventory; `api_check.builder` sets the exit status.

These mechanisms are `big-update`'s, which pass the characterization suite; the specs name what differs.

### What is kept between builds

`env.domaindata["mat"]` holds the `ProjectIndex` and the `PageRecords`, and `DATA_VERSION` guards both. No parsed object is kept, so the stored data loads whatever the file types are. Sphinx purges a page's records before it reads the page again.

A file keeps its classification, and is not read for it again, while these are unchanged:

- its stamp: the modification time in nanoseconds, and the size;
- the names of the other files in its folder with the same stem, such as `area.mexa64` beside `area.m`;
- its read settings: the encoding, the MATLAB version and the file type's own settings.

A file that could not be read is always read again.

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

The modules form 17 layers. From top to bottom they fall into five groups:

- **Layers 14 to 17, the tools and the entry points:** the `scmd` commands, the API check, and `setup()` in `extension`.
- **Layers 10 to 13, the pages:** the auto directives, sidecar docs, links to other projects and the extra HTML files.
- **Layers 8 and 9, the domain:** the Sphinx domain `mat`, with the page records, help text and config it and the pages use.
- **Layers 5 to 7, the project:** the file types, the walk, the index and the parsed objects.
- **Layers 1 to 4, the base:** naming rules, file helpers, the data classes and the file-type contract.

Three rules hold for every layer.

- **Imports go down.** A module imports only modules in lower layers, never one in its own layer. Imports inside functions and under `TYPE_CHECKING` count. import-linter checks this rule against the layers contract in `pyproject.toml` (see "The import contract" below).
- **Calls go down.** A function calls its own module, the modules it imports, and the parts `setup()` gave its module. Those parts lie lower too: `index` and `objects` call the file types (layer 5), and `folder_documenters` calls the documenters (layers 11 and 12). A part is called only through a contract defined at or below its caller, never looked up in a registry.
- **Sphinx comes in through `setup()` only.** Sphinx and docutils call the package only through what `setup()` gave them: event callbacks, the domain, directives, roles, a post-transform and the builder. The lowest module that can hold each one defines it, and only `extension.setup_with()` connects it.

Code does not recurse: loops use an explicit stack, `os.walk` with pruning, or the tree-sitter cursor and query API. Re-entry through Sphinx and docutils is bounded (flag F4 of the [module-map notes](https://github.com/sphinx-contrib/matlabdomain/blob/1.0-rc/.scratch/big-update-try-2/module-map-notes.md)).

**Parts are passed in, never stored.** A module that needs parts has one function that takes them: `domain.domain_class(file_types)`, `config.checks(file_types)`, `sidecars.exclusion(file_types)`, `folder_documenters.directives(documenters)`. `setup_with()` calls each once. A callback reaches the file types, the index and the parsed objects through `domain.of(env)`, never through a module-level variable. The `config-inited` callbacks run before a domain instance exists; they get the file types from `setup_with()`.

| Layer | Modules                                                 | What the layer is                                                                                                                               |
| ----- | ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 17    | `cli`, `extension`                                      | `scmd`; `setup()`.                                                                                                                              |
| 16    | `quickstart`                                            | The quickstart tool.                                                                                                                            |
| 15    | `api_check`, `apidoc`, `skills`, `unlisted_folders`     | Tools.                                                                                                                                          |
| 14    | `command`                                               | What the `scmd` commands share.                                                                                                                 |
| 13    | `folder_documenters`, `external`, `html_output`         | Folder and namespace pages; other projects; what an HTML build writes besides pages.                                                            |
| 12    | `class_documenters`, `filetype_pages`                   | Auto directives for classes and their members. A file type's own page module, in `filetype_pages`.                                              |
| 11    | `documenters`, `sidecars`                               | Auto directives for files (functions, scripts, plain files) and the page part of the contract; sidecar docs.                                    |
| 10    | `embedded`                                              | Project text rendered into a page.                                                                                                              |
| 9     | `domain`                                                | The Sphinx domain `mat`.                                                                                                                        |
| 8     | `page_records`, `help_text`, `config`                   | What the pages hold; help text as reST; the `matlab_*` table.                                                                                   |
| 7     | `objects`                                               | The parse stage: a file's parsed object, on first request.                                                                                      |
| 6     | `index`, `file_type_list`                               | The index stage: every file classified and named, and the class files beside method files parsed. The list of the file types the package ships. |
| 5     | `filetypes`, `resolution`, `reporting`, `walk`          | The file types (`.m`, `.mlapp`); the lookup order; the one place that gives a warning to Sphinx; the walk over the project.                     |
| 4     | `filetype`                                              | The project part of the file-type contract.                                                                                                     |
| 3     | `model`                                                 | The data that crosses module boundaries: object types, warnings, parsed objects.                                                                |
| 2     | `output_names`, `owned_files`, `file_text`, `container` | Small helpers about files: names of files the package writes, files it owns, reading a project file as text, reading a zip container.           |
| 1     | `naming`, `package_version`                             | Every naming rule; the package's version. Standard library only.                                                                                |

**The project model runs without Sphinx.** Layers 1 to 7, except `reporting`, do not import Sphinx or docutils. Nor do `page_records`, `help_text`, `apidoc.pages`, `api_check.rules`, `quickstart.detect` and `quickstart.report`. So the `scmd` tools can index and parse a project without a Sphinx application.

**The core and the tools.** The core, the file types, their page modules and their list `file_type_list` are layers 1 to 13, and the tools sit above them, so neither can import a tool. The core is those layers without the file types, their page modules and `file_type_list` (the glossary's **Core**). `extension` gives Sphinx the core and the API check's builder; `cli` gives `scmd` its commands; neither imports the other. `config` imports no tool, though its table lists the tools' `matlab_*` names too, so every run must know every name.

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

Every file type, `.m` included, plugs in through one contract; the core never names one. `file_type_list.file_types()` lists the project parts, `extension.pages()` lists the page parts, and `setup()` passes both in. There is no registry, and importing a file type's module registers nothing.

**The project part** is a `FileType` (`filetype`, layer 4). It reads files and imports no Sphinx, so `scmd` uses it too. It declares its `extensions`, its `object_types`, its `member_separator` and its `settings`, whose names start with `matlab_`. `classify` does as little as it must and gives the object type, `name` gives the MATLAB name, and `parse` gives the object with its members. A project part imports only layers 1 to 4 and its own parser library, keeps no state and imports no other file type.

**The page part** is needed when a file type's objects are of a class the core does not render. It is a `Pages` value (`documenters`): the documenters, and the callbacks Sphinx must call for these objects. The core's own documenters come the same way, as `documenters.PAGES` and `class_documenters.PAGES`. A page module is `filetype_pages/<file type>.py`, in layer 12. It imports its own file type and the core up to layer 11, and no other file type or page module; the Imports line of its spec says so, and check 4 of the diagram test holds it.

**The guard.** The core calls a file type only through `classify_file`, `name_file` and `parse_file` of `filetype`.

- A file that cannot be read, or an exception in `classify` or `name`, gives one `mat.parse_error`, and the file has no classification. Folder listings and API pages leave it out.
- An exception in `parse`, or a result that breaks the contract (`filetype.md` lists the checks), gives one `mat.parse_error`, and the object is documented without content.

**What the core derives** from the parts:

- which files the walk takes, and how a path reference splits;
- the config table;
- the directive `mat:<name>` and role `:mat:<role>:` of each object type, and the auto directives;
- the documenter a folder listing uses;
- the words of API pages, the API check and the quickstart report.

`setup_with()` refuses parts that clash or are incomplete, so a file type cannot be half there:

- an extension given twice;
- two different object types of one name, or a taken name;
- a setting not starting with `matlab_`;
- two documenters for one object class;
- an object type whose object class no documenter renders.

**Adding a file type** is its own modules and one line in `file_type_list.file_types()`. If its objects need pages of their own, it adds a page module in `filetype_pages/` and one line in `extension.pages()`. No other module changes. The first page module also turns on its package in `pyproject.toml`: the layer `(filetype_pages)` loses its parentheses and the package joins "The commands import no page code", which import-linter refuses for a package that does not exist. Simulink is not in 1.0 (decision 7), but the contract must be ready for it. A made-up file type in the tests, built from outside the package, proves it.

## The diagram

One row per layer, top to bottom as in the contract. A module may import any module in a row below it, and none in its own row or above. Dashed arrows are calls to parts that `setup()` passed in. Two settings make mermaid draw each layer as a row: `"layout": "dagre"` in the first line, and `direction TB` in every layer box (flag F11 of the notes).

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
        unlisted_folders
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
    index -. "classify, name, parse" .-> filetypes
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

On failure it prints the rows to paste. Checks 1 to 3 run now; check 4 starts for a module in the PR that brings it.

## The import contract

The contract is `[tool.importlinter]` in `pyproject.toml`, rooted at `sphinxcontrib.matlab`. The layers contract uses `containers` and `exhaustive`, so a module in no layer fails, and it has no `ignored_imports`. Seven other contracts state these rules:

- Only the list of file types names a file type. The one other module that may is a file type's page module, which imports its own; no page module ships in 1.0, so that exception matches nothing yet and does not count as unused.
- File types do not import each other.
- Only the `.m` parser imports tree-sitter.
- The project model does not import Sphinx or docutils.
- The commands import no page code.
- Only `quickstart.write` runs other programs.
- No module imports the package root.

Four more set the order inside the packages.

From the foundation PR on, import-linter runs in pre-commit and CI. A layer whose modules do not exist yet is in parentheses (optional) until its PR. `(filetype_pages)` stays optional in 1.0, because no page module ships.

## Package layout

The code is one package, `sphinxcontrib/matlab/` (decision 15), so import-linter analyses only this package. The specs must stay out of the wheel (decision 14), and the skill folders' `.md` files must stay in; from the foundation PR on, a wheel test checks both.

The [module-map notes](https://github.com/sphinx-contrib/matlabdomain/blob/1.0-rc/.scratch/big-update-try-2/module-map-notes.md) hold the line counts, PR sequence, layouts weighed, flags and prototype.
