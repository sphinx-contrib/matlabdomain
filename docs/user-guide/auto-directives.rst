Auto directives
===============

.. note::

   This is a pre-release. The auto directives of functions, scripts, plain
   files, classes and their members, folders and namespaces work;
   :doc:`sidecars` have a directive of their own.

An auto directive documents a file from its code: it reads the file's
signature and its :doc:`help-text`, and writes the description that
:doc:`directives-and-roles` describes, as if you had written it by hand.

.. code-block:: rst

   .. mat:autofunction:: geom.area

   .. mat:autoscript:: /examples/setup_path.m

=============================  ==============================================
Directive                      Documents
=============================  ==============================================
``mat:autofunction``           a function file, as ``mat:function``
``mat:autoscript``             a script, as ``mat:script``
``mat:autodata``               a script, as ``mat:data``
``mat:autoclass``              a class and its members, as ``mat:class``
``mat:automethod``             a method, as ``mat:method``, or a static
                               method, as ``mat:staticmethod``
``mat:autoattribute``,         a property or an enumeration member, as
``mat:autoenum``               ``mat:attribute``
``mat:autoevent``              an event, as ``mat:event``
``mat:autoapplication``        an App Designer app, a ``.mlapp`` file, as
                               ``mat:application`` (`Apps`_)
``mat:autofolder``             a folder, as ``mat:folder``, and with
                               ``:members:`` its files
``mat:autonamespace``          a namespace, as ``mat:namespace``, and with
                               ``:members:`` the files of all its folders
``mat:auto<type>``             a file of another file type, as
                               ``mat:<type>``
=============================  ==============================================

``<type>`` is the name of an object type that a file-type extension brings,
not a file's extension. The extension brings the object types of ``.m``
files and of apps only, so a plain file has an auto directive only when an installed
file-type extension brings one; ``mat:automd5`` is no directive.

What to write
-------------

