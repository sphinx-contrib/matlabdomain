# `documenters`

## Purpose

What an **auto directive** does, once, for every **object type**: read the options, find the object, write the description directive with the signature and the **help text**, write the members, and parse what was written. It defines the page part of the file-type contract (`Pages`, `Callback`) and the base documenter (`MatDocumenter`) that every documenter of the package and of a file type derives from. It also holds the three documenters of files without members: of a function, of a script, and of a file whose object class is `model.FileObject`.

A file type that brings documenters is written against this spec: what a documenter declares, what it may override, and which functions it calls are all in "Public interface".

## Layer and imports

Layer 11.

- Imports: `embedded`, `domain`, `help_text`, `objects`, `index`, `resolution`, `reporting`, `model`, `naming`; also `sphinx.ext.autodoc`, `sphinx`, `docutils` and the standard library.
- Called by: `extension` (`Pages`, `PAGES`, `auto_directives`), `class_documenters`, `folder_documenters` and the page module of a file type (everything below), Sphinx (the `run()` of an auto directive).
- Calls at run time what it does not import: the documenters of other modules, which `run_inside` is given as classes; the file types' `parse`, through `objects`; the callbacks other extensions connect to the three autodoc events.
- The page settings (`matlab_auto_link`, `matlab_inherited_members`, `matlab_link_shadowed_files_to_chooser_pages`) are read from Sphinx's config by name. The project settings come from `domain.of(env)`.

## Public interface

### The page part

```python
class Callback(NamedTuple):
    event: str
    function: Callable[..., Any]
    priority: int = 500


@dataclass(frozen=True)
class Pages:
    documenters: tuple[type[MatDocumenter], ...]
    callbacks: tuple[Callback, ...] = ()


PAGES: Pages  # (FunctionDocumenter, ScriptDocumenter, FileDocumenter), no callbacks
```

- `Callback`: `extension.setup_with` calls `app.connect(event, function, priority)` for each. `event` is the name of an event of Sphinx or of an extension that is set up; `function` takes what that event gives, the application first. `500` is Sphinx's own default.
- `Pages`: what a page part brings. `documenters` are the documenters of its object classes, each once. `callbacks` are connected in order, after the core's own.
- `extension.pages()` gives the one list of page parts; `PAGES` here and `class_documenters.PAGES` are the core's two.

### What a documenter declares

```python
@dataclass(frozen=True)
class Auto:
    name: str
    accepts: tuple[ObjectType, ...]
    writes: ObjectType | None = None


BASE_OPTIONS: Mapping[str, Callable[[Any], Any]]
MEMBER_OPTIONS: Mapping[str, Callable[[Any], Any]]


class MatDocumenter(Documenter):
    domain: ClassVar[str] = "mat"
    object_class: ClassVar[type[Object] | None] = None
    described_by: ClassVar[type[ObjectDirective]] = ObjectDirective
    autos: ClassVar[tuple[Auto, ...]] = ()
    option_spec: ClassVar[Mapping[str, Callable[[Any], Any]]] = BASE_OPTIONS
    member_order: ClassVar[int] = 0
    help_signature: ClassVar[bool] = False

    @classmethod
    def auto_for(cls, object_type: ObjectType) -> Auto | None: ...
```

