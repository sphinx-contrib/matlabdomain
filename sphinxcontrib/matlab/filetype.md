# `filetype`

## Purpose

`filetype` is the project part of the file-type contract (ADR 0003): what a file type declares, the data it exchanges with the core, and the guard through which the core calls it.

A **file type** reads its own files. The core never names one. It gets the file types of a build as one `FileTypes` value, and calls each only through `classify_file`, `name_file` and `parse_file`. These three are the guard: they turn every failure of a file type, or a file it cannot read, into one `mat.parse_error`, so the build goes on.

This module holds everything the core derives from the file types' declarations: the extensions, the reference syntax, the object types and the settings. So no other module asks a file type what it is.

The page part of the contract (`Pages`) is in `documenters`, because it needs Sphinx and this module must not.

## Layer and imports

Layer 4.

- Imports: `model`, `naming`; also only the standard library (`abc`, `re`, `collections.abc`, `dataclasses`, `pathlib`, `typing`).
- Imports no Sphinx and no docutils.
- Called by: `index` (`classify_file`, `name_file`), `objects` (`parse_file`), and every module that is handed a `FileTypes`: `walk`, `config`, `domain`, `sidecars`, `file_type_list`, the tools.
- Calls at run time: the methods of the `FileType` objects it is given. They are the file types of layer 5, passed in by `setup()` or by a tool. A file type never calls back.

## Public interface

A file type subclasses `FileType`. Whoever builds the set of a build (`file_type_list`, a test, another extension) passes the file types to `FileTypes`, which refuses a set that cannot work together and derives what the core needs. At the index stage `index` calls `classify_file` and `name_file`; for the class file of a class folder with method files it calls `parse_file` too, to learn its properties. At the parse stage `objects` calls `parse_file`. Each returns the file type's result after checking it, or a `Failed` that holds one `mat.parse_error`. None of them raises an `Exception`.

### What a file type declares

```python
class FileType(ABC):
    extensions: tuple[str, ...]
    object_types: tuple[ObjectType, ...]
    member_separator: str
    precedence: int = 0
    settings: tuple[Setting, ...] = ()

    @abstractmethod
    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified: ...

    @abstractmethod
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName: ...

    @abstractmethod
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile: ...
```

- `extensions`: the file names it takes, each a dot and lower-case letters or digits, such as `(".slx", ".mdl")`. A file is of this type when its name ends with one of them, compared exactly; `Foo.M` is no project file.
- `object_types`: every **object type** its files and the **members** in them can have. It may use the core's (`model.FUNCTION`, `model.CLASS`, `model.SCRIPT`) or declare its own.
- `member_separator`: what follows the file's name before a member, in a **path reference** and in a **MATLAB name**: `.` for `.m`. What comes after it is one member key.
- `precedence`: which of two files of one MATLAB name in one folder MATLAB runs: the one of the file type with the higher number. It is 0 for `.m` and 1 for `.mlapp`. `index` reads it when it makes the name table.
- `settings`: its own config values.
- `classify`: the cheap stage. It is called for every new and changed file before any page is read, so it does no more than the classification needs. For a file that is not of its type after all, it returns no object type, with a warning that says why: `index` then gives the file no MATLAB name. For a file of its type that is not valid it returns no object type and `invalid`, with a warning, and the file keeps the name. A file type may give no warning for a file that it never warns about.
- `name`: the file's names. It reads no file. The shared rules are functions of `naming`.
- `parse`: the full stage. It returns one object whose object type is `classified.object_type`, with its members.

A file type keeps no state between calls. The same arguments and the same file content give the same result.

A member key is a text that `naming.is_member_key` takes; `model` and `naming.PathReference.with_member` refuse any other. The file type makes sure of it.

### The data

All are frozen dataclasses that compare by value. They can be hashed and pickled when what a file type puts in them can:

- a `Setting`'s `check` is a function defined at module level;
- a `Setting`'s `default`, and the values in `ReadSettings.own`, are hashable and picklable.

`FileTypes` refuses a default that is not hashable; the rest is the file type's duty.

