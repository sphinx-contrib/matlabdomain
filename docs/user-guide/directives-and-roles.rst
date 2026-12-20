Directives and roles
====================

.. note::

   This is a pre-release. The directives and roles below are those you write
   by hand. :doc:`auto-directives` write the same directives from the help
   text of a file.

The extension adds the Sphinx domain ``mat``. Its directives describe MATLAB
objects on a page, and its roles link to them. Every object has a **path
reference**: its path from :confval:`matlab_src_code_project_root`, with
``/`` and the file's extension, such as ``+geom/Circle.m``. A member follows
its file: ``+geom/Circle.m.area``. A folder ends in ``/``: ``tools/``. Most
objects also have a **MATLAB name**, the name MATLAB calls them by, such as
``geom.Circle``. A page may use either.

Describing an object
--------------------

Each kind of object has its directive:

=============================  ==============================================
Directive                      Describes
=============================  ==============================================
``mat:function``               a function file
``mat:class``                  a class; its content may hold its members
``mat:method``                 a method
``mat:staticmethod``           a static method
``mat:attribute``              a property or an enumeration member
``mat:event``                  an event
``mat:script``                 a script
``mat:data``                   a script documented as data
``mat:application``            an App Designer app
``mat:folder``                 a folder (below)
``mat:namespace``              a namespace (below)
=============================  ==============================================

A file type of another extension brings a directive for each kind of object
it adds.

.. code-block:: rst

   .. mat:function:: scale(x, [factor]) -> y

      Scales ``x``.

      :param x: The values.
      :type x: double
      :returns: The scaled values.

   .. mat:class:: geom.Circle

      A circle.

      .. mat:method:: area(obj)

         The area.

      .. mat:attribute:: r

         The radius.

The signature is a name, then optionally the arguments in ``(...)``, where
arguments in ``[...]`` are optional, then optionally ``->`` and what it
returns. A member in the content of its class may be written with its key
alone (``area``) or with the class's name in front (``geom.Circle.area``).

The name is looked up in the project, as a role's text is (below):

* When it finds one file, or one member of a file, the directive describes
  it: ``geom.Circle`` describes ``+geom/Circle.m``, and so does
  ``+geom/Circle.m``.
* When it finds several, it warns ``mat.ambiguous`` and describes an object
  without a file.
* When it finds nothing, it describes an object without a file. A name
  without ``/``, such as ``Manual`` or ``nmpkg.sub.written``, is its MATLAB
  name. A name with ``/``, such as ``tools/written``, or with an extension,
  such as ``other.m``, is a path: the object has no MATLAB name and is shown
  by that path. ``./`` and ``../`` are read
  from the current folder (below). A name that cannot be a path, such as
  ``a//b``, warns ``mat.directive``, and nothing is described.

The options of every object directive:

``:no-index:``
   Shows the description without an anchor, an index entry or an entry in
   the inventory, so links go to another description of the object.

``:annotation:``
   A text shown after the signature.

``:reference:``
   The path reference of the object. The signature then gives the MATLAB
   name that is shown; a signature that is the path reference itself means
   the object has no MATLAB name.

Some directives also take flags, options without a value that show a word
before the name: ``mat:class`` takes ``:abstract:`` and ``:sealed:``,
``mat:method`` and ``mat:staticmethod`` take ``:abstract:`` and
``:sealed:``, and ``mat:attribute`` takes ``:abstract:``, ``:constant:``,
``:dependent:`` and ``:read-only:``. The auto directives write them from
the code (:doc:`auto-directives`).

An object should be described once in the whole project. A second
description of it, on the same page or another, warns ``mat.duplicate``
in every build until one of them has ``:no-index:`` or is removed; links go
to the first description on the last page, by page name. A folder and a
namespace may be described on several pages.

The signature shows the MATLAB name, with its namespace in front unless
:confval:`matlab_add_namespace_names` is ``False``. An object without a
MATLAB name, such as ``bad-name.m``, which MATLAB cannot call, shows its
path reference.

