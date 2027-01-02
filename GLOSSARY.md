# matlabdomain

A Sphinx extension that documents MATLAB code. These are the words for how MATLAB code is laid out, and for how its documented objects are named, found and addressed. A MATLAB thing, such as a `.m` or `.slx` file, has MATLAB's word, and a word for it that is not listed has the meaning it has in the MathWorks documentation. A Sphinx thing, such as a folder that `sphinx-build` takes, has Sphinx's word. An entry says so where MathWorks uses the word for something else. The glossary page of the docs, `docs/reference/glossary.rst`, is for users: Sphinx's words, and the first words of the extension that a user meets. For a word that both define, this file is the authority. The page says the same in plainer words, may leave out what a user does not need, and never says otherwise. A change of such a word changes both, in one commit; `tests/test_documentation.py` holds the list of the words in both.

## Language

### MATLAB code layout

**Project**:
The MATLAB code being documented: the files below the **project root** that the folders of the **search path** and the listed folders of **off-path files** bring. It need not be a project in MATLAB's sense, a folder that MATLAB's Projects tools manage.
_Avoid_: source directory, src dir

**Project root**:
The folder that every **path reference** is relative to.
_Avoid_: source root, `matlab_src_dir`

**File type**:
A kind of MATLAB file the tool documents, known by its extensions: `.m`, `.mlapp`, and later Simulink (`.slx` and `.mdl`). No file type is privileged; `.m` is one of them.
_Avoid_: handler, extension (for the concept)

**Core**:
The code that indexes and documents any project: layers 1 to 13 of the package, without the **file types** (`filetypes`, `filetype_pages`) and their list (`file_type_list`). It calls a file type only through the file-type contract and never names one. The tools, `scmd` and the API check, sit above it.
_Avoid_: engine, framework

**Project part**:
The part of a **file type** that reads its files: it gives each file its **classification** and its names, and reads the **objects** in it. It does not use Sphinx, so the `scmd` tools use it too.

**Page part**:
The part of a **file type** that shows its **objects** on a page. A file type has one only when its objects hold something the tool's own pages do not show, as a Simulink model does.

**Classification**:
The **object type** a file's **file type** gives it: what the file defines (a function, a class, a script, an application). A file that cannot be read, is not what its extension says, or declares nothing where it starts to declare something (`function = 1;`), has none.
_Avoid_: file kind

**Namespace**:
A scope for the names of functions and classes, formed by `+` folders: `+a/+b/Foo.m` is `Foo` in namespace `a.b`, and `b` is an inner namespace of `a`. One namespace can span several **namespace folders**: MATLAB treats those of one name as one.
_Avoid_: package, module

**Namespace folder**:
A folder whose name starts with `+`. It contributes its files to a **namespace**.
_Avoid_: package folder

**Class folder**:
A folder whose name is `@` and the name of a class, for a class written in several files: `@Foo` holds class `Foo`. Its other function files are the class's methods when it holds the class's file; see **Method file**.

**Method file**:
A function file directly in a **class folder**, other than the file that defines the class: a method of that class. In a class folder without that file, its function files stay functions. A P-file or MEX file there is a method too; a page describes it by hand in the class's content.

**Private folder**:
A folder named `private`. Only the functions and scripts in the folder immediately above it can call its functions, which MathWorks calls private functions; in a **class folder**, only the class's own code can.

**Plain folder**:
Any folder that is not a **namespace folder**, **class folder** or **private folder**. Its files are in the **global namespace**. One on the **search path** is what MathWorks calls a path folder.
_Avoid_: module

**Global namespace**:
The top-level MATLAB names: those of files outside every **namespace folder**.

**MATLAB version**:
The one **supported release** whose behaviour the tool follows for a **project**, such as its naming and calling rules. The user sets it; the default is the newest supported release.
_Avoid_: MATLAB release (for the setting)

**Supported release**:
A MATLAB release that the tool has been assessed against and accepts as the **MATLAB version**. The newest one can be older than the newest MATLAB.

**Deviation**:
A place where the tool, on purpose, does not do what MATLAB does. Each is listed with its reason on the docs page "Where matlabdomain differs from MATLAB". A difference that is not there is a defect until it is decided and listed.
_Avoid_: exception, quirk

