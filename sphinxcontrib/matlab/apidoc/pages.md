# `apidoc.pages`

## Purpose

The page model of `scmd apidoc`: which **API pages** a **project** gets, what each one lists and what each is called. It takes a `ProjectIndex` and the options that shape the pages, and returns the pages as data: each with its name, the name of its template and the variables that template gets. `apidoc.command` renders and writes them; `quickstart.command` takes only `ApidocOptions` and `GROUPS`.

It promises that every listed file is on exactly one namespace or folder page, and every sidecar doc on exactly one, as an item or as a README; that no two pages have one name in any letter case; and that the same index, file types and options give an equal result.

It hides the grouping by **namespace** or by folder, where a **class folder**, a **private folder** and a **sidecar doc** go, the split of a long page, and every order. It is pure: it reads no file, imports no Sphinx and no jinja2, and returns its warnings as data. It does not parse; a page is made from the index stage alone.

## Layer and imports

Layer 15, in the package `apidoc`, whose `__init__.py` holds only its docstring. It is below `apidoc.command` (the contract "apidoc: the command over the page model", which arrives with `apidoc.command` in PR 14).

- Imports: `index`, `filetype`, `output_names`, `model`, `naming`; also only the standard library.
- Imports no Sphinx, no docutils and no jinja2; the contract "The project model does not import Sphinx or docutils" lists it. It imports nothing of layers 9 to 13 and no other tool.
- Called by: `apidoc.command` (`build_pages`) and `quickstart.command` (`ApidocOptions`, `GROUPS`).
- Calls at run time: nothing that is passed in. Of the `FileTypes` it reads `object_types()` and `object_type(name)`; it calls no file type.

## Public interface

One function, `build_pages`, turns an index into a `PageModel`: the pages, sorted by name, and the warnings. Each `Page` names one of five templates and holds that template's variables. The options decide the grouping: a page for each **namespace** that has a listed file or a sidecar doc, the global namespace included (`group = "namespace"`, the default), or a page for each page folder that has one, the class folders left out (`group = "folder"`); a group with more items than `page_size` gets several pages, and a root page lists them all.

For example, the project `util.m`, `+geo/Point.m`, `+geo/@Shape/Shape.m` with its method file `area.m`, `+geo/README.md` and `docs/guide.md`, with the sidecar suffix `.md`, gives these pages, in the order of the groups (`PageModel.pages` itself is sorted by name):

| Page               | Template  | Title           | Lists                                                                          |
| ------------------ | --------- | --------------- | ------------------------------------------------------------------------------ |
| namespace grouping |           |                 |                                                                                |
| `global`           | namespace | `Global`        | Functions: `util.m`; Sidecar docs: `docs/guide.md`                             |
| `geo`              | namespace | `namespace geo` | Classes: `+geo/Point.m`, `+geo/@Shape/Shape.m`; Sidecar docs: `+geo/README.md` |
| `index`            | root      | `API reference` | `global`, `geo`                                                                |
| folder grouping    |           |                 |                                                                                |
| `root`             | folder    | `folder ./`     | Functions: `util.m`                                                            |
| `+geo/index`       | folder    | `folder +geo/`  | Classes: `+geo/Point.m`, `+geo/@Shape/Shape.m`; its README `+geo/README.md`    |
| `docs/index`       | folder    | `folder docs/`  | Sidecar docs: `docs/guide.md`, on its page `guide-md`                          |
| `docs/guide-md`    | sidecar   |                 | `docs/guide.md`                                                                |
| `index`            | root      | `API reference` | `root`, `+geo/index`, `docs/index`                                             |

The class folder `@Shape/` gets no page: its files go with the folder above. Its method file `area.m` is not listed; the entry of its class documents it, with `:members:`. The sections below give each rule.

### The options

```python
GROUPS: tuple[str, ...]  # ("namespace", "folder")


@dataclass(frozen=True)
class ApidocOptions:
    group: str = "namespace"
    separate: bool = False
    maxdepth: int = 4
    tocfile: str = "index"
    page_size: int = 100
    private: bool = False
```

What shapes the pages: one field for each of `matlab_apidoc_group`, `matlab_apidoc_separate`, `matlab_apidoc_maxdepth`, `matlab_apidoc_tocfile`, `matlab_apidoc_page_size` and `matlab_apidoc_private`, with the defaults of the config table. `GROUPS` holds the values of `group`; `config` writes the same two, and a test keeps them equal. The output folder, the template folder and the flags of a run are not here; they are arguments of `apidoc.command.generate`.

### The pages

