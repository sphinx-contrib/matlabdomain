# `objects`

## Purpose

The parse stage. An `ObjectStore` gives the parsed **object** of any file of the index. It asks the file's **file type** to parse the file on the first request, through the guard of `filetype`, and keeps the result for the rest of the build, in this process.

It also does what needs more than one file:

- It puts the **method files** of a **class folder** into their class.
- It finds a **member** by its **path reference**, in any object.
- It finds the **superclasses** of a class, and the **inherited members** of the class.

The module promises four things:

- **One parse.** A store parses a file at most once, however the file is reached.
- **One walk.** What a class inherits is worked out once in a build, and a superclass is not looked up again for another subclass.
- **No exception for a bad file.** A file that cannot be read or parsed when the store asks for it gives the object of its object type without content, and one warning. A file without a classification gives no object and no warning: the index stage has reported it.
- **Nothing kept.** Nothing parsed is kept between builds or sent between processes (module-map notes, flag F12).

It hides when a file is parsed and how often. The modules above ask for an object by reference and get it with the warnings of its parse; they never call a file type.

## Layer and imports

Layer 7.

- Imports: `index`, `resolution`, `filetype`, `model`, `naming`; also only the standard library (`collections.abc`, `dataclasses`).
- Imports no Sphinx and no docutils.
- Called by: `domain`, which makes one `ObjectStore` at `builder-inited` and holds it on the domain instance; `documenters`, `class_documenters` and `folder_documenters`, through `domain.of(env)`; `api_check.builder`.
- Calls at run time: `parse` of each file type, only through `filetype.parse_file`; `resolution.find_file` with `ProjectIndex.names` and `ProjectIndex.text_context`, for a superclass.

## Public interface

A caller makes one `ObjectStore` from the index and the file types of a build. `get` gives the object of a file, with the warnings of its parse and the files it was made from. `member`, `superclasses` and `inherited` answer from the same objects, so a file they need is parsed once too. `get`, `superclasses` and `inherited` raise for a reference that is no file of the index, which is the caller's mistake; `member` returns `None` for it. A file that cannot be read or parsed raises nothing.

```python
@dataclass(frozen=True)
class Loaded:
    object: Object | None
    warnings: tuple[ProjectWarning, ...] = ()
    files: tuple[PathReference, ...] = ()
    unreadable: bool = False


@dataclass(frozen=True)
class Superclass:
    name: str
    reference: PathReference | None = None
    found: Found | None = None


@dataclass(frozen=True)
class Declared:
    member: Object
    owner: PathReference
    reference: PathReference


@dataclass(frozen=True)
class Inheritance:
    members: tuple[Declared, ...] = ()
    classes: tuple[PathReference, ...] = ()
    beside: tuple[Declared, ...] = ()


class ObjectStore:
    def __init__(self, index: ProjectIndex, file_types: FileTypes) -> None: ...
    def get(self, reference: PathReference) -> Loaded: ...
    def member(self, reference: PathReference) -> Object | None: ...
    def reference_of(self, file: PathReference, member: Object) -> PathReference: ...
    def superclasses(
        self, class_reference: PathReference
    ) -> tuple[Superclass, ...]: ...
    def inherited(self, class_reference: PathReference) -> Inheritance: ...
    def member_keys(self, reference: PathReference) -> MemberKeys | None: ...
    def reached(
        self, class_reference: PathReference, stop: Collection[str]
    ) -> frozenset[PathReference]: ...
```

### `ObjectStore`

One store serves one build in one process. It holds the `ProjectIndex` and the `FileTypes` it was given, the objects it has parsed and what it has worked out from them, and nothing else.

- `domain` makes a new store in every build. So a page that is read again parses its files again.
- In a `-j` build each worker has its own store, and each parses the files its pages ask for.
- `file_types` are the file types the index was built with. A store that was given others raises (see Errors and warnings).

A file is parsed with the read settings it was classified with, `index.settings.read_settings(file_type)`. So the store takes no settings of its own.

### `get`

The object of a project file. `reference` is the reference of a `FileRecord` of the index.

`get` returns a `Loaded`:

- `object`: the object. It is `None` exactly when the file has no **classification**.
- `warnings`: the parse-stage warnings of every file in `files`, in that order. For a class, the warnings of putting its method files in come after them, in the order of the method files. The caller notes the warnings in the page records, by the `path` of each warning; `domain` reports them once per file at `env-updated`.
- `files`: the files the object was made from, the file itself first. The caller notes each as rendered, with its stamp from the index, so the page is read again when any of them changes.
- `unreadable`: whether the file itself could not be read at this stage. A file that was readable when it was indexed can be gone or locked when it is parsed. A method file that cannot be read is told by its own `Loaded`, not by that of its class.