```python
@dataclass(frozen=True)
class Setting:
    name: str
    default: object
    types: tuple[type, ...]
    check: Callable[[object], str | None] | None = None
```

One row for the config table.

- `name` starts with `matlab_`.
- `types` are the types a value may have; empty means any.
- `check` gets a value of the right type and returns the message for a bad one, without the setting's name: `config` puts the name in front.

A change of the value makes Sphinx read every page again, because it changes what a file reads as. `config.table` refuses a name that the package's own table or its list of removed names already has.

```python
@dataclass(frozen=True)
class ReadSettings:
    fallback_encoding: str | None
    version: MatlabVersion
    own: tuple[tuple[str, object], ...] = ()

    def value(self, name: str) -> object: ...
```

What a file type may know of the config:

- `fallback_encoding`: the encoding of project files that are not valid UTF-8, for `file_text.decode`. It is `None` when none is configured.
- `version`: the **MATLAB version**.
- `own`: the values of its own `settings`, by name. `value` returns one, and raises `KeyError` for a name the file type did not declare.

Two `ReadSettings` that are equal read a file the same way; `index` relies on it.

```python
@dataclass(frozen=True)
class ProjectFile:
    path: Path
    reference: PathReference
    placement: Placement
    siblings: tuple[str, ...] = ()
```

One file of the **project**: its absolute path, its path reference, the `naming.Placement` of its folder, and `siblings`. These are the names of the other files of its folder that have its stem (`foo.mexa64` beside `foo.m`), sorted. A folder of that name is not among them.

```python
@dataclass(frozen=True)
class Classified:
    object_type: ObjectType | None = None
    listed: bool = True
    folder_help: bool = False
    help_only: bool = False
    invalid: bool = False
    warnings: tuple[ProjectWarning, ...] = ()
```

The **classification** of a file and what else the cheap stage finds.

- `object_type`: `None` when the file is not of this file type after all, or when it is `invalid`.
- `listed`: folder listings and **API pages** show the file.
- `folder_help`: the file holds the help text of its folder, as `Contents.m` does.
- `help_only`: the file is a **help-only file**.
- `invalid`: the file is of this file type, but what it holds is not valid and gives no object type. It keeps the MATLAB name of its place, so a directive still finds it by name and documents it without content; a file with `object_type` `None` that is not `invalid` has no MATLAB name.

```python
@dataclass(frozen=True)
class FileName:
    matlab_name: str | None
    callable: bool = True
    not_callable_reason: str = ""
    class_member: bool = False
    warnings: tuple[ProjectWarning, ...] = ()
```

- `matlab_name`: `None` when no MATLAB code can name the file.
- `callable`, `not_callable_reason`: whether the file is **callable** at the MATLAB version, and if not, why, in words for a warning. A file that is not callable stays in the index, and a page documents it by its **path reference**. Folder listings, the pages of `scmd apidoc` and the API check leave it out. A **method file** whose own name is wrong is no method of its class either; one that only a folder above makes not callable stays a method of it (`class_member`, below). Those modules read `callable`; none of them asks why.
- `class_member`: by the layout and its own name alone, the file is a member of the class of its **class folder**. It can be true for a file that is not callable because of a folder above it: its class is not callable either. `name` reads no file, so whether the folder holds the class's file is for `index` and `objects` to find.
- `warnings`: `mat.not_callable`, when this file type reports it.

```python
@dataclass(frozen=True)
class ParsedFile:
    object: Object
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class Failed:
    warning: ProjectWarning
    unreadable: bool
```

`Failed` is what a guarded call returns in place of a file type's result. `unreadable` is true when the file could not be read (`OSError`). It is false when the file type raised another exception or returned a wrong value.

### The file types of one build

```python
class FileTypeError(ValueError): ...


class FileTypes:
    def __init__(self, file_types: Iterable[FileType]) -> None: ...
    def __iter__(self) -> Iterator[FileType]: ...
    def __len__(self) -> int: ...
    def for_file(self, name: str) -> FileType | None: ...
    def extensions(self) -> tuple[str, ...]: ...
    def syntax(self) -> ReferenceSyntax: ...
    def object_types(self) -> tuple[ObjectType, ...]: ...
    def object_type(self, name: str) -> ObjectType: ...
    def settings(self) -> tuple[Setting, ...]: ...
```