```python
NAMESPACE_TEMPLATE = "namespace.rst.jinja"
FOLDER_TEMPLATE = "folder.rst.jinja"
OBJECT_TEMPLATE = "object.rst.jinja"
SIDECAR_TEMPLATE = "sidecar.rst.jinja"
ROOT_TEMPLATE = "root.rst.jinja"


@dataclass(frozen=True)
class ListedFile:
    ref: str
    object_type: str
    directive: str
    options: Mapping[str, str]
    title: str
    display: str
    matlab_name: str | None
    callable: bool
    private: bool
    docname: str | None = None


@dataclass(frozen=True)
class ListedSidecar:
    ref: str
    name: str
    docname: str | None = None


@dataclass(frozen=True)
class Page:
    name: str
    template: str
    context: Mapping[str, object]


@dataclass(frozen=True)
class PageModel:
    pages: tuple[Page, ...]
    warnings: tuple[ProjectWarning, ...] = ()


def build_pages(
    index: ProjectIndex, file_types: FileTypes, options: ApidocOptions
) -> PageModel: ...
```

- `Page`: one page. `name` is its Sphinx document name relative to the output folder, with `/` and without a suffix. `template` is one of the five template names. `context` holds the variables of that template, by name (below). It is a mapping because jinja2 takes one, and its keys are an interface to the templates a project brings.
- `ListedFile`, `ListedSidecar`: one project file and one sidecar doc on a page. A template reads their fields by name. `object_type` holds the name of an **object type**; the glossary keeps "kind" for folders.
- `build_pages`: the pages of the index, sorted by `name` (by code point), and the `mat.apidoc` warnings of the page model.

### Which files are listed

A file of the index is listed when all of these hold. Nothing else is asked, and no object type and no extension is named.

- Its record is `listed`. A file without a **classification** is not.
- It is no method file of its class: `method_of` is `None`. Every other file of a class folder is listed, also in a class folder without a class file.
- Its record is not `private`, or `options.private` is true.
- Its object type, `file_types.object_type(record.object_type)`, has a `section`.

What a `ListedFile` holds:

| Field                     | Value                                                                                                                                                                                                                                                                                                                             |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ref`                     | `naming.quote` of the text of the file's **path reference**: the argument of the directive, quoted when the name needs it                                                                                                                                                                                                         |
| `object_type`             | the name of its object type                                                                                                                                                                                                                                                                                                       |
| `directive`               | `mat:auto` and that name: `mat:autofunction`, `mat:autoapplication`                                                                                                                                                                                                                                                               |
| `options`                 | the options of the directive, each with the value `""`. `members` and `undoc-members` when the object type has `has_members`, then `show-inheritance` when its object class is `model.ClassObject` or derived from it; none otherwise. So an object with members is written with `:members:`, and no file is parsed to find them. |
| `title`, `display`        | the file's **MATLAB name**; the text of its path reference when it has none                                                                                                                                                                                                                                                       |
| `matlab_name`, `callable` | the record's `matlab_name`; whether it is not `None`                                                                                                                                                                                                                                                                              |
| `private`                 | the record's `private`                                                                                                                                                                                                                                                                                                            |
| `docname`                 | `None`, or the name of the file's own page (below)                                                                                                                                                                                                                                                                                |

A `ListedSidecar` holds `naming.quote` of the text of the sidecar doc's reference (`ref`) and its file name (`name`).

**Where a file goes.** The page folder of a file or sidecar doc is its folder, cut before the first class folder on the way from the project root (`naming.placement`). So a class folder gets no page, and what is in it or below it goes with the folder above. The namespace of a file or sidecar doc is `FolderRecord.namespace` of its page folder without the private folders at its end; `None` is the **global namespace**. So a `+` folder that gives no names (`+for/`) is in the global namespace.

**Sections.** The listed files of a page are in sections, one for each object type that has one of them, titled by `ObjectType.section`. The order is that of `file_types.object_types()`. On a folder page the object types whose object class is `model.ClassObject` or derived from it come first. With the shipped file types that is Functions, Classes, Scripts, Apps on a namespace page and Classes, Functions, Scripts, Apps on a folder page. In a section the files are sorted by `title` without case (`str.casefold`), then by `ref`. Sidecar docs are sorted by `name` without case, then by `ref`.

**Items and ranged pages.** The items of a group are its listed files, in the order of the sections, then its sidecar docs. A page holds at most `page_size` items. A group with more gets several pages: page `n` is named `output_names.ranged_page_name(name, n)`, and each title ends in the numbers of its first and last item, ` (1-100)`. A page has the sections of the files on it.

### Namespace grouping

- **Groups.** One for each namespace that has a listed file or a sidecar doc, whatever folders it is spread over, and one for the global namespace when it has any.
- **Files with one name.** Listed files of one group that have the same `title` are each titled by their path reference (`title` and `display`), and each such title gives one warning.
- **Names.** `output_names.namespace_page_names(groups, tocfile=options.tocfile, taken=...)`: `global`, `a.b`. `taken` holds the names of the pages of single files, in lower case.
- **Titles.** `Global`, or `model.NAMESPACE.label`, a space and the namespace's MATLAB name: `namespace a.b`.
- **Sidecar docs** are rendered on the page of their namespace. They get no page of their own, and a README is a sidecar doc like any other.
- **With `separate`,** every listed file also gets a page of its own, from `OBJECT_TEMPLATE`. The names are `output_names.api_page_names(references, tocfile=options.tocfile)` for the references of all listed files at once. A file's `docname` is that name.
- **Order of the groups:** the global namespace, then the namespaces by name without case, then by name.

### Folder grouping

- **Groups.** One for each page folder that has a listed file or a sidecar doc. A folder with nothing of its own gets no page. A private folder is a page folder like any other: it gets a page when `options.private` lists a file of it, and whenever it holds a sidecar doc.
- **README.** The sidecar doc directly in the page folder whose stem is `readme` in any letter case, the first in the order of sidecar docs (by `name` without case, then by `ref`), is the folder's README. It is no item and gets no page; the folder's first page renders it as its introduction. A README in a class folder is an ordinary sidecar doc.
- **Names.** One call, `output_names.api_page_names(references, sidecars, tocfile=options.tocfile)`: `references` are the page folders and, with `separate`, the listed files; `sidecars` are the sidecar docs that are no README. So `a/+p/` is `a/+p/index`, the root folder is `root` (or `~72oot` when `tocfile` is `root` or `root-<number>`, in any letter case), a file is `a/+p/Cls.m` and a sidecar doc `a/guide-md`.
- **Titles.** `model.FOLDER.label`, a space and the folder's path reference: `folder +demo/`, `folder ./`. A namespace in two folders gets a page for each. Files with one name keep their titles and give no warning.
- **Sidecar docs.** Each one that is no README gets a page of its own, from `SIDECAR_TEMPLATE`, with or without `separate`. Its `docname` on the folder page is relative to the output folder of that page (`guide-md`).
- **With `separate`,** every listed file gets a page of its own, from `OBJECT_TEMPLATE`. Its `docname` on the folder page is relative to the output folder of that page: `Cls.m`, `@Shape/Shape.m`.
- **Order of the groups:** the root folder, then the folders by their names without case, folder by folder, then by path reference.

### The root page

Both groupings end with one root page, from `ROOT_TEMPLATE`, named `options.tocfile`. It lists the pages of every group, ranged pages included, in the order of the groups. Pages of single files and of sidecar docs are not on it; the page that lists them links to them. It is made also when nothing is listed; then it lists nothing.

Open (CHF-66): the scenarios pin this flat list. The maintainer decided on 2026-12-13 that the toctrees are nested: a namespace page lists its child namespaces, a folder page its subfolders, and the root page only the top ones. The issue holds a proposed pattern and four open points, and was to be settled before this PR; it is still `needs-triage`. So the page model keeps the flat list. The recommendation is the issue's proposed pattern: a page's parent is the nearest namespace or page folder above it that has a page, the root page lists Global (or the root folder) and every page without such a parent, the pages of one group stay together and the children are on its first page. It needs one more variable, `children`, on the namespace and the folder template, and changes the root page of CH-APIDOC-01, 02 and 05; it can come in PR 14 with the templates, or after 1.0.0, since no name or address changes with it.

### What a template gets

`NAMESPACE_TEMPLATE`, one page of a namespace:

| Variable               | Value                                                                                                                                                     |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docname`              | the page's name: `demo`, `demo-2`, `global`                                                                                                               |
| `title`                | the title, with the range when the namespace has several pages                                                                                            |
| `namespace`            | the namespace's MATLAB name; `None` for the global namespace                                                                                              |
| `kind`                 | `"namespace"` or `"global"`                                                                                                                               |
| `page`, `pages`        | the number of this page, from 1, and the number of pages of the namespace                                                                                 |
| `first`, `last`        | the numbers of the first and the last item on this page, from 1 across the pages; both 0 on the one page of a folder whose only sidecar doc is its README |
| `sections`             | pairs `(title, files)`, a tuple of `ListedFile`, for the sections on this page                                                                            |
| `sidecars`             | the `ListedSidecar` on this page, with `docname` `None`                                                                                                   |
| `sidecar_section`      | `model.SIDECAR.section`, the title of the section of sidecar docs                                                                                         |
| `separate`, `maxdepth` | the options                                                                                                                                               |