What `get` does depends on the file:

- **A file without a classification** is not parsed. The result is `Loaded(None, (), (reference,))`: the index stage has reported the file, and the directive that names it documents the empty object of its own object type.
- **Any other file** is parsed on the first request. The store calls `filetype.parse_file` with the file type of the file's name, `record.project_file()`, `record.classified(file_types)` and the read settings. For a class that the index has parsed for its properties, it takes that result (`ProjectIndex.parsed`).
  - A `ParsedFile` gives its object and its warnings.
  - A `Failed` gives `classified.object_type.empty()`, the object of the file's object type without content, and its one warning, a `mat.parse_error`. `Loaded.unreadable` is that of the `Failed`.
- **Later requests** for the same reference return the same `Loaded` and read nothing.

#### The class of a class folder

A class folder can hold methods in files of their own. When the record is its folder's `class_file` and the object is a `model.ClassObject`, `get` puts these method files into the class. They are the records whose `method_of` is this reference, in walk order. Each is parsed as its own file, as `get` parses it, and its `FunctionObject` gives one `model.Method`:

- `key`: the stem of the method file.
- `help_text`, `help_line`, `line`, `signature`: those of the file's object. The lines are lines of the method file.
- `attributes`: those of the `MethodDeclaration` in the class's `declarations` whose `name` is the key; none when the class does not declare the method.
- `object_type`: `model.STATIC_METHOD` when those attributes give `Static` as true, else `model.METHOD`.
- `file`: the reference of the method file.

The result is a new `ClassObject`. A method whose key no member of the class has follows the members of the `classdef` file. Its `files` are the class file and then the method files, and its `warnings` are those of all of them.

`get` of a method file returns that file's own object, a `FunctionObject`, as its classification says. An object is always of the object class of its file's classification and knows no owner (`model.md`). The method is a member of the class: its reference is `record.method_of.with_member(stem, separator)`, or that of the method file beside a property of its name.

For example, take this class folder:

```text
@Box/
    Box.m          classdef Box, with the property size, the constructor Box,
                   and the signature "made = make(n)" in a methods (Static) block
    make.m         function made = make(n)
    open.m         function open(box, how)
    private/
        tidy.m     function tidy(box)
```

- `get` of `/@Box/Box.m` gives a class with the members `size`, `Box`, `make` and `open`: the members of the `classdef` file, then the method files in walk order.
- `make` is a `Method` of the object type `STATIC_METHOD`, with the attributes of its declaration. `open` is not declared, so it is a `METHOD` without attributes. Each has the help text, the signature and the lines of its own file, and that file as its `file`.
- `files` is `/@Box/Box.m`, `/@Box/make.m`, `/@Box/open.m`. Three files were parsed, each once.
- `/@Box/private/tidy.m` is no method file (`index.md`), so it is not in the class.
- `get` of `/@Box/open.m` gives the function of that file. The method is the member `/@Box/Box.m.open` of the class.

The rules for the cases beside the plain one:

- **A method file beside a property of its name.** The class has both members, as in MATLAB (`tests/matlab_runs/matlab-checks-24.md`, section 1): `o.area` is the property and `area(o)` the method. The property is `/@Box/Box.m.area` and the method `/@Box/area.m`. The class gets one `mat.property_and_method` warning, but not for a private property, which leaves its name to the method outside the class; when a `methods` block declares the method too, MATLAB refuses the class (section 3 there), and the warning is a `mat.invalid_matlab`.
- **A method file with the key of another member of the `classdef` file.** The member stays, and the method file joins no class (below). So does MATLAB, checked in R2026b: it runs a method with a body in the `classdef` file instead of the file, and keeps an abstract signature abstract. MATLAB refuses a class with an event or an enumeration member of that key, and then the class gets one `mat.invalid_matlab` warning (see Errors and warnings).
- **A class whose parse failed** is the empty `ClassObject`, and gets its method files too.
- **A method file whose parse failed** gives a method without content, with the attributes of its declaration.

Three method files are put into no class. Each stays the function that `get` gives for its own reference, is not parsed for the class, and is not in `files` of the class. Only the third can get a warning here:

- A file whose stem is no member key (`naming.is_member_key`), such as one that ends with a space. No reference can name it as a member. Only a file type that calls such a file a class member gives one: a `.m` file of that name has no `class_member`, so it has no `method_of`.
- The second of two method files with one stem, which two file types can give (`run.m` and `run.toy`). The first in walk order is the method.
- A file with the key of a member of the `classdef` file that is no property, as above. Of two such files with one stem, the first in walk order gets the warning.

A record with `method_of` whose object is no `FunctionObject` is left out of the class too. `index` gives `method_of` only to a function, so only an index made by hand has such a record; the store does not rely on the index for it.

### `member`

The member that a member reference names: the member of `get(reference.parent).object` whose `key` is `reference.member`, compared exactly. The reference of a method file beside a property of its name gives the method.

It returns `None` when the index has no such file, the file has no classification, or the object has no member with that key. It raises `ValueError` for a reference that names no member (`ProjectIndex.member_of`).

It works on any object class, a file type's own included, because it reads only `Object.members` and `Object.key`. One loop finds the member; members are one level deep.

The caller gets the warnings and the files with `get(reference.parent)`, which reads nothing again.

`reference_of` is the other way: the reference of a member that `get` gives for a file. It is `file.with_member(key, separator)`, and for the method beside a property of its name that of its method file.

### `superclasses`, `inherited`, `member_keys` and `reached`

All four take the reference of a file record of the index, and raise the `KeyError` of `get` for any other. The store keeps what the first three give, so a later request looks no name up and parses nothing.

`superclasses` gives the direct superclasses of a class: one `Superclass` for each name in `ClassObject.superclasses`, in that order.

- `found` is what `resolution.find_file` finds for the name in the context of the class's file (`ProjectIndex.text_context`). The name is a full MATLAB name, and this is the lookup order of ADR 0006: the current folder that the file's entry gives, `top`, the search path in its order, `bottom`. The class's namespace and its private folder are not searched (`tests/matlab_runs/matlab-checks-5.md`). It is `None` when no file has the name (`handle`, a class of another project).
- `reference` is the reference of that file when its object type has the object class `model.ClassObject` or one derived from it, and else `None`: when the file that MATLAB would choose is no class, MATLAB refuses the class, and no later file of the name is taken.
- A reference whose object is no `ClassObject` has no superclasses.

`inherited` gives an `Inheritance`: the members a class inherits from the project classes among its superclasses, each a `Declared` with the file of the class that declares it (`owner`) and its path reference there (`reference`, as `reference_of` gives it).

- **Which class a member comes from** is MATLAB's choice (`tests/matlab_runs/matlab-checks-26.md`, sections 1 to 3, and `matlab-checks-27.md`, sections 1, 2 and 5). The class's own members are taken first; none of them is inherited. Of several superclasses that declare a key, the first of these rules that applies decides:
  1. A class that derives from another comes before it, wherever they stand after the `<`. With `Sub < Plain & Changed`, both `< Base`, and `Changed` with its own `level`, `Sub` has that one and not the `level` of `Base`.
  2. A sealed method comes before one that is not sealed.
  3. A member that is not abstract comes before an abstract one.
  4. The first in a walk of the superclasses, depth-first and left to right as each class lists them, comes first. MATLAB refuses most classes in which this rule decides; two abstract members and two `delete` methods are the exceptions.
