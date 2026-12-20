# `extension`

## Purpose

`extension` gives the package to Sphinx. Sphinx calls the package root's `setup(app)`, which calls `extension.setup`. That passes the **file types** and the page parts the package ships to `setup_with`, which registers the config table, the domain, every directive and the builder, and connects every callback.

It promises three things:

- **One place, one order.** Everything is registered in `setup_with`, in the order in which Sphinx must be told things, and nothing later.
- **A half-added file type is refused.** A **project part** without its **page part**, or two parts that clash, stop the setup with an error before anything is registered.
- **No shared state.** Nothing is kept in a module, so two applications in one process share nothing.

It holds no behaviour of its own: each thing it registers is made by the module that owns it. It is the only module that knows all the page modules. Until the page modules arrive, `setup_with` does a part of this (see "Before the page modules").

## Layer and imports

Layer 17.

- Imports: `file_type_list`, `filetype`, `config`, `domain`, `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `external`, `html_output`, `api_check.builder`, `package_version`; also `sphinx.application`, `sphinx.errors` and the standard library (`collections.abc`, `typing`).
- No module imports it but the package root, `sphinxcontrib/matlab/__init__.py`, which imports it inside its own `setup(app)`. A contract checks that.
- Called by: Sphinx, through the package root's `setup(app)`; a test, through a small extension of its own that calls `setup_with` with the file types and page parts it wants.
- Calls at run time: `app`'s registration methods, and the factory functions of the modules it imports. It calls no file type.

## Public interface

`setup` is what Sphinx reaches. It hands the shipped parts to `setup_with`. `setup_with` checks the parts, registers everything for one application and returns the extension's metadata. A test calls `setup_with` with parts of its own, through a small extension of its own.

```python
def pages() -> tuple[Pages, ...]: ...
def setup(app: Sphinx) -> dict[str, object]: ...
def setup_with(
    app: Sphinx, file_types: FileTypes, pages: Sequence[Pages]
) -> dict[str, object]: ...
```

- `pages`: the one list of the page parts the package ships, `(documenters.PAGES, class_documenters.PAGES)`. It returns a new value on every call. The `.mlapp` file type has no page part: its object class is the core's `FileObject`.
- `setup`: `setup_with(app, file_type_list.file_types(), pages())`.
- `setup_with`: registers everything for one application, in the order below, and returns the extension's metadata. Nothing is kept in a module: the file types reach the callbacks through the factory functions here, and through the domain instance afterwards.

A file type with documenters of its own needs two lines of wiring and no change to the core:

- its page module's `PAGES` in `pages`;
- its project part in `file_type_list`.

The first page module also turns on its package in `pyproject.toml`, as the architecture page's "Adding a file type" says.

### What `setup_with` does, in order

1. **Checks the parts** (see "The checks of the parts"). Nothing is registered before every check has passed, so a refusal leaves the application as it was.
2. `app.setup_extension("sphinx.ext.autodoc")`, for its config values and its three events. No documenter of the package is given to Sphinx's registry.
3. **The config table.** `table = config.table(file_types)`; `config.register(app.add_config_value, table)`.
4. **The domain.** `app.add_domain(domain.domain_class(file_types))`. The class brings `mat:<T.name>` for every **object type** with an object class, `mat:folder`, `mat:namespace`, `mat:currentfolder`, the roles and the folder index.
5. **The hand-written directive of a documenter.** For each documenter whose `described_by` is not `domain.ObjectDirective`, and each object type `T` of its object class: `app.add_directive_to_domain("mat", T.name, described_by, override=True)`.
6. **The auto directives.** For each documenter of every page part, `documenters.auto_directives(documenter, file_types.object_types())`. Each result is added as `mat:<name>`.
7. **The listings and the sidecar docs.** `folder_documenters.directives(all documenters)` gives `mat:autofolder` and `mat:autonamespace`. `sidecars.AutoSidecar` is `mat:autosidecar`.
8. **The builder.** `app.add_builder(api_check.builder.ApiCheckBuilder)`.
9. **The callbacks**, in the order of the table below. Then the callbacks of each page part, in the order of `pages` and of each `Pages.callbacks`: `app.connect(event, function, priority)`.
10. **The metadata.** Returns `{"version": package_version.version(), "parallel_read_safe": True, "parallel_write_safe": True}`. There is no `env_version`: the domain's `data_version` (`domain.DATA_VERSION`) guards what is kept between builds.

### The callbacks

Sphinx calls the callbacks of one event by priority and, within one priority, in the order they were connected. Each is connected with Sphinx's default priority, 500, unless the table gives a number.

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

The checks make one promise: for every object type `T` that a file can be classified as, `mat:<T.name>`, `:mat:<T.role>:` and `mat:auto<T.name>` exist, and a documenter renders its object class. `scmd apidoc` and the folder listings rely on that without checking it. The object types of folders, **namespaces** and **sidecar docs** have no object class; `folder_documenters` and `sidecars` render them.

Take the made-up file type of the test suite, `Toy`. Its object type `gadget` has the object class `Gadget` and the role `gadget`. With its page part in `pages`, the domain class brings `mat:gadget` and `:mat:gadget:` (step 4), and `documenters.auto_directives` makes `mat:autogadget`, which `setup_with` adds (step 6). No line here names any of them. Without its page part, nothing renders `Gadget`, and `setup_with` refuses with:

```text
sphinxcontrib.matlab: the object type 'gadget' of Toy has the object class Gadget, which no documenter renders; add its page part.
```

`FileTypes(...)` has already refused what the project parts alone show (`filetype.md`):

- an extension given twice;
- two different object types of one name;
- a setting that does not start with `matlab_`, or is declared twice;
- a bad member separator.

`setup_with` checks what needs the page parts or the core's own names. Each row is refused:

| Refused                                                                                                                                                                                                | Found by                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------- |
| a setting of a file type that the package's table or its removed names already have                                                                                                                    | `config.table` (`FileTypeError`)               |
| two documenters for one object class                                                                                                                                                                   | `folder_documenters.directives` (`ValueError`) |
| a documenter without an object class; a documenter that does not declare `auto<name>` for an object type that is no member type; an auto directive that accepts an object type of another object class | `documenters.auto_directives` (`ValueError`)   |
| an object type with an object class that no documenter of `pages` renders                                                                                                                              | here                                           |
| an object type whose `name` is a directive name of the domain's own (`domain.OWN_DIRECTIVES`) or starts with `auto`                                                                                    | here                                           |
| an object type whose `role` is one of the domain's own roles (`domain.OWN_ROLES`)                                                                                                                      | here                                           |
| two auto directives of one name, or an auto directive named like a directive that is registered                                                                                                        | here                                           |

### The package root

`sphinxcontrib/matlab/__init__.py` holds `__version__` (`package_version.version()`) and

```python
def setup(app):
    from sphinxcontrib.matlab import extension

    return extension.setup(app)
