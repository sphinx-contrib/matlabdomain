# `extension`

## Purpose

Where everything is put together for Sphinx. `setup_with()` takes the **file types** and the page parts, registers the config table, the domain, every directive and the builder, and connects every callback. It is the only module that knows all the page modules, and it holds no behaviour of its own: each thing it registers is made by the module that owns it.

It hides the order in which Sphinx must be told things, and it is where a half-added file type is refused: a **project part** without its **page part**, or two parts that clash.

## Layer and imports

Layer 17.

- Imports: `file_type_list`, `filetype`, `config`, `domain`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `external`, `html_output`, `api_check.builder`, `package_version`, and until `domain` arrives `index` and `reporting` ("Before the page modules", below); also `sphinx.application`, `sphinx.errors` and the standard library (`collections.abc`, `pathlib`).
- No module imports it but the package root, `sphinxcontrib/matlab/__init__.py`, which imports it inside its own `setup(app)`. A contract checks that.
- Called by: Sphinx, through the package root's `setup(app)`; a test, through a small extension of its own that calls `setup_with` with the file types and page parts it wants.
- Calls at run time: `app`'s registration methods, and the factory functions of the modules it imports. It calls no file type.

## Public interface

```python
def pages() -> tuple[Pages, ...]: ...
def setup(app: Sphinx) -> dict[str, object]: ...
def setup_with(
    app: Sphinx, file_types: FileTypes, pages: Sequence[Pages]
) -> dict[str, object]: ...
```

- `pages`: the one list of the page parts the package ships: `(documenters.PAGES, class_documenters.PAGES)`. A new value on every call. The `.mlapp` file type has no page part: its object class is the core's `FileObject`. A file type with documenters of its own adds its page module's `PAGES` here, and its project part in `file_type_list`; these two lines are all the wiring it needs, and the core does not change. The first page module also turns on its package in `pyproject.toml`, as the architecture page's "Adding a file type" says.
- `setup`: `setup_with(app, file_type_list.file_types(), pages())`.
- `setup_with`: registers everything for one application, in the order below, and returns the extension's metadata. Nothing is kept in a module: the file types reach the callbacks through the factory functions here and through the domain instance afterwards.

### What `setup_with` does, in order

1. **Checks the parts** (below). Nothing is registered before every check has passed, so a refusal leaves the application as it was.
2. `app.setup_extension("sphinx.ext.autodoc")`, for its config values and its three events. No documenter of the package is given to Sphinx's registry.
3. **The config table.** `table = config.table(file_types)`; `config.register(app.add_config_value, table)`.
4. **The domain.** `app.add_domain(domain.domain_class(file_types))`. The class brings `mat:<T.name>` for every **object type** with an object class, `mat:folder`, `mat:namespace`, `mat:currentfolder`, the roles and the folder index.
5. **The hand-written directive of a documenter.** For each documenter whose `described_by` is not `domain.ObjectDirective`, and each object type `T` of its object class: `app.add_directive_to_domain("mat", T.name, described_by, override=True)`.
6. **The auto directives.** For each documenter of every page part, `documenters.auto_directives(documenter, file_types.object_types())`; each result is added as `mat:<name>`.
7. **The listings and the sidecar docs.** `folder_documenters.directives(all documenters)` gives `mat:autofolder` and `mat:autonamespace`; `sidecars.AutoSidecar` is `mat:autosidecar`.
8. **The builder.** `app.add_builder(api_check.builder.ApiCheckBuilder)`.
9. **The callbacks**, in the order of the table below. Then the callbacks of each page part, in the order of `pages` and of each `Pages.callbacks`: `app.connect(event, function, priority)`.
10. Returns `{"version": package_version.version(), "parallel_read_safe": True, "parallel_write_safe": True}`. What is kept between builds is guarded by the domain's `data_version` (`domain.DATA_VERSION`), so there is no `env_version`.

### The callbacks

Sphinx calls the callbacks of one event by priority and, within one priority, in the order they were connected. All are connected with Sphinx's default priority, 500, unless a number is given.