**Index**:
The quick sweep over the **project**: every file of a known **file type** in it, with its **classification** and names, before any page is rendered. A file in it is **callable** or not; a file not in it is **left out**.

**Callable**:
Whether MATLAB, at the configured **MATLAB version**, can call a file in the index by its **MATLAB name**. Each **file type** decides. A file is not callable when MATLAB cannot call its own name (`run-analysis.m`; a keyword, but for a function or script directly in a `+` or `@` folder), when a `+` or `@` folder above it has a name MATLAB cannot call, or a keyword names the first namespace (`+for/`), or when its place keeps MATLAB from calling it (`@C/sub/x.m` from R2026a, `@Bad/Other.m`, a class or an app in a **private folder**, any file of a `+`, `@` or private folder there). Only its name, its place and its **classification** count, not whether its code is valid: a file whose class has another name is callable. A file that is not callable stays in the index and is documented by its **path reference**.

**Left out**:
Not in the index, so no auto directive, folder listing or link reaches it: a file whose folder is not listed, a file the exclude patterns match, a name with a control character, or what lies in a folder named like a code file (`tools.m/`). A file whose name MATLAB cannot call is not left out: it is not **callable**.
_Avoid_: dropped, excluded, skipped

**Search path**:
The **project**'s folders that MATLAB searches for a name, in order: the first folder that has the name wins. Each folder brings its own files and those of its **namespace folders**, **class folders** and **private folder**, not its **plain folders**. The user exports it from MATLAB.
_Avoid_: path list, MATLAB path (for the setting), include path

**Off-path file**:
A documented file whose folder is not on the **search path**, such as an example or a test. MATLAB finds it by name only when its folder is the current folder. Being off the path does not make a file not **callable**.
_Avoid_: not-on-path file, included file

**Precedence**:
MATLAB's choice between several files of the same name: by the order of the **search path**, and within one folder by the kind of file. The function `+pkg/f.m` wins over the static method `f` of a class `pkg` in any order. The file it picks **shadows** the others, which are still documented. MathWorks calls it the function precedence order; its class precedence is something else, the choice of a method by the classes of the arguments.

**Help text**:
The comment block MATLAB's `help` shows for a file or **member**, written before or after its declaration.
_Avoid_: docstring, help comment

**Help-only file**:
A `.m` file with **help text** and no code: `Contents.m`, or the file beside a MEX file or a P-file that holds its help, which MathWorks calls a help file.

**Argument section**:
A section of a **help text** that describes one kind of argument of a function, one **argument entry** for each: its inputs, its **name-value arguments** or its outputs. Its heading says which: `Inputs`, `Name-Value Arguments`, `Outputs`.
_Avoid_: parameter section, entry section

**Empty argument section**:
An **argument section** with its heading and no **argument entry**: the author's mark of where the argument entries of that kind go.
_Avoid_: placeholder section

**Argument entry**:
One argument in an **argument section**: its name, then what an `arguments` block declares of it (size, class, **validation functions**, default value), each part optional, then its description. Say "argument entry", never "entry" alone, which would be an **object**.
_Avoid_: parameter, field, entry (alone)

**Name-value argument**:
An optional input that a caller gives by its name and a value, `Tolerance=1e-6`; an `arguments` block declares it as a field of a structure, `opts.Tolerance`.
_Avoid_: name-value pair, option, keyword argument, kwarg

**Validation function**:
A function in the braces of an argument's declaration that checks its value, such as `mustBePositive`; MathWorks also says validator.
_Avoid_: property (for one)

**Sidecar doc**:
A documentation file (reST or Markdown) kept next to the code it documents.
_Avoid_: companion file

**Simulink sidecar doc**:
A **sidecar doc** with the stem of the Simulink file beside it (`plant.md` beside `plant.slx`) that holds that file's documentation, as **help text** does for a `.m` file. The file's page shows it after the description; a library's is split by **library block**. It is listed nowhere by itself.
_Avoid_: documentation file, Simulink sidecar document

### Objects and names

**Object**:
Anything documented: what a file defines, a **member**, a **folder object** or a **namespace object**. In MATLAB an object is an instance of a class; say **instance** for that.
_Avoid_: entity, entry