```

It is above every layer, and no module imports it (a contract checks that). Importing `sphinxcontrib.matlab`, or any low module of it, loads only the version lookup: no Sphinx extension code and no tree-sitter. `extension` is imported when Sphinx calls `setup`.

### Before the page modules

Until all the page modules arrive, `setup_with` does a part of the list above:

- `pages()` is `(documenters.PAGES, class_documenters.PAGES)`, as above.
- Of the steps, it runs 1, 2, 3, 4, 5, 6 (the auto directives of the page parts it is given), 7, the two callbacks of `config`, the two callbacks of `sidecars` (`exclusion(file_types)` and `merge_slugs`), the four callbacks of `domain` (`index_stage`, `outdated`, `updated`, `excluded_target`) in the order of the table, the callbacks of `html_output` and of the page parts, and 10. Step 8 and the other callbacks arrive with their modules. `mat:autosidecar` is a taken name, as the listings are.
- All the checks of the parts run. `folder_documenters.directives` is called with the documenters of every page part before `documenters.auto_directives`, so two documenters of one object class are refused first; a documenter without an object class is left to `auto_directives`. An object type whose object class no documenter renders is refused after the auto directives are made, so a documenter's own error comes first. `mat:autofolder` and `mat:autonamespace` are taken names: an auto directive of a documenter named like one is refused as a directive of the domain is.

## Invariants

- `setup_with` registers nothing when a check fails.
- After `setup_with`, every directive of the domain `mat`, every config value that starts with `matlab_` and the builder `matlab-api-check` exist. Nothing else of the package is registered later: no module registers anything at import time or in a callback.
- Two applications in one process, each set up with its own file types and page parts, share nothing: no module-level list, no registry, no cache of file types. A test sets up two and builds both.
- The file types of a build are exactly those given to `setup_with`; only `setup` asks `file_type_list`.
- No documenter of the package is in Sphinx's documenter registry (`app.registry.documenters`).
- The order of the table in "The callbacks" holds for every event that has two callbacks of the package.
- A build with `-j` is safe to read and to write in parallel: what a worker changes comes back through the domain's `merge_domaindata`.
- The module names no file type, no object type and no extension.
- Nothing here is recursive.

## Errors and warnings

Every refusal is a `sphinx.errors.ExtensionError`, raised before anything is registered. Its message starts with `sphinxcontrib.matlab: `. Sphinx prints it as an extension error. From Sphinx 8.2 on, it is shown inside Sphinx's crash report, as every raised error is (CHF-01, wontfix).

| Condition                                                                                                               | Message after the prefix                                                                                               |
| ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `FileTypeError` from `config.table`, `ValueError` from `folder_documenters.directives` or `documenters.auto_directives` | that error's text                                                                                                      |
| an object type with an object class that no documenter renders                                                          | `the object type '<name>' of <FileType> has the object class <Class>, which no documenter renders; add its page part.` |
| an object type named like a directive of the domain, or `auto...`                                                       | `the object type '<name>' of <FileType> would take the directive mat:<name>, which is taken.`                          |
| a role of the domain's own                                                                                              | `the object type '<name>' of <FileType> has the role '<role>', which is the domain's own.`                             |
| an auto directive name twice                                                                                            | `<Documenter> and <Documenter> both bring the directive mat:<name>.`                                                   |
| an auto directive named like a directive of the domain (`mat:<T.name>`, `domain.OWN_DIRECTIVES`)                        | `<Documenter> brings the directive mat:<name>, which is taken.`                                                        |