| Event                                                        | Connected, in this order                                                                                                             | Why the order                                                              |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| `config-inited`                                              | `config.checks(file_types)[0]`; `sidecars.exclusion(file_types)`; then the page parts' (`class_documenters.check_inherited_members`) | `sidecars` reads values that `config` has checked                          |
| `builder-inited`                                             | `config.checks(file_types)[1]`; `domain.index_stage`; `html_output`'s `builder_inited`; `api_check.builder.check_config`             | the index stage needs checked values; the two others need `domain.of(env)` |
| `env-get-outdated`                                           | `domain.outdated`; `html_output`'s `outdated`                                                                                        |                                                                            |
| `env-updated`                                                | `domain.updated`                                                                                                                     |                                                                            |
| `warn-missing-reference`                                     | `domain.excluded_target`                                                                                                             |                                                                            |
| `doctree-read`                                               | `sidecars.merge_slugs`                                                                                                               |                                                                            |
| `missing-reference`                                          | `external`'s `resolve_missing` with priority 400; its `keep_quiet` with priority 900                                                 | around intersphinx's own callback (500)                                    |
| `env-get-updated`, `html-page-context`, `html-collect-pages` | `html_output`'s `updated`, `page_context`, `collect_pages`                                                                           |                                                                            |
| `build-finished`                                             | `html_output`'s `finished`; `api_check.builder.set_status`                                                                           |                                                                            |

`external.resolvers()` and `html_output.callbacks()` are each called once, here; their results hold the state of one application. `external`'s `role_resolver` is added with `app.add_post_transform`.

### The checks of the parts

`FileTypes(...)` has already refused what the project parts alone show: an extension given twice, two different object types of one name, a setting that does not start with `matlab_` or is declared twice, a bad member separator (`filetype.md`). `setup_with` checks what needs the page parts or the core's own names:

| Refused                                                                                                                                                                                                | Found by                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------- |
| a setting of a file type that the package's table or its removed names already have                                                                                                                    | `config.table` (`FileTypeError`)               |
| two documenters for one object class                                                                                                                                                                   | `folder_documenters.directives` (`ValueError`) |
| a documenter without an object class; a documenter that does not declare `auto<name>` for an object type that is no member type; an auto directive that accepts an object type of another object class | `documenters.auto_directives` (`ValueError`)   |
| an object type with an object class that no documenter of `pages` renders                                                                                                                              | here                                           |
| an object type whose `name` is a directive name of the domain's own (`folder`, `namespace`, `currentfolder`) or starts with `auto`                                                                     | here                                           |
| an object type whose `role` is one of the domain's own roles (`resolution.ANY_ROLE`, and the others `domain.md` lists)                                                                                 | here                                           |
| two auto directives of one name, or an auto directive named like a directive that is registered                                                                                                        | here                                           |

So for every object type `T` that a file can be classified as, `mat:<T.name>`, `:mat:<T.role>:` and `mat:auto<T.name>` exist and a documenter renders its object class. `scmd apidoc` and the folder listings rely on that without checking it. The object types of folders, **namespaces** and **sidecar docs** have no object class; `folder_documenters` and `sidecars` render them.

### The package root

`sphinxcontrib/matlab/__init__.py` holds `__version__` (`package_version.version()`) and

```python
def setup(app):
    from sphinxcontrib.matlab import extension

    return extension.setup(app)
```

It is above every layer, and no module imports it (a contract checks that). Importing `sphinxcontrib.matlab`, or any low module of it, loads no Sphinx extension code and no tree-sitter, only the version lookup: the import of `extension` happens when Sphinx calls `setup`.

### Before the page modules

The foundation PR has no `domain` and no page module, so `setup_with` does part of the list above. It takes no page parts: it is `setup_with(app, file_types)`, and `setup` is `setup_with(app, file_type_list.file_types())`. `pages()` and the `pages` parameter arrive with `documenters` (PR 6). Of the steps it runs 1 (the check of `config.table`), 2, 3, the two callbacks of `config`, and 10.

In place of `domain.index_stage` it connects, at `builder-inited` after `config`'s check, a callback of its own: `config.project_settings(app.config, app.srcdir, file_types)`, `index.build(settings, file_types)` with no previous index, and `reporting.warn_all` of the index's `warnings()`, in every build. It keeps nothing, so each build walks, classifies and names every file again. `domain` (PR 4) replaces it, and the imports of `index` and `reporting` go with it.

