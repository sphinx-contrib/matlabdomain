# matlabdomain

A Sphinx extension that documents MATLAB code. These are the words for how MATLAB code is laid out, and for how its documented objects are named, found and addressed.

## Language

### MATLAB code layout

**Project**:
The MATLAB code being documented: everything below the **project root**.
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
The **object type** a file's **file type** gives it: what the file defines (a function, a class, a script, an application). A file that cannot be read, or is not what its extension says, has none.
_Avoid_: file kind

**Namespace**:
A group of MATLAB names formed by `+` folders: `+a/+b/Foo.m` is `Foo` in namespace `a.b`. One namespace can span several **namespace folders**.
_Avoid_: package, module

**Namespace folder**:
One `+` folder, contributing its files to a **namespace**.
_Avoid_: package folder

**Class folder**:
An `@Foo` folder that holds class `Foo`; its other function files are the class's methods when it holds the class's file; see **Method file**.

**Method file**:
A function file directly in a **class folder**, other than the file that defines the class: a method of that class. In a class folder without that file, its function files stay functions.

**Private folder**:
A `private/` folder whose files only code in its parent folder (or class) can call.

**Plain folder**:
Any folder that is not a **namespace folder**, **class folder** or **private folder**. Its files are in the **global namespace**.
_Avoid_: module

**Global namespace**:
The top-level MATLAB names: those of files outside every **namespace folder**.

**MATLAB version**:
The MATLAB release whose naming and calling rules the tool applies.
_Avoid_: MATLAB release (for the setting)

**Callable**:
Whether MATLAB, at the configured **MATLAB version**, can call a file in the index by its **MATLAB name**. A file that is not callable has a valid name in valid folders, but its place keeps MATLAB from calling it (`@C/sub/x.m` from R2026a, `@Bad/Other.m`, `@C/+p/f.m`); it is documented by **path reference**. A file or folder whose own name is not valid is **left out** instead.

**Left out**:
Not in the index, so no auto directive, folder listing or link reaches it: a file or folder whose own name is not a valid name for its **file type**, or a folder whose name is not valid for MATLAB. A page can still describe it by hand.
_Avoid_: dropped, excluded, skipped

**Precedence**:
MATLAB's choice between several files of the same name. The tool deliberately does not model it; same-named files are all documented.
_Avoid_: shadowing (as something the tool resolves)

**Help text**:
The comment block MATLAB's `help` shows for a file or **member**, written before or after its declaration.
_Avoid_: docstring, help comment

**Help-only file**:
A file with **help text** and no code, such as `Contents.m`.

**Sidecar doc**:
A documentation file (reST or Markdown) kept next to the code it documents.
_Avoid_: companion file

### Objects and names

**Object**:
Anything documented: what a file defines, a **member**, a **folder object** or a **namespace object**.
_Avoid_: entity, entry

**Object type**:
What an **object** is: `function`, `class`, `script`, `application`, `method`, `attribute` (a property or an enumeration member), `folder`, `namespace`. It names the object's directive and role, as in `mat:function`.
_Avoid_: kind, file kind

**Object class**:
The Python class of a parsed **object**, such as the class for functions. Several **object types** may share one; each has one documenter, which renders every object of it.

**Member**:
An **object** inside the object a file defines, such as a method, property, event or enumeration member of a class.

**Inherited member**:
A **member** that a class takes from a class of the project among its bases, listed on the class's page with `:inherited-members:`. It is described under the class that inherits it (`Sub.m.run`) and keeps the help text, file and lines of the class that declares it.

**Object without content**:
The **object** that `ObjectType.empty()` makes: its **object type**, every other field at its default, so no **help text**, no line and no **members**. A file whose parse fails, or that has no **classification** and that an **auto directive** names, is documented as one.

**Auto directive**:
A directive that documents an **object** from its file: `mat:autofunction`, `mat:autoclass`, `mat:autofolder`. It writes the directive of the **object type**, with the **help text** as content.

