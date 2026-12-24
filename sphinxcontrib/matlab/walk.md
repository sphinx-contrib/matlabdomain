# `walk`

## Purpose

`walk` finds what is in the **project**: its folders, its project files and its **sidecar docs**, each with its **path reference**. `index` calls it in the index stage, at `builder-inited`, and `sidecars` calls it at `config-inited`. The module also holds the settings of a project (`ProjectSettings`) and the include and exclude patterns that select its files (`Selection`), which `config` and the tools use.

The walk hides the file system from the modules above. It deals with links, link cycles, folders and names that cannot be read, names that differ only by Unicode form, and the folders Sphinx itself writes. It opens no file. It takes the extensions from the **file types** it is given and calls none of them. It returns its warnings as data and logs nothing.

## Layer and imports

Layer 5.

- Imports: `filetype`, `model`, `naming`, `owned_files` (`is_link`); also only the standard library (`os`, `stat`, `re`, `unicodedata`, `collections.abc`, `pathlib`, `dataclasses`).
- Imports no Sphinx and no docutils.
- Called by: `index` (`walk`, `Selection`, the types `ProjectSettings`, `WalkedFile` and `WalkedFolder`), `sidecars` (`walk` at `config-inited`, `is_within`), `config` (`ProjectSettings`, `normalize_pattern`, `PatternError`, `Selection`, `is_within`, the constants), `apidoc.command` (the type `ProjectSettings`), `domain` (the type `ProjectSettings`), `quickstart.command` (`ProjectSettings`, `walk`, `normalize_pattern`, `split_patterns`, `PatternError`, `DEFAULT_EXCLUDE`), and `api_check.builder` (`normalize_pattern`, `split_patterns`, `PatternError`, `Selection`).
- Calls at run time: nothing it does not import. Of a `FileTypes` it uses `extensions()` and `for_file()` only, which read the declared extensions.

## Public interface

The module has three parts. `ProjectSettings` is what the index stage reads of the config. `Selection` tells which files the include and exclude patterns select, by the rules of Sphinx's `exclude_patterns`. `walk` goes once through the project root and returns a `Walked`: the folders, project files and sidecar docs in walk order, and the warnings. The same tree and the same arguments give an equal `Walked`.

### The settings of a project

```python
SIDECAR_SUFFIXES: tuple[str, ...]  # (".md", ".rst")
DEFAULT_INCLUDE: tuple[str, ...]  # ("**/*",)
DEFAULT_EXCLUDE: tuple[str, ...]
# ("README.*", "CHANGES.*", "CHANGELOG.*", "LICENSE.*",
#  "CONTRIBUTING.*", "CODE_OF_CONDUCT.*", "SECURITY.*")


@dataclass(frozen=True)
class ProjectSettings:
    root: Path | None
    include: tuple[str, ...] = DEFAULT_INCLUDE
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
- `include`, `exclude`: patterns as `normalize_pattern` returns them.
- `sidecar_suffixes`: the suffixes of sidecar docs, each one of `SIDECAR_SUFFIXES`. Empty: the project has no sidecar docs.
- `source_folder`: the Sphinx source folder; for a tool, the folder of `conf.py`.
- `fallback_encoding`, `version`: for `ReadSettings`. The walk does not read them.
- `own`: the values of the file types' own settings, `(name, value)`.
- `read_settings`: the `filetype.ReadSettings` of one file type: `fallback_encoding`, `version`, and the pairs of `own` whose names that file type's `settings` declare, in their order. A declared name without a pair gets the `Setting.default`.

`SIDECAR_SUFFIXES` are the two formats a sidecar doc can have, in the order every list of them takes. They are not file types: no file type reads a sidecar doc.

### The include and exclude patterns

```python
class PatternError(ValueError): ...


def normalize_pattern(pattern: object) -> str: ...
def split_patterns(text: str) -> list[str]: ...


class Selection:
    def __init__(self, include: Sequence[str], exclude: Sequence[str]) -> None: ...
    def includes(self, reference: PathReference) -> bool: ...
    def matches(self, text: str) -> bool: ...
    def walks(self, folder: PathReference) -> bool: ...
    @property
    def literal_folders(self) -> tuple[str, ...]: ...