- **A property and a method of one key** do not take each other's place, whichever classes they come from: the class has both, as in MATLAB (`tests/matlab_runs/matlab-checks-24.md`, sections 4, 5 and 8). Any other member takes both places.
- **Not inherited:** the constructor (the member whose key is the stem of the superclass's file), an `EnumerationMember`, and a private member. A member is private when `model.access(member).level` is `private`. Such a member does not take its key: another superclass's member of that key is inherited.
- `classes`: the files of the superclasses, direct or not, each once: the direct ones in the order after the `<`, then their superclasses, level by level. A superclass without a reference is not among them, and neither is the class itself, so a diamond and a cycle of superclasses end. This order decides no owner. A caller that uses what `inherited` gives notes the files of each (`get(c).files`), so the page is read again when a superclass changes.
- `members`: the members of one owner together, the owners in the order of `classes`, and those of one owner in its order.
- `beside`: those of `members` whose path under the class, `/Sub.m.level`, is that of another member. Of a property and a method of one key the class's own has the path, a private one too, else the property. So no address of a class's own member depends on its superclasses.

A pair of a property and a method that meet by inheritance gives no warning, and neither does a class that MATLAB refuses for its superclasses: MATLAB accepts the first without a word, and says the second itself.

For example, `Bottom < Left & Right`, where `Left` and `Right` both derive from `zoo.Top`, and `zoo.Top` from `handle`:

- `classes` is `Left`, `Right`, `zoo.Top`. `handle` has no reference.
- The members of `Left` come first, then those of `Right`, then those of `zoo.Top`.
- A method `walk` that `zoo.Top` and `Right` both declare is inherited from `Right`, which derives from `zoo.Top`.

`member_keys` gives the same for a lookup, as `resolution.MemberKeys`: every member key, own and inherited, and for each inherited member where it comes from (`InheritedMember`: the `reference` of the `Declared`, and whether it is in `beside`). It is `None` for a file without an object: nobody knows its members. `domain` gives it to `resolution.resolve`.

`reached` gives the files of the superclasses without those that `stop` names and those that the class has through them only. `stop` holds stems of files or MATLAB names (`FileRecord.matlab_name`); one `str` is one name. With `stop` holding `Left`, `Bottom` above reaches `Right` and `zoo.Top`, through `Right`. `stop` changes no owner. The class documenter uses it for `:inherited-members: <names>`: it describes in full the members whose owner is reached. This module reads no setting and no option.

## Invariants

- No module but `filetype` calls `parse` of a file type, and this module calls `filetype.parse_file` only. It never classifies or names a file.
- A store parses a file at most once, and one that its index parsed not again, however it is reached: directly, as a method file of its class, or through any other method.
- The module reads no file itself, writes nothing and gives nothing to a logger. A file that cannot be read or parsed raises nothing; it gives a warning and the object without content.
- `Loaded.object` is `None` exactly when the file has no classification. Otherwise it is an instance of the object class of the record's object type.
- Every object a store returns keeps the invariants of `model`: no two members have one key but a property and the method of a method file, a member has no members, and a `Method` whose `Static` attribute is true has the object type `STATIC_METHOD`.
- A `Method` with a `file` is found only among the members of the class of that file's folder, and that file's record has `method_of` equal to the class file.
- A class folder without a `class_file` puts no file into any object (CHF-11).
- `inherited` returns no path reference twice and none of the class's own members, a key twice only for a property and a method, and ends for every project.
- Every owner in `Inheritance.members` is in `Inheritance.classes`, and every member of `beside` is in `members`.
- The name of a superclass is looked up once for each class that writes it, however many subclasses that class has.
- Two stores share nothing, and the module holds no state of its own. Nothing a store holds is stored between builds or sent between processes.
- The module names no file type and no extension, and nothing in it is recursive.

## Errors and warnings

The module raises for a caller's mistake:

| Condition                                                                                 | Type         | Message                                                                                               |
| ----------------------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------- |
| any method but `member` and `reference_of`, with a reference that is no file of the index | `KeyError`   | the text of the reference                                                                             |
| `get` of a file with a classification that no file type of the store takes                | `ValueError` | `No file type of the store takes <reference>; a store needs the file types its index was built with.` |
| `member` of a reference that names no member                                              | `ValueError` | `<reference> names no member.`                                                                        |

A store that was given other file types than its index was built with also raises the `KeyError` of `FileRecord.classified`, for an object type that none of them declares. A `get` that raises keeps nothing: the next request for the reference raises again.

Warnings are data, a `model.ProjectWarning` in `Loaded.warnings`; the module reports none itself. Three warnings are the module's own, all in the warnings of the class:

| Condition                                                                                   | Subtype                   | Message                                                                                                                                                                                                                                                                                           | Location                                 |
| ------------------------------------------------------------------------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| a method file has the key of an event or an enumeration member the `classdef` file declares | `mat.invalid_matlab`      | `<class reference> declares '<key>' at line <n> and has the method file <file reference>, which MATLAB refuses; the method file is left out of the class.`                                                                                                                                        | the class file, line `<n>` of the member |
| a method file has the key of a property the `classdef` file declares, not a private one     | `mat.property_and_method` | `<class reference> declares the property '<key>' at line <n> and has the method file <file reference>. MATLAB has both: write <property reference> for the property and <file reference> for the method. Rename one of them, or add 'mat.property_and_method' to suppress_warnings to keep both.` | the same                                 |
| a method file has the key of a property, and a `methods` block declares the method too      | `mat.invalid_matlab`      | `<class reference> declares the property '<key>' at line <n> and has the method file <file reference>, whose method it declares too, which MATLAB refuses; rename the property or the method.`                                                                                                    | the same                                 |

A member without a line gives the message without ` at line <n>`, and a warning without a line. A key declared twice in one file is another case: MATLAB refuses it, and the parser documents the last declaration (`filetypes/m/parser.md`).

Every other warning in `Loaded.warnings` is, unchanged, a file type's own parse-stage warning or the one `mat.parse_error` of a `Failed` (see `filetype.md` and the file types' specs). A superclass that is not found gives no warning here: most classes derive from classes outside the project. `class_documenters` warns when an off-path file has its name, or when the search path chose among several files.