**Documenter**:
What writes the reST of one **object** for an **auto directive**: the description directive of its **object type**, its signature, its **help text** and its **members**, as a person would write them by hand. One documenter renders one object class; a **file type** with a **page part** brings its own.
_Avoid_: autodocumenter (Sphinx's registry, which the package does not use)

**Written type**:
The **object type** of the description directive an **auto directive** writes: its own, or another it names, as `mat:autodata` writes a script as `mat:data`. The autodoc events get its name.

**Described object**:
An **object** that a page of the documentation describes, by an **auto directive** or by a directive written by hand. Only a described object can be linked to.

**Object without a file**:
A **described object** whose **path reference** names no file of the **project**: a directive written by hand whose name finds nothing, such as `Manual` or `tools/written`. The name is its **MATLAB name**, unless it holds `/`, ends in an extension of the file types (`other.m`) or is written in quotes: such a name is a path, and the object has none.

**Shown name**:
The name a page shows for a **described object**: its **MATLAB name**, or its **path reference** when it has none.

**Path reference**:
An **object**'s identity: its path from the **project root**, with extension and `/` separators, each name as it is on disk in NFC, white space kept. A **member** follows its file after the file type's member separator (`.` for `.m`) as one member key, folders end in `/`, and the root is `./`. A **namespace object**'s is its `+` folder names joined with `/`, without a `/` at the end (`+a/+b`). A file or folder whose name holds a tab, a line break or another control character has none: a page cannot write it, and it is left out. On Windows, neither has one whose name ends in `.` or a space, which an ordinary path cannot reach.
_Avoid_: dotted name, ref (in prose)

**Quoted reference**:
How a page writes a **path reference** in a directive or a role: in double quotes, `"tools/f.m"`, taken exactly as written between them, `""` standing for one `"`. Unquoted text there is a **MATLAB name**. A member follows the closing quote after its file type's separator, `"Cls.m".area`. Help text is not a page: it names files as MATLAB's "See also" does, without quotes.

**MATLAB name**:
The name MATLAB uses for an **object** (`pkg.Cls.method`), shown to readers. Unlike a **path reference**, it need not be unique.
_Avoid_: display name, qualified name, dotted name

**Ambiguous name**:
A **MATLAB name** shared by more than one documented **object**.

**Current folder**:
The folder that relative names on a page resolve against, as in MATLAB.

**Folder object**:
A documented folder. A **class folder** is not one; it is documented through its class.

**Namespace object**:
The one documented **object** for a **namespace**, covering all of its **namespace folders**.

**Chosen description**:
Of the pages that describe one **object**, the description that links, the inventory and the folder index use. Describing an object on two pages gives `mat.duplicate`, unless it is a **folder object**, a **namespace object** or a **sidecar doc**.

**Parse-stage warning**:
A warning that a file type or `objects` gives while it parses a file, as opposed to a warning of the index stage. It is reported in every build while a page holds the file as rendered.

### Documentation output

**Anchor**:
An **object**'s id within a page: `mat-` followed by its escaped **path reference**. Two objects share one only when they share a path reference: the method `m` of `Odd.m` and the file `Odd.m.m` do ([CHF-19](.scratch/characterization/issues/19-anchors-method-and-file-share-reference.md)).

**Stable address**:
A URL that survives moving an **object** to another page: `mat/name/<MATLAB name>` or `mat/ref/<path reference>`, each escaped for a file name, and a name too long for one shortened with a hash.
_Avoid_: permalink

**Chooser page**:
The page at an **ambiguous name**'s **stable address**, listing every **object** that has the name.

**Case twin**:
One of two or more **MATLAB names** or **path references** that differ only in letter case, in the same output folder: `CaseDemo` and `casedemo`, or the **members** `Circle.m.area` and `Circle.m.Area`. Each keeps its exact name in its **stable address**; where the output folder ignores case, the twins share one **chooser page**.

**Page records**:
What the package keeps of each page between builds: the **objects** it describes, the files it rendered, and whether it looked a name up or links to objects. From them it says which pages to read again and which to write again.

**In step**:
An output (one builder writing into one folder) is in step with the doctrees when no page was read or removed since it last wrote. One that is not writes every page.

**API page**:
A page that `scmd apidoc` writes from the **project**, as opposed to one a person writes.
_Avoid_: autogenerated page

**Marker**:
The text in a file the package wrote that says so: the first line of an **API page**, a comment in a **stable address** file. The package removes only a file that carries its marker. A write that has a marker writes over a file without it only when told to (`--force`): such a file is a person's. `scmd quickstart` writes its files without a marker.
_Avoid_: owner line, stamp

**API check**:
An audit of how completely and correctly a **project**'s **objects** are documented.
_Avoid_: doc check, lint

### Releases

**Known issue**:
A limitation of a release that a user can hit, listed in the docs with what to do instead and the upstream report where there is one. An issue file says it is one with `Known issue: yes`; its docs entry goes when the issue is `done`.
_Avoid_: known bug, known limitation