- `object_class`: the **object class** it renders. A documenter renders the objects of every object type `T` with `T.object_class is object_class`; a subclass of the object class is another object class. `None` only for a documenter that is in no `Pages`: the two of `folder_documenters`.
- `described_by`: the hand-written directive its output uses: `domain.ObjectDirective`, or a subclass that names `flags`. `setup_with` registers it as `mat:<T.name>` for every object type of the object class.
- `autos`: its auto directives. `Auto.name` is the directive's name without `mat:` (`automethod`). `accepts` are the object types whose objects the directive documents; each has the documenter's object class. `writes` is the object type of the directive it writes; `None` writes the object's own type.
- With `autos = ()` the documenter has the default: for every object type `T` of its object class, `Auto("auto" + T.name, (T,))`. A documenter that declares `autos` has exactly those. It must declare one named `auto<T.name>` for every object type `T` of its object class that is no member type (`T.member` is false), so every object type a file can be classified as has `mat:auto<name>`; **API pages** write that name.
- `option_spec`: its options, each with a converter as docutils' option specs have them. Every documenter has `BASE_OPTIONS`: `no-index` and its old name `noindex`. `MEMBER_OPTIONS` adds the options of an object with members and of a listing, in the table below. A documenter takes the table, a part of it, or adds options of its own.
- `member_order`: Sphinx's attribute: the place of its objects with `:member-order: groupwise`. `help_signature`: a first line of the help text that is a signature is read as the signature (below).
- `auto_for`: the first of its auto directives that accepts the object type, the default included; `None` when none does. A listing documents a file with it.

| Option of `MEMBER_OPTIONS`                                                                                                   | Value in the directive                    | Converted                                                                                                   |
| ---------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `members`, `private-members`, `protected-members`, `hidden-members`, `access-list-members` and its old name `friend-members` | none, or names split at commas            | `ALL`, or the list of names                                                                                 |
| `exclude-members`                                                                                                            | names split at commas                     | the set of names; `EMPTY` without a value                                                                   |
| `member-order`                                                                                                               | `alphabetical`, `groupwise` or `bysource` | the word                                                                                                    |
| `inherited-members`                                                                                                          | none, or class names split at commas      | the set of names to stop at; empty for all bases (the package's own converter: Sphinx's gives `{'object'}`) |
| `undoc-members`, `show-inheritance`, `no-index`, `noindex`                                                                   | none                                      | `True`                                                                                                      |

### The object

```python
@dataclass(frozen=True)
class Subject:
    reference: PathReference
    object: Object
    record: FileRecord
    owner: PathReference | None = None
    described: PathReference | None = None

    @property
    def names(self) -> tuple[str, ...]: ...


def load(env: BuildEnvironment, reference: PathReference) -> Loaded: ...
def find_object(
    directive: SphinxDirective, name: str, auto: Auto
) -> Subject | None: ...
```

- `Subject`: what one documenter documents. `reference` is the **path reference** of the object where it is defined: a file's, or a member's. `object` is the parsed object. `record` is the index record of the file its lines are in: for a method with `Method.file`, that method file. `owner` is the reference of the object it is a member of; `None` for what a file defines. `described` is the reference it is described under when that is not `reference`: an inherited member is described under the class that inherits it.
- `names`: the texts that name it in `:members:`, `:exclude-members:` and the access options. A member has one, its key. A file has two: its name without the extension, then its name. `names[0]` is the name `autodoc-skip-member` gets and the name it is sorted by.
- `load`: `objects.get(reference)` of `domain.of(env)`, and for each of `Loaded.files` one `records.note_rendered(env.docname, file, index.stamp(file), warnings)` with the warnings of `Loaded.warnings` whose `path` is that file. Every documenter reads a file through it, so every file whose parsed content a page uses is noted. The warnings are not reported here; the build reports them once (`page_records.parse_warnings`).
- `find_object`: the object an auto directive's argument names. `name` is the argument without a signature. It does this, in order:

1. Calls `records.note_lookup(env.docname)`, then `resolution.resolve` on `index.names(file_types)` with `domain.context(env)`, in which `accepts` is the set `auto.accepts`. So two files of one MATLAB name and two object types are each found by the directive of their own type.
2. `Found` of a file: `load`, and the `Subject` of the object the file defines.
3. `Found` with a member key: `load` of the file, then `objects.member` of `entry.reference.with_member(key, entry.member_separator)`. No such member gives the warning of step 5. A member whose object type is not in `auto.accepts` gives the `mat.directive` warning of step 6. The member's `Subject` has the file as `owner`.
4. `Ambiguous`: one `mat.ambiguous` warning with the text of `resolution.advice`; nothing is documented.
5. `NotFound` without `other`, or with an `other` that is `Ambiguous`: `mat.not_found`; nothing is documented.
6. `NotFound` whose `other` is one file without a classification (its record has no object type) and no member key: `load`, which notes the file, and a `Subject` with the object `empty()` of `auto.writes`, or of `auto.accepts[0]` without one. The file is documented without content, as the directive's own type (CH-FAULT-06). A directive whose type is a member type gives the warning of step 5 instead. An `other` with a member key is step 3's: the member is documented when its type is accepted, a member the file does not have gives the warning of step 5, and one of another type the `mat.directive` warning. Any other `other`: `mat.directive`, "cannot document"; nothing is documented.