Fields
~~~~~~

The content of a description may hold the fields of Sphinx: ``:param x:``
(also ``:parameter:``, ``:arg:``, ``:argument:``, ``:keyword:``,
``:kwarg:``, ``:kwparam:``) with ``:type x:``, ``:var x:`` (also
``:ivar:``, ``:cvar:``) with ``:vartype x:``, ``:raises:`` (also
``:raise:``, ``:exception:``, ``:except:``), ``:returns:`` and ``:rtype:``.
A type links to the object of its name; a type that no page describes,
such as ``double``, stays text without a warning.

Folders and namespaces
----------------------

``mat:folder``
   Describes a folder: a path such as ``tools/`` or ``tools``, ``.`` for the
   project root, or the MATLAB name of a namespace that has one folder. The
   only folder of a namespace is shown as ``namespace <name>``. A text
   that names a file and no folder, such as ``tools/scale.m``, warns
   ``mat.directive``. A name of
   several folders warns ``mat.ambiguous`` and describes nothing. A class
   folder, such as ``@Box``, warns ``mat.directive``: describe its class
   instead. A ``mat:folder`` that warns this way describes nothing and does
   not change the current folder.

``mat:namespace``
   Describes a namespace by its MATLAB name, such as ``geom`` for
   ``+geom/`` or ``a.b`` for ``+a/+b/``, however many folders it has. A name
   that is no namespace of the project warns ``mat.not_found``.

``mat:currentfolder``
   Describes nothing, and sets the current folder; ``None`` clears it.

Both describing directives take the options ``:synopsis:``, ``:platform:``,
``:deprecated:`` and ``:no-index:``. A link to the folder or namespace shows
them in its title, and the folder index lists them.

Where a text stands
~~~~~~~~~~~~~~~~~~~

``mat:folder`` and ``mat:currentfolder`` make a folder the **current
folder**, and ``mat:namespace`` makes a namespace the current namespace,
until the next of the three or the end of the page. Each replaces what the
one before set. After ``.. mat:currentfolder:: alpha``, the text ``f`` finds
``alpha/f.m`` before any other ``f.m``, and ``./f.m`` is ``alpha/f.m``.
After ``.. mat:namespace:: geom``, ``Circle`` finds ``geom.Circle``.

The content of a description stands in the folder of its object, and the
content of a class in the class: there ``area`` finds the class's member.

The folder index
~~~~~~~~~~~~~~~~

The index ``mat-folderindex``, "MATLAB Folder Index", lists every described
folder and namespace, with its synopsis, its platform and "Deprecated".
Link to it with ``:ref:`mat-folderindex```.

Linking to an object
--------------------

Each kind of object has its role: ``:mat:func:``, ``:mat:class:``,
``:mat:meth:``, ``:mat:attr:``, ``:mat:event:``, ``:mat:scpt:``,
``:mat:data:``, ``:mat:app:``, ``:mat:folder:``, ``:mat:namespace:``, and
``:mat:sidecar:`` for a sidecar doc. ``:mat:obj:`` links to an object of
any kind, as Sphinx's ``:any:`` does; ``:mat:const:`` and ``:mat:enum:``
are kept for pages written for 0.x and link to whatever the name finds.

The text of a role is found in this order:

#. a path reference from the project root: ``+geom/Circle.m``,
   ``tools/scale.m``, ``tools/``;
#. where the text stands: a member of the current class, a path from the
   current folder (``./f.m``, ``../beta/f.m``), a name in the current
   namespace, and a name that the current folder sees, its ``private/``
   folder included;
#. a MATLAB name: ``geom.Circle``, ``geom.Circle.area``, ``scale``;
#. a folder path without its ``/``: ``tools``.

The first step that finds something decides. A role links to the
description of what it finds, wherever in the project that is. A role
looks among the described objects only: a file that no page describes is
not linked.

A role of one kind looks for objects of its kind first. When it finds none,
it links to an object of another kind, as Sphinx's Python domain does.