`FOLDER_TEMPLATE`, one page of a folder, gets `docname` (`+demo/index`, `+demo/index-2`, and `root` for the root folder, or `~72oot` as above), `title`, `page`, `pages`, `first`, `last`, `sections`, `sidecars` (each with its `docname`), `sidecar_section`, `separate` and `maxdepth` as above, and:

| Variable  | Value                                                                                                      |
| --------- | ---------------------------------------------------------------------------------------------------------- |
| `ref`     | `naming.quote` of the folder's path reference: `+demo/`, `./`                                              |
| `kind`    | `"root"` for the project root, `"namespace"` for a folder with a `FolderRecord.namespace`, else `"folder"` |
| `is_root` | whether it is the project root                                                                             |
| `readme`  | on page 1, `naming.quote` of the path reference of the folder's README; else `None`                        |

`ROOT_TEMPLATE` gets `docname` (the toc file), `title` (`API reference`), `pages` (the names of the listed pages) and `maxdepth`. `OBJECT_TEMPLATE` gets the fields of one `ListedFile` as variables, with `docname` the page's own name. `SIDECAR_TEMPLATE` gets `ref`, `name` and `docname`, the page's own name.

A variable may be added; none is renamed or removed.

## Invariants

- `build_pages` reads no file, gives nothing to a logger and keep nothing between calls. The same index, file types and options give an equal result.
- The module names no object type, no file type and no extension. Every word it shows for an object type is a field of `ObjectType`; its own words are `Global` and `API reference`.
- Every `directive` is `mat:auto` and the name of the file's object type, and every `ref` is `naming.quote` of the text of a reference of the index, so it reads back in a directive.
- No two pages have one name, in any letter case, also when `tocfile` is a group's name, `-` and a number (`global-2`, `root-2`). Every name comes from `output_names`, which gets all references of a call at once and escapes a group's name that the root page or a split page would share.
- Every listed file is on exactly one namespace or folder page, and with `separate` has exactly one page of its own. Every sidecar doc is on exactly one page, as an item or as a README.
- No method file, no file without a classification and no file that is not `listed` is on a page. Without `options.private`, no file below a private folder is.
- Two files with one stem in one folder are both listed (FT1-R10): files are told apart by path reference.
- The pages of one group hold its items in order, `page_size` on each but the last, and `first` and `last` count them without a gap.
- There is exactly one root page, and it is named `options.tocfile`.
- Nothing here is recursive.

## Errors and warnings

| Condition                          | Type         | Message                                              |
| ---------------------------------- | ------------ | ---------------------------------------------------- |
| `options.group` is not in `GROUPS` | `ValueError` | `group must be 'namespace' or 'folder', not <repr>.` |
| `options.page_size` is less than 1 | `ValueError` | `page_size must be 1 or more, not <value>.`          |

`config` has checked both values before `apidoc.command` makes the options.

Warnings, returned in `PageModel.warnings` in the order of this table. All have the subtype `apidoc`, and no path and no line: the message names the files.

