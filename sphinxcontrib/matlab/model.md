# `model`

## Purpose

Defines the data about **objects** that passes between modules: the words of an **object type**, the object a file type's parse returns, and a warning that is not yet reported. File types make the objects, and `objects` makes the `Method` of a method file in a **class folder**. File types, the walk, naming, the page records, the config and the guard of `filetype` make warnings. Almost every module above reads them.

The module promises three things:

- Everything here is a frozen dataclass that compares by value and can be pickled.
- Every fact about a parsed object is a field with a default. No reader tests whether an object has an attribute, and "the object without content" is an object like any other.
- A value that breaks a rule of the error table is refused when it is made, with a `ValueError`.

The module does not parse, look up or render, and no method reaches the index, the domain or Sphinx. An object does not know its **path reference**, its **MATLAB name**, its **classification** or its owner. Those are in the index and in `objects`.

## Layer and imports

Layer 3.

- Imports: `naming`; also only the standard library (`dataclasses`, `pathlib`).
- Imports no Sphinx and no docutils.
- Called by: `filetype` and the file types, which make the objects and the warnings; `objects`, which puts the method files of a **class folder** into their class; `reporting`, which gives a `ProjectWarning` to Sphinx; and every module that reads objects, object types or warnings: `resolution`, `walk`, `index`, `page_records`, `help_text`, `config`, `domain`, `documenters`, `class_documenters`, `folder_documenters`, `external`, `api_check`, `apidoc`, `quickstart`.
- Calls at run time: `naming.is_member_key`, when an object is made; nothing that is passed in.

## Public interface

A file type's `parse` returns one parsed object for the file: an `Object` of the class its object type names, with the file's **members** inside it. Documenters, the **API check** and the tools read the object's fields and its object type's words; they never parse a file themselves. Warnings travel beside the object as `ProjectWarning` values until `reporting` gives them to Sphinx.

For example, the `.m` file type parses this `Shape.m`:

```matlab
classdef Shape < handle
    % A shape on the page.
    properties (Access = private)
        Width (1,1) double {mustBePositive} = 1 % The width.
    end
    methods
        function a = area(obj)
            % The area.
            a = obj.Width^2;
        end
    end
end
```

into this object (fields left at their defaults are not shown):

```python
ClassObject(
    object_type=CLASS,
    help_text="A shape on the page.",
    help_line=2,
    line=1,
    superclasses=("handle",),
    members=(
        Property(
            object_type=ATTRIBUTE,
            key="Width",
            help_text="The width.",
            help_line=4,
            line=4,
            attributes=Attributes((("Access", "private"),)),
            size=("1", "1"),
            type="double",
            validators=("mustBePositive",),
            default="1",
        ),
        Method(
            object_type=METHOD,
            key="area",
            help_text="The area.",
            help_line=8,
            line=7,
            signature=Signature(inputs=(Argument("obj"),), outputs=(Argument("a"),)),
        ),
    ),
)
```

The object holds no path reference and no MATLAB name: if `Shape.m` is at the project root, the index knows the file as `Shape.m` and the class as `Shape`. `access(...)` of the `Width` member gives `Access("private")`.

### Object types

```python
@dataclass(frozen=True)
class ObjectType:
    name: str
    object_class: type["Object"] | None
    label: str
    role: str
    section: str
    noun: str
    plural: str
    index_text: str
    parentheses: bool = False
    has_members: bool = False
    member: bool = False
    prefix: str = ""

    def empty(self) -> "Object": ...
```

An object type is what an object is, with every word shown for it. Every such word is a field; no other module types one in.

