# `index`

## Purpose

The index stage. `build` walks the **project** and makes a record for every file that a listed folder brings and the exclude patterns keep: its **classification** and its **MATLAB name**. It also makes the records of folders, **namespaces** and **sidecar docs**. It gives `resolution` the name table of the project with its **search path**, and says where the text of a file stands. `domain` builds the index at `builder-inited` in every build; until `domain` arrives in PR 4, `extension` does it, in its `builder-inited` callback. The tools `apidoc` and `quickstart` build the same index without Sphinx.

The module promises three things:

- **No objects.** It asks each file's **file type** only through the guard of `filetype`, for the classification and the names, and stores no parsed object. It parses one kind of file, a class with method files, for the keys of its properties ("The properties of a class", below). A file type may parse a file to classify it; the `.m` file type does so only where the first line of code cannot settle it (see `filetypes/m/file_type.md`).
- **Plain data.** `ProjectIndex` is plain data for `env.domaindata["mat"]`. It holds an object type by its name, never an `ObjectType`, and no text and no parsed object, so stored data loads whatever the file types are.
- **Kept work.** A file keeps its classification from the last build, and is not read again, while its stamp, its siblings and its read settings are unchanged and it could be read last time ("What is kept", below). The module hides what is kept from the last build and when a file is read again.

## Layer and imports

Layer 6.

- Imports: `walk`, `resolution`, `filetype`, `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`, `pathlib`, `typing`).
- Imports no Sphinx and no docutils.
- Called by: `domain` (`build` and `changes` at `builder-inited`), `objects`, `page_records` (`Changes`, the stamps), `documenters`, `class_documenters`, `folder_documenters`, `sidecars`, `api_check.builder`, `apidoc`, `quickstart`.
- Calls at run time: `walk.walk`; `naming.bringing_folder`; `classify` and `name` of each file type, only through `filetype.classify_file` and `filetype.name_file`; `parse`, only through `filetype.parse_file`.

## Public interface

A caller gives `build` the settings, the file types and the last index, and gets a `ProjectIndex`: the records of the files, folders, namespaces and sidecar docs, the lookups by folder, the warnings of the index stage, and the name table. `changes` compares two indexes, so that `page_records` can tell which pages to read again. Nothing changes an index after `build` returned it.

### The records

All are frozen dataclasses that compare by value and can be pickled.

```python
@dataclass(frozen=True)
class Stamp:
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class FileRecord:
    reference: PathReference
    path: Path
    stamp: Stamp
    siblings: tuple[str, ...] = ()
    member_separator: str = ""
    object_type: str | None = None
    listed: bool = False
    folder_help: bool = False
    help_only: bool = False
    unreadable: bool = False
    refused: bool = False
    warnings: tuple[ProjectWarning, ...] = ()
    matlab_name: str | None = None
    callable: bool = False
    not_callable_reason: str = ""
    class_member: bool = False
    method_of: PathReference | None = None
    private: bool = False
    reads_as_member: bool = False
    name_warnings: tuple[ProjectWarning, ...] = ()

    def project_file(self) -> ProjectFile: ...
    def classified(self, file_types: FileTypes) -> Classified: ...
```

`FileRecord` is one project file. `reference`, `path`, `stamp` and `siblings` come from the walk; `member_separator` comes from its file type.

- `object_type`: the classification, as the name of an **object type**. It is `None` when the file has none: its file type gave none, or a guarded call returned `Failed`.
- `listed`, `folder_help`, `help_only`: as in `filetype.Classified`. A file without a classification is not `listed`, so folder listings and **API pages** leave it out. It is neither `folder_help` nor `help_only`.
- `unreadable`: the file could not be read. A page that rendered it is read again in every build.
- `refused`: its file type read it, gave no object type and did not call it `invalid`: the file is not of that type after all, such as a `.mlapp` file that is no zip container.
- `warnings`: those of the classification: the file type's own, or the one of a `Failed`.
- `matlab_name`, `callable`, `not_callable_reason`, `class_member`: as in `filetype.FileName`.
- A file that its file type `refused` is no MATLAB object, and has no MATLAB name: `callable` is false, `not_callable_reason` is `its file type gave it no object type`, and a directive finds it only by its path reference. So it does not share a name with a file of another type, such as `Broken.m` beside a `Broken.mlapp` that is no zip container.
- Another file without a classification, one that cannot be read, whose guarded call returned `Failed`, or that its file type calls `invalid`, such as a `.m` file with `function = 1;`, is still named, so a directive still finds it by name. `naming.matlab_name` names it from its placement and stem alone, without what it defines. Then:
  - `callable` is whether it has that name;
  - `not_callable_reason` is `naming.not_callable_reason`;
  - `class_member` is false.
