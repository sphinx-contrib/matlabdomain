# `apidoc.pages`

## Purpose

The page model of `scmd apidoc`: which **API pages** a **project** gets, what each one lists and what each is called. It takes a `ProjectIndex` and the options that shape the pages, and returns the pages as data: each with its name, the name of its template and the variables that template gets. `apidoc.command` renders and writes them; `quickstart.command` takes only `ApidocOptions` and `GROUPS`.

It promises that every listed file is on exactly one namespace or folder page, and every sidecar doc on exactly one, as an item or as a README; that every page but the root page is listed by exactly one other; that no two pages have one name in any letter case; and that the same index, file types and options give an equal result.

It hides the grouping by **namespace** or by folder, where a **class folder**, a **private folder** and a **sidecar doc** go, which page lists which, the split of a group that is too long for one page, whether a directive names its file by MATLAB name or by path, and every order. It is pure: it reads no file, imports no Sphinx and no jinja2, and returns its warnings as data. It does not parse; a page is made from the index stage alone.

## Layer and imports

Layer 15, in the package `apidoc`, whose `__init__.py` holds only its docstring. It is below `apidoc.command` (the contract "apidoc: the command over the page model").

- Imports: `index`, `filetype`, `output_names`, `resolution`, `model`, `naming`; also only the standard library.
- Imports no Sphinx, no docutils and no jinja2; the contract "The project model does not import Sphinx or docutils" lists it. It imports nothing of layers 9 to 13 and no other tool.
- Called by: `apidoc.command` (`build_pages`) and `quickstart.command` (`ApidocOptions`, `GROUPS`).
- Calls at run time: nothing that is passed in. Of the `FileTypes` it reads `object_types()` and `object_type(name)`; it calls no file type.

## Public interface

One function, `build_pages`, turns an index into a `PageModel`: the pages, sorted by name, and the warnings. Each `Page` names one of five templates and holds that template's variables. The options decide the grouping: a page for each **namespace** that has a listed file or a sidecar doc, the global namespace included (`group = "namespace"`, the default), or a page for each page folder that has one, the class folders left out (`group = "folder"`); a group with more items than `page_size` gets several pages, and a root page lists them all.

For example, the project `/util.m`, `/+geo/Point.m`, `/+geo/@Shape/Shape.m` with its method file `area.m`, `/+geo/README.md` and `/docs/guide.md`, with the sidecar suffix `.md`, gives these pages, in the order of the groups (`PageModel.pages` itself is sorted by name):

| Page               | Template  | Title           | Lists                                                              |
| ------------------ | --------- | --------------- | ------------------------------------------------------------------ |
| namespace grouping |           |                 |                                                                    |
| `global`           | namespace | `Global`        | Functions: `util`; Sidecar docs: `/docs/guide.md`                  |
| `geo`              | namespace | `namespace geo` | Classes: `geo.Point`, `geo.Shape`; Sidecar docs: `/+geo/README.md` |
| `index`            | root      | `API reference` | `global`, `geo`                                                    |
| folder grouping    |           |                 |                                                                    |
| `root`             | folder    | `folder /`      | Functions: `util`                                                  |
| `+geo/index`       | folder    | `folder /+geo/` | Classes: `geo.Point`, `geo.Shape`; its README `/+geo/README.md`    |
| `docs/index`       | folder    | `folder /docs/` | Sidecar docs: `/docs/guide.md`, on its page `guide-md`             |
| `docs/guide-md`    | sidecar   |                 | `/docs/guide.md`                                                   |
| `index`            | root      | `API reference` | `root`, `+geo/index`, `docs/index`                                 |

The class folder `@Shape/` gets no page: its files go with the folder above. Its method file `area.m` is not listed; the entry of its class documents it, with `:members:`. The sections below give each rule.

### The options

