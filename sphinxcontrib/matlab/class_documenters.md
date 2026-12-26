# `class_documenters`

## Purpose

`class_documenters` writes the page of a MATLAB class: `mat:autoclass` and the auto directives of one **member** (`mat:automethod`, `mat:autoattribute`, `mat:autoenum`, `mat:autoevent`). A class page shows more than a file's help text, and this module hides what that is: the attribute words, the line of superclasses, the class signature, the members in summary sections, the members a class inherits, and what stands after a property's name.

It is the core's second page part. It is written against `documenters` as a file type's page module is: each documenter sets the class attributes and overrides `format_args`, `format_outputs`, `flags`, `annotation`, `lead`, `help` and `document_members`, and nothing else. Which members a page shows is not decided here: the access rule is `model.access` and the filter is `documenters.select_members`.

## Layer and imports

Layer 12.

- Imports: `documenters` and the modules it imports (`embedded`, `domain`, `help_text`, `objects`, `index`, `resolution`, `reporting`, `model`, `naming`); also `sphinx.ext.autodoc`, `sphinx`, `docutils` and the standard library.
- Called by: `extension` (`PAGES`), Sphinx (the `config-inited` callback and the auto directives `documenters.auto_directives` makes of these documenters), `folder_documenters`, which is given the documenters as classes and does not import this module.
- Calls at run time what it does not import: the file types' `parse`, through `objects`; the callbacks of the three autodoc events, through `documenters`.
- It reads the page settings `matlab_class_signature`, `matlab_show_property_default_value`, `matlab_show_property_specs` and `matlab_inherited_members` from Sphinx's config by name, and Sphinx's `autoclass_content` and `autodoc_docstring_signature`.

## Public interface

Four documenters, the three hand-written directives that carry their flags, and one callback:

```python
class ClassDirective(ObjectDirective):
    flags = ("abstract", "sealed")


class MethodDirective(ObjectDirective):
    flags = ("abstract", "sealed")


class AttributeDirective(ObjectDirective):
    flags = ("abstract", "constant", "dependent", "read-only")


class ClassDocumenter(MatDocumenter): ...


class MethodDocumenter(MatDocumenter): ...


class AttributeDocumenter(MatDocumenter): ...


class EventDocumenter(MatDocumenter): ...


def check_inherited_members(app: Sphinx, config: Config) -> None: ...


PAGES: Pages
```

`PAGES` holds the four documenters in this order and one callback: `Callback("config-inited", check_inherited_members)`.

| Documenter            | `object_class`    | Auto directives                                                         | `described_by`       | `option_spec`                   | `member_order` |
| --------------------- | ----------------- | ----------------------------------------------------------------------- | -------------------- | ------------------------------- | -------------- |
| `ClassDocumenter`     | `ClassObject`     | the default: `mat:autoclass`                                            | `ClassDirective`     | `MEMBER_OPTIONS`                | 20             |
| `MethodDocumenter`    | `Method`          | `Auto("automethod", (METHOD, STATIC_METHOD))`                           | `MethodDirective`    | `BASE_OPTIONS`                  | 50             |
| `AttributeDocumenter` | `AttributeMember` | `Auto("autoattribute", (ATTRIBUTE,))`, `Auto("autoenum", (ATTRIBUTE,))` | `AttributeDirective` | `BASE_OPTIONS` and `annotation` | 60             |
| `EventDocumenter`     | `Event`           | the default: `mat:autoevent`                                            | `ObjectDirective`    | `BASE_OPTIONS`                  | 70             |