- A file without a classification gets no `mat.not_callable`.
- `method_of`: for a **method file** of a **class folder**, the reference of the file that defines the class (below).
- `private`: a folder above the file is a **private folder**. But a plain folder below a private folder that the search path lists is an ordinary folder, as MATLAB takes it (`tests/matlab_runs/matlab-checks-19.md`, section 3b): with `/private/x/` in `matlab_src_search_path`, `/private/x/ax.m` is not private, and `/private/x/private/p.m` is. The rule is on the folder that brings the file (`naming.bringing_folder`): the file is private unless that folder is in `matlab_src_search_path`, below every private folder above the file. So a folder that only `matlab_src_off_path_folders` lists keeps its files private, also below a listed one: with `/private/x/z/` in it, `/private/x/z/f.m` is private.
- `reads_as_member`: the text of the reference is that of a member of another file (CHF-19, below).
- `name_warnings`: those of `FileName` (`mat.not_callable`).
- `properties`: for the class of a class folder with method files, the keys of the properties its file declares, in their order. `None` for every other file, and when the parse failed.
- `project_file()`, `classified(file_types)`: the two arguments `filetype.parse_file` needs. `classified` takes the `ObjectType` from `file_types` by name.

```python
@dataclass(frozen=True)
class FolderRecord:
    reference: PathReference
    path: Path
    namespace: str | None = None
    private: bool = False
    unreadable: bool = False
    sphinx_project: bool = False
    class_file: PathReference | None = None
    help_file: PathReference | None = None


@dataclass(frozen=True)
class NamespaceRecord:
    reference: PathReference
    matlab_name: str
    folders: tuple[PathReference, ...]


@dataclass(frozen=True)
class SidecarRecord:
    reference: PathReference
    path: Path
    stamp: Stamp
```

`FolderRecord` is one folder of the walk, whatever its `naming.FolderKind`. The project root has one too.

- `namespace`: `naming.folder_namespace` of its placement. That is the MATLAB name of the namespace it is a folder of, or `None`.
- `private`: that of the folder's reference, as for a file in it. So a private folder is `private` itself.
- `unreadable`, `sphinx_project`: the walk's.
- `class_file`: for a class folder, the first file directly in it, in walk order, that meets both conditions; `None` for a class folder without such a file, and for every other folder:
  - its stem is the folder's name without `@`;
  - its object type has the object class `model.ClassObject` or one derived from it.
- `help_file`: the first file directly in the folder whose classification says `folder_help`.

A file is a **method file**, and its `method_of` is its folder's `class_file`, when all of these hold:

- it is directly in that folder, and is not the class file;
- its `FileName.class_member` is true: `/@Box/bad-name.m`, which no code can call, stays a function of its own, while `/+for/@Box/open.m` is a method file of a class that is not callable either;
- its object type has the object class `model.FunctionObject` or one derived from it.

A file in a private folder of a class folder is never one (decision 24). `objects` puts method files into their class.

For example, take this class folder:

```text
@Box/
    Box.m          classdef Box
    open.m         function open(box)
    private/
        tidy.m     function tidy(box)
```

- The record of `/@Box/` has the `class_file` `/@Box/Box.m`.
- `/@Box/open.m` is a method file: its `method_of` is `/@Box/Box.m`. Its entry in the name table has no MATLAB name, so `Box.open` is found through the class.
- `/@Box/private/tidy.m` is `private`. It is no method file, because it is not directly in the class folder.