- `name`: the type's name. It names the directive `mat:<name>` and the type of an inventory entry, and it is what a record kept between builds holds. The auto directive of a type is `mat:auto<name>` unless its documenter names another (`documenters`).
- `object_class`: the class of the parsed objects of this type. `None` for a type that no file type parses: a **folder object**, a **namespace object**, a **sidecar doc**.
- `label`: the word the domain shows for the type.
- `role`: the role, `:mat:<role>:`. Two object types may share one; the role then finds objects of either.
- `section`: the title of the section that lists such objects on an **API page**; `""` when API pages have none.
- `noun`: one such object, in the report of `scmd quickstart`.
- `plural`: several of them, in the summary of the **API check**.
- `index_text`: the entry in the general index, a `%` format; `""` for no entry. The first `%s` is the object's MATLAB name, or for a **member** its own name. The second, if there is one, is the owner: the folder's path reference for what a file defines, the class's MATLAB name for a member. The texts keep `%s` because Sphinx's message catalog translates them; the domain does the translation.
- `parentheses`: the name is shown with `()`: in a signature without arguments and in the text of a link. CHF-12 (ready) decorates a link by the target's object type, so the type must say it.
- `has_members`: an object of this type can have **members**. `scmd apidoc` does not parse, so it writes `:members:` by this field.
- `member`: an object of this type is a member of another object. True for `METHOD`, `STATIC_METHOD`, `ATTRIBUTE` and `EVENT`.
- `prefix`: the word the domain shows before the name in a signature: `class` for `CLASS`, `static` for `STATIC_METHOD`, none for the others.
- `empty()`: the object of this type without content, `object_class(object_type=self)`.

The module defines the core object types below. A file type may use them or declare its own. `has_members` is true for `CLASS` alone.

| Constant        | `name`         | `object_class`    | `label`       | `role`      | `section`    | `noun`        | `plural`       | `index_text`              | `parentheses` |
| --------------- | -------------- | ----------------- | ------------- | ----------- | ------------ | ------------- | -------------- | ------------------------- | ------------- |
| `FUNCTION`      | `function`     | `FunctionObject`  | function      | `func`      | Functions    | function      | functions      | `%s() (function in %s)`   | yes           |
| `CLASS`         | `class`        | `ClassObject`     | class         | `class`     | Classes      | class         | classes        | `%s (class in %s)`        | no            |
| `SCRIPT`        | `script`       | `ScriptObject`    | script        | `scpt`      | Scripts      | script        | scripts        |                           | no            |
| `DATA`          | `data`         | `ScriptObject`    | data          | `data`      |              | data          | data           | `%s (data in %s)`         | no            |
| `METHOD`        | `method`       | `Method`          | method        | `meth`      |              | method        | methods        | `%s() (%s method)`        | yes           |
| `STATIC_METHOD` | `staticmethod` | `Method`          | static method | `meth`      |              | static method | static methods | `%s() (%s static method)` | yes           |
| `ATTRIBUTE`     | `attribute`    | `AttributeMember` | attribute     | `attr`      |              | property      | properties     | `%s (%s attribute)`       | no            |
| `EVENT`         | `event`        | `Event`           | event         | `event`     |              | event         | events         | `%s (%s event)`           | no            |
| `FOLDER`        | `folder`       | `None`            | folder        | `folder`    |              | folder        | folders        | `%s (folder)`             | no            |
| `NAMESPACE`     | `namespace`    | `None`            | namespace     | `namespace` |              | namespace     | namespaces     | `%s (namespace)`          | no            |
| `SIDECAR`       | `sidecar`      | `None`            | sidecar doc   | `sidecar`   | Sidecar docs | sidecar doc   | sidecars       |                           | no            |

- `ATTRIBUTE` is the type of a property and of an enumeration member. Its `noun` and `plural` are those of a property, which is what the API check counts.
- `DATA` is the type of a script that a page documents as data. No file has it as its classification.
- `application` is not here. The `.mlapp` file type declares it, with the object class `FileObject` and the words application, `app`, Apps, app, apps, `%s (application in %s)`.

### Parsed objects

```python
@dataclass(frozen=True)
class Object:
    object_type: ObjectType | None = None
    key: str = ""
    help_text: str = ""
    help_line: int | None = None
    line: int | None = None
    members: tuple["Object", ...] = ()
```

`Object` is the base of every parsed object. These six fields are all the core reads from an object class that a file type brings.