```

A pattern matches a whole reference by the rules of Sphinx's `exclude_patterns`:

- `*` matches within one name, and `**` matches across `/`;
- `?` matches one character other than `/`;
- `[abc]` and `[!abc]` match one character of a set;
- a pattern that starts with `**/` also matches without it.

The walk translates the patterns itself, because it may not import Sphinx.

- `normalize_pattern`: one pattern as the walk matches it. A pattern that starts with `"` is a **quoted reference** (`naming.read_quoted`): the name between the quotes, white space kept, with nothing after the closing quote; `*`, `?` and `[...]` keep their meaning in it. Then: relative to the project root, in Unicode NFC, with `/` separators, empty and `.` segments dropped and each `..` resolved against the segment before it. A `/` at the end is kept. It raises `PatternError` for a value that cannot be a pattern (see Errors and warnings). The caller puts the setting's name in front.
- `split_patterns`: the patterns of a text that lists them, as `-D` gives a list and as `scmd quickstart` reads a reply. For example, `a.m, "x,y.m" ,utils/` gives `a.m`, `"x,y.m"` and `utils/`. The rules:
  - The text is split at each comma and line break outside double quotes.
  - A quoted pattern is read as `naming.read_quoted` reads it, `""` included, so a comma or a line break between its quotes splits nothing.
  - A quote opens only where a part starts, after the white space before it. A `"` elsewhere is a literal character, as `normalize_pattern` reads it, so `a"b,c"d` gives `a"b` and `c"d`.
  - Each part loses the white space around it, outside its quotes, and empty parts are dropped.
  - A part whose quote does not close is kept as it is, and `normalize_pattern` refuses it.
- `Selection`: the include and exclude patterns of a project, each normalized with `normalize_pattern`, which raises `PatternError` for a value that cannot be a pattern. It matches the text of a path reference, with case, on every system.
- `includes`: a file with this reference is selected: `walks` is true for every folder above it, an include pattern matches the reference and no exclude pattern does. It does not look at the disk, so it also tells why a file that exists is not in the project (CHF-05).
- `matches`: an include pattern matches this text and no exclude pattern does. It does not ask about the folders above, so it serves a text that is no file's reference: a member's or a **sidecar doc**'s. The API check's ignore patterns use it.
- `walks`: the walk enters this folder. It does not when an exclude pattern matches the folder's reference, with or without its final `/`. It does not when no include pattern can match a file in or below it. A pattern can when the folder is:
  - the literal folder the pattern starts with, or a folder above that one;
  - a folder below it, and the pattern has a wildcard in a folder segment or `**` in its last segment.
