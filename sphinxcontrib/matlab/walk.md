# `walk`

## Purpose

`walk` finds what is in the **project**: its folders, its project files and its **sidecar docs**, each with its **path reference**. `index` calls it in the index stage, at `builder-inited`, and `sidecars` calls it at `config-inited`. The module also holds the settings of a project (`ProjectSettings`) and what selects its files, the listed folders and the exclude patterns (`Selection`), which `config` and the tools use.

The walk hides the file system from the modules above. It deals with links, link cycles, folders and names that cannot be read, names that differ only by Unicode form, and the folders Sphinx itself writes. It opens no file. It takes the extensions from the **file types** it is given and calls none of them. It returns its warnings as data and logs nothing.

## Layer and imports

Layer 5.

- Imports: `filetype`, `model`, `naming`, `owned_files` (`is_link`); also only the standard library (`os`, `stat`, `re`, `unicodedata`, `collections.abc`, `pathlib`, `dataclasses`).
- Imports no Sphinx and no docutils.
- Called by: `index` (`walk`, `Selection`, the types `ProjectSettings`, `WalkedFile` and `WalkedFolder`), `sidecars` (`walk` at `config-inited`, `Selection`, `is_within`), `config` (`ProjectSettings`, `SearchPathChange`, `normalize_pattern`, `PatternError`, `Disk`, `is_within`, the constants), `apidoc.command` (the type `ProjectSettings`), `domain` (`Disk`, `is_within`, the type `ProjectSettings`), `quickstart.command` (`ProjectSettings`, `walk`, `normalize_pattern`, `split_patterns`, `PatternError`, `DEFAULT_EXCLUDE`), `quickstart.detect` (`Selection`, `Disk`, `code_folders`, `is_within`), `unlisted_folders` (`unlisted_folders`, the constants, the type `ProjectSettings`), `api_check.builder` (`normalize_pattern`, `split_patterns`, `PatternError`, `Patterns`), and `api_check.rules` (the type `MissingFolder`).
- Calls at run time: nothing it does not import. Of a `FileTypes` it uses `extensions()` and `for_file()` only, which read the declared extensions.

## Public interface

The module has four parts. `ProjectSettings` is what the index stage reads of the config. `Selection` tells which files the **search path** and the off-path folders bring, without those the exclude patterns match. `Disk` finds a path reference on disk. `walk` goes once through the project root and returns a `Walked`: the folders, project files and sidecar docs in walk order, the listed folders that do not exist, and the warnings. The same tree and the same arguments give an equal `Walked`.

### The settings of a project

```python
SIDECAR_SUFFIXES: tuple[str, ...]  # (".md", ".rst")
DEFAULT_EXCLUDE: tuple[str, ...]
# ("README.*", "CHANGES.*", "CHANGELOG.*", "LICENSE.*",
#  "CONTRIBUTING.*", "CODE_OF_CONDUCT.*", "SECURITY.*", "**/node_modules")
SEARCH_PATH_SETTING: str  # "matlab_src_search_path"
OFF_PATH_SETTING: str  # "matlab_src_off_path_folders"
CHANGES_SETTING: str  # "matlab_src_search_path_changes"


@dataclass(frozen=True)
class SearchPathChange:
    top: tuple[PathReference, ...] = ()
    bottom: tuple[PathReference, ...] = ()
    current_folder: PathReference | None = None


@dataclass(frozen=True)
class ProjectSettings:
    root: Path | None
    search_path: tuple[PathReference, ...] = ()
    off_path_folders: tuple[PathReference, ...] = ()
    search_path_changes: tuple[tuple[PathReference, SearchPathChange], ...] = ()
    exclude: tuple[str, ...] = DEFAULT_EXCLUDE
    sidecar_suffixes: tuple[str, ...] = ()
    source_folder: Path | None = None
    fallback_encoding: str | None = None
    version: MatlabVersion = DEFAULT_VERSION
    own: tuple[tuple[str, object], ...] = ()

    def read_settings(self, file_type: FileType) -> ReadSettings: ...
```