A test cannot reach these with a `FileTypes` that has a clash `filetype` refuses: `FileTypes(...)` raises first, and the test's own extension shows that error.

The module gives no warning.

## Scenarios

Every scenario of the suite goes through `setup()`, so all 136 cover the module. These show its own part:

| Scenario                     | What it shows of this module                                                                                                                                                                      | Status                                                                                                 |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| CH-FTYPE-01 to CH-FTYPE-04   | `mat:application`, `mat:autoapplication` and `:mat:app:` exist without any line here that names them: they are derived from the `.mlapp` file type's object type and the core's `FileDocumenter`. | As pinned.                                                                                             |
| CH-FTYPE-06                  | A folder listing renders an app with the documenter of its object class, taken from the page parts.                                                                                               | As pinned.                                                                                             |
| CH-FTYPE-07                  | `.m` files go through the same registration as any file type.                                                                                                                                     | As pinned.                                                                                             |
| CH-CONFIG-01 to CH-CONFIG-06 | The config callbacks run before anything of the project is read.                                                                                                                                  | As pinned; a `ConfigError` is shown inside Sphinx's crash report from Sphinx 8.2 on (CHF-01, wontfix). |
| CH-CONFIG-10                 | `check_config` of the API check runs at `builder-inited` in every build.                                                                                                                          | As pinned.                                                                                             |
| CH-INCR-06                   | A `-j 2` build: the metadata says reading and writing are parallel-safe.                                                                                                                          | As pinned.                                                                                             |
| CH-CLASS-08                  | The callback of a page part (`check_inherited_members`) is connected like the core's own.                                                                                                         | As pinned.                                                                                             |

No scenario shows a refusal, two applications in one process, or a file type with a page part of its own. The made-up file type of the test suite shows them. A small extension calls `setup_with` with the shipped parts plus its own, and one test for each row of the refusal table gives `setup_with` a part that is half there.