`NamespaceRecord` is one namespace: `naming.namespace_reference` of its name, the name, and the references of its **namespace folders**, sorted by text. A `+` folder that gives no names belongs to no namespace: one inside a class folder, one in a private folder (`/private/+q/`), one whose name is no identifier, or one whose run starts with a keyword (`/+for/`, `/+for/+a/`).

`SidecarRecord` is one sidecar doc. It is not read, not named and not classified, so it never competes with code for a name.

### The index

```python
@dataclass(frozen=True)
class ProjectIndex:
    settings: ProjectSettings
    files: Mapping[PathReference, FileRecord]
    folders: Mapping[PathReference, FolderRecord]
    namespaces: Mapping[str, NamespaceRecord]
    sidecars: Mapping[PathReference, SidecarRecord]
    walk_warnings: tuple[ProjectWarning, ...] = ()
    missing: tuple[MissingFolder, ...] = ()

    def files_in(self, folder: PathReference) -> tuple[FileRecord, ...]: ...
    def folders_in(self, folder: PathReference) -> tuple[FolderRecord, ...]: ...
    def sidecars_in(self, folder: PathReference) -> tuple[SidecarRecord, ...]: ...
    def stamp(self, reference: PathReference) -> Stamp | None: ...
    def selection(self) -> Selection: ...
    def warnings(self) -> tuple[ProjectWarning, ...]: ...
    def names(self, file_types: FileTypes) -> NameTable: ...
    def methods(self) -> dict[PathReference, PathReference]: ...
    def method_files(self) -> dict[PathReference, PathReference]: ...
    def beside_properties(self) -> dict[PathReference, PathReference]: ...
    def member_of(
        self, reference: PathReference
    ) -> tuple[PathReference, str] | None: ...
    def parsed(self, reference: PathReference) -> ParsedFile | Failed | None: ...
    def changes_key(self, file: PathReference) -> PathReference | None: ...
    def text_context(self, file: PathReference) -> Context: ...
```

The mappings are in walk order. `namespaces` is keyed by MATLAB name and sorted by it.

- `settings`: the settings the index was built with. `settings.read_settings(file_type)` is what each file of that file type was classified with, and what `objects` parses it with.
- `files_in`, `folders_in`, `sidecars_in`: what is directly in a folder, in walk order. `files_in` gives every file: listed or not, classified or not, and both of two files with one stem (FT1-R10). The caller filters.
- `stamp`: the stamp of a project file or a sidecar doc; `None` when the index has neither.
- `missing`: the listed folders that do not exist, as `walk` gives them (`walk.MissingFolder`).
- `selection`: the `walk.Selection` of `settings`, which tells why a file that exists is not in the project. It is made once and left out of the pickle and of comparison.
- `warnings`: every warning of the index stage, in this order. The caller gives them to `reporting`, in every build.
  1. the walk's warnings, in walk order;
  2. each file's classification warnings, in walk order;
  3. each file's `name_warnings`, in walk order.
- `names`: the name table for `resolution`, with the folders of `settings.search_path` in their order: one `Entry` for each folder of the project, then one for each namespace, then one for each file. The folders and the files are in walk order.
  - A file's entry has its reference, its MATLAB name, its `ObjectType` (`None` without a classification), its member separator and the `precedence` of its file type.
  - The entry of a method file (with `method_of`) has no MATLAB name. It is found as a member through its class, by the path of the class's file or by its own path (`methods`).
  - A file with `class_member` in a class folder without a `class_file` keeps its MATLAB name, a function's. Old-style classes are not supported (CHF-11, wontfix).
  - A folder's entry has the type `model.FOLDER` and, as its MATLAB name, `FolderRecord.namespace`. A folder with no project file and no sidecar doc in it or below it has no entry, since the project does not have it: a folder of images, say. The project root always has one, and so has a folder that is `unreadable`.
  - A namespace's entry is its **namespace object**: the reference and the name of its `NamespaceRecord`, with the type `model.NAMESPACE`. Its folders may be on the search path or not.
  - Sidecar docs have no entry; they are found in `sidecars`.
  - The table holds `ObjectType` values, so it is not stored. It is kept on the instance for the `FileTypes` it was made with, and left out of the pickle and of comparison.