The warnings go to the page records, and no object is stored (module-map notes, flag F12).

## Scenarios

| Scenario                 | What it shows of this module                                                                                                                                                                                        | Status                                                                                                                                                              |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CLASS-06              | The method files of `@First`, `/src/@Second` and `/+pkg/@Third` are among the methods of their class, with the help text, signature and lines of their own files; the files of `private/` and `dlls/` are not.      | As pinned.                                                                                                                                                          |
| CH-NAMES-04              | A method file that the class declares takes the attributes of its declaration; one it does not declare has none. Each is a member of its class file: `/@NmBox/NmBox.m.nm_open`, `/+nmpkg/@NmCls/NmCls.m.nm_helper`. | As pinned.                                                                                                                                                          |
| CH-HELP-04               | A method made from a method file has the help text its file's parse gave.                                                                                                                                           | As pinned (CHF-31, `wontfix`): the block before `function` wins, as in any function file and as in MATLAB R2026b. The choice is the parser's; nothing changes here. |
| CH-CLASS-01              | The superclasses of a class in order: `handle` has no reference, a class of the project has one.                                                                                                                    | As pinned.                                                                                                                                                          |
| CH-CLASS-07              | A diamond `Bottom < Left & Right`, both `< zoo.Top`: the inherited members, their owners, and the order `Left`, `Right`, `zoo.Top`.                                                                                 | Changed: `walk` of `Right`, which overrides that of `zoo.Top`, is inherited from `Right`, as in MATLAB; it was from `zoo.Top`, the first in the walk.               |
| CH-FAULT-06              | A file that cannot be read is not parsed again: `Loaded.object` is `None`, with no second warning, and the directive documents it without content.                                                                  | As pinned.                                                                                                                                                          |
| CH-INCR-01               | After an edit, the page that is read again gets its objects from a new store; the output equals a clean build.                                                                                                      | As pinned. No scenario pins that an object is kept between builds (module-map notes, flag F12).                                                                     |
| CH-INCR-06               | In a `-j 2` build each worker parses with its own store; the pages and the warnings equal a serial build's.                                                                                                         | As pinned.                                                                                                                                                          |
| CH-NAMES-08, CH-FAULT-01 | `@OldStyle/` has no classdef: `get` of each of its files gives a function of its own, and no class gets a method.                                                                                                   | Stays (CHF-11, wontfix): old-style classes are not supported.                                                                                                       |
| CH-ANCHORS-08            | The text `/Odd.m.m` parses as the member `m` of `/Odd.m`, which `member` finds; the file of that name is reached by `get` with its record's reference.                                                              | Stays (CHF-19), an accepted cost: MATLAB cannot call the file, and its `mat.not_callable` is the only warning.                                                      |

The module arrives before any page (PR 2), so no scenario passes with it alone. Unit tests cover it in `tests/test_objects.py`, and from PR 9 on the folder listings' scenarios too:

- a counting file type shows one parse per file and store;
- small class folders show the method files, a key that a method file shares with a method, an abstract signature, a property, an event and an enumeration member of the `classdef` file, the last two with their warning, and a class or a method file whose parse fails;
- a table of class hierarchies (a chain, a diamond, a cycle, a private, an abstract and a sealed member) and of superclasses that several files define, on and off the search path and with an entry in its changes, shows `superclasses` and `inherited`, and a chain deeper than Python's recursion limit shows that nothing recurses;
- a table of superclasses that declare a property, a method or both of one name shows `beside`, and that `member_keys` finds each of them;
- a second request, and one for a class with the same superclasses, show that the superclasses are walked once;
- a table of stop names shows `reached`;
- the made-up file type of the test suite shows `member` on an object class of its own with the separator `/`.