- The constructor keeps the order given. It raises `FileTypeError` for a set that cannot work together (see Errors and warnings).
- `for_file`: the file type of a file name, by its extension; `None` for any other name.
- `extensions`: all extensions, in order. The walk takes the files with these, and refuses a folder named like one.
- `syntax`: each extension with its member separator, for `naming.parse_reference`.
- `object_types`: every object type of every file type, each once, in order. One object type may be declared by several file types.
- `object_type`: the object type of a name. It raises `KeyError` for a name no file type declares. A record kept between builds holds an object type's name, not the `ObjectType`, so stored data loads without a file type's module.
- `settings`: all rows, in order.

### The guard

```python
def classify_file(
    file_type: FileType, file: ProjectFile, settings: ReadSettings
) -> Classified | Failed: ...


def name_file(
    file_type: FileType,
    file: ProjectFile,
    classified: Classified,
    version: MatlabVersion,
) -> FileName | Failed: ...


def parse_file(
    file_type: FileType,
    file: ProjectFile,
    classified: Classified,
    settings: ReadSettings,
) -> ParsedFile | Failed: ...
```

Each calls the method of the same name and returns its result. It returns `Failed` instead when:

- the method raises an `Exception`;
- `classify` returns an object type that is not one of `file_type.object_types`;
- `parse` returns an object whose object type is not `classified.object_type`, an object with a key (only a member has one), or a member whose object type is not one of `file_type.object_types` (`FileTypes.object_type` could not load a record of it);
- the method returns a value of another type than it declares: a result of another class, `warnings` that are not a tuple of `ProjectWarning`, from `classify` an `object_type` that is neither an `ObjectType` nor `None`, or from `parse` an `object` that is not an `Object`.

`name_file` and `parse_file` are called only with a `Classified` that has an object type.

Take the file `/+tools/Pump.toy`, whose file type's `parse` raises `ValueError("bad byte")`. `parse_file` returns:

```python
Failed(
    ProjectWarning(
        "parse_error",
        "+tools/Pump.toy cannot be parsed (ValueError: bad byte); "
        "it is documented without content.",
        file.path,
    ),
    unreadable=False,
)
```

Had `parse` raised `OSError(5, "Input/output error")`, the text would be `+tools/Pump.toy cannot be read (Input/output error); it is documented without content.`, and `unreadable` true.

The callers decide what a `Failed` means for the build:

- `index`, after `classify_file` or `name_file`: the file has no classification. Folder listings and API pages leave it out. An unreadable file is read again in the next build.
- `objects`, after `parse_file`: the file's object is `classified.object_type.empty()`, the object without content.

## Invariants

- No module but this one calls `classify`, `name` or `parse` of a file type.
- A guarded call never raises an `Exception`. `KeyboardInterrupt` and `SystemExit` pass through. No code of the file type runs outside the guard's `try`: the checks of a result run inside it, and the text of an exception is read with a fallback to its type's name.
- A guarded call returns exactly one warning for a failure, and a file type's own warnings unchanged otherwise.
- `FileTypes` is not changed after it is built, and nothing is registered anywhere when it is built or when a file type's module is imported.
- This module names no file type and no extension.
- Nothing here is recursive.

## Errors and warnings

`FileTypes(...)` raises `FileTypeError` where the set is built, before `extension.setup_with()` gets it. `config.table` raises it too, for a setting that the package already has, with a message of its own (see `config.md`), and `setup_with()` turns that one into an `ExtensionError`. `cli` prints a `FileTypeError` and exits with 2.