`ProjectSettings` is what the index stage reads of the config, without a Sphinx application. It is frozen, compares by value and can be pickled. `config.project_settings` makes it for a build and for a tool; a test makes it directly.

- `root`: the absolute **project root**; `None` when none is configured.
- `search_path`, `off_path_folders`: the two lists of folders, in their order. A folder is in one of them, once, and is plain: `config` refuses any other.
- `search_path_changes`: what the code of a file, or of the files a listed folder brings, does to the search path. Each pair is the file or the folder, and a `SearchPathChange`: the folders `addpath` puts at the top and at the bottom, and the folder `cd` makes current.
- `exclude`: patterns as `normalize_pattern` returns them.
- `sidecar_suffixes`: the suffixes of sidecar docs, each one of `SIDECAR_SUFFIXES`. Empty: the project has no sidecar docs.
- `source_folder`: the Sphinx source directory; for a command, the one it is given.
- `fallback_encoding`, `version`: for `ReadSettings`. The walk does not read them.
- `own`: the values of the file types' own settings, `(name, value)`.
- `read_settings`: the `filetype.ReadSettings` of one file type: `fallback_encoding`, `version`, and the pairs of `own` whose names that file type's `settings` declare, in their order. A declared name without a pair gets the `Setting.default`.

`SIDECAR_SUFFIXES` are the two formats a sidecar doc can have, in the order every list of them takes. They are not file types: no file type reads a sidecar doc.

### The exclude patterns

```python
class PatternError(ValueError): ...


def normalize_pattern(pattern: object) -> str: ...
def split_patterns(text: str) -> list[str]: ...


class Patterns:
    def __init__(self, patterns: Iterable[str]) -> None: ...
    def matches(self, text: str) -> bool: ...
```

A pattern matches a whole reference by the rules of Sphinx's `exclude_patterns`:

- `*` matches within one name, and `**` matches across `/`;
- `?` matches one character other than `/`;
- `[abc]` and `[!abc]` match one character of a set;
- a pattern that starts with `**/` also matches without it.

The walk translates the patterns itself, because it may not import Sphinx.

- `normalize_pattern`: one pattern as the walk matches it. It is relative to the project root, in Unicode NFC, with `/` separators, without a `/` at its start, so `/utils/` and `utils/` are one pattern, white space kept, empty and `.` segments dropped and each `..` resolved against the segment before it. A `/` at the end is kept. It raises `PatternError` for a value that cannot be a pattern (see Errors and warnings). The caller puts the setting's name in front.
- `split_patterns`: the patterns of a text that lists them, as `-D` gives a list and as `scmd quickstart` reads a reply. It is split at each comma and line break; each part loses the white space around it, and empty parts are dropped. A name that holds a comma is written with `?` in its place, as nothing escapes a comma: `a.m, x?y.m ,utils/` gives `a.m`, `x?y.m` and `utils/`.
- `Patterns`: patterns, each normalized with `normalize_pattern`, which raises `PatternError` for a value that cannot be a pattern.
- `matches`: a pattern matches the text of a reference, with case, on every system. The text can be any reference's: a file's, a folder's, a member's or a **sidecar doc**'s. The API check's ignore patterns use it.

### The folders of a project

```python
class Selection:
    def __init__(self, settings: ProjectSettings) -> None: ...
    def brings(self, folder: PathReference) -> bool: ...
    def excludes(self, reference: PathReference) -> bool: ...
    def walks(self, folder: PathReference) -> bool: ...
    def takes(self, reference: PathReference) -> bool: ...


@dataclass(frozen=True)
class Located:
    path: Path
    exists: bool
    other_case: PathReference | None = None


class Disk:
    def __init__(self, root: Path) -> None: ...
    def locate(self, reference: PathReference) -> Located: ...


def code_folders(
    settings: ProjectSettings, file_types: FileTypes
) -> tuple[PathReference, ...]: ...


@dataclass(frozen=True)
class Unlisted:
    folders: tuple[PathReference, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()
    unreadable: tuple[PathReference, ...] = ()


def unlisted_folders(settings: ProjectSettings, file_types: FileTypes) -> Unlisted: ...
```