```python
GROUPS: tuple[str, ...]  # ("namespace", "folder")


@dataclass(frozen=True)
class ApidocOptions:
    group: str = "namespace"
    separate: bool = False
    maxdepth: int = 2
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
- Its record is `callable`: no page shows a file that MATLAB cannot call, with `options.private` either.
- It is no method file of its class: `method_of` is `None`. Every other file of a class folder is listed, also in a class folder without a class file.
- Its record is not `private`, or `options.private` is true.
- Its object type, `file_types.object_type(record.object_type)`, has a `section`.

What a `ListedFile` holds:

| Field              | Value                                                                                                                                                                                                                                                                                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ref`              | the argument of the directive: the file's **MATLAB name** where the **search path** finds the file by it, else the text of its **path reference** (below)                                                                                                                                                                         |
| `object_type`      | the name of its object type                                                                                                                                                                                                                                                                                                       |
| `directive`        | `mat:auto` and that name: `mat:autofunction`, `mat:autoapplication`                                                                                                                                                                                                                                                               |
| `options`          | the options of the directive, each with the value `""`. `members` and `undoc-members` when the object type has `has_members`, then `show-inheritance` when its object class is `model.ClassObject` or derived from it; none otherwise. So an object with members is written with `:members:`, and no file is parsed to find them. |
| `title`, `display` | the file's MATLAB name; the text of its path reference when it has none; `ref` for files of one name in one group (Namespace grouping)                                                                                                                                                                                            |
| `matlab_name`      | the record's `matlab_name`                                                                                                                                                                                                                                                                                                        |
| `private`          | the record's `private`                                                                                                                                                                                                                                                                                                            |
| `docname`          | `None`, or the name of the file's own page (below)                                                                                                                                                                                                                                                                                |

`ref` is what `resolution.name_first` gives for the file, where the group's page stands: on a namespace page the namespace is the current one, and on a folder page the folder is. So it is the path for a file that another one shadows, for an **off-path file** and for a private file, and on the page of `/tools/` also for `/tools/f.m` when there is a `/tools/private/f.m`, which the name `f` finds there.

A `ListedSidecar` holds the text of the sidecar doc's reference (`ref`) and its file name (`name`).

**Where a file goes.** The page folder of a file or sidecar doc is its folder, cut before the first class folder of its row (`naming.placement`): the row starts after the last plain folder, which ends it as it ends a MATLAB name. So a class folder gets no page, and what is in it goes with the folder above. Below a subfolder of a class folder a row starts afresh: `/@Shape/helpers/+ns/x10.m`, which is `ns.x10`, goes with `/@Shape/helpers/+ns/`, in the namespace `ns`, and `/@Shape/helpers/@K/K.m`, which is `K`, with `/@Shape/helpers/`, in the global namespace. The namespace of a file or sidecar doc is `FolderRecord.namespace` of its page folder without the private folders at its end; `None` is the **global namespace**. So a sidecar doc of a `+` folder that gives no names (`+for/`) is in the global namespace.

**Sections.** The listed files of a page are in sections, one for each object type that has one of them, titled by `ObjectType.section`. The order is that of `file_types.object_types()`. On a folder page the object types whose object class is `model.ClassObject` or derived from it come first. With the shipped file types that is Functions, Classes, Scripts, Apps on a namespace page and Classes, Functions, Scripts, Apps on a folder page. In a section the files are sorted by `title` without case (`str.casefold`), then by path reference. Sidecar docs are sorted by `name` without case, then by `ref`.

**Items and ranged pages.** The items of a group are its listed files, in the order of the sections, then its sidecar docs. A page holds at most `page_size` items. A group with more is split: its own page becomes the **overview page**, which has no item, and the items go on **ranged pages** numbered from 1. Ranged page `n` is named `output_names.ranged_page_name(name, n)`, and its title is that of the group with the numbers of its first and last item, `Global (1-100)`. It has the sections of the files on it. An overview page uses the template of its group.

**Which page lists which.** The rules are those of both groupings; a place is a namespace or a folder.

- The parent of a page is the nearest place above it that has a page. A page without one is a top page, which the root page lists.
- A place with nothing of its own to list gets a page when two or more child pages would stand below it. With one it gets none, and the child page goes to the next place above. A class folder gets none either way: the pages of `/@Shape/helpers/` and `/@Shape/other/` are child pages of the place above `/@Shape/`. So `/+a/+b/+c/f.m` alone gives one page, and with `/+a/+b/+d/g.m` beside it also the page of `a.b`, which lists the two.
- The global namespace and the project's root folder are entries of the root page and nobody's parent. They get no page without items of their own.
- The child pages of a group are on its own page alone, which for a split group is the overview page. So are the ranged pages. The page above lists only the group's own page.
- The pages of single files and of sidecar docs are listed by the group's page, or by the ranged page, that has the file or sidecar doc as an item.
- A level stays as wide as it is: no page groups its entries by letter or by number.

### Namespace grouping