| Condition                                                            | Message                                                                                |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| an extension is not a dot and lower-case letters or digits           | `<FileType>: the extension '<ext>' must be a dot and lower-case letters or digits.`    |
| two file types take one extension                                    | `<FileType> and <FileType> both take '<ext>' files.`                                   |
| one file type takes an extension twice                               | `<FileType> takes '<ext>' files twice.`                                                |
| two file types declare object types that are not equal with one name | `<FileType> and <FileType> declare different object types named '<name>'.`             |
| one file type declares two such object types                         | `<FileType> declares two different object types named '<name>'.`                       |
| a setting's name does not start with `matlab_`                       | `<FileType>: the setting '<name>' must start with 'matlab_'.`                          |
| a setting's default is not hashable                                  | `<FileType>: the default of the setting '<name>' must be hashable.`                    |
| two file types declare one setting name                              | `<FileType> and <FileType> both declare the setting '<name>'.`                         |
| one file type declares a setting name twice                          | `<FileType> declares the setting '<name>' twice.`                                      |
| a member separator is empty or has white space                       | `<FileType>: the member separator must be one or more characters without white space.` |

The guard's warnings are returned as data, in `Failed`. The path is the file's; there is no line.

| Condition                        | Subtype           | Message                                                                     |
| -------------------------------- | ----------------- | --------------------------------------------------------------------------- |
| `OSError` in a guarded call      | `mat.parse_error` | `<reference> cannot be read (<strerror>); <what follows>`                   |
| another exception                | `mat.parse_error` | `<reference> cannot be parsed (<ExceptionType>: <message>); <what follows>` |
| a wrong value from the file type | `mat.parse_error` | `<reference> cannot be parsed (<what was wrong>); <what follows>`           |

The placeholders:

- `<FileType>` is the name of the file type's class. In a `FileTypeError`, when two different classes of the set have that name, each is named by its module and qualified name (`toy_file_type.Toy and test_filetype.Toy both take '.toy' files.`). Two instances of one class count as one file type.
- `<strerror>` is the `OSError`'s `strerror`, or its text when it has none or reading it raises, or its type's name when it has neither.
- `<message>` is the exception's text. Without one, or when making it raises, the parentheses hold `<ExceptionType>` alone.
- `<what follows>` says what the stage does with the file. From `classify_file` and `name_file`: `it is left out of folder listings and API pages.` From `parse_file`: `it is documented without content.` So a build and `scmd apidoc` report a file that cannot be read with one text and one subtype.
- `<what was wrong>` names the method and what it returned:
  - `<method> returned a value of the type '<type>', not a <Class>`
  - `<method> returned warnings that are not a tuple of ProjectWarning`
  - `classify returned a value of the type '<type>' as its object type`
  - `classify returned the object type '<name>', which <FileType> does not declare`
  - `parse returned a value of the type '<type>' as its object`
  - `parse returned an object of the object type '<name>', not '<name>'` (`None` in place of the first name for an object without one)
  - `parse returned an object with the key '<key>'`
  - `parse returned the member '<key>' of the object type '<name>', which <FileType> does not declare`

The second and third rows name Python things on purpose: they report a defect of the file type, not of the file. A file type reports a file that is malformed in a way it expects with a warning of its own, in words (CHF-22).

## Scenarios

| Scenario          | What it shows of this module                                                                                     | Status                                                                                                                                                                                                                                      |
| ----------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-FAULT-06       | A file that cannot be read gives one `mat.parse_error`, is documented without content, and the build completes.  | Changes: the warning comes from the index stage and ends `it is left out of folder listings and API pages.`, and with CHF-22 (ready) it has the file as its location. The directive that names the file still documents it without content. |
| CH-FTYPE-01 to 06 | A second file type, `.mlapp`, with an object type of its own, is indexed, named and parsed through the contract. | Changes with FT1-R8 (ready): a file type other than `.m` no longer gets `.m` behaviour, because naming and classification are its own `name` and `classify`.                                                                                |
| CH-FTYPE-05       | A malformed file gives one `mat.parse_error` and is documented without content.                                  | Changes with CHF-22 (ready): the warning has a location, and it is worded by the file type, without Python exception names.                                                                                                                 |
| CH-FAULT-01       | A whole corpus of project files goes through the three guarded calls with exactly the pinned warnings.           | As pinned.                                                                                                                                                                                                                                  |

No scenario covers an exception inside a file type, a wrong value from one, or a `FileTypeError`. The made-up file type of the test suite does (module-map notes, "The proof"), with unit tests of the guard.