| Condition                                                                                                                    | Subtype      | Message                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| no group: nothing is listed                                                                                                  | `mat.apidoc` | `no documentable files were found.`                                                                                                                           |
| each `Collision` of `api_page_names`, in the order of `collisions`: with two or more names                                   | `mat.apidoc` | `the output names of <names> in <folder> are equal or differ only by case; conflicting characters are escaped as ~XX.`                                        |
| ... with one name, which equals the folder's own page                                                                        | `mat.apidoc` | `the output name of <name> in <folder> is equal to that of the folder's own page or differs only by case; conflicting characters are escaped as ~XX.`         |
| namespace grouping: namespaces whose names differ only by case, which `namespace_page_names` escapes; by the lower-case name | `mat.apidoc` | `the output names of <names> in the output folder are equal or differ only by case; conflicting characters are escaped as ~XX.`, with the MATLAB names sorted |
| namespace grouping: listed files of one group with one title; by group, then by title                                        | `mat.apidoc` | `<title> is defined by several files in <where>: <references>; they are listed by path.`                                                                      |

- A file without a classification is left out without a warning of this module: the index stage has reported it (`mat.parse_error`, `... it is left out of folder listings and API pages.`), and the command reports `index.warnings()` as they are.
- `<names>` are `Collision.names`, joined with `, `, and `<name>` is the one name. `<folder>` is `Collision.folder` with `/` at its end, or `the output folder` at the top (`Collision.folder` is `""`).
- A name equal to the folder's own page happens at the top: with `tocfile = "x.m"` and `separate`, the page of the file `x.m` would be the root page. Below the top, the own page is `index`, and the walk refuses a folder named like a `.rst` file, so no index gives one there.
- `<where>` is `namespace <name>` or `Global`. `<references>` are the files' path references, sorted and joined with `, `.

Three more points about the warnings:

- A collision is reported in both groupings: `output_names.md` gives every `Collision` to this warning. Namespaces whose names differ only by case get the same warning, as their folders do in folder grouping.
- No warning says that a file's object type has no directive: every object type of a file has `mat:auto<name>`, and an object type without a `section` says that API pages do not list it.
- The warnings are returned, not logged, and `apidoc.command` gives them to `reporting` with the prefix `[scmd apidoc]`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                                                                                                                                                                                                          | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-APIDOC-01               | Namespace grouping: the pages `global`, `a`, `a.b`, `nmpkg` and the root page with Global first. Sections by `ObjectType.section`. Method files, `Contents.m` and private files are not listed; the files of `@Bad/` and `@OldStyle/`, which have no class file, are. Files without a MATLAB name are titled by path. `nm_shared` in two folders is listed by path, with one warning. | As pinned. Open (CHF-66): the root page lists only the top namespaces, and `a` lists `a.b`.                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-02               | Folder grouping: one page per folder with files, the root folder's `root`, class folders on the page of the folder above, Classes before Functions, no warning for `nm_shared`. `separate` in namespace grouping: one page per file, and each `docname` in a toctree.                                                                                                                 | As pinned. Open (CHF-66): a folder page lists its subfolders, and the root page only the top folders.                                                                                                                                                                                                                                                                                                                                                                 |
| CH-APIDOC-05               | `private`: `private/nm_priv.m` and `@ApCls/private/ap_cls_helper.m` on Global, `+nmpkg/private/pk_priv.m` on `nmpkg`. `page_size = 4`: `global` to `global-4` with ranges in the titles, all on the root page. `maxdepth`. `tocfile = "global"`: the root page is `global` and Global is `~67lobal`.                                                                                  | As pinned. Open (CHF-66): what the root page lists.                                                                                                                                                                                                                                                                                                                                                                                                                   |
| CH-APIDOC-06               | Sidecar docs as items of their namespace's page, sorted by name without case, a README among them; a private file left out.                                                                                                                                                                                                                                                           | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| CH-APIDOC-08               | `thing.m` and `thing.mlapp`: both listed, each under its own object type's section and directive, titled by path, with one warning.                                                                                                                                                                                                                                                   | As pinned. FT1-R8 (ready) leaves it: each file is named by its own file type, and both names are `thing`. CHF-41 (ready) is resolved: in a build of the pages, a section titled by path keeps its implicit target, since the `domain` of 1.0 gives the object's signature no name that a title can share. The page that is written stays as pinned; `test_a_section_titled_by_path_keeps_its_target` builds the Global page of the two files and finds no `dupnames`. |
| CH-APIDOC-09, CH-QSTART-06 | A file that cannot be read is left out.                                                                                                                                                                                                                                                                                                                                               | Changes: the one warning is the index stage's `mat.parse_error`, with the text a build gives, in place of a `mat.apidoc` warning with a text of its own.                                                                                                                                                                                                                                                                                                              |
| CH-QSTART-04               | The warnings for `helper` and `thing`, each in two files, when `quickstart.command` writes the first API pages.                                                                                                                                                                                                                                                                       | Changes with CHF-45 (ready): the `.mlapp` file that is no zip container has no classification and is left out of the API pages. The two warnings are as pinned.                                                                                                                                                                                                                                                                                                       |
| CH-FTYPE-05                | The scenario builds its pages by hand; `test_an_app_that_cannot_be_read_is_on_no_page` gives such files to `build_pages`, each beside a valid file of the same name and another type, in both groupings and with `separate`.                                                                                                                                                          | Changes with CHF-45 (ready): the file that is no zip container and the empty file have no classification and are left out of API pages. On `big-update` they were listed as apps.                                                                                                                                                                                                                                                                                     |

No scenario covers folder grouping with sidecar docs, a README, `separate` or ranged pages; a collision of output names; a namespace in two folders; an object type of a file type's own with a `section`; or a project with nothing to list. Unit tests cover them on indexes built from small trees, with the made-up file type of the test suite for the sections, and a table test compares the variables of each template with the tables above.