A folder of either list **brings** its own files and what is in its `+`, `@` and `private/` folders, at any depth. It never brings a plain subfolder, which has to be listed itself. A plain folder inside a `+`, `@` or `private/` folder is a plain subfolder too: `/+geom/data/` is listed as such.

- `Selection`: what the listed folders bring, without what the exclude patterns match. It does not look at the disk.
- `brings`: a listed folder brings the files that are directly in this folder. The listed folder is the one `naming.bringing_folder` gives.
- `excludes`: a pattern matches the reference or a folder above it. A folder is matched with and without its final `/`. It tells why a file that exists is not in the project (CHF-05).
- `walks`: the walk enters this folder: it is brought or is above a listed one, and no pattern matches it. The folders above it are taken as entered.
- `takes`: a file directly in a walked folder is in the project: its folder is brought, and no pattern matches the file.
- `Disk`: finds path references below a root, and reads each folder's listing once.
- `Located`: `path` spells each name as its folder lists it, which can be another Unicode form. `exists` is true when every name is there and the last is of the reference's kind, a folder or a file. `other_case` is the reference in the letter case of the disk, when a name is there in another letter case only; `config` refuses such a folder, since a link would match on one system and not on another.
- `code_folders`: the folders of the root that hold project files, in the order of MATLAB's `genpath`: a folder, then its subfolders, by code point. Like `genpath` it leaves out what a `+`, `@`, `private` or `resources` folder holds. It is the search path that `scmd quickstart` guesses.
- `unlisted_folders`: the folders below the root that hold project files, or sidecar docs of `settings.sidecar_suffixes`, that no list brings, for `scmd unlisted-folders`. Its walk enters every folder that the exclude patterns do not match, so it sees what `walk` leaves out. A folder is named when it is the `naming.bringing_folder` of a project file or a sidecar doc and in neither list; so a folder of sidecar docs only is named when their suffix is set. So the `+`, `@` and `private/` folders that a listed folder brings are never named, and neither are what the exclude patterns match, folders whose name starts with `.` and Sphinx's output. A plain folder below a `+`, `@` or `private/` folder is named when it holds project files, as `/+geom/data/` is; unlike `code_folders` it is not left out. A folder below a class folder is named when `settings.version.class_subfolders_callable` is false, from R2026a, only when it brings a file that `naming.matlab_name` names, without knowing what the file defines: the code of a namespace or class folder below it, which has its name at every release (CHF-72). None of the files directly in it, or in its `private/`, can be called then, so listing it for those alone would only give `mat.not_callable`; nor can the code of a `+` folder directly in a class folder below it, or in its `private/`. A sidecar doc does not count there, whatever its stem: it is no code, as at the releases before CHF-72. The folders are sorted by their names from the root, by code point, which is the order of `code_folders`. `warnings` are those of the walk, in walk order: also one `mat.config` for each listed folder that does not exist. `unreadable` has the folders whose entries could not be listed, in the order of `folders`: what is below them is not known, so a caller cannot tell that the lists are complete. The same tree and settings give an equal `Unlisted`; a root that is `None` or no folder gives an empty one.

### The walk

```python
@dataclass(frozen=True)
class WalkedFolder:
    path: Path
    reference: PathReference
    unreadable: bool = False
    sphinx_project: bool = False


@dataclass(frozen=True)
class WalkedFile:
    file: ProjectFile
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class WalkedSidecar:
    path: Path
    reference: PathReference
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class MissingFolder:
    setting: str
    folder: PathReference


@dataclass(frozen=True)
class Walked:
    folders: tuple[WalkedFolder, ...] = ()
    files: tuple[WalkedFile, ...] = ()
    sidecars: tuple[WalkedSidecar, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()
    missing: tuple[MissingFolder, ...] = ()


def walk(settings: ProjectSettings, file_types: FileTypes) -> Walked: ...
def is_within(path: Path, folder: Path) -> bool: ...
```