**Object type**:
What an **object** is on a page: `function`, `class`, `script`, `application`, `method`, `staticmethod`, `attribute`, `event`, `folder`, `namespace`. It names the object's directive and gives its role, as in `mat:function` and `:mat:func:`. `attribute`, Sphinx's word, is the one type for a property and for an **enumeration member**, which are two things in MATLAB; it is no **attribute**.
_Avoid_: kind, file kind

**Attribute**:
A value that modifies how a class, a **member** or an `arguments` block behaves, such as `Constant` or `Access = private`. For the **object type** `attribute`, say property or **enumeration member**.
_Avoid_: modifier, flag (what a page shows of one)

**Object class**:
The Python class of a parsed **object**, such as the class for functions. Several **object types** may share one; each has one documenter, which renders every object of it.

**Member**:
An **object** inside the object a file defines: a property, method, event or **enumeration member** of a class. A page can also describe, in a class's content, a member that no `.m` file declares: a method in a P-file or MEX file of the class folder, a member inherited from a MATLAB class, a dynamic property.

**Library block**:
A block of a Simulink library that is documented as a **member** of the library: a masked block, or a subsystem without a mask that has ports, found at the top of the library or inside subsystems that have neither a mask nor ports; or one that the configuration adds. A block linked from another library is not one.
_Avoid_: masked block (for one without a mask)

**Valid block name**:
A **library block**'s name as its **member** key holds it: each block name on its path made a valid MATLAB name, as `matlab.lang.makeValidName` does (`Floating (3DOF)` becomes `Floating_3DOF_`). A page shows the block's own name, with a line break written as a space, as Simulink allows.
_Avoid_: sanitized name, cleaned name

**Enumeration class**:
A class with an `enumeration` block, which declares a fixed set of named instances. Its **object type** is `class`, as for any other class.
_Avoid_: enum, enumeration (alone)

**Enumeration member**:
One of the named instances that an **enumeration class** declares, such as `Color.Red`. It is no property, and MATLAB refuses one that has the name of a property, method or event of its class.
_Avoid_: enum

**Superclass**:
A class that another class, its subclass, is derived from. A class names its direct superclasses after `<` in its `classdef` line, by their full **MATLAB names**; the superclasses of those are its superclasses too. A class in a **private folder** is never one. A page lists the direct ones in its "Bases:" line, which is Sphinx's label.
_Avoid_: super class, base class, base, parent class

**Inherited member**:
A **member** that a class takes from a class among its **superclasses**. Of several superclasses that declare it, it is the one that MATLAB uses. The class's page shows one from a class of the project in the **inherited list** or by a **full description**; one from a MATLAB class, such as `delete` from `handle`, is described by hand in the class's content.

**Inherited list**:
The last section of a class's **members** on its page, "Inherited Members": one line for each **superclass** of the project that declares members the class inherits, with a link to each of them. It describes nothing itself: a link goes to the description of the member under this class, else to that under the class that declares it.
_Avoid_: linked list, inherited summary

**Full description**:
The form in which a class's page shows an **inherited member** as it shows the class's own: with its help text, under the class that inherits it (`/Sub.m.run`). A page has it only when asked, in place of the member's name in the **inherited list**. When the class also has a property or a method of the same name, of the other kind, only one of the two has that path: the class's own, else the property.
_Avoid_: full entry, copy

**Object without content**:
The **object** that `ObjectType.empty()` makes: its **object type**, every other field at its default, so no **help text**, no line and no **members**. A file whose parse fails, or that has no **classification** and that an **auto directive** names, is documented as one.

**Auto directive**:
A directive that documents an **object** from its file: `mat:autofunction`, `mat:autoclass`, `mat:autofolder`. It writes the directive of the **object type**, with the **help text** as content.

**Signature**:
The outputs, name and inputs of a function or method, as its function definition line writes them after the word `function`: `[total, count] = f(x, y)`. It comes from the code or is written by hand in a directive, never from the **help text**.
_Avoid_: calling syntax, prototype