A core documenter so finds a name among the object types of the core's object classes, and a file type's documenter among its own. On `big-update` an auto directive took any file and documented it as its own type; `resolve` is strict now (FT1-R8, ready), and a file of another object class is a warning, not a crash (FT1-R9, ready).

### Writing one object

```python
class MatDocumenter(Documenter):  # continued
    subject: Subject | None
    auto: Auto | None
    project: Project
    place: tuple[str | None, int | None]

    def __init__(
        self,
        directive: DocumenterBridge,
        subject: Subject | None,
        auto: Auto | None,
        indent: str = "",
        *,
        place: tuple[str | None, int | None],
        args: str | None = None,
        retann: str | None = None,
    ) -> None: ...
    def generate(
        self, more_content: StringList | None = None, *args: Any, **kwargs: Any
    ) -> None: ...
    def format_args(self, **kwargs: Any) -> str | None: ...
    def flags(self) -> tuple[str, ...]: ...
    def annotation(self) -> str | None: ...
    def lead(self) -> tuple[str, ...]: ...
    def help(self) -> tuple[Help, ...]: ...
    def document_members(self, all_members: bool = False) -> None: ...
    def write(self, line: str) -> None: ...
    def warn(self, subtype: str, message: str) -> None: ...
```

- `__init__`: `place` is the source and line of the auto directive a person wrote; a documenter inside another has its outer documenter's. `args` and `retann` are the signature given in the directive. `project` is `domain.of(env)`. `subject` and `auto` are `None` only in the two documenters of `folder_documenters`, which have no parsed object and override `generate`.
- `generate`: writes the object into `directive.result`, as listed below. Sphinx's other parameters are taken and not read.
- `format_args`: the arguments read from the object, as `(a, b)`; `None` for none. The base gives `None`.
- `flags`: the flag options of `described_by` to write, each one of its `flags`. `annotation`: the text of `:annotation:`; `None` writes no such option. The base gives no flags and `None`.
- `lead`: reST lines written before the help text, such as a line that names the base classes. The base gives none.
- `help`: the help texts to render, in order. The base gives one: `Help(object.help_text, object.help_line)`. A class gives its constructor's as a second one when it is asked to.
- `document_members`: writes the members, with `select_members` and `run_inside`. The base writes nothing.
- `write`: adds one line the documenter makes itself, at the current indent. Its source is that of the object's help text (`embedded.Origin(record.path, help_of=reference).source`), so a name in it is looked up from the object's folder, and its line is `object.line`, or 1 without one. Without a subject the line has the source and line of `place`.
- `warn`: reports one page warning at `place`: `reporting.warn(domain.warning_at(subtype, message, *place))`.

A documenter of a file type sets the class attributes and overrides `format_args`, `flags`, `annotation`, `lead`, `help` and `document_members` as it needs. It overrides nothing else. To show the sidecar doc beside its file it writes the line `.. mat:autosidecar:: <reference>` with `write`: `sidecars.render` gives nodes, and a documenter's result is lines.

`generate` writes, in this order:

1. The signature. With `help_signature`, no signature in the directive, and Sphinx's `autodoc_docstring_signature` on: when the first line of the first help text is the object's name (its key, or its file's name without the extension, in the same letter case), optionally after names that end in `.`, then optionally `(arguments)` and after them `->` and a text, and nothing more, the arguments and the text are the signature, and that line and the blank lines after it are not part of the help text. Otherwise the signature given in the directive, else `format_args()`. Then `autodoc-process-signature` is emitted and may replace both parts.
2. An empty line, then `.. mat:<type>:: <name><signature>`. The type is `auto.writes`, else the object's own. The name is the **MATLAB name**: the record's for a file; for a member `naming.member_name` with the MATLAB name of the file it is described under; `naming.quote` of the text of the reference when there is none. The signature is the arguments, then `->` and the text when there is one.
3. The options: `:no-index:` when `no-index` or `noindex` is set; `:reference:` with `naming.quote` of the text of `described`, else of `reference`, so a reference with white space a page would lose reads back; one option for each of `flags()`; `:annotation:` with `annotation()`. Then an empty line. What follows is the content, indented by three spaces.
4. The lines of `lead()`.
5. The help text. Each of `help()` is rendered and added on its own: `help_text.render` with the `help_text.Options` of the config (`matlab_auto_link`, `add_function_parentheses`, `matlab_link_shadowed_files_to_chooser_pages`, the document's `tab_width`), the project's name table, and a `HelpContext` with `reference`, `path` of the record, and the lookup context `help_text` asks for: the folder of the file as current folder, the file as current class when the subject's object type has members (`has_members`), the `owner` when it has one, and the object types of the file types. Its `member` is `objects.member` behind a `load` of the member's file. `Rendered.warnings` go to `reporting.warn_all`. When `Rendered.looked_up` is not empty the page is noted with `note_lookup`. Then `autodoc-process-docstring` is emitted with the lines, and `help_text.follow` gives the lines it left their file lines. Each line is added with the source and line of `embedded.Origin(record.path, line_of, help_of=reference)`. A help text that is blank emits the event with no lines.
6. The content of the auto directive, each line with its own source and line. Then `document_members()`.

What the package uses of Sphinx's class-based `Documenter` (decision 26). On Sphinx 9 the class is in `sphinx.ext.autodoc._legacy_class_based` and `sphinx.ext.autodoc` gives it under the same name. Sphinx no longer uses it for its own directives, but it is not deprecated and needs no switch, so decision 26 stands. The table is what a rework replaces when Sphinx drops it.

| Use                         | Names                                                                                                                                                                                                                                                                                                                                                           |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Overridden                  | `__init__`, `generate`, `format_name`, `format_args`, `format_signature`, `add_directive_header`, `get_sourcename`, `add_content`, `document_members`                                                                                                                                                                                                           |
| Called as Sphinx wrote them | `Documenter.__init__` (with the reference's text as `name`), `add_line`, `format_signature` (after the help-line rule; it emits `autodoc-process-signature`), `process_doc` (it emits `autodoc-process-docstring`)                                                                                                                                              |
| Attributes read or set      | `directive` (the bridge: `env`, `genopt`, `result`, `state`, `lineno`), `env`, `config`, `options`, `name`, `indent`, `args`, `retann`, `object` (the parsed object), `fullname` (the reference's text), `objtype` (set on the instance to the written type's name), and the class attributes `content_indent`, `option_spec`, `member_order`, `titles_allowed` |
| Never called                | `parse_name`, `resolve_name`, `import_object`, `get_real_modname`, `check_module`, `get_object_members`, `filter_members`, `sort_members`, `can_document_member`, `documenters`, `get_attr`, `get_doc`, and the module analyzer                                                                                                                                 |
| Beside the class            | `Options`, `ALL`, the converters `bool_option`, `members_option`, `exclude_members_option`, `member_order_option` (`EMPTY` is what `exclude_members_option` gives), and from `sphinx.ext.autodoc.directive` `DocumenterBridge` and `DummyOptionSpec`                                                                                                            |

`process_documenter_options`, `parse_generated_content`, `AutodocDirective`, `app.add_autodocumenter` and Sphinx's registry of documenters are not used. `extension.setup_with` still sets up `sphinx.ext.autodoc`, for its config values (`autodoc_default_options`, `autodoc_member_order`, `autodoc_docstring_signature`, `autoclass_content`) and its three events. On `big-update` a static method had the name `method` in these events; here every object has the name of its written type, one rule for every file type.

| Event                       | Arguments after the application                                                                                                                                                                           | Result                                                                  |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `autodoc-process-signature` | the written type's name, the text of `reference`, the parsed object, the documenter's `Options`, the arguments as `(a, b)` or `None`, the text after `->` or `None`                                       | a pair replaces the arguments and the text                              |
| `autodoc-process-docstring` | the same first four, then the list of help lines, which a callback changes in place                                                                                                                       | none                                                                    |
| `autodoc-skip-member`       | the written type's name of the outer object (`folder` and `namespace` for a listing), `names[0]` of the member, its parsed object, whether the rules below leave it out, the outer documenter's `Options` | `True` leaves it out, `False` keeps it, `None` leaves the rule's answer |

### Options

```python
def read_options(
    documenter: type[MatDocumenter],
    config: Config,
    written: Mapping[str, str | None],
    handed_on: Mapping[str, Any] | None = None,
) -> Options: ...
def split_argument(argument: str) -> tuple[str, str | None, str | None]: ...
def directive_options(
    directive: SphinxDirective, documenter: type[MatDocumenter]
) -> Options | None: ...
```

`read_options` gives the `Options` of one documenter. `written` are the options as a directive has them, unconverted. It is the package's own code, because Sphinx's reads `autodoc_default_options` for its own option names only.

1. The defaults: each entry of `autodoc_default_options` whose name is in `documenter.option_spec` and whose value is not `False`. `:no-<option>:` in `written`, for any option of the spec, removes that default.
2. An option in `written` replaces its default. For an option whose value is a list or set of names, a written value that starts with `+` is added to the default's names; without a default the `+` is dropped.
3. Each value is converted by the option spec. A name in `written` that is neither an option of the spec nor `no-` and one, and a value its converter refuses, raise `ValueError` with the reason.
4. `friend-members` is read as `access-list-members` when that option is not set.
5. `inherited-members` is not set while `matlab_inherited_members` is off.
6. `handed_on` holds converted values an outer documenter gives; each whose name is in the spec replaces what steps 1 to 5 gave.

`split_argument` splits an auto directive's argument into a name, the arguments and the text after `->`: a name or a **quoted reference**, then optionally `(arguments)` without parentheses inside, then optionally `->` and a text. A quoted reference is read with `naming.read_quoted`, and the name keeps its quotes for `find_object`, whose lookup reads them; a `(` inside the quotes is no argument.

`directive_options` is the option half of an auto directive's `run()`: `read_options` with `directive.options`. A `ValueError` is reported as the error of the table below and gives `None`; the directive then adds nothing. `inherited-members` written in the directive while `matlab_inherited_members` is off gives its warning, once for the directive. From the defaults that option is dropped without a warning here; `class_documenters` warns once for the build.

### Members and documenters inside one another

```python
@dataclass(frozen=True)
class Selected:
    members: tuple[Subject, ...]
    missing: tuple[str, ...] = ()


def select_members(
    documenter: MatDocumenter,
    candidates: Sequence[Subject],
    *,
    documented: Callable[[Subject], bool] | None = None,
    group: Callable[[Subject], int] | None = None,
) -> Selected: ...
def run_inside(
    outer: MatDocumenter,
    documenter: type[MatDocumenter],
    subject: Subject,
    handed_on: Mapping[str, Any] | None = None,
) -> None: ...
```

`select_members` decides which of `candidates` the outer `documenter` writes, and in what order, from its options. `documented` says whether a candidate counts as having help; without it, one with a help text that is not blank. `group` gives the place of a candidate for `groupwise`.

1. **Asked for.** Without `members`, none. With `members` alone, every candidate. With names, the candidates one of whose `names` is written; a written name that no candidate has is in `missing`, and the caller words the warning.
2. **Excluded.** A candidate one of whose `names` is in `exclude-members` is left out.
3. **Access**, only when `members` has no names; a candidate that `members` names passes whatever its access. With `a = model.access(candidate.object)`: a `private` level needs `private-members`, a `protected` level `protected-members`; else a hidden member needs `hidden-members`; else a `list` level needs `access-list-members`. The option alone allows every such member; with names it allows the members it names, and `access-list-members` the members one of whose `a.classes` it names, with or without `?`. So the level wins over `hidden`, and `hidden` over a list, as on `big-update`. An object that is no member of a class is public and not hidden.
4. **Help.** A candidate that passed, named or not, is kept when it is `documented` or `undoc-members` is set.
5. **`autodoc-skip-member`** is emitted for every candidate that steps 1 and 2 left, with what steps 3 and 4 decided. The first callback that returns `True` or `False` decides.
6. **Order**, by `member-order`, else `autodoc_member_order`. `alphabetical`: by `names[0]` in code-point order, then by the text of the reference. `groupwise`: by `group`, then as `alphabetical`. `bysource`: the order of `candidates`.

`run_inside` writes one object into the result of `outer`: a member into its class, a file into a listing.

- The inner documenter gets options of its own: `read_options(documenter, config, {}, handed_on)`. So its defaults come from `autodoc_default_options` for its own option names, and it sees no option of the outer one that the outer one does not hand on. On `big-update` the inner documenter shared the outer one's options.
- It gets a `DocumenterBridge` of its own with those options, whose `result` is the outer bridge's `result`; the outer `indent`; the outer `place`; and the auto directive `documenter.auto_for(subject.object.object_type)`.
- Its `generate()` is called. Nothing is parsed; the outermost auto directive parses the whole result.
- Sphinx's `document_members` and registry are not used, and no documenter of the package is in the registry.

### The directive

```python
class AutoDirective(SphinxDirective):
    documenter: ClassVar[type[MatDocumenter]]
    auto: ClassVar[Auto]
    has_content = True
    required_arguments = 1
    final_argument_whitespace = True

    def run(self) -> list[Node]: ...


def auto_directives(
    documenter: type[MatDocumenter], object_types: Iterable[ObjectType]
) -> dict[str, type[AutoDirective]]: ...
def parse_result(
    directive: SphinxDirective, result: StringList, origin: Origin
) -> list[Node]: ...
```

- `auto_directives`: one directive class for each auto directive of the documenter, by `Auto.name`. `object_types` are those of the file types; the default of a documenter without `autos` is derived from them. `setup_with` registers each as `mat:<name>` and refuses a name that is taken. It takes the place of the signed-off outline's `AutoFunction`, `AutoScript` and `AutoFile`: a directive belongs to one `Auto` of one documenter, and `mat:autoapplication` cannot be a class the core names.
- `AutoDirective`: its option spec is `DummyOptionSpec`, so `read_options` sees every option as written. `run()` calls `split_argument`, then `directive_options`, then `find_object`; without options or without a subject it adds nothing. It makes the bridge and the documenter, with its own source and line as `place`, calls `generate` with its content, and returns `parse_result` with the origin of the subject's help text.
- `parse_result`: the parse half. An empty result gives no nodes. Otherwise `embedded.parse_into(directive.state, result, origin)` inside `domain.written_at(env, source, line)` of the directive, and `Parsed.nodes`. So every description in the result is recorded at the directive a person wrote. `Parsed.missing` is not used: it is for sidecar docs.

### The three documenters

```python
class FunctionDocumenter(MatDocumenter): ...


class ScriptDocumenter(MatDocumenter): ...


class FileDocumenter(MatDocumenter): ...
```

| Documenter           | `object_class`   | Auto directives                                                                         | Signature                                                                                              | `member_order` |
| -------------------- | ---------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | -------------- |
| `FunctionDocumenter` | `FunctionObject` | the default: `mat:autofunction`                                                         | the names of `signature.inputs`, joined by `, `, in parentheses; none without inputs; `help_signature` | 30             |
| `ScriptDocumenter`   | `ScriptObject`   | `Auto("autoscript", (SCRIPT,))`, `Auto("autodata", (SCRIPT,), DATA)`                    | none                                                                                                   | 0              |
| `FileDocumenter`     | `FileObject`     | the default: `mat:auto<name>` of every object type a file type declares with this class | none                                                                                                   | 0              |

All three have `BASE_OPTIONS`, `described_by = ObjectDirective`, no flags, no annotation and no members. `mat:autodata` documents a script as `mat:data`; a listing documents it as `mat:script`, the first `Auto` that accepts it.

## Invariants

- One object class has one documenter, and an object is written by the documenter of its object type's class. `find_object` never returns an object whose type the directive does not accept. Every description a documenter writes has `:reference:`.
- Every line of help text in a result has the source `domain.help_source` of its file and its line there. Every line a documenter makes has the source of its object's help text. The content of a directive keeps its own.
- Every file whose parsed content a page shows is noted with `note_rendered`, through `load`. Every auto directive notes one lookup.
- The options of an inner documenter never hold an option of the outer one that was not handed on by name.
- A documenter writes only into its bridge's `result`. It parses nothing; one `parse_result` parses the whole result of the outermost directive. Documenters are at most three deep: a listing, a file, a member.
- The module keeps no state and no registry; `PAGES` is a constant. It names no file type and no extension, and the object types it names are `model`'s.
- A warning is made with `domain.warning_at` and given to Sphinx by `reporting`. No text has the prefix.

## Errors and warnings

All are at the auto directive a person wrote. `<directive>` is its name as written. The error of an option had no subtype on `big-update`; it has one because `reporting` gives every record of the package to Sphinx.

| When                                                                                         | Subtype                      | Text                                                                                                                                       |
| -------------------------------------------------------------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| the argument names nothing, or a member its file does not have                               | `mat.not_found`              | `don't know which object to document for <repr of the argument> (use a path reference, a MATLAB name, or a "mat:currentfolder" directive)` |
| the same, and `settings.root` is `None` (CHF-04, ready)                                      | `mat.not_found`              | `don't know which object to document for <repr of the argument>: matlab_src_code_project_root is not set, so the project has no files`     |
| the argument names several objects                                                           | `mat.ambiguous`              | `resolution.advice`: `'<text>' matches several objects: <references>; <hint>`                                                              |
| the argument names an object of a type the directive does not accept (FT1-R8, FT1-R9, ready) | `mat.directive`              | `mat:<auto name> cannot document <reference>, whose object type is <label>, not <labels it accepts, joined by " or ">`                     |
| `:inherited-members:` is written and `matlab_inherited_members` is off                       | `mat.directive`              | `:inherited-members: needs matlab_inherited_members = True in conf.py; the inherited members are left out`                                 |
| an option is unknown or its value is refused                                                 | `mat.directive`, error level | `An option to <directive> is either unknown or has an invalid value: <reason>`                                                             |
| the help text is being rendered already                                                      | `mat.directive`              | `embedded`'s refusal                                                                                                                       |
| a name in the help text is ambiguous                                                         | `mat.ambiguous`              | `help_text`'s, at `<file>:<line>`                                                                                                          |

`extension.setup_with` turns the `ValueError`s of `auto_directives` into its refusal.

| Raised       | By                | Text                                                                                                                                                                                                                                                                   |
| ------------ | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ValueError` | `read_options`    | the reason: `unknown option '<name>'`, or the converter's message                                                                                                                                                                                                      |
| `ValueError` | `auto_directives` | `<Documenter> has no object class.`; `<Documenter> must declare the auto directive 'auto<name>'.` when `autos` lacks the one of an object type that is no member type; `<Documenter>: '<auto name>' accepts the object type '<name>', which has another object class.` |

## Scenarios

| ID                                    | What it shows of this module                                                                                                               | Status                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-HELP-01, 02, 03, 08                | A function's help text is written under its signature, each line with its line of the file.                                                | As pinned.                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-HELP-06                            | A script's help text, by `mat:autoscript`.                                                                                                 | As pinned here; what the parser gives changes with CHF-23 and CHF-67.                                                                                                                                                                                                                                                                                                                         |
| CH-HELP-09                            | Lines that napoleon rewrote keep file lines: `follow` after `autodoc-process-docstring`.                                                   | Changes with LOC-4 and CHF-29 (ready): each rewritten line has the line of its own entry.                                                                                                                                                                                                                                                                                                     |
| CH-HELP-10, CH-HELP-11                | The source and line of every help line; an include in help text.                                                                           | As pinned for 11. Changes with E2E-F4 and CHF-30 (ready) for 10, in `embedded`.                                                                                                                                                                                                                                                                                                               |
| CH-FTYPE-07, CH-NAMES-01              | The signature of a function: inputs in parentheses, `()` without inputs, a signature from the first help line, one given in the directive. | Open (CHF-10): pinned behaviour: a signature read from the code shows the inputs only, and nothing shows what an `arguments` block declares; recommendation: keep that for 1.0.                                                                                                                                                                                                               |
| CH-FTYPE-01, CH-FTYPE-05, CH-FTYPE-06 | `mat:autoapplication` is the file documenter's default directive; an app that cannot be read is documented without help.                   | As pinned.                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-FTYPE-03                           | `thing.m` and `thing.mlapp`, by name.                                                                                                      | Changes with FT1-R8 (ready): `mat:autofunction:: thing` documents the function and `mat:autoapplication:: thing` the app; neither is ambiguous.                                                                                                                                                                                                                                               |
| CH-FTYPE-04, CH-REFS-10               | An app given to `mat:autofunction`, a function given to `mat:autoapplication` and to `mat:autoclass`.                                      | Changes with FT1-R8 and FT1-R9 (ready): each warns "cannot document" and writes nothing; the build goes on.                                                                                                                                                                                                                                                                                   |
| CH-FAULT-03                           | `mat:autofunction` of a blank file.                                                                                                        | Changes with CHF-25 (ready): the file is a script, so the directive warns "cannot document"; `mat:autoscript` documents it.                                                                                                                                                                                                                                                                   |
| CH-FAULT-06                           | An auto directive of a file that cannot be read documents it without content, as the directive's own type.                                 | As pinned.                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-REFS-05                            | An auto directive of a name the project does not have.                                                                                     | As pinned.                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-CONFIG-08                          | Auto directives without a project root.                                                                                                    | Changes with CHF-04 (ready): the second `mat.not_found` text.                                                                                                                                                                                                                                                                                                                                 |
| CH-ANCHORS-08                         | One function documented twice: both descriptions are recorded at their auto directives.                                                    | Changes with CHF-18 (ready), in `page_records`. Open (CHF-19) for `Odd.m.m`: pinned behaviour: the text finds the method `m` of `Odd.m`, and `mat:autofunction` documents it; recommendation: keep the reference format and let `index` warn. With FT1-R8 (ready) the text still finds the method, so `mat:autofunction:: Odd.m.m` warns "cannot document" and `mat:automethod` documents it. |
| CH-CLASS-10, CH-CLASS-11              | `select_members`: names, `:exclude-members:`, `:no-undoc-members:`, and `autodoc-skip-member` returning `False`, `True` or `None`.         | As pinned.                                                                                                                                                                                                                                                                                                                                                                                    |
| CH-NSPACE-01                          | The order of a listing.                                                                                                                    | Open (CHF-38): pinned behaviour: code-point order, so upper case first; recommendation: sort without regard to case, with case as the tie-break.                                                                                                                                                                                                                                              |

No scenario has an option that only a file type's documenter has, a `+` value, a default of `False`, or a documenter with `autos` beside the core's. Unit tests cover `read_options` row by row, `select_members` on subjects made in the test, `auto_directives` and its errors, and a documenter of the made-up file type of the test suite that is run alone and inside a listing.