The text of a role
~~~~~~~~~~~~~~~~~~

=====================================  ======================================
Written                                Shown
=====================================  ======================================
``:mat:func:`scale```                  ``scale()``
``:mat:func:`tools/scale.m```          ``tools/scale.m()``
``:mat:func:`~tools/scale.m```         ``scale.m()``
``:mat:meth:`~geom.Circle.area```      ``area()``
``:mat:folder:`~tools/```              ``tools``
``:mat:func:`Scaling <scale>```        ``Scaling``
``:mat:func:`!scale```                 ``scale()``, without a link
=====================================  ======================================

``~`` shows the last part: the member's key, the file's name or the
folder's name. ``!`` makes no link. With ``add_function_parentheses`` (the
default), the text of a function or a method ends in ``()``: a link to a
class shows none, whatever the role; ``:mat:obj:`` and ``:any:`` add none.

A text that starts with a dot and not with ``./`` or ``../``, such as
``.area``, is no reference: it warns ``mat.not_found``. Write the MATLAB
name, or a path from the current folder.

A name of several objects
~~~~~~~~~~~~~~~~~~~~~~~~~

When a text finds several objects, the role stays text and warns
``mat.ambiguous``, with the objects it found and what to write instead:
usually a path reference. With
:confval:`matlab_link_shadowed_files_to_chooser_pages`, a MATLAB name of
several described files links to its chooser page instead, a page that
lists them, in the builds that write stable addresses (``html`` and
``dirhtml``, see :doc:`stable-addresses`). Other builds, such as
``singlehtml`` and LaTeX, show the text without a warning. A name without a
chooser page, such as the name of a private file, still warns.

Under ``-n``, a role that finds nothing gives Sphinx's own warning, such as
``[ref.func]``; a role to a file that
:confval:`matlab_src_include_patterns` and
:confval:`matlab_src_exclude_patterns` leave out gives ``mat.not_found``
and says so. A role whose whole text matches a regular expression of
:confval:`matlab_external_names`, such as ``:mat:class:`handle```, and a
type in a field (``:type x: double``) give no warning. Without ``-n`` such
a role stays text without a warning.

.. _links-into-other-projects:

Links into other projects
~~~~~~~~~~~~~~~~~~~~~~~~~

With ``sphinx.ext.intersphinx`` among the extensions, a role that no
object of the project describes is looked up in the inventories that
``intersphinx_mapping`` names, by the rules of the project: by path
reference, by MATLAB name, and a folder with or without its ``/``. An
object of the project always wins, and a name that is ambiguous in the
project is not looked up elsewhere.

.. code-block:: python

   extensions = ["sphinxcontrib.matlab", "sphinx.ext.intersphinx"]
   intersphinx_mapping = {"lib": ("https://lib.example.org/", None)}

.. code-block:: rst

   :mat:func:`scale`, :mat:func:`util/scale.m`, :mat:folder:`util`
   :mat:func:`lib:util/scale.m`
   :external:mat:class:`geom.Circle`, :external+lib:mat:func:`scale`

In another project a lookup differs from one in this project in four ways:

* There is no current folder, namespace or class: write the MATLAB name or
  the path reference from the other project's root. A text with a leading
  dot, ``.area``, is not looked up there.
* A role finds objects of its own kind only, and ``:mat:obj:`` any kind:
  ``:mat:func:`geom.Circle``` does not link to a class of another project.
* ``lib:`` in front of the text looks in that inventory alone. The
  ``:external:`` roles of intersphinx look in other projects only, never in
  this one, and ``:external+lib:`` in one.
* ``intersphinx_disabled_reftypes`` holds as in intersphinx: with ``["*"]``,
  ``["mat:*"]`` or a type such as ``["mat:function"]``, a role without
  ``lib:`` does not find the items of the inventories that it leaves out,
  ``:mat:obj:`` neither, and ``lib:`` and the ``:external:`` roles still do.
  A type is that of the item in the other project's inventory, so
  ``["mat:folder"]`` also leaves out the one folder of a namespace, and
  ``["mat:module"]`` the modules of a 0.x project.

