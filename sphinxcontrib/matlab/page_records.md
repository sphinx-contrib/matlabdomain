# `page_records`

## Purpose

What each page holds between builds, and the rules that read it. Sphinx keeps one `PageRecords` in `env.domaindata["mat"]`. For every page it holds:

- the objects the page describes;
- the **project files** and **sidecar docs** the page rendered, or read to know which **members** a class has, each with its stamp and its parse-stage warnings;
- whether the page looked a name up, and whether it links to MATLAB objects;
- the missing targets of the sidecar docs it rendered.

For every output it holds whether the output is in step with the doctrees, and the pages stored for it.

From that data, pure rules answer five questions:

1. Which pages must be read again (`outdated`).
2. Which description of an object the links go to (`described_objects`, `description`, `names`).
3. Which descriptions are duplicates (`reconcile`).
4. Which parse-stage warnings a build reports (`parse_warnings`).
5. Which pages an output must write again (`pages_to_write`).

The module promises three things:

- **A build equals a clean build.** After a build, what every page shows of the MATLAB code, links to it included, equals what a build without stored data gives, as long as the callers keep the two contracts of [While a page is read](#while-a-page-is-read).
- **Plain data.** The records pickle and compare by value, so Sphinx can store them and merge them from `-j` workers.
- **Warnings in every build.** `reconcile` and `parse_warnings` give a duplicate description and a parse-stage warning in every build until their cause is gone, also when no page was read. `domain` reports them at `env-updated`.

It reads no file, gives no warning to Sphinx and knows no file type.

## Layer and imports

Layer 8.

- Imports: `index`, `resolution`, `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`, `pathlib`, `typing`).
- Imports no Sphinx and no docutils.
- Called by: `domain`, which holds one `PageRecords` in `env.domaindata["mat"]` and calls `purge` (`clear_doc`), `merge` (`merge_domaindata`), `outdated` (`env-get-outdated`), `reconcile` and `parse_warnings` (`env-updated`), `names`, `described_objects` and `description` (roles, `get_objects`, the folder index), `note_described`, `note_lookup` and `note_link` (directives and roles); the documenters and `sidecars`, through `domain.of(env)` (`note_rendered`, `note_lookup`, `note_described`, and `sidecars` also `note_missing`); `html_output` (`pages_to_write`, `replace_output_pages`); `api_check.builder` (`rendered`, `missing_targets`).
- Calls at run time: nothing it does not import. Of a `ProjectIndex` it reads `stamp()`, `files`, `methods()`, the search path of its settings and the `unreadable` flag of a file's record; of a `Changes`, `affects_lookups`.

## Public interface

While Sphinx reads a page, the directives, roles, documenters and `sidecars` note what the page does: `note_described`, `note_rendered`, `note_lookup`, `note_link` and `note_missing`. Between pages and processes, `domain` calls `purge` and `merge`. Before reading, `domain` calls `outdated`; after reading, it calls `reconcile`, `parse_warnings` and `names`, and the outputs call `pages_to_write` and `replace_output_pages`. Callers change the data only through the methods.

A page is named by its Sphinx document name, a `str`. The module gives these names no meaning; it sorts them as texts.

### What is stored

```python
@dataclass(frozen=True)
class Described:
    reference: PathReference
    matlab_name: str | None
    object_type: str
    page: str
    anchor: str
    path: Path
    line: int | None = None
    title: str = ""
    synopsis: str = ""
    platform: str = ""
    deprecated: bool = False
    inherited: bool = False


@dataclass(frozen=True)
class RenderedFile:
    stamp: Stamp
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class Output:
    builder: str
    folder: str


@dataclass(frozen=True)
class MissingTarget:
    sidecar: PathReference
    image: bool
    target: str
    path: Path
    line: int | None = None


@dataclass
class PageRecords:
    described: dict[str, tuple[Described, ...]]
    rendered: dict[str, dict[PathReference, RenderedFile]]
    lookups: set[str]
    linking: set[str]
    missing: dict[str, tuple[MissingTarget, ...]]
    in_step: set[Output]
    output_pages: dict[Output, frozenset[str]]
```

**`Described`** is one description of one object on one page: of a file's object, a **member**, a **folder object**, a **namespace object** or a **sidecar doc**, written by hand or by an auto directive.