- `mat:autoclass` writes `mat:class`, and `mat:autoevent` writes `mat:event`.
- `mat:automethod` documents a method and a static method, and writes the member's own type: `mat:method` or `mat:staticmethod`. There is no `mat:autostaticmethod`. `MethodDirective` describes both types.
- `mat:autoattribute` and `mat:autoenum` are one documenter. Each accepts a property and an enumeration member, since both have the object type `ATTRIBUTE`, and each writes `mat:attribute`.
- The three directive classes are the hand-written directives with their flags; `extension.setup_with` registers them in place of the domain's `ObjectDirective`.
- `ClassDirective` also gives a class an entry in the table of contents of its page, under the section it stands in, as Sphinx gives one to a Python class: the parts are the shown name split at its dots (`("geom", "Circle")`), or for a class shown by its path reference the shown path whole (`("/private/Secret.m",)`), and the entry is the last part, or the whole name when `toc_object_entries_show_parents` is `all`. With `toc_object_entries` off there is none. No other object type has an entry.
- A member directive names its member as a role names a method: a MATLAB name or a path reference with the member key (`Cls.method`, `/+pkg/Cls.m.method`), or, in the content of its class, the key alone. `documenters.find_object` reads it: a key alone finds the member before a file of its name, and warns "cannot document" when the directive does not accept the member's type. A member the class inherits is not found this way: it is documented on its own under the class that declares it.

Take `/+geom/Circle.m`, a class with a constructor `obj = Circle(r)`, a property `Radius (1,1) double = 1` and a method `area(obj)`, each with help text. With the default settings, `.. mat:autoclass:: geom.Circle` with `:members:` writes, in outline:

```rst
.. mat:class:: geom.Circle
   :reference: /+geom/Circle.m

   CIRCLE A circle.

   .. container:: members

      Constructor Summary
         ..

         .. mat:method:: geom.Circle.Circle(r)
            :reference: +geom/Circle.m.Circle
            ...
      Property Summary
         ..

         .. mat:attribute:: geom.Circle.Radius
            :reference: +geom/Circle.m.Radius
            :annotation: (1,1) double = 1
            ...
      Method Summary
         ..

         .. mat:method:: geom.Circle.area
            :reference: +geom/Circle.m.area
            ...
```

### The class

**Flags.** `abstract` when the class attribute `Abstract` is true (`Attributes.get` gives `True`), `sealed` when `Sealed` is. No other class attribute is shown.

**Signature.** The constructor is the method whose key is the name of the class file without its extension.

- Without `matlab_class_signature`, and for a class without a constructor, `format_args` gives `None`, and the class is shown without arguments.
- With it, the arguments are the names of all the constructor's inputs, joined by `, `, in parentheses; a constructor without inputs gives `()`, since a class's object type has no parentheses of its own.
- With it, when `autodoc_docstring_signature` is on and the first line of the constructor's help text is a signature with arguments as `documenters.read_help_signature` reads one (the name is the constructor's key), its arguments are shown in their place.
- A signature written in the directive is always shown.

**Superclasses.** With `show-inheritance`, `lead()` gives the line `Bases: <links>` and an empty line, when `objects.superclasses(reference)` is not empty. The links are joined by `, `, in the order of the `classdef` line. The word `Bases:` is translated. Which class a name finds is `objects`' rule: a superclass is a full MATLAB name, looked up by the search path as MATLAB does.

- A superclass with a `reference` is `help_text.link_role`, `` :mat:class:`<name> <reference>` `` with what reST would read otherwise escaped, where the name is the superclass's **MATLAB name**, or the text of its reference when it has none.
- A name that finds nothing in the project (`handle`, `matlab.mixin.Copyable`) is `` :mat:class:`<name as written>` ``, which may link to a class of another project.
- Every other name is `` :mat:class:`!<name as written>` ``, which is no link: a name that finds a file that is no class, which MATLAB refuses as a superclass; one that only an **off-path file** that is a class has; and one that a role in the class would take for something else, such as a class of the same **namespace** or a member.

With `show-inheritance` or `inherited-members`, `lead()` also warns for each name, at the file and the line of the class: `mat.off_path` for a name that finds nothing while a class off the path has it (a full name: a file of the private folder does not count), and `mat.shadowed` for one that the search path chose among several files. With `inherited-members` it warns in the same way for the names in the `classdef` lines of the classes further up, each at its own file and line. `domain.note_text_warning` takes them, so a class that several others inherit from is named once in a build.