- `methods`: for each method file whose stem can be a member key (`naming.is_member_key`), the reference of its method: `/@Box/open.m` gives `/@Box/Box.m.open`. Beside a property of its name the method keeps the reference of its file, so `/@Box/area.m` gives itself (`beside_properties`). `names` gives it to the name table, and `domain` to the table of the described objects.
- `method_files`: `methods`, turned round: the method file of each method that has one.
- `beside_properties`: for each property that has a method file of its name beside it, that file: `/@Box/Box.m.area` gives `/@Box/area.m`. MATLAB has both members (`tests/matlab_runs/matlab-checks-24.md`, section 1), so each has a path reference of its own: the property the member's, the method that of its file. Of two method files with one stem it is the first in walk order.
- `member_of`: the file and the key of the member that a reference names: `/@Box/Box.m.area` and `/@Box/area.m` both give `/@Box/Box.m` and `area` when both members are there. `None` for a reference that names no member; the path of any other method file is one, which `methods` turns into the member's first. For a member reference it does not say whether the file has the member.
- `parsed`: what the parse of a class gave when `build` needed its properties, so that `objects` does not parse the file again. `None` for every other file, and in another process.
- `changes_key`: the key of the entry in `matlab_src_search_path_changes` for the text of a file, or `None` without one. It is the file itself, else the folder that brings it (`naming.bringing_folder`): the file's own entry replaces that of its folder, and the two are not put together.
- `text_context`: the `resolution.Context` of a file's text, for its help text and for the content of its description:
  - `own_folder` is the file's folder, `namespace` its namespace. A file in a private folder has the namespace of the folder above, and one in a class folder that of its class.
  - `top` and `bottom` are those of its entry.
  - `current_folder` is that of its entry. Without one, a file on the search path has none, and an **off-path file** has the folder that brings it: MATLAB runs such a file from its folder (`tests/matlab_runs/matlab-checks-6.md`, check 1).

  The caller adds the current class and the object types. A file that this file calls has its own context: an entry does not carry over.

`methods`, `method_files`, `beside_properties` and the contexts are worked out once for an index. They and what `parsed` gives are left out of the pickle and of comparison.

### Building and comparing

```python
def build(
    settings: ProjectSettings,
    file_types: FileTypes,
    previous: ProjectIndex | None = None,
) -> ProjectIndex: ...


@dataclass(frozen=True)
class Changes:
    files_added: frozenset[PathReference] = frozenset()
    files_removed: frozenset[PathReference] = frozenset()
    files_changed: frozenset[PathReference] = frozenset()
    files_retyped: frozenset[PathReference] = frozenset()
    folders_added: frozenset[PathReference] = frozenset()
    folders_removed: frozenset[PathReference] = frozenset()
    sidecars_added: frozenset[PathReference] = frozenset()
    sidecars_removed: frozenset[PathReference] = frozenset()
    sidecars_changed: frozenset[PathReference] = frozenset()

    @property
    def affects_lookups(self) -> bool: ...


def changes(previous: ProjectIndex | None, current: ProjectIndex) -> Changes: ...
```

`build` runs in every build. It walks the project, classifies each file, names each file, and makes the records. Settings without a project root give an index without records.

**What is kept.** A file takes its classification from `previous` (`object_type`, `listed`, `folder_help`, `help_only`, `unreadable`, `refused`, `warnings`, `properties`), and is not read, when all of these hold; otherwise `classify_file` is called:

- `previous` was built for the same project root and has a record with the same reference and path (a file whose name changed only in Unicode form keeps its reference, not its path);
- the stamp and the siblings are the same;
- the `ReadSettings` of the file's file type are equal (`==`) in both;
- the record is not `unreadable`;
- the object type it names, if any, is one of the file type's `object_types`.

These are the things `classify` is given. For example, `area.m` beside `area.mexa64` has the sibling `area.mexa64`. Delete the `.mexa64` file, and `area.m` is classified again, though its stamp is the same.