- `walk`: one `os.walk` from the project root, top down, with pruning. A `root` that is `None` or no folder gives an empty `Walked`. Every reference is made with `PathReference.with_folder` and `with_file` from `naming.ROOT`, so it is NFC.
- `WalkedFolder`: a folder of the project, the root (`naming.ROOT`) first. A folder above a listed one is in the project too; when no list brings it, none of its files are. `unreadable`: its entries could not be listed, so it has none. `sphinx_project`: it is not the root and holds a `conf.py`, so it is the Sphinx source directory of another project; `sidecars` keeps such folders out of Sphinx's own documents.
- `WalkedFile`: a project file as `filetype.ProjectFile` (absolute path, path reference, `naming.placement` of the reference, siblings) with its modification time in nanoseconds and its size, both from `os.stat`, which follows a link. `index` makes its `Stamp` from the two.
- `ProjectFile.siblings`: the names of the other files in the same folder whose name before the last dot is the file's stem, in NFC, sorted. Only regular files count (a link counts as what it points to), never a folder or a FIFO: a folder `foo.mexa64/` is no sibling of `foo.m`. They come from the folder's listing, whatever the patterns select, so the file `foo.mexa64` counts beside `foo.m`.
- `WalkedSidecar`: a sidecar doc. It is no project file and has no siblings.
- `MissingFolder`: a listed folder that does not exist, with the setting that lists it. The API check counts each as an error.
- `is_within`: `path` is `folder` or below it, by their real paths, compared as the file system compares names; false across drives.

#### An example

Take this project root, with the `.m` file type, `search_path = (/,)`, `sidecar_suffixes = (".md",)` and the default patterns:

```text
+pkg/f.m
.git/h.m
README.md
a.m
a.mexa64
b.m
notes.md
old/c.m
```

`walk` returns:

- `folders`: `/`, then `/+pkg/`.
- `files`: `/a.m` with the sibling `a.mexa64`, `/b.m`, then `/+pkg/f.m`. The root's own files come before those of its subfolders.
- `sidecars`: `notes.md`. `README.md` is not one, because `DEFAULT_EXCLUDE` excludes it.
- `warnings`: none.

`old/` is in no list, so it is left out without a warning, and so is `.git/`. `a.mexa64` is in no list, since no file type takes it, but it is a sibling of `a.m`.

#### The order

The walk takes the entries of a folder sorted by name, by code point, files and folders together. The warnings come in that order, a name that is not valid UTF-8 included, with three exceptions:

- the warnings of the settings are first;
- sidecar docs are tested last;
- the permission errors of a folder give one warning after all its entries.

A subfolder is entered after all entries of its folder were taken, and is walked whole before the next one. So in `files` a folder's own files come before those of its subfolders.

#### The folders of the settings

Before the walk, each folder of the two lists is looked for on disk, and so is each file that `search_path_changes` names. One that an exclude pattern matches is not looked for. One that does not exist gets one `mat.config` warning, and a folder is in `missing` too. A folder whose name starts with `.`, or that is below such a one, gets a `mat.config` warning, because the walk never enters it.

#### The rules for an entry

In a folder that is only above listed ones, no entry is looked at but the folders that `Selection.walks` enters. In a folder that a list brings, the first rule that applies decides for each entry:

1. A name the walk refuses. Each gets one warning, and the entry is left out. A plain folder of such a name that is in no list gets none.
   - a name that is not valid UTF-8;
   - a name that holds a control character (Unicode category `Cc`, a tab and a line break among them) or U+2028 or U+2029, because no page can write its reference;
   - on Windows only, a name that ends in `.` or a space. The entry is left out before it is opened or walked into, because an ordinary path drops that ending and reaches another entry (`lib.` reaches `lib`).
2. An entry that cannot be examined.
   - One that gives a permission error is counted, unless its name starts with `.`. The folder gets one warning for all of them.
   - Another error (a broken link) leaves the entry out without a warning.