The argument names one file, as a role's text does: a MATLAB name, such as
``geom.area``, or a path, which starts with ``/``, ``./`` or ``../``, such as
``/+geom/area.m`` (:ref:`writing-a-path`). It may be written as a whole signature:
``.. mat:autofunction:: a = area(r)`` shows that in place of what the code
declares. An argument that cannot be read, such as ``area(r`` with its ``(`` unclosed, warns ``mat.directive``, as
for a directive written by hand.

On a Markdown page, write an auto directive in an ``eval-rst`` block: it writes
reST, which MyST would read as Markdown.

The content of the directive is written after the help text, as more text
of the description:

.. code-block:: rst

   .. mat:autofunction:: geom.area

      An example:

      .. code-block:: matlab

         a = geom.area(2);

Each directive documents objects of its own type only. A name that finds a
file of another type warns ``mat.directive`` and documents nothing:

.. code-block:: text

   index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autofunction cannot document /examples/setup_path.m, whose object type is script, not function [mat.directive]

A file that cannot be read is documented without help text, as the
directive's own type. When several files have the name, the directive takes the
one that MATLAB runs, whatever its type (:ref:`which-file-a-name-finds`). A
name that finds nothing warns ``mat.not_found`` and documents nothing. For a
name written almost right, such as ``tools/scale.m``, the warning says what to
write (:ref:`almost-right`). See :doc:`../reference/warnings`.

.. _function-class-or-script:

Function, class or script
-------------------------

A ``.m`` file is what MATLAB makes of it. Its first line of code decides, that
is, the first line that is not empty and not a comment (a line that starts
with ``...`` is one):

=========================================  ==================================
The file                                   Is
=========================================  ==================================
starts with ``function``                   a function
starts with ``classdef``                   a class
starts with any other code                 a script
starts with local functions, and has code  a script. Its help text is the
after them                                 comment block at its top; without
                                           one it has none
has comments and no code, beside a MEX     a function: the documentation of
file or a P-file of the same name          that file
has comments and no code, otherwise        a script
is empty                                   a script, with a
                                           ``mat.empty_code_file`` warning
=========================================  ==================================

A file with a syntax error is what its first line of code says, and is
documented as far as it could be read, with a ``mat.invalid_matlab`` warning.
A function file with leftover code outside its functions, such as ``x = 1;``
after the last ``end`` of ``area.m``, is refused by MATLAB when one of them has
the name of the file. It is a function too, and the warning gives the line of
the code.
A P-file or a MEX file without a ``.m`` file is not documented: it has no text to
read. Put a help-only file beside it, a ``.m`` file with help text and no code
(:ref:`describing-an-object`).

A file that starts with ``function`` or ``classdef`` and declares neither, such
as ``function = 1;``, is none of the three, and MATLAB refuses it. It gets one
``mat.invalid_matlab`` warning and is in no listing. ``mat:autofunction`` or
``mat:autoclass`` documents it as an object without content: the name and the
anchor, no arguments, no members and no help text.

.. _files-matlab-reads-by-name:

Files MATLAB reads by name
~~~~~~~~~~~~~~~~~~~~~~~~~~

MATLAB and Simulink look for some files by their name, letter case included:

* in a plain folder, ``startup.m``, ``finish.m``, ``pathdef.m``,
  ``matlabrc.m``, ``slblocks.m``, ``sl_customization.m`` and
  ``rtwmakecfg.m``;
* in a plain folder and in a namespace folder, ``Contents.m``.

There, such a file has no MATLAB name: a directive or a role finds it only by
its path, as in ``.. mat:autoscript:: /tools/startup.m``. No listing shows it
unless ``:members:`` names the file, and no warning is given about its
name, its encoding or its code.
Anywhere else a file of that name is an ordinary file: ``/+pkg/startup.m``
is the function ``pkg.startup``, and ``/@Shape/finish.m`` is a method.

The signature
-------------

The signature of a function shows its outputs and the names of its inputs, as
the ``function`` line writes them: ``[total, count] = area(r, n)``,
``[a] = area(r)``, ``varargout = area(varargin)``. A function without inputs
shows ``()``, and one without outputs starts with its name. What an
``arguments`` block declares is not shown.

The signature never comes from the help text. MATLAB has no standard form for
one there, so a first line such as ``% a = area(r, n)`` is help, and is shown
with the rest of it. Where the code says too little, as
``function out = area(varargin)`` does, write the signature in the directive:

.. code-block:: rst

   .. mat:autofunction:: a = area(r, n)

A signature written with arguments is shown as it is written: ``area(r, n)``
shows no output. Outputs without arguments, ``a = area``, keep the arguments of
the code. Sphinx's ``autodoc_docstring_signature`` has no effect.

Options
-------

``:no-index:`` (or its old name ``:noindex:``) writes the description
without an anchor and an index entry, as for a directive written by hand.
It takes no value: ``:no-index: false`` is an error, as are a value on
``:undoc-members:`` and ``:show-inheritance:``.
``autodoc_default_options`` in ``conf.py`` gives every auto directive the
options of its names; ``:no-<option>:`` turns one off for one directive. An
option a directive does not have is an error:

.. code-block:: text

   index.rst:5: ERROR: [sphinxcontrib-matlabdomain] An option to mat:autofunction is either unknown or has an invalid value: unknown option 'members' [mat.directive]

Classes
-------

``mat:autoclass`` documents a class: its flags, its signature,
its help text and, with ``:members:``, its members in sections. The class
has an entry in the table of contents of its page, as a Python class has;
Sphinx's ``toc_object_entries`` and ``toc_object_entries_show_parents``
apply.

The example documents a class of the sample project of these docs, the
folder ``docs/src`` of the repository, and its superclass, which its
``Bases:`` line and its inherited members link to. The two class files come
first, then the directives, then what they write. ``:members:`` leaves out
the hidden property ``Tag`` and the private method ``check``:

.. literalinclude:: ../src/+shapes/Shape.m
   :language: matlab
   :caption: docs/src/+shapes/Shape.m

.. literalinclude:: ../src/+shapes/Circle.m
   :language: matlab
   :caption: docs/src/+shapes/Circle.m

.. literalinclude:: ../snippets/autoclass.rst
   :language: rst

.. include:: ../snippets/autoclass.rst

The class line shows the flags ``abstract`` and ``sealed`` when the class's
``Abstract`` and ``Sealed`` attributes are true; no other class attribute
is shown. ``:show-inheritance:`` writes a line ``Bases:`` with the
direct superclasses in the order of the ``classdef`` line. One of the project
links to its description; another, such as ``handle``, is written as a role
a person writes, so it links when a page or intersphinx describes it.

The signature shows no arguments, unless :confval:`matlab_class_signature`
is on or the directive gives them (``.. mat:autoclass:: Circle(r)``). With
the setting, it shows the names of the constructor's inputs. The constructor is
the method named like the class file.

Sphinx's ``autoclass_content`` decides the help text: ``"class"`` (the
default) the class's, ``"both"`` the class's and then the constructor's,
``"init"`` the constructor's, or the class's when the constructor has
none. With ``"both"`` and ``"init"`` the constructor gets no section of its
own.

The members
~~~~~~~~~~~

The members are written in up to five sections, in this order:
"Constructor Summary", "Property Summary", "Enumeration Values", "Method
Summary" and "Event Summary". A section without a member is not written. What
the class inherits is in a last section (:ref:`inherited-members`).
Within a section they follow ``:member-order:``, else
``autodoc_member_order``: ``alphabetical`` (the default), ``bysource``
(the order of the class file, then the methods in files of their own in a
class folder, by file name, also when the class file declares them), or
``groupwise``, which puts static methods before the other methods.
``get.`` and ``set.`` methods and converters with a dotted name are no
members.

==============================  ============================================
Option                          Effect
==============================  ============================================
``:members:``                   the public members with help text;
                                ``:members: a, b`` the members named,
                                whatever their access
``:undoc-members:``             members without help text too; an
                                enumeration member is listed without help
``:exclude-members: a, b``      leaves these out
``:private-members:``           private members too, or those named
``:protected-members:``         protected members too, or those named
``:hidden-members:``            members with ``Hidden`` true too, or those
                                named
``:access-list-members:``       members whose access is a list of classes,
                                such as ``{?Friend}``, too; with names, those
                                whose list names one of them, with or
                                without ``?``. ``:friend-members:`` is its
                                old name
``:inherited-members:``         the inherited members with their help text,
                                not only their names
                                (:ref:`inherited-members`)
``:member-order:``              ``alphabetical``, ``groupwise`` or
                                ``bysource``
``:show-inheritance:``          the ``Bases:`` line
==============================  ============================================

Which access a member has is read from ``Access``, ``GetAccess`` and, for
an event, ``ListenAccess``. A private level needs ``:private-members:``, a
protected one ``:protected-members:``, whatever else the member has; then a
hidden member needs ``:hidden-members:``. A name in ``:members:`` that the
class does not have warns ``mat.not_found``:

.. code-block:: text

   index.rst:4: WARNING: [sphinxcontrib-matlabdomain] missing attribute radius in object /+shapes/Circle.m [mat.not_found]

A member's description shows what its block says:

* a method: its outputs and its inputs, without a first ``obj`` or ``self`` (a
  static method and the constructor keep it), and ``abstract`` and ``sealed`` when
  its ``methods`` block says so: a method declared without a body in a
  ``methods (Abstract)`` block is documented as abstract. A method in its
  own file of a class folder has the attributes the ``classdef`` file
  declares for it, and the help text and lines of its file. A property and
  a method file of one name are both described
  (:ref:`property-and-method-file`).
* a property: ``abstract``, ``constant``, ``dependent`` and ``read-only``,
  then its size, class and validators (:confval:`matlab_show_property_specs`)
  and its default (:confval:`matlab_show_property_default_value`):
  ``Radius (1,1) double {mustBePositive} = 1``. A property is read-only when
  it is not constant, its ``SetAccess`` (else its ``Access``) is given and
  is not public, and it differs from its ``GetAccess`` (else its
  ``Access``, public when neither is given).
* an enumeration member: its arguments, ``Red (1, 0, 0)``, with
  :confval:`matlab_show_property_default_value`.
* an event: its name.

``mat:automethod``, ``mat:autoattribute``, ``mat:autoenum`` and
``mat:autoevent`` document one member: ``.. mat:automethod:: shapes.Circle.area``,
or ``.. mat:autoattribute:: /+shapes/Circle.m.Radius``. In the content of a
class, the member's name alone is enough. A member that a class only inherits is
documented by the name of the class that declares it
(:ref:`inherited-members`). ``:annotation: text`` writes
``= text`` after a property's or an enumeration member's name in place of
what the code says; ``:annotation:`` without a value writes nothing there.

.. _inherited-members:

Inherited members
~~~~~~~~~~~~~~~~~

With ``:members:``, the last section of a class is "Inherited Members", the
**inherited list**. It has one line for each superclass of the project that
declares members the class inherits. The class ``Tank`` has the property
``Volume`` and the methods ``drain`` and ``level``, and ``Boiler < Tank`` adds the
property ``level``. The section of ``Boiler`` is then:

.. code-block:: text

   Inherited Members
      From Tank: Volume, drain(), level()

* The direct superclasses come first, in the order after the ``<``, then their
  superclasses. In a line the properties come first, then the methods, then the
  events.
* A member that the class overrides is not in the list. Neither are
  constructors, enumeration members and private members, which no class inherits.
  A property and a method of one name do not override each other
  (:ref:`property-and-method-file`).
* The options of the class choose from the inherited members as from its own:
  ``:members: a, b``, ``:undoc-members:``, ``:exclude-members:`` and those for
  the access.
* A name links to the description of the member under this class when a page has
  one, else to that under the superclass. When no page has either, the name is
  text, without a warning.
* A superclass outside the project, such as ``handle``, has no line. It is named
  in the ``Bases:`` line of ``:show-inheritance:`` only.

When several superclasses declare a member, it is that of the class whose member
MATLAB uses: a superclass that overrides the member of its own superclass comes
before that one, wherever they stand after the ``<``; a sealed method comes before
one that is not, and an abstract member gives way to one that is not.

The list repeats no help text. ``:inherited-members:`` gives each inherited
member a **full description** instead, in the section of its kind, under the class
that inherits it: ``Boiler.drain``, with its own address, the help text of ``Tank``
and a line "Inherited from" that links to ``Tank``.
:confval:`matlab_inherited_members` does it for every class. Each works without
the other:

=====================================  =========================================
Written                                What the page of the class has
=====================================  =========================================
nothing                                the inherited list
``:inherited-members:``                full descriptions
``:inherited-members: Tank``           full descriptions, but the members from
                                       ``Tank``, and from its superclasses
                                       through it, are in the inherited list
``:no-inherited-members:``             the inherited list, whatever the default
                                       of the project is
``matlab_inherited_members = True``    full descriptions for every class, those
in ``conf.py``                         of the API pages too
=====================================  =========================================

``inherited-members`` in ``autodoc_default_options`` works as the option does. The
``Bases:`` line and the "Inherited from" line link to a class of the project as a
role does: under ``-n``, a class that no page describes warns that the reference
target is not found.

.. rubric:: What full descriptions cost

A name in the inherited list costs next to nothing. A full description costs
about as much as any other description, in the time of the build and in the size
of the site, and a class hierarchy has many of them. They can triple the site of
a project with many class hierarchies. That of matpower, with 547 classes, has
28 MB without inherited members and 92 MB with full descriptions, measured on
2026-12-26. So do not turn them on for a large project: keep the list, and write
``:inherited-members:`` at the few classes whose page has to be read alone.

.. rubric:: One inherited member

An auto directive documents a member by the class that declares it:
``.. mat:automethod:: Tank.drain``. For ``Boiler.drain`` it warns
``mat.directive``, which gives the name to write, and documents nothing. To
describe the member under ``Boiler``, write the description by hand:
``.. mat:method:: Boiler.drain`` (:ref:`inherited-member-names`).

Folders and namespaces
----------------------

``mat:autofolder`` describes a folder as ``mat:folder`` does, and
``mat:autonamespace`` a namespace as ``mat:namespace`` does. With
``:members:`` each lists files after the description, each written by the
auto directive of its own type: a function as by ``mat:autofunction``, a
class with its members as by ``mat:autoclass``, a script as by
``mat:autoscript``.

.. code-block:: rst

   .. mat:autofolder:: /tools/
      :members:

   .. mat:autonamespace:: geom
      :members:
      :undoc-members:

The argument of ``mat:autofolder`` is read as that of ``mat:folder``: the
path of a folder, which ends in ``/``, with ``/`` for the project root. The
argument of ``mat:autonamespace`` is the MATLAB name of a namespace, ``a.b`` for
``/+a/+b/``. An argument of ``mat:autofolder`` that is no folder of the project
warns ``mat.not_found``, as for ``mat:folder``, and nothing is described or
listed. For ``tools`` the warning says to write ``/tools/``, for ``geom``
``/+geom/``, and for a class folder the name of its class. A folder's name may
have parentheses, as ``/v(2)/``; after a folder or a namespace, arguments in
parentheses warn ``mat.directive`` and are left out. Outputs, as in
``pkg = geom``, give the same warning, and nothing is described or listed. The
directive takes ``:synopsis:``, ``:platform:`` and ``:deprecated:`` as
``mat:folder`` does, and its content follows the description, outside it.

What is listed:

* A folder listing has the files directly in the folder. A namespace
  listing has those of every folder of the namespace, and the class of each
  class folder directly in one of them. No listing goes into a subfolder:
  ``private/``, a plain subfolder, a class folder in a folder listing and an
  inner namespace are not listed; give each its own directive. A private
  folder is listed when the directive names it.
* ``:members:`` alone lists the files that their file type lists: the
  :ref:`files MATLAB reads by name <files-matlab-reads-by-name>` are not. The
  help of ``Contents.m`` is not shown as the folder's. A
  :ref:`file MATLAB cannot call <files-matlab-cannot-call>`, such as
  ``/bad-name.m``, is not listed either. A file that cannot be
  classified, or is no function, class or script, is never listed.
* ``:members: a, b`` lists the files named. A
  name is the file's name, ``area.m``, or its name without the extension,
  ``area``, which names every file of that name in the folder, one for
  each file type that has one. A file that MATLAB reads by name is named with
  its extension: ``:members: Contents.m``. A file MATLAB cannot call is
  listed when it is named, either way. Only files directly in the folder are
  named: an item with a ``/`` warns ``mat.directive``, with the name to write.
  A name no file has warns ``mat.not_found``:

  .. code-block:: text

     index.rst:4: WARNING: [sphinxcontrib-matlabdomain] missing attribute mentioned in :members:: folder /tools/, attribute nosuch [mat.not_found]

* A file without help text is listed with ``:undoc-members:``.
  ``:exclude-members:`` leaves files out by name. The access options do
  nothing to a file.
* ``:member-order:`` and ``autodoc_member_order`` order the files:
  ``alphabetical`` by the name without the extension, upper case first;
  ``groupwise`` by the documenter's group (scripts and files of other
  types, then classes, then functions) and then by name; ``bysource`` by the path
  reference, which for a namespace puts its folders one after the other.