**Documenter**:
What writes the reST of one **object** for an **auto directive**: the description directive of its **object type**, its **signature**, its **help text** and its **members**, as a person would write them by hand. One documenter renders one object class; a **file type** with a **page part** brings its own.
_Avoid_: autodocumenter (Sphinx's registry, which the package does not use)

**Written type**:
The **object type** of the description directive an **auto directive** writes: its own, or another it names, as `mat:autodata` writes a script as `mat:data`. The autodoc events get its name, but `method` for a static method, as Sphinx's autodoc does.

**Described object**:
An **object** that a page of the documentation describes, by an **auto directive** or by a directive written by hand. Only a described object can be linked to.

**Object without a file**:
A **described object** whose **MATLAB name** finds nothing in the **project** and is no **near miss**: a directive written by hand, such as `Manual` or `my-tool`. It has no **path reference** and is written by its **MATLAB name** only, which takes the **current namespace** in front when the page set one (`geom.fastarea`).

**Shown name**:
The name a page shows for a **described object**: its **MATLAB name**, or its **path reference** when it has none.

**Path reference**:
An **object**'s identity: its path from the **project root**, starting with `/`, with extension and `/` separators, each name as it is on disk in NFC, white space kept: `/tools/f.m`. A **member** follows its file after the file type's member separator (`.` for `.m`) as one member key (`/Cls.m.area`); a method whose **method file** has the name of a property of the class has the path of its file (`/@Cls/area.m`). Folders end in `/`, and the root is `/`. A **namespace object**'s is its `+` folder names after `/`, without a `/` at the end (`/+a/+b`), which a page never writes. A file or folder whose name holds a tab, a line break or another control character has none: a page cannot write it, and it is left out. On Windows, neither has one whose name ends in `.` or a space, which an ordinary path cannot reach.
_Avoid_: dotted name, ref (in prose), quoted reference

**Relative path**:
A path a page writes from the **current folder**, starting with `./` or `../`: `./f.m`, `../lib/`. It resolves to a **path reference**.

**MATLAB name**:
The name MATLAB uses for an **object** (`pkg.Cls.method`), shown to readers. Objects often share one, such as two files `f.m` in different folders; they share a **path reference** only in the case that **Anchor** names.
_Avoid_: display name, qualified name, dotted name

**Ambiguous name**:
A **MATLAB name** that matches **objects** in the docs of several other projects. Within the **project** no name is ambiguous: **precedence** chooses.

**Current folder**:
The folder that is searched for a **MATLAB name** before the **search path**, like MATLAB's current folder. A page sets it. The text of an **off-path file** has its own folder, or the **plain folder** above when that is a `+`, `@` or `private` folder; the text of a file on the search path has none, unless the user gives it one. From it, the files of its **private folder** are found by name, which MATLAB's command line does not do. **Relative paths** resolve against it on a page, and against the file's own folder in a file's text.

**Current namespace**:
The **namespace** in which a page's **MATLAB names** are tried first. A page sets it; inside **help text** and a directive's content it is the namespace of the object's file.

**Current class**:
The class whose description a text stands in. A name there is tried first as one of its **members**, the inherited ones included.

**Lookup**:
Finding the **object** that a page's text names.

**Near miss**:
A text on a page whose **lookup** finds nothing and that is almost the text of an **object** of the **project**: `tools/f.m` for `/tools/f.m`, `/tools` for `/tools/`, `bad-name` for the file `/bad-name.m`, which is not **callable**. So is every text with a `/` or a file extension that is no path, such as `nosuch/f.m`, though nothing is close to it. A directive refuses it with `mat.not_found`, which says what to write; it does not describe an **object without a file**.
_Avoid_: typo, close match

**Lookup order**:
The order in which **lookup** tries a text: a path from the root or a **relative path**; else, as a **MATLAB name**, a member of the **current class**, a name in the **current namespace**, a file of the private folder beside the text, a name the **current folder** has, the folders that a file's code adds at the top, the name on the **search path**, the folders it adds at the bottom, a **namespace object**. The first step with a match decides.
_Avoid_: precedence (MATLAB's choice)

**Folder object**:
A documented folder: one that has files of the **project** or **sidecar docs**, in it or below it. A **class folder** is not one; it is documented through its class.

**Folder listing**:
What a folder's **auto directive** lists with `:members:`: the **callable** files of one folder. A file that is not callable, or that MATLAB reads by name, is listed only when the page names it.

**Namespace object**:
The one documented **object** for a **namespace**, covering all of its **namespace folders**.

**Chosen description**:
Of the pages that describe one **object**, the description that links, the inventory and the folder index use. Describing an object on two pages gives `mat.duplicate`, unless it is a **folder object**, a **namespace object** or a **sidecar doc**.

**Parse-stage warning**:
A warning that a file type or `objects` gives while it parses a file, as opposed to a warning of the index stage. It is reported in every build while a page holds the file as rendered.

### The Sphinx project

**Sphinx source directory**:
The folder of a Sphinx project's pages, usually `docs`: the first folder that `sphinx-build` takes, the same folder in each version's copy under sphinx-multiversion, or a folder that sphinx-multiproject sets for a project. The relative paths of `exclude_patterns`, of an inventory in `intersphinx_mapping`, of `matlab_src_code_project_root` and of `matlab_apidoc_output_dir` start there. It need not be the **project root**, the folder of the MATLAB code: the word says nothing about where the code is. Sphinx calls it the source directory; "Sphinx" in front says whose source it is, since "source" alone is the MATLAB code here.
_Avoid_: source directory, source dir, Sphinx source folder

**Configuration directory**:
The folder of the `conf.py` that `sphinx-build` reads first: the first folder that `sphinx-build` takes, unless its `--conf-dir` option names another one. The relative paths of `html_static_path` and `templates_path` start there. It differs from the **Sphinx source directory** of a build in three cases: with `--conf-dir`; under sphinx-multiversion, which builds each version in that version's copy, with the configuration directory of the checkout that it runs in; and under sphinx-multiproject, which sets a Sphinx source directory for each project and keeps the configuration directory, also for a path that the `conf.py` of a project sets. The word is Sphinx's, as is the option that names it, `--conf-dir` (`-c`), which `scmd` keeps.
_Avoid_: configuration folder, conf directory, config directory, config folder

**Doctree directory**:
The folder where Sphinx keeps the doctrees, the pickled pages and the environment of a build, so that the next build reads only what changed. `sphinx-build -M html docs docs/_build` puts it at `docs/_build/doctrees`, beside the output directory `docs/_build/html`. With `--builder html` and no `--doctree-dir` it is `.doctrees` inside the output directory, where a tool that publishes that folder publishes it too. The word is Sphinx's, as is the option that names it, `--doctree-dir` (`-d`).
_Avoid_: doctrees folder, doctree folder, `.doctrees`

**Output directory**:
The folder that a builder writes its output into, and that a site is published from. `sphinx-build -M html docs docs/_build` and `sphinx-autobuild -M html docs docs/_build` put it at `docs/_build/html`; `--builder html` takes it as the second folder, after the **Sphinx source directory**. sphinx-autobuild serves this folder. The word is Sphinx's.

### Documentation output

**Anchor**:
An **object**'s id within a page: `mat-` followed by its escaped **path reference**, `mat-/tools/f.m`. An **object without a file** has `mat-` followed by its escaped **MATLAB name** (`mat-Manual`), and a **sidecar doc** `mat-sidecar-` followed by its path. Two objects share one only when they share a path reference: the method `m` of `/Odd.m` and the file `/Odd.m.m` do ([CHF-19](.scratch/characterization/issues/19-anchors-method-and-file-share-reference.md)).

**Stable address**:
A URL that survives moving an **object** to another page: `mat/name/<MATLAB name>`, or `mat/ref` followed by the **path reference** with its leading `/`, each escaped for a file name, and a name too long for one shortened with a hash. A file's MATLAB name has one only when the **search path** chooses that file.
_Avoid_: permalink

**Chooser page**:
The page at a **stable address** that **case twins** share, listing each of them.

**Case twin**:
One of two or more **MATLAB names** or **path references** that differ only in letter case, in the same output folder: `CaseDemo` and `casedemo`, or the **members** `/Circle.m.area` and `/Circle.m.Area`. Each keeps its exact name in its **stable address**; where the output folder ignores case, the twins share one **chooser page**.

**Page records**:
What the package keeps of each page between builds: the **objects** it describes, the files it rendered, and whether it looked a name up or links to objects. From them it says which pages to read again and which to write again.

**In step**:
An output (one builder writing into one folder) is in step with the doctrees when no page was read or removed since it last wrote. One that is not writes every page.

**API page**:
A page that `scmd apidoc` writes from the **project**, as opposed to one a person writes.
_Avoid_: autogenerated page

**Front page**:
The page a reader of a docs site opens first: the root document of the **Sphinx source directory**.
_Avoid_: landing page, home page

**Overview page**:
The **API page** of a namespace or folder that has more items than one page holds. It has the description, the child pages and the list of the **ranged pages**, and none of the items.
_Avoid_: index page, landing page

**Ranged page**:
One of the numbered **API pages** that hold the items of a namespace or folder with an **overview page**, titled with the numbers of its first and last item: "Global (401-500)".
_Avoid_: split page, page part (the part of a file type)

**Marker**:
The text in a file the package wrote that says so: the first line of an **API page**, a comment in a **stable address** file. The package removes only a file that carries its marker. A write that has a marker writes over a file without it only when told to (`--force`): such a file is a person's. `scmd quickstart` writes its files without a marker.
_Avoid_: owner line, stamp

**API check**:
An audit of how completely and correctly a **project**'s **objects** are documented.
_Avoid_: doc check, lint

### The docs of this package

The words of the docs pages' own ground work ([ADR 0009](.agents/adr/0009-docs-for-four-readers.md)), for those who write them.

**Live example**:
An example of the docs that shows its reST source and then what it renders, on the same page: a `literalinclude` of a **snippet**, then an `include` of it. The **objects** it describes come from the **sample project**.
_Avoid_: demo, rendered example

**Snippet**:
A file of `docs/snippets` that pages include, and that is no page of its own: the source of a **live example**, or a fact that several pages give.

**Sample project**:
The MATLAB code in `docs/src` that the docs index for their **live examples**. No **API page** is written from it.
_Avoid_: demo project, example project

**Hover tip**:
The definition of a term of the docs' glossary page, shown where a link to that term is hovered or focused, in the `html` and `dirhtml` builds. `docs/_ext/glossary_tips` writes them.
_Avoid_: tooltip

### Releases

**Known issue**:
A limitation of a release that a user can hit, listed in the docs with what to do instead and the upstream report where there is one. An issue file says it is one with `Known issue: yes`; its docs entry goes when the issue is `done`.
_Avoid_: known bug, known limitation

**Opt-in setting**:
A `matlab_` setting, off by default, that turns on a change a 1.x release brings which alters what an existing **project** sees: a new **file type**, or a **deviation** taken away. Only a major release turns one on by default ([ADR 0010](.agents/adr/0010-new-file-types-are-opt-in.md)).
_Avoid_: feature flag, experimental setting

### Agent skills

These are the words of the shipped skill `writing-help-text`. Each carries the skill's name, so that common words keep their common meaning.

**writing-help-text style guide**:
A project's rules for its **help text**, with examples. The project's maintainer approves it before any help text is written to it.
_Avoid_: style guide (alone, for this one)

**writing-help-text director**:
The agent that runs the skill: it splits the **project** into batches, hands each to a **writing-help-text worker** with the **writing-help-text style guide**, and merges the lists the workers bring back. It writes no help text itself.
_Avoid_: director (alone), orchestrator, coordinator

**writing-help-text worker**:
An agent that a **writing-help-text director** gives one batch: it writes that batch's **help text** to the **writing-help-text style guide** and records what it finds along the way. It changes comments only, never code.
_Avoid_: worker (alone), sub-agent (for the role)

**writing-help-text code issue**:
A problem in a **project**'s code that a **writing-help-text worker** notices while it writes **help text**: recorded for the maintainer, never fixed by the worker.
_Avoid_: code smell (for the entry)

**writing-help-text help-text issue**:
A problem in a **help text** that a **writing-help-text worker** cannot settle from the code alone, such as an unknown unit or an unclear purpose: recorded for the maintainer.
_Avoid_: documentation issue, doc issue

**writing-help-text inconsistency**:
A place where a **help text** says something the code does not do. The **writing-help-text worker** rewrites the help text to match the code and records the old text, in case the code is what is wrong.
_Avoid_: mismatch, discrepancy

**writing-help-text headings pass**:
The first run of the **writing-help-text workers** over the whole scope, before any prose: each writes only the headings of the **argument sections** its files need, an **empty argument section** where an `arguments` block declares the arguments. The maintainer commits it once, so that `scmd argument-sections` can fill the sections without `--force`.
_Avoid_: headings step, first pass