**The properties of a class.** The file that defines the class of a class folder is parsed when the folder has a method file, and the record gets its `properties`. A class whose record of the last build has them is not parsed again. So a method file that is added later finds them, or has the class parsed then. No other class is parsed. After a `Failed` the record has none, each build asks again, and the method files have their members' references; the parse stage reports the failure.

**What is computed again.** Every name: `name_file` is called for every file with a classification, in every build; it reads no file. Also `method_of`, the folder and namespace records, and every warning of the walk and of naming.

**After a `Failed`.** When `classify_file` or `name_file` returns a `Failed`, the file has no classification, and the warning of the `Failed` joins `warnings`. An auto directive that names the file documents it without content. Then:

- With `unreadable`, the file is read again in the next build.
- Without it, the record is kept like any other, with no classification and with its warning, until what `classify` was given changes: a file type gives the same result for the same arguments.

`changes` compares two indexes, for `page_records.outdated(changes, index)`.

- `files_added`, `files_removed`: references only one of them has. `files_changed`: in both, with another stamp. `files_retyped`: in both, with another `object_type`; having none counts as one, so a file that became readable is here. So does a method file whose method has another reference, since its class has a new property of its name or lost it.
- `folders_added`, `folders_removed`, `sidecars_added`, `sidecars_removed`, `sidecars_changed`: the same for folders and sidecar docs.
- `affects_lookups`: something was added or removed, or a file was retyped. Then a name can resolve differently, and every page that looked a name up is read again. A changed stamp alone does not count: only the pages that rendered that file are read again, which `page_records` finds from its own stamps and `stamp()`.
- With `previous` of `None`, or built for another project root, everything of `current` is added and everything of `previous` removed.

## Invariants

- `build` calls a file type only through `classify_file`, `name_file` and `parse_file`, the last only for a class with method files. It gives nothing to a logger and raises nothing for what is on disk.
- A build with an unchanged project, the same settings and the last index as `previous` calls `classify_file` for no file that could be read last time, and returns an index equal to `previous`.
- An index pickles and loads without any file type's module: it holds `str`, `int`, `bool`, `Path`, config values and the dataclasses of `naming`, `model.ProjectWarning`, `walk` and this module.
- Every stored class is a frozen dataclass with exactly the fields above; `domain` keeps them beside `DATA_VERSION`.
- Every key of `files`, `folders` and `sidecars` is the record's reference, and the folder of every file and sidecar doc is a key of `folders`.
- `object_type`, when not `None`, is the name of one of the object types of the file's file type.
- A record with `method_of` names a key of `files` whose record is its folder's `class_file`.
- Every class folder has a `FolderRecord`, with or without a `class_file` (CHF-11).
- `reads_as_member` is true exactly when `naming.parse_reference(str(reference), file_types.syntax()) != reference`.
- `warnings()` gives the same warnings in every build of an unchanged project, whether a classification was kept or made.
- The module names no file type and no extension, and nothing in it is recursive.

## Errors and warnings

| Condition                                                                                                        | Type         | Message                                |
| ---------------------------------------------------------------------------------------------------------------- | ------------ | -------------------------------------- |
| `FileRecord.classified` of a record without a classification                                                     | `ValueError` | `<reference> has no classification.`   |
| `FileRecord.classified` or `ProjectIndex.names` with file types that declare no object type of the record's name | `KeyError`   | the name, from `FileTypes.object_type` |