**Help text.** By Sphinx's `autoclass_content`:

- `class`, the default: the class's help text.
- `both`: the class's, then the constructor's.
- `init`: the constructor's when it is not blank, else the class's.

With `autodoc_docstring_signature` the constructor's help is without its signature line. Each is a `Help` of its own with its own first line, so every line keeps its line of the file.

**Members.** `document_members` does this:

1. The candidates are the class's own `members`, in the order `objects` gives them: those of the `classdef` file in its order, then the method files of a class folder in walk order, also those the `classdef` file declares. So `bysource` follows the class file and then the names of the method files. Each is a `Subject` with the reference `objects.reference_of` gives, `class.with_member(key, separator)` or, for a method beside a property of its name, that of its method file, the class file as `owner`, and as `record` the class file's, or the method file's for a `Method` with `file`.
2. With `inherited-members` set, the members of `objects.inherited(class, stop)` are added after them, where `stop` are the option's names. Each is a `Subject` with the reference and the record of the member in its owning class, that class as `owner`, and `described` as `Inherited.reference`: `class.with_member(key, separator)`, or with the owning class after an `@` where the class has a property and a method of the key. Each of `Inheritance.classes` is read with `domain.load`, those beyond `stop` too since the paths depend on them, so the page is read again when a superclass changes. `domain.note_text_warning` takes each of `Inheritance.warnings`, so a class that several pages document warns once in a build. Which members are inherited is `objects`' rule (decision 25).
3. `documenters.select_members` chooses among the candidates and orders them. A candidate counts as documented when its help text is not blank or it is an `EnumerationMember`, so an enumeration member is listed without help. The group for `groupwise` is 49 for a static method, and else the `member_order` of the member's documenter. Each name of `Selected.missing` gives the `mat.not_found` warning below.
4. The selected members are written in five sections, in this order: `Constructor Summary` (the constructor), `Property Summary` (each `Property`), `Enumeration Values` (each `EnumerationMember`), `Method Summary` (every other `Method`) and `Event Summary` (each `Event`). Within a section they keep the order `select_members` gave, so inherited and own members mix unless the order is `bysource`. A section without a member is not written (CHF-39, ready). With `autoclass_content` `both` or `init` the constructor's section is not written.
5. The sections are one definition list in a `container` directive with the class `members`, in the content of the class. A section's title is the term and its members are the definition, which starts with an empty comment (`..`), so it is there before the first member. Without a member in any section nothing is written.
6. Each member is written with `documenters.run_inside` and the documenter of its object class. `no-index` is the one option handed on.

**Access.** Which members `:members:` alone shows is `documenters.select_members` with `model.access`; the class documenter adds nothing to it.

| A member with                                    | Is shown with `:members:` alone when                                                         |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| level `public`, not hidden                       | always                                                                                       |
| level `private`                                  | `:private-members:` is given alone or names it                                               |
| level `protected`                                | `:protected-members:` is given alone or names it                                             |
| `hidden`, and a level that is `public` or `list` | `:hidden-members:` is given alone or names it                                                |
| level `list`, not hidden                         | `:access-list-members:` is given alone or names one of `Access.classes`, with or without `?` |

In every row the member must also have help text, unless `:undoc-members:` is given. A member that `:members:` names is shown whatever its access. `:friend-members:` is the old name of `:access-list-members:`.

### The members

**A method.** `help_signature` is on, so with `autodoc_docstring_signature` and no signature written in the directive, a first help line that is the method's signature gives it, as for a function.

- `format_args` gives the names of the inputs, joined by `, `, in parentheses, and `None` for a method without inputs; the domain then shows `()`, since a method's object type has `parentheses`.
- `format_outputs` gives the outputs, as for a function: `obj = C(a)` for a constructor. The class's own signature (`matlab_class_signature`) shows arguments only.
- A first input named `obj` or `self` is left out, unless the method is the constructor or its type is `STATIC_METHOD`.
- The flags are `abstract` and `sealed`, from `Abstract` and `Sealed` of its `methods` block.
- A method with `file` has that file's record, so its help lines have the method file as their source and its lines.