3. A folder.
   - Left out without a warning: its name starts with `.`; it is `_build` in `source_folder`; `Selection.walks` is false for it, so also a plain folder that no list brings.
   - Named like a file: its name, in lower case, ends with an extension of the file types or with one of `SIDECAR_SUFFIXES`, after at least one character. `mat.folder_name`; left out.
   - A link (a symbolic link or a Windows junction, as `owned_files.is_link` tells) whose real path is outside the real path of the root: `mat.outside_root`; left out. One that points to its own folder or a folder above it on the walk: `mat.link_cycle`; left out. Folders are compared by identity, the `st_dev` and `st_ino` of `os.stat` (on Windows the file index), so as the file system compares them: a link `../A` to a folder `a` on a file system that ignores case is a cycle. `source_folder`, for `_build` and for sidecar docs, is found the same way; one that does not exist is none of the walk's folders. Any other link is followed, and what it holds is in the project under the link's name.
   - A name that differs from an earlier name of the same folder only by Unicode form: one warning; left out.
   - When it is entered: a folder that cannot be listed gets one warning and stays in `folders`, `unreadable`. A Sphinx output folder is left out whole, without a warning.
4. A project file: a regular file (a link counts as what it points to) whose name, in NFC, `file_types.for_file` takes. It is taken when all three tests pass:
   - `Selection.takes` is true;
   - it is no link that leaves the root (`mat.outside_root`);
   - no earlier name has its reference (one warning).
5. A sidecar doc: another file whose name ends with one of `settings.sidecar_suffixes`, compared exactly. It is taken by the three tests of rule 4, unless its folder is a Sphinx source directory or below one: `source_folder`, when that is below the root and is not the root, or a folder with `sphinx_project`. The sidecar docs of a folder are tested after its other entries.
6. Any other entry is not in the project: another file, and an entry that is neither a folder nor a regular file (a FIFO, a socket, a device).

A Sphinx output folder is a folder other than the root that holds any of these:

- `.buildinfo` or `environment.pickle`;
- both `objects.inv` and `searchindex.js`;
- a folder `doctrees` or `.doctrees` with `environment.pickle` in it.

Such folders hold copies of project files.

#### White space in a name

A folder, a project file or a sidecar doc is taken whatever white space its name holds, at its start, inside or at its end, and gets no warning: a page writes its path as it is, `/ leading space/test.m`. A file whose name has white space after its extension, such as `f.m `, has no extension of a file type; like any other file of no file type it is not taken.

#### A name that ends in `.` or a space on Windows