* When files of two folders of a namespace have one name, each is listed. The
  name links the one that MATLAB runs; link to the other by its path reference.

The member options written at the listing reach every file it lists:
``:undoc-members:``, ``:exclude-members:``, ``:member-order:``, the access
options, ``:inherited-members:``, ``:show-inheritance:`` and ``:no-index:``
reach a class in the listing as if written at its ``mat:autoclass``, and
the class always shows its members. A sidecar doc is not listed; see
:doc:`sidecars`.

Apps
----

``mat:autoapplication`` documents an App Designer app, a ``.mlapp`` file.
Its help text is what App Designer keeps in the app's details: the summary,
then the description, as two paragraphs. An app has no members, and no
signature is read from it: its name is shown without ``()``. A signature
written after the name is shown as written, as for any object, such as the
startup arguments of an app: ``.. mat:autoapplication:: Viewer(radius)``.

An app defines a class, and is named as MATLAB names a class:

* in a plain folder or a namespace folder, by its file name:
  ``/apps/Viewer.mlapp`` is ``Viewer``, ``/+tools/Viewer.mlapp`` is
  ``tools.Viewer``;
* in a class folder, only when it has the folder's name:
  ``/@Panel/Panel.mlapp`` is ``Panel``. Another app in a class folder, or in
  a subfolder of one, is no method of the class and has no MATLAB name;