**A property.** The flags come from the attributes of its `properties` block: `abstract`, `constant` and `dependent` when `Abstract`, `Constant` and `Dependent` are true, and `read-only`. `model.access` does not cover the set access, so read-only is read here. A property is read-only when:

- it is not `Constant`;
- the value of `SetAccess`, or else of `Access`, is given and is not `public`;
- and that value differs from the value of `GetAccess`, or else of `Access`, where `public` stands for a value that is not given.

Text values are compared as `Attributes.word` gives them, and a list of classes as its tuple: `SetAccess = {?A}` is read-only beside a public get access, not beside `GetAccess = {?A}`. An empty list is `private`, as `model.access` reads it.

`annotation()` of a property is its specification and its default, the parts joined by a space:

1. With `matlab_show_property_specs`: the size as `(1,1)`, its parts joined by `,`; then the type; then the validators as `{a,b}`. Each part only when the property declares it.
2. With `matlab_show_property_default_value` and a default: `=` with a space on each side, and the default. A default over several lines is shortened to its first line, `...` with a space on each side, and its last line, each without white space at its ends (CHF-40, ready).
3. Neither gives no annotation.

**An enumeration member.** No flags. With `matlab_show_property_default_value` and arguments, `annotation()` is the arguments joined by `, `, in parentheses: `(1, 0, 0)`.

**`:annotation:`**, the option of `mat:autoattribute` and `mat:autoenum`, replaces what `annotation()` reads from the code; the flags stay. With a value the annotation is ` = <value>`; without a value there is none. A member that `:members:` writes gets the option from `autodoc_default_options` only, since the class documenter hands on `no-index` alone.

**An event.** No signature, no flags, no annotation.

**An inherited member.** `lead()` of a member with `described` gives `Inherited from <link>.` and an empty line, where the link is to the owning class, made as a superclass's link. The member is described under the inheriting class (`Sub.baseMethod`), also when the class has a property and a method of that name: both have the name, and each its own path. Its help text has the source and lines of the superclass's file.

### The callback

`check_inherited_members` is connected to `config-inited`. When `matlab_inherited_members` is off and `autodoc_default_options` has `inherited-members` with a value other than `False`, it gives one warning for the build. The warning of a directive that writes the option is `documenters.directive_options`'.

## Invariants

- A member is keyed by its path reference; a name in an option is compared with the key and nothing is looked up in a name table. So a member and a file of one name never mix (FT1-R10, ready).
- A member is in exactly one section, and a title is never written over nothing.
- An inherited member has two references: the one it is defined at, which its help text and its `Inherited from` link use, and the one it is described under.
- Every file whose content a class page shows is noted: the class file and its method files by `domain.load` of the class, each superclass of an inherited member by the same.
- Who may use a member is `model.access`' rule and the filter is `documenters.select_members`; nothing here reads `ListenAccess` or `Hidden`, and `Access`, `GetAccess` and `SetAccess` only for a property's flag `read-only`.
- A member documenter writes no members, so documenters here are two deep, and three in a listing.
- The module keeps no state. It names no file type and no extension.

## Errors and warnings

| When                                                                                                                                                              | Subtype         | Text                                                                                                                                         | Where                                    |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| a name in `:members:` is no member of the class, the inherited ones included when they are asked for                                                              | `mat.not_found` | `missing attribute <name> in object <class reference>`                                                                                       | the auto directive                       |
| a superclass is found nowhere, and an off-path class has the name                                                                                                 | `mat.off_path`  | `domain.off_path_message`                                                                                                                    | the class file, at the line of the class |
| with `matlab_warn_shadowed = True`, the search path chose the file of a superclass among several; not in a file with an entry in `matlab_src_search_path_changes` | `mat.shadowed`  | `domain.shadowed_message`                                                                                                                    | the class file, at the line of the class |
| `autodoc_default_options` sets `inherited-members` while `matlab_inherited_members` is off                                                                        | `mat.directive` | `autodoc_default_options sets inherited-members, which needs matlab_inherited_members = True in conf.py; the inherited members are left out` | no location                              |