- `reference`, `matlab_name`: the object's **path reference** and MATLAB name; `None` for an object without a MATLAB name.
- `object_type`: the name of its **object type** (`ObjectType.name`), never the `ObjectType`, so the data loads without a file type's module.
- `page`, `anchor`: the page and the id on it that a link goes to. The caller gives the anchor: `naming.anchor(reference)` for an object, `naming.sidecar_anchor(reference)` for a sidecar doc.
- `path`, `line`: where the description is written: the absolute path of the file (the page's source, a file it includes, or the sidecar doc) and the line of the directive. For content an auto directive made, they are those of the outermost auto directive on the page. `line` is `None` when it is not known.
- `title`: the title of a sidecar doc, which a link to it shows. `synopsis`, `platform`, `deprecated`: the options of a folder object or a namespace object, for the folder index and the title of a link to it. All four are empty for other objects.
- `inherited`: whether the class of a member inherits it, and does not declare it. The code says so when the page is read; a role that takes no members looks past such a member when a page is written (`domain.md`, "Resolving").

**`RenderedFile`** is a project file or sidecar doc that a page rendered, or that it read to know which members a class has, for one it describes by hand or one that a role names: the `index.Stamp` it had then, and the parse-stage warnings of that file.

**`MissingTarget`** is a link or an image of a rendered sidecar doc whose target does not exist: the sidecar doc, whether it is an image, the target as written, and the file and line it is written in (the sidecar doc or a file it includes). `sidecars` notes what `embedded.Parsed.missing` holds; the **API check** reads them.

**`Output`** is one builder writing into one folder. `folder` is the absolute path of the output folder as a text with `/`, in the case-folded form of the system (`os.path.normcase`); the caller makes it.

**`PageRecords`** holds them all. Every field has an empty default. The first five fields are per page:

| Field       | What it holds for a page                            |
| ----------- | --------------------------------------------------- |
| `described` | its descriptions, in the order they were noted      |
| `rendered`  | the files it rendered                               |
| `lookups`   | the page, when it looked a name up                  |
| `linking`   | the page, when it links to MATLAB objects           |
| `missing`   | the missing targets of the sidecar docs it rendered |

The last two, `in_step` and `output_pages`, are per output.

The fields are named because `Described`, `RenderedFile`, `Output`, `MissingTarget` and `PageRecords` are the stored classes of this module. They are listed with exactly these fields beside `domain.DATA_VERSION` (decision 27), in `tests/test_stored_data.py`, which reads the version from the spec of `domain` until that module is built. `Stamp`, `ProjectWarning` and `PathReference` are stored inside them and are listed by their own modules. What `note_described` compares a description with is made from `described` when a page needs it. It is not stored and plays no part in comparison.

### While a page is read

```python
def note_described(self, description: Described) -> bool: ...
def note_rendered(
    self,
    page: str,
    reference: PathReference,
    stamp: Stamp,
    warnings: Iterable[ProjectWarning] = (),
) -> None: ...
def note_lookup(self, page: str) -> None: ...
def note_link(self, page: str) -> None: ...
def note_missing(self, page: str, missing: MissingTarget) -> None: ...
def missing_targets(self) -> tuple[MissingTarget, ...]: ...
```

- `note_described` adds a description to its page. It returns `True` when the page had no description of that object yet; the directive then writes the anchor and the index entry. With `False` the directive writes neither, so a page never has one id twice. The description is stored either way, so `reconcile` can report it. The cost of a call does not grow with the page: the objects of a page are kept in a set.
- `note_rendered`: the page shows something of the content of this project file or sidecar doc, or needs to know which members its class has: for a member it describes by hand, or for a role that could name one. For a class these are the files of its superclasses too. A page that describes only the file by hand does not note it. `stamp` is `index.stamp(reference)` and `warnings` are the warnings of `objects.Loaded.warnings` whose `path` is this file, or one warning about a name in its text (`domain.note_text_warning`); none for a file that only a role needs, since the page shows nothing of it. A second note for the same page and file replaces the stamp and adds the warnings it does not have yet.
- `note_lookup`: the page asked the project index for something while it was read. Called by a documenter for its argument and when its **help text** looked names up (`help_text.Rendered.looked_up`), by `mat:autosidecar` for its argument, by a hand-written directive that looks its file, folder or namespace up in the index, found or not, and for a role whose text could name a member of a class.
- `note_link`: the page has a role of the `mat` domain or an `:any:` role. A role is resolved when its page is written, not when it is read, so it is no lookup, but for one whose text could name a member of a class: what the class inherits is worked out while the page is read.
- `note_missing`: a sidecar doc that the page rendered has a link or an image without a target.
- `missing_targets()` gives the missing targets of all pages, each once however many pages rendered the sidecar doc. They are sorted by the text of the sidecar doc's reference, then by path and line, then by target and image. `api_check.builder` reads them, and with `rendered` it knows which pages rendered a sidecar doc.

Two contracts on the callers keep `outdated` exact:

1. A documenter notes as rendered every file whose parsed content it used: each of `Loaded.files`, the files of every superclass of a class whose members it lists, and a file whose members the help text asked for, with those of its superclasses.
2. A documenter that lists the files of a folder or a namespace (`:members:`) notes as rendered every project file directly in it, the files it leaves out included, because whether a file is listed can change with its content.

### Between pages and processes

```python
def purge(self, page: str) -> None: ...
def merge(self, pages: Iterable[str], other: PageRecords) -> None: ...
```

- `purge` removes everything the five per-page parts hold of the page. `domain` calls it from `clear_doc`, before a page is read again or when it is removed.
- `merge` replaces, for each page in `pages`, the five per-page parts with those of `other`. A page that `other` has nothing of ends with nothing. `domain` calls it from `merge_domaindata`, with the pages a `-j` worker read.

Neither touches `in_step` or `output_pages`, which only the main process changes.

### The described objects

```python
def described_objects(self) -> tuple[Described, ...]: ...
def description(
    self, reference: PathReference, *, sidecar: bool = False
) -> Described | None: ...
def names(
    self,
    object_types: Iterable[ObjectType],
    index: ProjectIndex,
    syntax: ReferenceSyntax,
) -> NameTable: ...
```

Two descriptions are of one object when the texts of their references are equal and both or neither are of a sidecar doc. The sidecar doc `/Cls.m.md` and the member `md` of `/Cls.m` have one text and are two objects, with two anchors. Links, the inventory and the folder index use one of them, the **chosen description**:

- in general, the first one noted on the last page, in the order of the page names;
- for a sidecar doc, the first one on the first page.

For example, `f.m` described on `api/a` at line 3 and line 9 and on `guide` at line 4 is chosen on `guide`, line 4, whatever order the pages were read in.

- `described_objects`: the chosen description of every object, sorted by the text of the reference.
- `description`: the chosen description of the object with that reference text, or `None`; with `sidecar=True`, of the sidecar doc with it.
- `names`: the name table of the objects the pages describe, for `resolution.resolve`: one `Entry` for each chosen description but those of sidecar docs, in the order of `described_objects`, with an empty `member_separator`, since members are rows of their own. The table has the search path, the method files and the properties beside a method file of `index`. An entry is `by_hand` when the index has no file for it: an object without a file, or one that a page describes with the `:reference:` of a file that the project does not have. A folder object and a namespace object never are. `object_types` are all object types of the build: those of the file types and the core's. A stored type name that none of them has gives `object_type=None`. `domain` passes the arguments, makes the table once after reading and does not store it.

### The rules

```python
def outdated(self, changes: Changes, index: ProjectIndex) -> set[str]: ...
def reconcile(self) -> list[ProjectWarning]: ...
def parse_warnings(self) -> list[ProjectWarning]: ...
def pages_to_write(
    self,
    output: Output,
    pages: Iterable[str],
    before: tuple[Described, ...],
    changed: bool,
    moved: bool = False,
) -> set[str]: ...
def replace_output_pages(
    self, output: Output, pages: Iterable[str]
) -> frozenset[str]: ...
```

#### `outdated`: the pages to read again

It works from the index of this build and its `changes` against the last one. A page is read again when one of these holds:

1. It rendered a file whose stored stamp is not `index.stamp(reference)`. A file that is gone has no stamp there.
2. It rendered a file whose record in the index is `unreadable`. This holds in every build.
3. It looked a name up and `changes.affects_lookups` is true.

| What changed                                                                                     | Pages read again                                                                 | Why no other page                                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| the content of a project file or a sidecar doc                                                   | those that rendered it (1)                                                       | No name changed, so every lookup finds what it found. A page that did not note the file shows nothing of its content, and describes and names no member of its class or of a subclass; a link to it shows its name and goes to the same anchor. |
| a file, a folder or a sidecar doc was added, removed or moved, or a file got another object type | every page that looked a name up (3), and those that rendered a removed file (1) | A page without a lookup has hand-written text and roles that name no member of a class. Its roles are resolved when it is written, and `pages_to_write` names it.                                                                               |
| a file cannot be read                                                                            | those that rendered it, in every build (2)                                       | Only they show that it has no content.                                                                                                                                                                                                          |
| a `matlab_*` value, or the page's own source                                                     | Sphinx's rule                                                                    | Not this module's.                                                                                                                                                                                                                              |

Rule 3 reads every page with a lookup again, not only those whose names the change touches. A new file can change what any name finds, through a **private folder**, a class folder or a second file of one name, which it shadows or which shadows it. A folder listing and a namespace listing are covered by it, because their documenter looks its argument up.

#### `reconcile`: the duplicates

It returns one `mat.duplicate` for every description that is not the first of its object, on its page or among the pages:

- A second or later description on a page names the first one on that page.
- The first description on a page names the first description on the page before it, in the order of the page names, among the pages that describe the object.
- Folder objects, namespace objects and sidecar docs are left out of the second rule: describing one on several pages is no duplicate. Twice on one page still is. The object type that decides it is that of the later description.

The warnings are sorted by path, line and reference text. `reconcile` runs at `env-updated`, in the main process, in every build, so the warning stays until one description is removed. The message is in Errors and warnings.

#### `parse_warnings`: the warnings of the parse stage

It returns the parse-stage warnings of every file that any page holds as rendered, each file once. The files are sorted by the text of their references (two references with one text by their parts). A file's warnings are those its pages hold, each once, in the order of the page names.

It runs at `env-updated`, in the main process, in every build. A page that was not read again still holds its files' warnings, so a warning stays until its cause is gone. A `-j` build gives the same list, because the workers' notes come back through `merge` before it runs.

#### `pages_to_write`: the pages an output must write again

It gives the pages an output must write again besides those Sphinx names itself, and brings `in_step` up to date. `pages` are all pages of the project, `before` is what `described_objects()` gave before reading, `changed` says that a page was read or removed in this build, and `moved` that the files of the project changed what a role finds or shows (`domain.links_moved`).

1. When `output` is not in `in_step`, the result is every page: another builder changed the doctrees since this output was written.
2. Otherwise, when `moved`, or when the described objects differ from `before` in reference, page, anchor, object type, MATLAB name, title, synopsis, platform, deprecated or inherited, the result is the pages in `linking`: a link on them may go elsewhere now, or show another title. The title of a link to a folder object or a namespace object shows its synopsis, platform and deprecated (`domain.md`, "Resolving"). Only `path` and `line` change no link.
3. Otherwise the result is empty.

Then, when `changed` or `moved` is true, `in_step` is emptied; then `output` is added to it.

#### `replace_output_pages`

It stores `pages` for the output and returns the pages stored for it before that are not among them. `html_output` uses it for the **API pages** that are gone.

## Invariants

- After a build, the content of every page equals what a build without stored data gives. `outdated` with the two contracts on the callers is what makes it true.
- The stored data holds no `ObjectType`, no parsed object, no docutils node and no callable; it can be pickled and compared by value.
- After `purge(page)` no part holds anything of the page. After `merge(pages, other)` each of those pages holds exactly what `other` holds of it.
- A serial build and a `-j` build end with equal `PageRecords` and get equal lists from `reconcile` and `parse_warnings`.
- `described_objects`, `names`, `reconcile` and `parse_warnings` depend on what was noted, never on the order in which pages were read.
- `note_described` returns `True` at most once for one object on one page.
- `reconcile` and `parse_warnings` change nothing; calling them twice gives the same lists.
- A file's parse-stage warnings are in `parse_warnings()` once, however many pages rendered it.
- `outdated` returns only pages the records hold, and never a page that has neither a rendered file nor a lookup.
- The module names no file type and no extension. It knows three object types by name, `model.FOLDER`, `model.NAMESPACE` and `model.SIDECAR`, for the exceptions stated above.
- No function recurses, and nothing is kept outside the `PageRecords` it is called on.

## Errors and warnings

The module raises no exception of its own and gives no warning to Sphinx. `domain` passes the lists to `reporting.warn_all`.

| Condition                                                       | Subtype         | Message                                                                            | Location                                   |
| --------------------------------------------------------------- | --------------- | ---------------------------------------------------------------------------------- | ------------------------------------------ |
| an object is described a second time, on one page or on another | `mat.duplicate` | `duplicate object description of <reference>, other instance in <place>, <advice>` | `path` and `line` of the later description |

`<reference>` is the text of the path reference. `<place>` is where the other description is written, worded here because the message holds it: `Described.path` with `/` on every system (`Path.as_posix()`), then `:<line>` when the line is known. It has the form of a location that `reporting` words: `<src>/index.rst:10`.

`<advice>` is `remove one of them` when the later description is of a sidecar doc, which `mat:autosidecar` describes wherever it renders it, and which has no `:no-index:`; `use :no-index: for one of them` otherwise.

The parse-stage warnings of `parse_warnings` are returned as the file types and `objects` made them; this module changes neither text nor location.

Both lists are reported in every build, as the warnings of the index stage are, so a build with `-W` fails until the cause is gone.

## Scenarios

| Scenario          | What it shows of this module                                                                                                                                                                                                               | Status                                                                                                                                                                                                                                     |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CH-INCR-01        | After an edit of a function's help text, `outdated` gives only the page that rendered the file, not the page with roles to it.                                                                                                             | As pinned.                                                                                                                                                                                                                                 |
| CH-INCR-02        | After a `.m` file is added, every page that looked a name up is read again: the pages with auto directives for code, the page with a hand-written `mat:autosidecar`, and the page with roles, since one of them names a member of a class. | Changed with CHF-34, for the page with `mat:autosidecar`, and with the inherited members, for the page with roles.                                                                                                                         |
| CH-INCR-03        | After a file is removed and another moved, the same pages are read again, and the page with roles follows the described objects.                                                                                                           | Changed as CH-INCR-02.                                                                                                                                                                                                                     |
| CH-INCR-04        | A changed config value: Sphinx reads every page or none; `outdated` adds nothing.                                                                                                                                                          | As pinned for this module.                                                                                                                                                                                                                 |
| CH-INCR-05        | A `conf.py` appears beside a sidecar doc that a page rendered.                                                                                                                                                                             | Changes with E2E-F6 (ready): the sidecar doc is in `sidecars_removed`, so every page with a lookup is read again, and the page that rendered it by rule 1; the build equals a clean one.                                                   |
| CH-INCR-06        | A `-j 2` build, clean and after an edit, gives the pages and the sorted warnings of a serial build: `merge` and the two lists of `env-updated`.                                                                                            | As pinned.                                                                                                                                                                                                                                 |
| CH-INCR-07        | After another builder read a page, the HTML output is not in `in_step` and every page is written.                                                                                                                                          | As pinned.                                                                                                                                                                                                                                 |
| CH-INCR-08        | After an edit of a class file, `outdated` gives the page that describes two of its members by hand, and the page with a role to a member of the class.                                                                                     | Changed: the page with the role is read too.                                                                                                                                                                                               |
| CH-ANCHORS-08     | A function described on two pages: `mat.duplicate` at `other.rst:4` naming `index.rst:10`; roles go to the last page. The same function twice more on one page. A method and a file with one reference text.                               | Changes with CHF-18 (ready): each later description on the page gives `mat.duplicate` naming the first on it. The text `/Odd.m.m` is the method `m` of `/Odd.m`, so no page can describe the file of that name (CHF-19), an accepted cost. |
| CH-NSPACE-04      | A folder described by `mat:folder` and again by `mat:autofolder` on one page.                                                                                                                                                              | Changes with CHF-18 (ready): the second gives `mat.duplicate`.                                                                                                                                                                             |
| CH-CLASS-11       | A member described again by `mat:autoattribute` on the page of its class.                                                                                                                                                                  | Changes with CHF-18 (ready): the second gives `mat.duplicate`.                                                                                                                                                                             |
| CH-FAULT-01 to 05 | Single builds: every warning of a rendered file appears once, though several pages may render it.                                                                                                                                          | As pinned.                                                                                                                                                                                                                                 |

No scenario gives a `mat.*` warning in a second build (module-map notes, flag F10): the project of CH-INCR has no parse-stage warning and no duplicate, and CH-FAULT runs single builds. Unit tests on a `PageRecords` built by hand cover that, and also `purge` and `merge` on every part, a sidecar doc on two pages, a duplicate on three pages, a listing whose left-out file changes, and each row of the table of `outdated`.