The index words no warning of its own, and gives none to a logger. It returns, unchanged, those of `walk` (see `walk.md`), of the guard (`mat.parse_error`, see `filetype.md`) and of the file types (`mat.encoding`, `mat.invalid_matlab`, `mat.empty_code_file`, `mat.not_callable` and others, see their specs). `domain` and the tools give `warnings()` to `reporting`. Where a warning gets a location with CHF-22 (ready), the spec of its producer says so; the rows below are about which warnings there are and in what order.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                                            | Status                                                                                                                                                                                                                                                                                                   |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-INCR-01                 | After an edit, one file has another stamp and is classified again; `files_changed` holds it and `affects_lookups` is false.                                                                                             | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-INCR-02, 03             | A file added, removed or moved to another folder is in `files_added` and `files_removed`, a new folder in `folders_added`; `affects_lookups` is true.                                                                   | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-INCR-05                 | A `conf.py` appears in the folder of a sidecar doc, which is then none.                                                                                                                                                 | Changes with E2E-F6 (ready): the sidecar doc is in `sidecars_removed`, so the page that looked it up is read again and the build equals a clean one. On `big-update` sidecar docs were not compared. With CHF-33 (ready), `FolderRecord.sphinx_project` lets `sidecars` name the `conf.py` as the cause. |
| CH-CLASSIFY-03             | A `.mexa64` beside a help-only `.m` file reaches `classify` as a sibling; a sibling added or removed makes the file classified again.                                                                                   | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-FAULT-06                | A file that cannot be read: no classification, `unreadable`, one `mat.parse_error` in every build, and still the name `ft_locked`, by which `mat:autofunction` finds it. A folder that cannot be read keeps its record. | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-FAULT-08                | The walk's warning comes before the `mat.not_callable` of the file that was kept.                                                                                                                                       | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NAMES-04                | `/@NmBox/nm_open.m` has `method_of` `/@NmBox/NmBox.m`, and its entry has no MATLAB name; `NmBox.nm_open` is found through the class.                                                                                    | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NAMES-05                | Files below `private/` are `private`; a file in `/@EdgeBox/private/` is no method file.                                                                                                                                 | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NAMES-08                | The `mat.not_callable` warnings, one per file, in walk order.                                                                                                                                                           | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NAMES-08, CH-FAULT-01   | `@OldStyle/` holds no classdef: its record has no `class_file`, no file in it has `method_of`, and its files are functions named by the layout, found by those names.                                                   | Stays (CHF-11, wontfix): the names come from the layout alone, and old-style classes are not supported.                                                                                                                                                                                                  |
| CH-NAMES-11                | `Contents.m` and the other files left out of listings keep their records; `listed` is false, and they have no MATLAB name.                                                                                              | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NSPACE-02, 08           | A namespace in two folders is one `NamespaceRecord` with both; `package.subpkg` is a key of `namespaces`, and `nosuch`, `package.func` and `+package/` are not.                                                         | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-NSPACE-06               | `Contents.m` is the `help_file` of its folder.                                                                                                                                                                          | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-FTYPE-03                | `thing.m` and `thing.mlapp` in one folder.                                                                                                                                                                              | Changes with FT1-R10 (ready): `files_in` gives both, keyed by path reference, so a folder listing shows both.                                                                                                                                                                                            |
| CH-ANCHORS-08              | The file `Odd.m.m` beside the class `Odd.m` with a method `m`.                                                                                                                                                          | Stays (CHF-19), an accepted cost: the file has a record with `reads_as_member`, its `mat.not_callable` is the only warning, and a lookup of the text finds the method. MATLAB cannot call such a file.                                                                                                   |
| CH-CONFIG-08               | No project root: an index without records.                                                                                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                               |
| CH-CONFIG-09               | A file the patterns leave out has no record.                                                                                                                                                                            | Changes with CHF-05 (ready): `selection` lets `domain` say that the file exists and is left out.                                                                                                                                                                                                         |
| CH-APICHECK-06             | A folder that cannot be read.                                                                                                                                                                                           | Changes with CHF-44 (ready): `FolderRecord.unreadable` lets the API check count it and fail.                                                                                                                                                                                                             |
| CH-APIDOC-09, CH-QSTART-06 | The tools build the same index without Sphinx; a file that cannot be read has no classification.                                                                                                                        | As pinned here. CHF-46 (ready) changes the quickstart report.                                                                                                                                                                                                                                            |

No scenario gives a `mat.*` warning in a second build, changes a read setting between builds, or has a file type that raises (module-map notes, flag F10). Unit tests cover them: a counting file type shows which files `classify` is called for after each change of the list under "What is kept"; the made-up file type of the test suite shows a `Failed` from `classify` and from `name`; and a pickle test loads a stored index in a process that has not imported the file types.