A class directive given a function, and a member directive given a member of another type, get `documenters`' "cannot document" warning. Nothing here raises.

## Scenarios

| ID                                   | What it shows of this module                                                                                                                                                                    | Status                                                                                                                                                                                                                      |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-CLASS-01                          | `abstract` and `sealed` on the class line; the other class attributes are not shown; the `Bases:` line.                                                                                         | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-02                          | Specifications and defaults of properties with each setting on and off; the property flags.                                                                                                     | Changes with CHF-40 (ready): the default written with `...` is shortened too. The help text of `Table` and `Rows` goes with CHF-68, the parser's.                                                                           |
| CH-CLASS-03                          | Method flags, the `static` type, the constructor's section, and what `:members:` alone leaves out.                                                                                              | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-04                          | Events with `ListenAccess` and `Hidden`; enumeration members with arguments, listed without help.                                                                                               | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-05                          | `get.` and `set.` methods and dotted converters are no members, so they are in no section.                                                                                                      | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-06, CH-NAMES-04, CH-HELP-04 | Method files of a class folder among the methods, with their own help lines; a method in the `classdef` file.                                                                                   | As pinned. CHF-31 is the parser's.                                                                                                                                                                                          |
| CH-CLASS-07                          | Inherited members among the class's own, with `Inherited from` and their references under the class.                                                                                            | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-08                          | The warning for `inherited-members` in `autodoc_default_options`, once for the build.                                                                                                           | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-09                          | The class signature with `matlab_class_signature` on and off.                                                                                                                                   | As pinned.                                                                                                                                                                                                                  |
| CH-CLASS-10                          | Names in `:members:`, `:exclude-members:`, `:private-members:` alone and with names, under `autodoc-skip-member`.                                                                               | Changes with CHF-39 (ready): no title over an empty section.                                                                                                                                                                |
| CH-CLASS-11                          | Members with and without help, `mat:autoattribute` by name and by path, a method that is no constructor because its name is not the class's. Each class has its entry in the table of contents. | Changes with CHF-18 (ready), in `page_records`: the second description is a duplicate.                                                                                                                                      |
| CH-HELP-05, CH-HELP-07               | The help text of properties, enumeration members and classes, as the parser gives it.                                                                                                           | As pinned here. CHF-28 is the parser's.                                                                                                                                                                                     |
| CH-NAMES-02, CH-NAMES-03             | A class and its members in a namespace, with `matlab_add_namespace_names` on and off.                                                                                                           | As pinned.                                                                                                                                                                                                                  |
| CH-FAULT-02                          | A class the parser could read only in part is documented with what it has.                                                                                                                      | Changes with CHF-24 (ready), in the parser.                                                                                                                                                                                 |
| CH-REFS-10                           | `mat:autoclass` of a function.                                                                                                                                                                  | Changes with FT1-R9 (ready): `documenters` warns and the build goes on.                                                                                                                                                     |
| CH-ANCHORS-08                        | The method `m` of `/Odd.m`.                                                                                                                                                                     | Stays (CHF-19), an accepted cost: the method is described at `/Odd.m.m`, and MATLAB cannot call the file of that name. `mat:autofunction:: /Odd.m.m` finds the method and warns "cannot document" (FT1-R8, `documenters`'). |

No scenario has `autoclass_content` set, a signature in a constructor's help text, `:annotation:`, `:hidden-members:` or `:access-list-members:` with names, `:member-order:` in a class, or a property whose `SetAccess` is a list of classes. Unit tests cover each on classes parsed from text in the test, and the table of access rows one row at a time.