- `object_type`: what the object is. `None` only in an object made without arguments; a file type and `ObjectType.empty()` always give one.
- `key`: for a member, its part of the path reference: a text that `naming.is_member_key` takes, as the file type wrote it, in the letter case of the code. `""` for the object a file defines.
- `help_text`: the **help text**, its lines joined by `\n`; `""` for none.
- `help_line`: the line of the file, from 1, of the first line of `help_text`. `None` without help text, and for help text that is not on lines of the file (an app's description).
- `line`: the line, from 1, of the object's declaration. `None` for an object without one: a script, a file that is not text.
- `members`: the members, in the order the file declares them. Nothing here sorts them; the documenters sort by code point, upper case first, as MATLAB's `methods` does (CHF-38, wontfix).

A file type's own object class derives from `Object`, is a frozen dataclass defined at module level, and gives every field it adds a default.

```python
AttributeValue = bool | str | tuple[str, ...] | None


@dataclass(frozen=True)
class Attributes:
    items: tuple[tuple[str, AttributeValue], ...] = ()

    def has(self, name: str) -> bool: ...
    def get(self, name: str) -> AttributeValue: ...
    def word(self, name: str) -> str | None: ...
```

`Attributes` holds the MATLAB attributes of a class, a member or an `arguments` block, by name as written, in source order. A value is one of these:

- `bool`: a logical attribute: `Abstract`, `Abstract = true`, `~Hidden`, `Hidden = 0`.
- `str`: any other value, as written: `private`, `'private'`, `?Friend`.
- `tuple[str, ...]`: a cell, one text per element: `{?A, ?B}`.
- `None`: written without a value, when the file type knows no logical attribute of that name (`Test`).

The three methods read a value by name:

- `has` tells whether a name is given.
- `get` returns the value. It returns `None` for a name that is not given and for one written without a value (`Test`).
- `word` returns a text value without its quotes, so `private`, `'private'` and `"private"` all give `private`. It returns `None` for a name that is not given or whose value is not one text. The access rule of the class documenter and of the API check reads values through `word`, so the quotes are handled in one place.

```python
@dataclass(frozen=True)
class Argument:
    name: str
    help_text: str = ""
    help_line: int | None = None
    size: tuple[str, ...] = ()
    type: str = ""
    validators: tuple[str, ...] = ()
    default: str = ""
    attributes: Attributes = Attributes()
    fields: tuple["Argument", ...] = ()


@dataclass(frozen=True)
class Signature:
    inputs: tuple[Argument, ...] = ()
    outputs: tuple[Argument, ...] = ()
```

A `Signature` holds the inputs and the outputs of a function or method, each in the order of its declaration line. An argument that only an `arguments` block names follows them.

- `name`: as written: `x`, `varargin`, `~`.
- `help_text`, `help_line`: the comment of its line in an `arguments` block.
- `size`, `type`, `validators`, `default`: what its line in an `arguments` block declares, as source text: `("1", ":")`, `double`, `("mustBePositive",)`, `1`. Empty for what is not declared.
- `attributes`: those of the `arguments` block that declares it (`Repeating`, `Output`).
- `fields`: for a name-value argument `opts`, one `Argument` for each `opts.Name` line, named `opts.Name` as written. Each field keeps its own declared values and comment. A field has no fields; `Argument` refuses one that has.

A signature shows the inputs only today. It is decided that it shows the outputs too, before the name, as `help` does, and that what an `arguments` block declares is shown after 1.0 (CHF-10). `outputs`, the declaration fields and `fields` hold what both need.

```python
@dataclass(frozen=True)
class FunctionObject(Object):
    signature: Signature = Signature()


@dataclass(frozen=True)
class MethodDeclaration:
    name: str
    attributes: Attributes = Attributes()


@dataclass(frozen=True)
class ClassObject(Object):
    attributes: Attributes = Attributes()
    superclasses: tuple[str, ...] = ()
    declarations: tuple[MethodDeclaration, ...] = ()


@dataclass(frozen=True)
class ScriptObject(Object): ...


@dataclass(frozen=True)
class FileObject(Object): ...
```

These classes hold what a file defines.

- `FunctionObject`: a function file. Its local and nested functions are not in the model.
- `ClassObject`: a `classdef` file. `superclasses` are the names after `<`, as written, in order. `declarations` are the method signatures written without a body, each with the attributes of its `methods` block; `objects` reads them to give a method file of the class folder its attributes. Properties, methods, events and enumeration members are the `members`.
- `ScriptObject`: a script. It has help text and nothing else.
- `FileObject`: a file that has help text and nothing else the core shows. It is the object class of a file type that needs no page part.

```python
@dataclass(frozen=True)
class Method(Object):
    signature: Signature = Signature()
    attributes: Attributes = Attributes()
    file: PathReference | None = None


@dataclass(frozen=True)
class AttributeMember(Object): ...


@dataclass(frozen=True)
class Property(AttributeMember):
    attributes: Attributes = Attributes()
    size: tuple[str, ...] = ()
    type: str = ""
    validators: tuple[str, ...] = ()
    default: str = ""


@dataclass(frozen=True)
class EnumerationMember(AttributeMember):
    arguments: tuple[str, ...] = ()


@dataclass(frozen=True)
class Event(Object):
    attributes: Attributes = Attributes()
```

These classes hold the members of a class.

- `Method`: a method with a body, or an abstract method's signature. `attributes` are those of its `methods` block. `file` is the path reference of the method's own file in the class folder, and then `line` and `help_line` are lines of that file; `None` for a method written in the `classdef` file. `get.` and `set.` methods and converter methods with a dotted name are not members (decision 25).
- `AttributeMember`: the base of the two member classes whose object type is `ATTRIBUTE`. It adds no field. It exists because one object type has one object class.
- `Property`: `attributes` are those of its `properties` block. `size`, `type` and `validators` are as for an `Argument`. `default` is the source text of the default value. A value written over several lines keeps each line break as `\n`, with or without `...`, and the `...` is not part of the text (CHF-40, ready).
- `EnumerationMember`: `arguments` are the source texts of its constructor arguments: `("1", "0", "0")` for `Red (1, 0, 0)`.
- `Event`: `attributes` are those of its `events` block.

### Access

```python
@dataclass(frozen=True)
class Access:
    level: str  # "public", "protected", "private" or "list"
    classes: tuple[str, ...] = ()
    hidden: bool = False

    @property
    def public(self) -> bool: ...


def access(member: Object) -> Access: ...
```

`access` tells who may use a **member**, read from its attributes in one place. The class documenter, the **API check** and `objects.inherited` all ask here, so they agree.

- For a `Method`, a `Property` or an `Event`, the value read is that of the first attribute given (`Attributes.has`) among `Access`, `GetAccess` and `ListenAccess`. Any other object, an `EnumerationMember` included, is public and not hidden.
- `Attributes.word` gives `public`, `protected` or `private`, in lower case: that is the `level`.
- An empty tuple (`Access = {}`): the level is `private`, as in MATLAB, where such a list gives nobody access (`tests/matlab_runs/matlab-checks-8.md`, section 1).
- Another tuple, or a text that starts with `?`: the level is `list`, and `classes` holds the class names without `?`.
- No attribute, or any other value: `public`. A value that MATLAB refuses is such a value.
- `hidden`: `attributes.get("Hidden")` is `True`.
- `public`: the level is `public` and the member is not hidden.
- `SetAccess` is not part of it. A class's own `Hidden` is read by the caller. Which of level and `hidden` wins is the caller's rule, so the two are separate fields.

In valid code at most one of the three attributes is given. Checked in MATLAB R2026b: a level is written in lower case only (`Access = Private` is an error), `Access` cannot stand beside `GetAccess`, and `GetAccess` on a `methods` block or `Access` on an `events` block is an error.

### Warnings

```python
@dataclass(frozen=True)
class ProjectWarning:
    subtype: str
    message: str
    path: Path | None = None
    line: int | None = None
```

A `ProjectWarning` is a warning as data. Pure modules return it; only `reporting` gives it to Sphinx.

- `subtype`: the part after `mat.`: `parse_error` for `mat.parse_error`.
- `message`: the whole text as its producer words it. A warning about a project file starts with the file's path reference.
- `path`: the absolute path of what the warning is about: a project file, a folder, or the source file of a page. `None` when it is about no file, as a warning about a config value is.
- `line`: the line, from 1. `None` for a warning about a whole file or a folder.

## Invariants

- Every class here is a frozen dataclass. Two values with equal fields are equal, have the same hash, and are equal again after pickling.
- Two `ObjectType` values compare by value; their object classes compare by identity.
- Every field of `Object` and of each class derived from it here has a default. `object_class()` raises nothing for any of them.
- `t.empty()` is an instance of `t.object_class`, has the object type `t`, and has no help text, no line and no members.
- An object with an object type is an instance of that type's object class.
- In every object a file type or `objects` produces, a `Method` whose `Static` attribute is true has the object type `STATIC_METHOD` and any other has `METHOD`; a `Property` and an `EnumerationMember` have `ATTRIBUTE`.
- A member has a key and an object type, and no members of its own. No two members of one object have the same key.
- When `help_line` is given, line `i` of `help_text`, from 0, is line `help_line + i` of the file.

The model refuses what the error table below lists. It does not check two of the invariants above, which are the producer's rules:

- the object types of a `Method`, a `Property` and an `EnumerationMember`;
- the lines of `help_line`.

The file type and `objects` keep them, and their tests check them (`filetypes.m`, `objects`). A file type may declare an object type of its own whose object class is `Method`, so the model cannot tell a wrong object type from such a one.

- The model changes no text: keys, names and attribute values keep the letter case of the code.
- No object holds its path reference, its MATLAB name, its owner, a tree-sitter object or anything of Sphinx.
- The module names no file type and no extension, and nothing in it is recursive: an object is checked with one loop over its members.

## Errors and warnings

The model raises these exceptions when a value is made. Inside a file type's `parse`, the guard of `filetype` turns one into `mat.parse_error`.

| Condition                                                                             | Type         | Message                                                                                         |
| ------------------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------- |
| an object is not an instance of its object type's object class, or that type has none | `ValueError` | `An object of the class <Class> cannot have the object type '<name>'.`                          |
| a key that is not empty and that `naming.is_member_key` refuses                       | `ValueError` | `The key <repr> must be one line without white space at either end and without '/' at its end.` |
| a member without a key or without an object type                                      | `ValueError` | `A member needs a key and an object type.`                                                      |
| a member that has members                                                             | `ValueError` | `The member '<key>' has members; members are one level deep.`                                   |
| two members with one key                                                              | `ValueError` | `Two members have the key '<key>'.`                                                             |
| a field of an `Argument` that has fields                                              | `ValueError` | `The field '<name>' has fields; fields are one level deep.`                                     |
| `empty()` of an object type without an object class                                   | `ValueError` | `The object type '<name>' has no object class.`                                                 |

When a file declares a member name twice, the file type decides which declaration it keeps; the model only refuses two members with one key.

The model words no warning. It defines how one is held. The warnings about a file that a parse finds are these, with what the `ProjectWarning` of each holds:

| Subtype           | Found                                                                                                             | `path`   | `line`                                                                                                        |
| ----------------- | ----------------------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------- |
| `encoding`        | bytes that are not valid in the file's encoding                                                                   | the file | of the first such byte                                                                                        |
| `invalid_matlab`  | NUL bytes; a function declared with a dotted name; a class named unlike its file                                  | the file | of the NUL byte, of the name, of the `classdef`                                                               |
| `invalid_matlab`  | code that starts with `function` or `classdef` and declares neither; a syntax error; a member name declared twice | the file | of the first line of code, of the first syntax error or of the declaration left out, where known, else `None` |
| `empty_code_file` | a file with no character other than white space                                                                   | the file | `None`                                                                                                        |
| `parse_error`     | a file that cannot be read, or whose file type failed in a way it did not expect (the guard of `filetype`)        | the file | `None`                                                                                                        |

With CHF-22 (ready) every warning names its file, which `path` holds also when `line` is `None`. The texts are their producers': the `.m` file type and the guard of `filetype`.

The warnings of the walk, of naming (`mat.not_callable`), of the page records (`mat.duplicate`) and of the config are `ProjectWarning` values too.

## Scenarios

| Scenario                 | What it shows of this module                                                                                                    | Status                                                                                                                                                                                                                                                                        |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-NAMES-01, CH-FTYPE-07 | A signature is made from `Signature.inputs`, in declaration order, with `~` and `varargin` as written.                          | As pinned: signatures show inputs only, and nothing shows an `arguments` block's defaults, validators, comments and name-value fields. Decided (CHF-10): the outputs are shown before 1.0, `arguments` blocks after it. The model holds both, so neither needs a change here. |
| CH-NSPACE-01             | Keys keep their letter case and members their source order; the model sorts nothing.                                            | Stays (CHF-38, wontfix): the order is by code point (`Box`, `Poly` before `area`), as in MATLAB. The order is the documenters'.                                                                                                                                               |
| CH-CLASS-01              | A class's attributes as `bool`, text or a tuple of texts, and its superclasses in order.                                        | As pinned.                                                                                                                                                                                                                                                                    |
| CH-CLASS-02              | A property's `size`, `type`, `validators` and `default`.                                                                        | Changes with CHF-40 (ready): a default written over several lines keeps its line breaks with or without `...`, so every long default is shortened.                                                                                                                            |
| CH-CLASS-03              | A static method has the object type `staticmethod`; an abstract signature is a `Method`; access attributes are held as written. | As pinned.                                                                                                                                                                                                                                                                    |
| CH-CLASS-04              | Events with their attributes; enumeration members with their constructor arguments, documented as `attribute`.                  | As pinned.                                                                                                                                                                                                                                                                    |
| CH-CLASS-05              | `get.` and `set.` methods and a dotted converter are not members.                                                               | As pinned.                                                                                                                                                                                                                                                                    |
| CH-CLASS-06              | A method file of a class folder is a `Method` with `file`, and its lines are that file's.                                       | As pinned.                                                                                                                                                                                                                                                                    |
| CH-HELP-11               | `help_line` gives a warning in help text the line of the file.                                                                  | As pinned.                                                                                                                                                                                                                                                                    |
| CH-FTYPE-01              | An object type declared by a file type, with `FileObject` and without parentheses.                                              | Changes with CHF-12 (ready): the text of a link is decorated by the target's object type, so `()` follows a name only when that type's `parentheses` is true.                                                                                                                 |
| CH-REFS-09               | The role of a linked name is `ObjectType.role`.                                                                                 | Changes with FT1-R11 (ready): a script, an app and any other object type link from "See also" and auto-link.                                                                                                                                                                  |
| CH-FAULT-06              | A file that cannot be read is documented as an object without content, `empty()`.                                               | As pinned.                                                                                                                                                                                                                                                                    |
| CH-APICHECK-01           | The summary counts under `plural`: functions, classes, methods, properties, events, scripts, apps, sidecars.                    | As pinned.                                                                                                                                                                                                                                                                    |
| CH-QSTART-01             | The report's inventory uses `noun`.                                                                                             | As pinned.                                                                                                                                                                                                                                                                    |
| CH-APIDOC-01             | The sections of an API page are titled by `section`.                                                                            | As pinned.                                                                                                                                                                                                                                                                    |

No scenario tests the model alone; it arrives in the foundation PR, before any page. Unit tests cover it: the defaults and `empty()` of every object class, equality, hashing and pickling, each error of the table, `Attributes.get`, and the table of core object types against the words the scenarios above pin.