- **Groups.** One for each namespace that has a listed file or a sidecar doc, whatever folders it is spread over, one for the global namespace when it has any, and one for each namespace that gets a page for its child pages alone.
- **Files with one name.** Listed files of one group that have the same `title` are each titled by their `ref` (`title` and `display`): the one that the name finds keeps the MATLAB name, and each other one has its path reference. So no two have one title. Each such name gives one warning.
- **Names.** `output_names.namespace_page_names(groups, tocfile=options.tocfile, taken=...)`: `global`, `a.b`. `taken` holds the names of the pages of single files, in lower case.
- **Titles.** `Global`, or `model.NAMESPACE.label`, a space and the namespace's MATLAB name: `namespace a.b`.
- **Sidecar docs** are rendered on the page of their namespace. They get no page of their own, and a README is a sidecar doc like any other.
- **With `separate`,** every listed file also gets a page of its own, from `OBJECT_TEMPLATE`. The names are `output_names.api_page_names(references, tocfile=options.tocfile)` for the references of all listed files at once. A file's `docname` is that name.
- **Order of the groups,** in every toctree: the global namespace, then the namespaces by name without case, then by name.

### Folder grouping

- **Groups.** One for each page folder that has a listed file or a sidecar doc, and one for each folder that gets a page for its child pages alone. A private folder is a page folder like any other: it gets a page when `options.private` lists a file of it, and whenever it holds a sidecar doc.
- **README.** The sidecar doc directly in the page folder whose stem is `readme` in any letter case, the first in the order of sidecar docs (by `name` without case, then by `ref`), is the folder's README. It is no item and gets no page; the folder's own page renders it as its introduction. A README in a class folder is an ordinary sidecar doc.
- **Names.** One call, `output_names.api_page_names(references, sidecars, tocfile=options.tocfile)`: `references` are the page folders and, with `separate`, the listed files; `sidecars` are the sidecar docs that are no README. So `a/+p/` is `a/+p/index`, the root folder is `root` (or `~72oot` when `tocfile` is `root` or `root-<number>`, in any letter case, with a number from 1), a file is `a/+p/Cls.m` and a sidecar doc `a/guide-md`.
- **Titles.** `model.FOLDER.label`, a space and the folder's path reference: `folder /+demo/`, `folder /`. A namespace in two folders gets a page for each. Files with one name keep their titles and give no warning.
- **Sidecar docs.** Each one that is no README gets a page of its own, from `SIDECAR_TEMPLATE`, with or without `separate`. Its `docname` on the folder page is relative to the output folder of that page (`guide-md`).
- **With `separate`,** every listed file gets a page of its own, from `OBJECT_TEMPLATE`. Its `docname` on the folder page is relative to the output folder of that page: `Cls.m`, `@Shape/Shape.m`.
- **Order of the groups,** in every toctree: the root folder, then the folders by their names without case, folder by folder, then by path reference.

### The root page

Both groupings end with one root page, from `ROOT_TEMPLATE`, named `options.tocfile`. It lists the top pages in the order of the groups: the global namespace or the root folder, and each page without a parent. It is made also when nothing is listed; then it lists nothing.

### What a template gets

`NAMESPACE_TEMPLATE`, one page of a namespace:

| Variable               | Value                                                                                                                                      |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `docname`              | the page's name: `demo`, `demo-2`, `global`                                                                                                |
| `children`             | the names of the child pages, in order; empty on a ranged page                                                                             |
| `parts`                | the names of the ranged pages, in order, on every page of a split group; empty when the group is not split                                 |
| `part`                 | the number of this ranged page, from 1; `None` on the group's own page, which holds the description                                        |
| `title`                | the title, with the range on a ranged page                                                                                                 |
| `namespace`            | the namespace's MATLAB name; `None` for the global namespace                                                                               |
| `kind`                 | `"namespace"` or `"global"`                                                                                                                |
| `first`, `last`        | the numbers of the first and the last item on this page, from 1 across the pages; both 0 on a page without items, such as an overview page |
| `sections`             | pairs `(title, files)`, a tuple of `ListedFile`, for the sections on this page                                                             |
| `sidecars`             | the `ListedSidecar` on this page, with `docname` `None`                                                                                    |
| `sidecar_section`      | `model.SIDECAR.section`, the title of the section of sidecar docs                                                                          |
| `separate`, `maxdepth` | the options                                                                                                                                |

`FOLDER_TEMPLATE`, one page of a folder, gets `docname` (`+demo/index`, `+demo/index-2`, and `root` for the root folder, or `~72oot` as above), `title`, `children`, `parts`, `part`, `first`, `last`, `sections`, `sidecars` (each with its `docname`), `sidecar_section`, `separate` and `maxdepth` as above, and:

| Variable  | Value                                                                                                      |
| --------- | ---------------------------------------------------------------------------------------------------------- |
| `ref`     | the text of the folder's path reference: `/+demo/`, `/`                                                    |
| `kind`    | `"root"` for the project root, `"namespace"` for a folder with a `FolderRecord.namespace`, else `"folder"` |
| `is_root` | whether it is the project root                                                                             |
| `readme`  | on the folder's own page, the text of the path reference of its README; else `None`                        |

The names in `children` and `parts`, and each `docname` of a folder page, are relative to the output folder of the page, as a toctree on it reads them: `+sub/index`, `index-1`.

`ROOT_TEMPLATE` gets `docname` (the toc file), `title` (`API reference`), `pages` (the names of the top pages), `folder_index` (whether a page describes a folder or a namespace, so the MATLAB Folder Index is not empty) and `maxdepth`. `OBJECT_TEMPLATE` gets the fields of one `ListedFile` as variables, with `docname` the page's own name. `SIDECAR_TEMPLATE` gets `ref`, `name` and `docname`, the page's own name.

A variable may be added; none is renamed or removed.

## Invariants

- `build_pages` reads no file, gives nothing to a logger and keep nothing between calls. The same index, file types and options give an equal result.
- The module names no object type, no file type and no extension. Every word it shows for an object type is a field of `ObjectType`; its own words are `Global` and `API reference`.
- Every `directive` is `mat:auto` and the name of the file's object type, and every `ref` finds its file from the page that has it, whatever its sidecar docs and help texts hold. Only a current folder or namespace that `rst_prolog` or a user's template sets can change that.
- No two pages have one name, in any letter case, also when `tocfile` is a group's name, `-` and a number (`global-1`, `root-1`). Every name comes from `output_names`, which gets all references of a call at once and escapes a group's name that the root page or a ranged page would share.
- Every page but the root page is an entry of exactly one other page: of `pages`, `children` or `parts`, or as the `docname` of an item.
- Every listed file is on exactly one namespace or folder page, and with `separate` has exactly one page of its own. Every sidecar doc is on exactly one page, as an item or as a README.
- No method file, no file without a classification, no file that is not `listed` and no file that is not `callable` is on a page. Without `options.private`, no private file is; a plain folder below a private one that the search path lists is an ordinary folder.
- Two files with one stem in one folder are both listed (FT1-R10): files are told apart by path reference.
- The ranged pages of a group hold its items in order, `page_size` on each but the last, and `first` and `last` count them without a gap.
- There is exactly one root page, and it is named `options.tocfile`.
- Nothing here is recursive: a namespace may be as deep as the project has it.

## Errors and warnings

| Condition                          | Type         | Message                                              |
| ---------------------------------- | ------------ | ---------------------------------------------------- |
| `options.group` is not in `GROUPS` | `ValueError` | `group must be 'namespace' or 'folder', not <repr>.` |
| `options.page_size` is less than 1 | `ValueError` | `page_size must be 1 or more, not <value>.`          |

`config` has checked both values before `apidoc.command` makes the options.

Warnings, returned in `PageModel.warnings` in the order of this table. All have the subtype `apidoc`, and no path and no line: the message names the files.