On Windows, a file or folder whose name ends in `.` or a space is not supported, and rule 1 leaves it out. Git for Windows refuses to check one out, and only an extended path (`\\?\`) can make one. An ordinary path drops a final `.` from a folder's name, and a final `.` or space from the last name, so reading it would read another entry.

The walk tells such a name from the name `os.walk` gives, and prunes such a folder before `os.walk` goes into it. `os.walk` has already asked for the entry's type by then (`is_dir()`, which may read the trimmed path). That tells nothing about the content and is harmless, since the name is dropped whatever type was read. No file of such a name is opened.

On Linux and macOS such a name is walked as any other.

## Invariants

- `walk` opens no file, writes nothing and gives nothing to a logger. It reads folder listings, `os.stat` and link targets.
- The same tree and the same arguments give an equal `Walked`.
- `folders`, `files` and `sidecars` are in walk order. Every folder but the root has its parent folder earlier in `folders`, and every file and sidecar doc has its folder there.
- No two items of a `Walked` have the same reference, and every reference is NFC and holds no control character.
- A file is in `files` only if `Selection.takes` is true for its reference. No file is both a project file and a sidecar doc.
- The walk ends on every tree: a link is followed only when it points to none of the folders above it, compared by identity.
- Nothing below a folder that was left out is in the result, and nothing outside the real path of the root.
- Every warning but `mat.config` has the absolute path of the folder or entry it is about, and no line. A `mat.config` warning is about a setting and has neither.
- `Patterns` agrees with `sphinx.util.matching.Matcher` on a table of patterns and references; a unit test compares the two.
- The module names no file type. The only suffixes it holds are `SIDECAR_SUFFIXES`.
- Nothing here is recursive: `os.walk` with pruning, and loops.

## Errors and warnings

`normalize_pattern` raises `PatternError`. `config` puts `<setting>: ` in front and raises `ConfigError`.

| Condition                                              | Message                                                    |
| ------------------------------------------------------ | ---------------------------------------------------------- |
| not a `str`, empty, or no glob pattern (`[z-a].m`)     | `<repr> is not a glob pattern.`                            |
| holds a backslash                                      | `<repr> must use '/' as the separator.`                    |
| starts with `//` or a drive                            | `<repr> must be relative to matlab_src_code_project_root.` |
| a `..` that goes above the root, or follows a wildcard | `<repr> leaves matlab_src_code_project_root.`              |
| nothing is left after normalizing                      | `<repr> names nothing below matlab_src_code_project_root.` |

`walk` raises nothing for what it finds on disk. It returns these warnings, as `model.ProjectWarning`:

| Condition                                                        | Subtype            | Message                                                                                                                                 | Path            |
| ---------------------------------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------- | --------------- |
| a folder cannot be listed                                        | `mat.parse_error`  | `<folder> cannot be read (<strerror>); its contents are not documented.`                                                                | the folder      |
| entries of a folder give a permission error                      | `mat.parse_error`  | `<folder>: <n> of its entries cannot be accessed (<strerror of the first>); these are not documented.`                                  | the folder      |
| a name is not valid UTF-8                                        | `mat.parse_error`  | `<folder>: the name <bytes of the name, as repr> is not valid UTF-8; it is not documented.`                                             | the folder      |
| a name holds a control character                                 | `mat.parse_error`  | `<folder>: the name <name, as ascii> holds a control character, which a page cannot write; it is not documented.`                       | the folder      |
| on Windows, a name ends in `.` or a space                        | `mat.parse_error`  | `<folder>: the name <name, as ascii> ends in a dot or a space, which Windows cannot open by an ordinary path; it is not documented.`    | the folder      |
| two names of a folder differ only by Unicode form                | `mat.parse_error`  | `<reference>: the names <first> and <second> in its folder differ only by Unicode form; <second> is not documented.`                    | the first entry |
| a link to its own folder or a folder above it                    | `mat.link_cycle`   | `<folder> links to <real path>, a folder that contains it; the link is not followed.`                                                   | the link        |
| a link that leaves the root                                      | `mat.outside_root` | `<reference> links to <real path>, outside matlab_src_code_project_root; it is not documented.`                                         | the link        |
| a listed folder does not exist                                   | `mat.config`       | `<setting>: the folder <folder> does not exist; it brings no files.`                                                                    | none            |
| the name of a listed folder, or of one above it, starts with `.` | `mat.config`       | `<setting>: <folder> is a folder whose name starts with '.', or is below one, and such a folder is not documented; it brings no files.` | none            |
| a file of the changes does not exist                             | `mat.config`       | `matlab_src_search_path_changes: the file <reference> does not exist; its entry has no effect.`                                         | none            |
| a folder named like a file                                       | `mat.folder_name`  | `<folder>: a folder must not be named like a <extension> file; its contents are not documented.`                                        | the folder      |

- `<folder>` and `<reference>` are path references; the root is `/`. The two names of the Unicode row are written as Python's `ascii` does (`'cafe\u0301.m'`).
- A real path is printed with `/` on every system.
- Every warning with a path has it as its location (CHF-22).
- `mat.folder_name` is an error, not a warning. A `ProjectWarning` has no level, so `reporting` must know it by its subtype. With CHF-07 and CHF-22 (ready) it has the folder as its location and `suppress_warnings` does not hide it.
- There is one walk. `sidecars` calls it at `config-inited` and drops the warnings. `index` keeps them and returns them first in its `warnings()`, and its caller gives them to `reporting`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                         | Status                                                                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| CH-FAULT-06                | A folder that cannot be listed: one `mat.parse_error`, the folder stays in the project without entries, the build completes.                                                                         | Changes with CHF-22 (ready): the warning has the folder as its location; its text is as pinned.            |
| CH-FAULT-07                | A link to a folder above it is not followed (`mat.link_cycle`); a link out of the root that no list brings is left out without a warning; a link to a file in the root is a project file of its own. | As pinned.                                                                                                 |
| CH-FAULT-08                | `café.m` in NFD and NFC in one folder: one `mat.parse_error` that names both; the one listed first is kept, under the NFC reference.                                                                 | Changes with CHF-22 (ready): the warning has the file that is kept as its location; its text is as pinned. |
| CH-FAULT-09                | A name that is not valid UTF-8: one `mat.parse_error` on its folder; the entry is left out.                                                                                                          | Changes with CHF-22 (ready): the warning has the folder as its location; its text is as pinned.            |
| CH-NAMES-09                | `x.m/`, `y.rst/` and `notes.MD/`: one `mat.folder_name` each, and nothing below them is in the project.                                                                                              | Changes with CHF-07 and CHF-22 (ready): the error has the folder as its location.                          |
| CH-NAMES-12                | The same folders with `suppress_warnings = ["mat.folder_name"]`.                                                                                                                                     | Changes with CHF-07 (ready): the errors still show. The walk returns them either way; `reporting` decides. |
| CH-CONFIG-09               | `/` on the search path, `/scratch/` off it, `/scratch/draft.m` excluded: the root files and `/scratch/idea.m` are taken, `tests/` is not walked.                                                     | As pinned. The warnings of the roles are `domain`'s, which asks `Selection`.                               |
| CH-CLASSIFY-03             | A `.mexa64` file beside a `.m` file is among its siblings.                                                                                                                                           | As pinned.                                                                                                 |
| CH-SIDECAR-01, 06          | A file with a configured suffix beside code is a sidecar doc and no project file; with no suffix configured there are none.                                                                          | As pinned.                                                                                                 |
| CH-INCR-05                 | A folder below the root with a `conf.py`: its `.rst` files are no sidecar docs, and the folder has `sphinx_project`.                                                                                 | As pinned for the walk. E2E-F6 and CHF-33 (ready) change what `index` and `sidecars` do with it.           |
| CH-ANCHORS-07, CH-NAMES-06 | Folders named `données/`, `my folder/`, `+shapes/`, `@Box/` and `private/` keep their names in the references.                                                                                       | As pinned.                                                                                                 |

No scenario covers these; unit tests on small trees do:

- a Sphinx output folder or `_build` below the root, a Windows junction (on Windows only), a link between two sibling folders, an entry that gives a permission error, a broken link, a `..` in a pattern, `is_within`, and a root that is no folder;
- what a listed folder brings and what it does not, the folders above a listed one, a listed folder that is excluded, missing or in another letter case, and `code_folders`, whose order is that of a MATLAB run (`tests/matlab_runs/windows-R2026b.md`, section 2);
- `unlisted_folders` on one tree with no list, with sidecar docs with and without their suffix set, a folder that cannot be read, with folders of each list, and with exclude patterns: a plain folder below a `private/` folder and below a `+` folder is named, the `+`, `@` and `private/` folders of a listed folder are not; and a subfolder of a class folder before R2026a and from it, with a private folder alone, and with the code of a namespace and a class folder (CHF-72); its warning for a listed folder that does not exist;
- the table that compares `Patterns` with Sphinx's matcher, and the table of `normalize_pattern`.

For finding 5 of the agent review of #380 they also cover:

- `/ leading space/test.m` beside `/leading space/test.m`, and `/two  spaces/` beside `/two spaces/`: all four taken, without a warning;
- a folder whose name starts with U+00A0 and one whose name ends with U+3000, each taken without a warning;
- a name with a tab and one with a line break, each left out with its warning, on Linux and macOS only, because Windows refuses U+0001 to U+001F in a name;
- one with U+2028, left out with its warning, on every system;
- a folder named with U+2000, whose reference holds U+2002 after NFC;
- on Windows only, a folder `lib.` beside `lib/` and a file `f.m.` made with extended paths, each left out with its warning and neither read, while `lib/` is walked (finding 5 of the agent review of #380, fourth round);
- the patterns ` leading space/*.m` and `/two  spaces/**` in the table of `normalize_pattern`;
- a table of `split_patterns` with its example, line breaks, empty parts, and quotes, which are characters like any other.

The made-up file type of the test suite, with two extensions, shows that the walk takes its files without a change here.