## Invariants

- `setup_with` registers nothing when a check fails.
- After `setup_with`, every directive of the domain `mat`, every config value that starts with `matlab_` and the builder `matlab-api-check` exist, and nothing else of the package is registered later: no module registers anything at import time or in a callback.
- Two applications in one process, each set up with its own file types and page parts, share nothing: no module-level list, no registry, no cache of file types. A test sets up two and builds both.
- The file types of a build are exactly those given to `setup_with`; `file_type_list` is asked only by `setup`.
- No documenter of the package is in Sphinx's documenter registry (`app.registry.documenters`).
- The order of the table above holds for every event that has two callbacks of the package.
- A build with `-j` is safe to read and to write in parallel: what a worker changes comes back through the domain's `merge_domaindata`.
- The module names no file type, no object type and no extension.
- Nothing here is recursive.

## Errors and warnings

Every refusal is a `sphinx.errors.ExtensionError`, raised before anything is registered. Its message starts with `sphinxcontrib.matlab: `. Sphinx prints it as an extension error; from Sphinx 8.2 on it is shown inside Sphinx's crash report, as every raised error is (CHF-01, wontfix).

| Condition                                                                                                               | Message after the prefix                                                                                               |
| ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `FileTypeError` from `config.table`, `ValueError` from `folder_documenters.directives` or `documenters.auto_directives` | that error's text                                                                                                      |
| an object type with an object class that no documenter renders                                                          | `the object type '<name>' of <FileType> has the object class <Class>, which no documenter renders; add its page part.` |
| an object type named like a directive of the domain, or `auto...`                                                       | `the object type '<name>' of <FileType> would take the directive mat:<name>, which is taken.`                          |
| a role of the domain's own                                                                                              | `the object type '<name>' of <FileType> has the role '<role>', which is the domain's own.`                             |
| an auto directive name twice                                                                                            | `<Documenter> and <Documenter> both bring the directive mat:<name>.`                                                   |

A test that passes a `FileTypes` it could not have made (the clashes `filetype` refuses) cannot reach these: `FileTypes(...)` raises first, and the test's own extension shows that error.

The module gives no warning.

## Scenarios

Every scenario of the suite goes through `setup()`, so the module is covered by all 136. Those that show its own part:

| Scenario                     | What it shows of this module                                                                                                                                                                      | Status                                                                                                 |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| CH-FTYPE-01 to CH-FTYPE-04   | `mat:application`, `mat:autoapplication` and `:mat:app:` exist without any line here that names them: they are derived from the `.mlapp` file type's object type and the core's `FileDocumenter`. | As pinned.                                                                                             |
| CH-FTYPE-06                  | A folder listing renders an app with the documenter of its object class, taken from the page parts.                                                                                               | As pinned.                                                                                             |
| CH-FTYPE-07                  | `.m` files go through the same registration as any file type.                                                                                                                                     | As pinned.                                                                                             |
| CH-CONFIG-01 to CH-CONFIG-06 | The config callbacks run before anything of the project is read.                                                                                                                                  | As pinned; a `ConfigError` is shown inside Sphinx's crash report from Sphinx 8.2 on (CHF-01, wontfix). |
| CH-CONFIG-10                 | `check_config` of the API check runs at `builder-inited` in every build.                                                                                                                          | As pinned.                                                                                             |
| CH-INCR-06                   | A `-j 2` build: the metadata says reading and writing are parallel-safe.                                                                                                                          | As pinned.                                                                                             |
| CH-CLASS-08                  | The callback of a page part (`check_inherited_members`) is connected like the core's own.                                                                                                         | As pinned.                                                                                             |

No scenario shows a refusal, two applications in one process, or a file type with a page part of its own. The made-up file type of the test suite does: a small extension calls `setup_with` with the shipped parts plus its own, and one test for each row of the refusal table gives `setup_with` a part that is half there. The prototype (module-map notes, flag F8) ran this arrangement on Sphinx 8.0 and 9.2: parts passed in by `setup()`, no registry, and the refusal of a file type without its page part.