| Condition                                                                                                                    | Subtype      | Message                                                                                                                                                                                                |
| ---------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| no group: nothing is listed                                                                                                  | `mat.apidoc` | `no documentable files were found.`                                                                                                                                                                    |
| each `Collision` of `api_page_names`, in the order of `collisions`: with two or more names                                   | `mat.apidoc` | `the output names of <names> in <folder> are equal or differ only by case; conflicting characters are escaped as ~XX.`                                                                                 |
| ... with one name, which equals the folder's own page                                                                        | `mat.apidoc` | `the output name of <name> in <folder> is equal to that of the folder's own page or differs only by case; conflicting characters are escaped as ~XX.`                                                  |
| namespace grouping: namespaces whose names differ only by case, which `namespace_page_names` escapes; by the lower-case name | `mat.apidoc` | `the output names of <names> in the output folder are equal or differ only by case; conflicting characters are escaped as ~XX.`, with the MATLAB names sorted                                          |
| namespace grouping: listed files of one group with one title; by group, then by title                                        | `mat.apidoc` | `<title> is defined by several files in <where>: <references>; the name finds <reference>, and each other one is titled by path.`, or `...; they are titled by path.` when the name finds none of them |

- A file without a classification is left out without a warning of this module: the index stage has reported it (`mat.parse_error`, `... it is left out of folder listings and API pages.`), and the command reports `index.warnings()` as they are.
- `<names>` are `Collision.names`, joined with `, `, and `<name>` is the one name. `<folder>` is `Collision.folder` with `/` at its end, or `the output folder` at the top (`Collision.folder` is `""`).
- A name equal to the folder's own page happens at the top: with `tocfile = "x.m"` and `separate`, the page of the file `x.m` would be the root page. Below the top, the own page is `index`, and the walk refuses a folder named like a `.rst` file, so no index gives one there.
- `<where>` is `namespace <name>` or `Global`. `<references>` are the files' path references, sorted and joined with `, `.

Three more points about the warnings:

- A collision is reported in both groupings: `output_names.md` gives every `Collision` to this warning. Namespaces whose names differ only by case get the same warning, as their folders do in folder grouping.
- No warning says that a file's object type has no directive: every object type of a file has `mat:auto<name>`, and an object type without a `section` says that API pages do not list it.
- The warnings are returned, not logged, and `apidoc.command` gives them to `reporting` with the prefix `[scmd apidoc]`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-APIDOC-01               | Namespace grouping: the pages `global`, `a`, `a.b`, `nmpkg` and the root page with Global first. Sections by `ObjectType.section`. Method files, `Contents.m` and private files are not listed; the files of `@Bad/` and `@OldStyle/`, which have no class file, are. The four files that are not callable are on no page. `nm_shared` in two folders, with one warning: the title and the directive of the file that the name finds have the name, those of the other its path. The root page lists only the top namespaces, and `a` lists `a.b`. | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-APIDOC-02               | Folder grouping: one page per folder with callable files, so none for `+for/`, the root folder's `root`, class folders on the page of the folder above, Classes before Functions, no warning for `nm_shared`. `separate` in namespace grouping: one page per file, and each `docname` in a toctree. A folder page lists the folders below it, and the root page only the top folders.                                                                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-APIDOC-05               | `private`: `/private/nm_priv.m` and `/@ApCls/private/ap_cls_helper.m` on Global, `/+nmpkg/private/pk_priv.m` on `nmpkg`. `page_size = 4`: the overview page `global`, alone on the root page, and `global-1` to `global-3` with ranges in the titles. `maxdepth`. `tocfile = "global"`: the root page is `global` and Global is `~67lobal`.                                                                                                                                                                                                        | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-APIDOC-06               | Sidecar docs as items of their namespace's page, sorted by name without case, a README among them; a private file left out.                                                                                                                                                                                                                                                                                                                                                                                                                        | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| CH-APIDOC-08               | `thing.m` and `thing.mlapp`: both listed, each under its own object type's section and directive, with one warning. The name finds the app, so the function is titled by path.                                                                                                                                                                                                                                                                                                                                                                     | As pinned. FT1-R8 (ready) leaves it: each file is named by its own file type, and both names are `thing`. CHF-41 (ready) is resolved: in a build of the pages, both sections keep their implicit targets, since the `domain` of 1.0 gives the object's signature no name that a title can share. The page that is written stays as pinned; `test_the_sections_of_one_name_keep_their_targets` builds the Global page of the two files and finds no `dupnames`. |
| CH-APIDOC-09, CH-QSTART-06 | A file that cannot be read is left out.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Changes: the one warning is the index stage's `mat.parse_error`, with the text a build gives, in place of a `mat.apidoc` warning with a text of its own.                                                                                                                                                                                                                                                                                                       |
| CH-QSTART-04               | The warnings for `helper` and `thing`, each in two files, when `quickstart.command` writes the first API pages.                                                                                                                                                                                                                                                                                                                                                                                                                                    | Changes with CHF-45 (ready): the `.mlapp` file that is no zip container has no classification and is left out of the API pages. The two warnings are as pinned.                                                                                                                                                                                                                                                                                                |
| CH-FTYPE-05                | The scenario builds its pages by hand; `test_an_app_that_cannot_be_read_is_on_no_page` gives such files to `build_pages`, each beside a valid file of the same name and another type, in both groupings and with `separate`.                                                                                                                                                                                                                                                                                                                       | Changes with CHF-45 (ready): the file that is no zip container and the empty file have no classification and are left out of API pages. On `big-update` they were listed as apps.                                                                                                                                                                                                                                                                              |

No scenario covers folder grouping with sidecar docs, a README, `separate` or ranged pages; a collision of output names; a namespace in two folders; branches that meet at a folder or namespace without files; an object type of a file type's own with a `section`; or a project with nothing to list. Unit tests cover them on indexes built from small trees, with the made-up file type of the test suite for the sections, and a table test compares the variables of each template with the tables above.