What the link shows:

* A role with its own text shows that text: ``:mat:func:`Scale <scale>```
  shows ``Scale``.
* A role to a file or a member of a 1.0 project shows the other project's
  name of it, whole and without ``()``: ``:mat:func:`scale``` shows
  ``scale``, and ``:mat:meth:`~geom.Circle.area``` shows
  ``geom.Circle.area``.
* A role to a folder shows its text, without ``lib:``:
  ``:mat:folder:`lib:util/``` shows ``util/``.
* A role to an object of a 0.x project shows its text, as in this project.

A namespace that the other project does not describe, but whose only
folder it does, is found by ``:mat:namespace:``. A name of several objects
of another project warns ``mat.ambiguous`` with their path references, and
a name that several inventories have lists them as ``<inventory>:<path
reference>``, which a role can name. With
:confval:`matlab_link_shadowed_files_to_chooser_pages`, a name of several
files links to the chooser page of the other project instead, when its
inventory has one: when that project was built with
:confval:`matlab_stable_urls` on.

The inventories of 0.x projects name their objects by MATLAB name, and
roles find those names. A 0.x ``module`` stands for a folder or a namespace,
and the inventory does not say which: ``:mat:obj:`` finds it, and
``:mat:folder:`` and ``:mat:namespace:`` do not. ``:any:`` is left to intersphinx, which looks the
text up as written: in a 1.0 inventory it finds a path reference, such as
``util/scale.m``. Under ``-n`` a role that no inventory answers gives
Sphinx's warning. An ``:external:`` role that finds nothing gives the
warning of intersphinx, also without ``-n``.

Quoted references
-----------------

Sphinx strips white space from the start and end of a directive's argument
and of a role's text, and makes each run of white space in a role's target
one space. A name that has such white space, or that would be read as
something else, is written in double quotes, in a role, in a signature, in
a folder argument and in ``:reference:``:

.. code-block:: rst

   :mat:func:`"two  spaces/f.m"`
   .. mat:function:: " lead/f.m"

Write a reference in double quotes when a name in it has white space at its
start or end, when it holds two white-space characters in a row or one other
than a plain space (such as a no-break space), when it starts with ``!``,
``~`` or ``.``, or when it holds ``(``, ``)``, ``<``, ``>``, ``,`` or ``"``.
In the quotes, ``""`` stands for one ``"``. ``~`` and an explicit text work
with quotes as without: ``:mat:func:`~"two  spaces/f.m"``` and
``:mat:func:`text <"two  spaces/f.m">```. The ``lib:`` of an inventory goes
before the quotes: ``:mat:func:`lib:"two  spaces/f.m"```. The ``mat.name_spacing`` warning
gives the reference as a page writes it.

On Windows a name that ends in ``.`` or a space cannot be opened by an
ordinary path: the file or folder is left out with a ``mat.parse_error``
warning.

What is read again
------------------

A build reads a page again when the page looked a name up (a hand-written
signature, a folder argument) and a file, folder or sidecar doc was added,
removed or became another kind of object. A description written by hand
shows nothing of its file, so an edit of the file alone does not read the
page again. An auto directive shows a file's help text, and its page is
read again when the file changes; a class page also when a method file of
its class folder, or a base class whose members it lists, changes.

The warnings of the MATLAB files, such as ``mat.parse_error``, and
``mat.duplicate`` are given in every build, also for a page that was not
read again. The warnings of a directive or a role, such as
``mat.directive`` and ``mat.ambiguous``, are given when its page is read
or written, as Sphinx gives its own: a second build that reads and writes
no page gives none of them, also with ``-W``. A build with ``-E`` reads
every page and gives them all.

When a description moves to another page, or one is added or removed, the
build writes again every page that links to a MATLAB object, so its links
lead to the page the object is on now.