- `literal_folders`: the folders that the include patterns name without a wildcard, before their first segment with one, as texts (`scratch/`; `""` for the root), each once, sorted. `config` checks that none resolves, through a link, to a place outside the project root.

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
class Walked:
    folders: tuple[WalkedFolder, ...] = ()
    files: tuple[WalkedFile, ...] = ()
    sidecars: tuple[WalkedSidecar, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()


def walk(settings: ProjectSettings, file_types: FileTypes) -> Walked: ...
def is_within(path: Path, folder: Path) -> bool: ...
```

- `walk`: one `os.walk` from the project root, top down, with pruning. A `root` that is `None` or no folder gives an empty `Walked`. Every reference is made with `PathReference.with_folder` and `with_file` from `naming.ROOT`, so it is NFC.
- `WalkedFolder`: a folder of the project, the root (`naming.ROOT`) first. `unreadable`: its entries could not be listed, so it has none. `sphinx_project`: it is not the root and holds a `conf.py`, so it is the Sphinx source folder of another project; `sidecars` keeps such folders out of Sphinx's own documents.
- `WalkedFile`: a project file as `filetype.ProjectFile` (absolute path, path reference, `naming.placement` of the reference, siblings) with its modification time in nanoseconds and its size, both from `os.stat`, which follows a link. `index` makes its `Stamp` from the two.
- `ProjectFile.siblings`: the names of the other files in the same folder whose name before the last dot is the file's stem, in NFC, sorted. Only regular files count (a link counts as what it points to), never a folder or a FIFO: a folder `foo.mexa64/` is no sibling of `foo.m`. They come from the folder's listing, whatever the patterns select, so the file `foo.mexa64` counts beside `foo.m`.
- `WalkedSidecar`: a sidecar doc. It is no project file and has no siblings.
- `is_within`: `path` is `folder` or below it, by their real paths, compared as the file system compares names; false across drives.

#### An example

Take this project root, with the `.m` file type, `sidecar_suffixes = (".md",)` and the default patterns:

```text
+pkg/f.m
.git/h.m
README.md
a.m
a.mexa64
b.m
notes.md
x.m/g.m
```

`walk` returns:

- `folders`: `./`, then `+pkg/`.
- `files`: `a.m` with the sibling `a.mexa64`, `b.m`, then `+pkg/f.m`. The root's own files come before those of its subfolders.
- `sidecars`: `notes.md`. `README.md` is not one, because `DEFAULT_EXCLUDE` excludes it.
- `warnings`: one `mat.folder_name`: `x.m/: a folder must not be named like a .m file; its contents are not documented.`

`.git/` is left out without a warning. `a.mexa64` is in no list, since no file type takes it, but it is a sibling of `a.m`.

#### The order

The walk takes the entries of a folder sorted by name, by code point, files and folders together. The warnings come in that order, a name that is not valid UTF-8 included, with two exceptions:

- sidecar docs are tested last;
- the permission errors of a folder give one warning after all its entries.

A subfolder is entered after all entries of its folder were taken, and is walked whole before the next one. So in `files` a folder's own files come before those of its subfolders.

#### The rules for an entry

For each entry, the first rule that applies decides:

1. A name the walk refuses. Each gets one warning, and the entry is left out:
   - a name that is not valid UTF-8;
   - a name that holds a control character (Unicode category `Cc`, a tab and a line break among them) or U+2028 or U+2029, because no page can write its reference;
   - on Windows only, a name that ends in `.` or a space. The entry is left out before it is opened or walked into, because an ordinary path drops that ending and reaches another entry (`lib.` reaches `lib`).
2. An entry that cannot be examined.
   - One that gives a permission error is counted, unless its name starts with `.`. The folder gets one warning for all of them.
   - Another error (a broken link) leaves the entry out without a warning.
3. A folder.
   - Left out without a warning: its name starts with `.`; it is `_build` in `source_folder`; `Selection.walks` is false for it.
   - Named like a file: its name, in lower case, ends with an extension of the file types or with one of `SIDECAR_SUFFIXES`, after at least one character. `mat.folder_name`; left out.
   - A link (a symbolic link or a Windows junction, as `owned_files.is_link` tells) whose real path is outside the real path of the root: `mat.outside_root`; left out. One that points to its own folder or a folder above it on the walk: `mat.link_cycle`; left out. Folders are compared by identity, the `st_dev` and `st_ino` of `os.stat` (on Windows the file index), so as the file system compares them: a link `../A` to a folder `a` on a file system that ignores case is a cycle. `source_folder`, for `_build` and for sidecar docs, is found the same way; one that does not exist is none of the walk's folders. Any other link is followed, and what it holds is in the project under the link's name.
   - A name that differs from an earlier name of the same folder only by Unicode form: one warning; left out.
   - When it is entered: a folder that cannot be listed gets one warning and stays in `folders`, `unreadable`. A Sphinx output folder is left out whole, without a warning.
4. A project file: a regular file (a link counts as what it points to) whose name, in NFC, `file_types.for_file` takes. It is taken when all three tests pass:
   - `Selection.includes` is true;
   - it is no link that leaves the root (`mat.outside_root`);
   - no earlier name has its reference (one warning).
5. A sidecar doc: another file whose name ends with one of `settings.sidecar_suffixes`, compared exactly. It is taken by the three tests of rule 4, unless its folder is a Sphinx source folder or below one: `source_folder`, when that is below the root and is not the root, or a folder with `sphinx_project`. The sidecar docs of a folder are tested after its other entries.
6. Any other entry is not in the project: another file, and an entry that is neither a folder nor a regular file (a FIFO, a socket, a device).

A Sphinx output folder is a folder other than the root that holds any of these:

- `.buildinfo` or `environment.pickle`;
- both `objects.inv` and `searchindex.js`;
- a folder `doctrees` or `.doctrees` with `environment.pickle` in it.

Such folders hold copies of project files.

#### White space at the start or end of a name

A folder, a project file or a sidecar doc that is taken, and whose name has white space at its start or end, gets one `mat.name_spacing` warning. The name is documented, but a page must write its reference in double quotes, since Sphinx strips such white space from a directive.

- A folder is taken when it is entered and is no Sphinx output folder, an unreadable one included. So its warning is the first of its own warnings, not in its parent's entry order.
- White space is as `naming` says: every character for which `str.isspace` is true, U+00A0 and U+3000 among them.
- A run of white space inside a name, or one white-space character other than a space, gets no warning; a role makes it one space, and `naming.quote` writes such a reference in quotes too.
- A file whose name has white space after its extension, such as `f.m `, has no extension of a file type: like any other file of no file type it is not taken, and it gets no warning.

#### A name that ends in `.` or a space on Windows

On Windows, a file or folder whose name ends in `.` or a space is not supported, and rule 1 leaves it out. Git for Windows refuses to check one out, and only an extended path (`\\?\`) can make one. An ordinary path drops a final `.` from a folder's name, and a final `.` or space from the last name, so reading it would read another entry.

The walk tells such a name from the name `os.walk` gives, and prunes such a folder before `os.walk` goes into it. `os.walk` has already asked for the entry's type by then (`is_dir()`, which may read the trimmed path). That tells nothing about the content and is harmless, since the name is dropped whatever type was read. No file of such a name is opened.

On Linux and macOS such a name is walked as any other, and a final space gets `mat.name_spacing`.

## Invariants

- `walk` opens no file, writes nothing and gives nothing to a logger. It reads folder listings, `os.stat` and link targets.
- The same tree and the same arguments give an equal `Walked`.
- `folders`, `files` and `sidecars` are in walk order. Every folder but the root has its parent folder earlier in `folders`, and every file and sidecar doc has its folder there.
- No two items of a `Walked` have the same reference, and every reference is NFC and holds no control character.
- A file is in `files` only if `Selection.includes` is true for its reference. No file is both a project file and a sidecar doc.
- The walk ends on every tree: a link is followed only when it points to none of the folders above it, compared by identity.
- Nothing below a folder that was left out is in the result, and nothing outside the real path of the root.
- Every warning has the absolute path of the folder or entry it is about, and no line.
- `Selection` agrees with `sphinx.util.matching.Matcher` on a table of patterns and references; a unit test compares the two.
- The module names no file type. The only suffixes it holds are `SIDECAR_SUFFIXES`.
- Nothing here is recursive: `os.walk` with pruning, and loops.

## Errors and warnings

`normalize_pattern` raises `PatternError`. `config` puts `<setting>: ` in front and raises `ConfigError`.

| Condition                                                  | Message                                                    |
| ---------------------------------------------------------- | ---------------------------------------------------------- |
| not a `str`, empty, or no glob pattern (`[z-a].m`)         | `<repr> is not a glob pattern.`                            |
| holds a backslash                                          | `<repr> must use '/' as the separator.`                    |
| starts with `/` or a drive                                 | `<repr> must be relative to matlab_src_code_project_root.` |
| a `..` that goes above the root, or follows a wildcard     | `<repr> leaves matlab_src_code_project_root.`              |
| nothing is left after normalizing                          | `<repr> names nothing below matlab_src_code_project_root.` |
| starts with `"` and is no quoted reference that ends there | `<repr> must end with its closing double quote.`           |

`walk` raises nothing for what it finds on disk. It returns these warnings, as `model.ProjectWarning`:

| Condition                                         | Subtype            | Message                                                                                                                                        | Path            |
| ------------------------------------------------- | ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- | --------------- |
| a folder cannot be listed                         | `mat.parse_error`  | `<folder> cannot be read (<strerror>); its contents are not documented.`                                                                       | the folder      |
| entries of a folder give a permission error       | `mat.parse_error`  | `<folder>: <n> of its entries cannot be accessed (<strerror of the first>); these are not documented.`                                         | the folder      |
| a name is not valid UTF-8                         | `mat.parse_error`  | `<folder>: the name <bytes of the name, as repr> is not valid UTF-8; it is not documented.`                                                    | the folder      |
| a name holds a control character                  | `mat.parse_error`  | `<folder>: the name <name, as ascii> holds a control character, which a page cannot write; it is not documented.`                              | the folder      |
| on Windows, a name ends in `.` or a space         | `mat.parse_error`  | `<folder>: the name <name, as ascii> ends in a dot or a space, which Windows cannot open by an ordinary path; it is not documented.`           | the folder      |
| a name has white space at its start or end        | `mat.name_spacing` | `<reference>: the name <name, as ascii> has white space at its start or end; write the reference in double quotes: <naming.quote(reference)>.` | the entry       |
| two names of a folder differ only by Unicode form | `mat.parse_error`  | `<reference>: the names <first> and <second> in its folder differ only by Unicode form; <second> is not documented.`                           | the first entry |
| a link to its own folder or a folder above it     | `mat.link_cycle`   | `<folder> links to <real path>, a folder that contains it; the link is not followed.`                                                          | the link        |
| a link that leaves the root                       | `mat.outside_root` | `<reference> links to <real path>, outside matlab_src_code_project_root; it is not documented.`                                                | the link        |
| a folder named like a file                        | `mat.folder_name`  | `<folder>: a folder must not be named like a <extension> file; its contents are not documented.`                                               | the folder      |

- `<folder>` and `<reference>` are path references; the root is `./`. The two names of the Unicode row are written as Python's `ascii` does (`'cafe\u0301.m'`).
- A real path is printed with `/` on every system.
- Every warning has a path, so with CHF-22 (ready) every one has a location. The issue names `mat.folder_name`; `model.md` reads it as every warning, and so does this spec.
- `mat.folder_name` is an error, not a warning. A `ProjectWarning` has no level, so `reporting` must know it by its subtype. With CHF-07 and CHF-22 (ready) it has the folder as its location and `suppress_warnings` does not hide it.
- There is one walk. `sidecars` calls it at `config-inited` and drops the warnings. `index` keeps them and returns them first in its `warnings()`, and its caller gives them to `reporting`.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                        | Status                                                                                                     |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| CH-FAULT-06                | A folder that cannot be listed: one `mat.parse_error`, the folder stays in the project without entries, the build completes.                                                        | Changes with CHF-22 (ready): the warning has the folder as its location; its text is as pinned.            |
| CH-FAULT-07                | A link to a folder above it is not followed (`mat.link_cycle`); a link out of the root is left out (`mat.outside_root`); a link to a file in the root is a project file of its own. | Changes with CHF-22 (ready): the warning has the link as its location; its text is as pinned.              |
| CH-FAULT-08                | `café.m` in NFD and NFC in one folder: one `mat.parse_error` that names both; the one listed first is kept, under the NFC reference.                                                | Changes with CHF-22 (ready): the warning has the file that is kept as its location; its text is as pinned. |
| CH-FAULT-09                | A name that is not valid UTF-8: one `mat.parse_error` on its folder; the entry is left out.                                                                                         | Changes with CHF-22 (ready): the warning has the folder as its location; its text is as pinned.            |
| CH-NAMES-09                | `x.m/`, `y.rst/` and `notes.MD/`: one `mat.folder_name` each, and nothing below them is in the project.                                                                             | Changes with CHF-07 and CHF-22 (ready): the error has the folder as its location.                          |
| CH-NAMES-12                | The same folders with `suppress_warnings = ["mat.folder_name"]`.                                                                                                                    | Changes with CHF-07 (ready): the errors still show. The walk returns them either way; `reporting` decides. |
| CH-CONFIG-09               | Include `*.m` and `scratch/**`, exclude `scratch/draft.m`: the root files and `scratch/idea.m` are taken, `tests/` is not walked.                                                   | As pinned. CHF-05 (ready) changes a role's warning in `domain`, which asks `Selection.includes`.           |
| CH-CLASSIFY-03             | A `.mexa64` file beside a `.m` file is among its siblings.                                                                                                                          | As pinned.                                                                                                 |
| CH-SIDECAR-01, 06          | A file with a configured suffix beside code is a sidecar doc and no project file; with no suffix configured there are none.                                                         | As pinned.                                                                                                 |
| CH-INCR-05                 | A folder below the root with a `conf.py`: its `.rst` files are no sidecar docs, and the folder has `sphinx_project`.                                                                | As pinned for the walk. E2E-F6 and CHF-33 (ready) change what `index` and `sidecars` do with it.           |
| CH-ANCHORS-07, CH-NAMES-06 | Folders named `données/`, `my folder/`, `+shapes/`, `@Box/` and `private/` keep their names in the references.                                                                      | As pinned.                                                                                                 |

No scenario covers these; unit tests on small trees do:

- a Sphinx output folder or `_build` below the root, a Windows junction (on Windows only), a link between two sibling folders, an entry that gives a permission error, a broken link, a `..` in a pattern, `is_within`, and a root that is no folder;
- the table that compares `Selection` with Sphinx's matcher, and the table of `normalize_pattern`.

For finding 5 of the agent review of #380 they also cover:

- ` leading space/test.m` beside `leading space/test.m`, and `two  spaces/` beside `two spaces/`: all four taken, with one `mat.name_spacing` for the first;
- a folder whose name starts with U+00A0 and one whose name ends with U+3000, each with one `mat.name_spacing`;
- a name with a tab and one with a line break, each left out with its warning, on Linux and macOS only, because Windows refuses U+0001 to U+001F in a name;
- one with U+2028, left out with its warning, on every system;
- a folder named with U+2000, whose reference holds U+2002 after NFC and is written in quotes;
- on Windows only, a folder `lib.` beside `lib/` and a file `f.m.` made with extended paths, each left out with its warning and neither read, while `lib/` is walked (finding 5 of the agent review of #380, fourth round);
- the quoted patterns `" leading space/*.m"` and `"two  spaces/**"` in the table of `normalize_pattern`;
- a table of `split_patterns` with the example of `split_patterns`, a quoted pattern holding a line break, `""` in quotes, and a quote that does not close.

The made-up file type of the test suite, with two extensions, shows that the walk takes its files without a change here.