* directly in a private folder, or in a ``+`` or ``@`` folder there, not at all:
  MATLAB allows no class in a private folder and finds no such folder in one.

An app without a MATLAB name warns ``mat.not_callable``, and a page documents
it by its path reference, ``/tools/private/Dialog.mlapp``
(:ref:`files-matlab-cannot-call`).

An app and a function file of the same name in one folder are both listed
and both documented. MATLAB runs the app, so ``thing`` is the app for every role
and directive, and ``.. mat:autofunction:: thing`` warns that it is one. Write
the function by its path: ``/apps/thing.m``.

A ``.mlapp`` file that is no zip container is no app: it warns
``mat.parse_error`` in every build and is left out of listings. It has no
MATLAB name, so a function file of the same name keeps its own, and a
directive that names it by its path reference documents it without content.

An app whose details cannot be read has no help text. It warns
``mat.parse_error`` in every build while a page documents it or lists its
folder, and a listing shows it only with ``:undoc-members:``:

.. code-block:: text

   src/apps/Old.mlapp:1: WARNING: [sphinxcontrib-matlabdomain] /apps/Old.mlapp has no part metadata/appMetadata.xml; it has no help text. [mat.parse_error]

Other extensions
----------------

An auto directive emits Sphinx autodoc's events, so extensions that use them
work on MATLAB help text: ``sphinx.ext.napoleon`` reads Google and NumPy
style sections, and a warning in a section it rewrote names the line of its
own entry in the file.

* ``autodoc-process-signature`` gets the written type (``function``), the
  path reference, the parsed object, the options, the arguments as
  ``(a, b)`` or ``None``, and the outputs as ``[c, d]`` or ``None``. Returning
  a pair replaces both. Outputs are ``r``, ``[c, d]`` or ``c, d``. A static
  method has the type ``method``, as in Sphinx's autodoc, though
  ``mat:staticmethod`` is written.
* ``autodoc-process-docstring`` gets the same first four and the list of
  help lines, which a callback changes in place.
* ``autodoc-skip-member`` gets the class's written type (``class``), the
  member's name, its parsed object, whether the rules above leave it out,
  and the class's options. ``True`` leaves it out, ``False`` keeps it. For
  a file of a listing it gets ``folder`` or ``namespace``, the file's name
  without its extension, its parsed object, and the listing's options.

Where help text comes from, and where a problem in it is reported, is on
:doc:`help-text`.
