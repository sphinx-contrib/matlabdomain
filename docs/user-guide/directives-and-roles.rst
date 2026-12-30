Directives and roles
====================

.. note::

   This is a pre-release. The directives and roles below are those you write
   by hand. :doc:`auto-directives` write the same directives from the help
   text of a file.

The extension adds the Sphinx domain ``mat``. Its directives describe MATLAB
objects on a page, and its roles link to them. A page names an object in one
of two ways:

* by its **path**, which starts with ``/``, ``./`` or ``../``:
  ``/+geom/Circle.m``;
* by its **MATLAB name**, the name MATLAB calls it by: ``geom.Circle``.

.. _writing-a-path:

Writing a path
--------------

A text that starts with ``/``, ``./`` or ``../`` is a path, and any other text
is a MATLAB name. ``tools/f.m`` without its ``/`` is no path, and finds
nothing. A MATLAB name has no extension either: ``scale.m`` asks for a member
``m`` of ``scale``. Write ``./scale.m`` or ``/tools/scale.m``.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Written
     - Names
   * - ``/tools/scale.m``
     - a file, from :confval:`matlab_src_code_project_root`, with its extension
   * - ``./scale.m``
     - a file in the :ref:`current folder <where-a-text-stands>`, or at the root
       when there is none
   * - ``../beta/f.m``
     - a file from the folder above the current one
   * - ``/+geom/Circle.m.area``
     - a member: it follows the file of its class
   * - ``/tools/``
     - a folder: it ends in ``/``
   * - ``/``
     - the project root

The path from the root is the **path reference** of an object. Every object
with a file has one, and the build prints it the same way everywhere: in
warnings, in ``objects.inv`` and on the pages that ``scmd apidoc`` writes.

A method in a file of its own in the class folder has two paths:
``/@Circle/area.m``, its file, and ``/@Circle/Circle.m.area``, the member of
its class. Both name the method, unless the class has a property of that name
(:ref:`property-and-method-file`).

A name may hold spaces, also at its start or several in a row, and
parentheses. Write it as it is, without quotes:

.. code-block:: rst

   :mat:func:`/two  spaces/f.m`
   .. mat:function:: /tools (old)/f.m(x)

Sphinx's own ``:any:`` role makes several spaces one; use ``:mat:obj:`` for
such a name.

The file of a path ends at the first extension that the end of the text, ``(``,
white space or a member follows. So beside a file ``/Odd.m`` the text
``/Odd.m.m`` is its member ``m`` and not a file ``Odd.m.m``, which MATLAB cannot
call either.

On Windows a name that ends in ``.`` or a space cannot be opened by an
ordinary path: the file or folder is left out with a ``mat.parse_error``
warning.

.. _describing-an-object:

Describing an object
--------------------

Use an auto directive, such as ``mat:autofunction`` (:doc:`auto-directives`), for
everything that has a ``.m`` file: it takes the signature and the help text from
the file, so the page follows the code.

A MEX file or a P-file holds no text to read. Put a **help-only file** beside it, a
``.m`` file of the same name with help text and no code. This is ``fastflow.m``
beside ``fastflow.mexa64``:

.. code-block:: matlab

   % FASTFLOW Adds up the flow, in compiled code.
   %
   % [total, count] = fastflow(x, y)

MATLAB goes on running the compiled file, and its ``help`` shows this text. The
auto directives and the generated API pages document it as a function. The help
text has the syntax lines, as in MathWorks' own help, so they are on the page. The
signature above them is ``fastflow()``, since the file has no ``function`` line. To
show the inputs and outputs there too, write them in the directive, or start the
file with a ``function`` line:

.. code-block:: rst

   .. mat:autofunction:: [total, count] = fastflow(x, y)

Write a description by hand only for what cannot have such a file: a command-line
tool, or compiled code in a folder that you cannot add a file to. Links find it as
any function:

.. code-block:: rst

   .. mat:function:: [total, count] = fastflow(x, y)

      Adds up the flow, in compiled code.

      :param x: The flow in each pipe.
      :param y: The length of each pipe.
      :returns: The sum, and the number of pipes.

   :mat:func:`fastflow` is the fast one.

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

A directive describes an object of its own object type only. When the name
finds an object of another object type, such as ``.. mat:class:: scale`` for
the function ``scale.m``, the directive describes nothing and warns
``mat.directive``, as an auto directive does. ``mat:method`` and
``mat:staticmethod`` take each other's objects, and so do ``mat:script`` and
``mat:data``. Any directive takes a file whose object type is not known, an
object that has no file, and, in the content of a class, a member that its
file does not declare.

.. code-block:: rst

   .. mat:function:: y = scale(x, [factor])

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

The signature is what the ``function`` line writes: optionally the outputs and
``=``, the name, then optionally the arguments in ``(...)``:

=========================================  =========================================
Written                                    Shown
=========================================  =========================================
``r = f(x)``                               the same
``[total, count] = f(x)``                  the same
``[total count]=f(x)``                     ``[total, count] = f(x)``
``f(x)``                                   the same, without outputs
``f``                                      ``f()``
``f(x[, y])``                              ``f(x[, y])``: ``y`` is optional
``f(sep=",", x={1,2}, y='a[1]')``          the same: three arguments
=========================================  =========================================

A comma separates two arguments, and ``[...]`` marks what it holds as optional.
In a MATLAB text and in the ``()``, ``{}`` or ``[]`` of a value they are part
of the argument, which is shown as written.

Only a function or a method has outputs. For a property, write the name alone
and its value with ``:annotation: = 1``. Python's ``f(x) -> r`` is no MATLAB: the
part after the name and the arguments is left out, and the warning
``mat.directive`` says what to write. A signature that cannot be read, such as
``[a, b] f(x)`` without its ``=``, gives the same warning and describes nothing,
and so do outputs for another object, such as ``level = 1`` for a property.
``[] = f(x)`` is a function without outputs.

A member in the content of its class may be written with its key
alone (``area``), with the class's name in front (``geom.Circle.area``) or by
its path (``/+geom/Circle.m.area``).

The name is looked up in the project, as a role's text is (below):

* When it finds a file, or a member of a file, the directive describes it:
  ``geom.Circle`` describes ``/+geom/Circle.m``, and so does
  ``/+geom/Circle.m``. Of several files of one name it is the one that MATLAB
  runs (:ref:`which-file-a-name-finds`).
* When a MATLAB name finds nothing, such as ``Manual`` or
  ``nmpkg.sub.written``, it is an object without a file. This is how a page
  documents what the project has no file for. A name that MATLAB could not call
  will do too: ``.. mat:function:: my-tool`` describes a command-line tool. Only
  a name with a ``/``, with the extension of a MATLAB file or with a dot at its
  start will not. After
  ``.. mat:namespace:: geom``, ``fastarea`` is ``geom.fastarea``.
* A path that finds nothing, such as ``/tools/other.m``, is refused: the
  directive warns ``mat.not_found`` and describes nothing. So is a name written
  almost right, and the warning says what to write
  (:ref:`almost-right`).
* A member that its file does not have, such as ``geom.Circle.volume``, is
  refused the same way. A member that the class inherits from a class of the
  project is one it has (:ref:`inherited-member-names`).
* A function has no members, so ``parser.parse`` is refused too when
  ``parser`` is a function of the project, also when that function returns a
  structure with a field ``parse``. Give the name in ``:reference:`` to describe
  it as an object without a file:

  .. code-block:: rst

     .. mat:function:: parser.parse(text)
        :reference: parser.parse

A member that no ``.m`` file declares, such as a method in a MEX file or one
that the class inherits from ``handle``, is described in the content of its
class, and only there. Here the class folder ``/@Box/`` holds ``Box.m`` and the
MEX file ``volume.mexa64``:

.. code-block:: rst

   .. mat:class:: Box

      .. mat:method:: volume

         The volume, from the MEX file.

Links find it as any member: ``Box.volume`` and ``/@Box/Box.m.volume``. In the
content of a class, a path must name a member of that class. Another path warns
``mat.directive``: write it outside the content. When the class itself is
refused, the members in its content are not described either, also with
``:reference:``: their text stays on the page, without an anchor or an entry in
the inventory, and only the class gives a warning.

The options of every object directive:

``:no-index:``
   Shows the description without an anchor, an index entry or an entry in
   the inventory, so links go to another description of the object.

``:annotation:``
   A text shown after the signature.

``:reference:``
   The path reference of the object, which starts with ``/``, or the MATLAB
   name of an object without a file. The signature then gives the MATLAB
   name that is shown; a signature that is the path reference itself means
   the object has no MATLAB name. The directive describes the object that
   ``:reference:`` names, whatever its object type: the auto directives write it for
   the object they found, and it names the object outright.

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
MATLAB name, such as ``/bad-name.m``, which MATLAB cannot call, shows its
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
   Describes a folder, written as its path: ``/tools/``, ``./sub/``, or ``/``
   for the project root. The only folder of a namespace is shown as
   ``namespace <name>``. A class folder, such as ``/@Box/``, is refused:
   describe its class instead.

``mat:namespace``
   Describes a namespace by its MATLAB name, such as ``geom`` for
   ``/+geom/`` or ``a.b`` for ``/+a/+b/``, however many folders it has. A name
   that is no namespace of the project warns ``mat.not_found``.

``mat:currentfolder``
   Describes nothing, and sets the current folder, written as its path; a
   class folder will do. ``None`` clears it.

A folder that the project does not have warns ``mat.not_found``, and the
directive does nothing: the current folder stays what it was. The project has a
folder when a file of the project or a :doc:`sidecar doc <sidecars>` is in
it or below it. A folder that the patterns leave out, or that holds only
images, is none. A text
that is no path of a folder warns the same way: for ``tools`` and ``geom`` the
warning says to write ``/tools/`` and ``/+geom/`` (:ref:`almost-right`).

Both describing directives take the options ``:synopsis:``, ``:platform:``,
``:deprecated:`` and ``:no-index:``. A link to the folder or namespace shows
them in its title, and the folder index lists them.

.. _where-a-text-stands:

Where a text stands
~~~~~~~~~~~~~~~~~~~

``mat:folder`` and ``mat:currentfolder`` make a folder the **current
folder**, and ``mat:namespace`` makes a namespace the current namespace,
until the next of the three or the end of the page. Each replaces what the
one before set. After ``.. mat:currentfolder:: /alpha/``, the text ``f`` finds
``/alpha/f.m`` before any other ``f.m``, and ``./f.m`` is ``/alpha/f.m``.
After ``.. mat:namespace:: geom``, ``Circle`` finds ``geom.Circle``.

Set in a sidecar doc, or in the content of the description of anything but a
folder or namespace, the current folder or namespace lasts only to the end of
that text.

The help text of a file and the content of its description stand in the file,
and find what the code of that file would find. The current folder and namespace
play no part there, also when one of the three directives stands in that text:
write a MATLAB name in full, or a path from the project root. The content of a
class stands in the class too: there ``area`` finds the class's member.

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
any kind, as Sphinx's ``:any:`` does. ``:mat:const:`` links to a constant
property, and ``:mat:enum:`` to an enumeration class (``:mat:enum:`Color```) or an
enumeration member (``:mat:enum:`Color.Red```).

A path names one object. A MATLAB name finds the object that MATLAB would find
(:ref:`which-file-a-name-finds`). A role looks through every file of the project
and links to the description of the one it finds, wherever on the pages that
is. A file that no page describes is not linked.

The object type of the role does not choose between objects. ``:mat:func:`thing```
links to a class when ``thing`` is a class, as Sphinx's Python domain does.
Only ``:mat:namespace:`` looks for a namespace first
(:ref:`class-and-namespace`).

.. _which-file-a-name-finds:

Which file a name finds
~~~~~~~~~~~~~~~~~~~~~~~

The first of these that has the name decides:

#. on a page and in help text: a member of the current class;
#. a name in the current namespace. After ``.. mat:namespace:: geom`` or
   ``.. mat:namespace:: geom.util``, the name ``geom`` and one that starts with
   ``geom.`` are read as the whole name first, as in MATLAB code;
#. the ``private/`` folder beside the text;
#. the current folder;
#. the folders that :confval:`matlab_src_search_path_changes` puts at the top for
   the file;
#. the folders of :confval:`matlab_src_search_path`, in their order;
#. the folders that the changes put at the bottom;
#. a namespace of that name, then an object without a file.

A folder has the files in it and those in its ``+`` and ``@`` folders. When one
folder has several files of the name, the order is ``f.mlapp``, ``f.m``,
``@f/f.mlapp``, ``@f/f.m``. The file is chosen first and then its member:
``Near.extra`` finds nothing when the first ``Near.m`` has no member ``extra``.

With ``matlab_src_search_path = ["/", "/tools/", "/lib/"]`` and the off-path
folder ``/examples/``, each of the last three folders with a ``scale.m``:

=============================================  ==============================
``scale``, written                             Finds
=============================================  ==============================
in the content of a class with that method     the method
after ``.. mat:currentfolder:: /lib/``         ``/lib/scale.m``
in the help text of ``/lib/scale.m``           ``/tools/scale.m``
in the help text of ``/examples/demo.m``       ``/examples/scale.m``
anywhere else                                  ``/tools/scale.m``
=============================================  ==============================

A file on the search path has no current folder, since its code can be called
from anywhere. A file off the search path has its own folder, since MATLAB runs
a script or a test there. ``/tools/scale.m`` *shadows* the other two: write their
path references to name them.

When no page describes the file that a name finds, and one describes a file that
it shadows, the name stays text and warns ``mat.undescribed``: a link would show
the wrong file. Set :confval:`matlab_warn_shadowed` to get a ``mat.shadowed``
warning for each use of a name that shadows another file.

The text of a role
~~~~~~~~~~~~~~~~~~

=====================================  ======================================
Written                                Shown
=====================================  ======================================
``:mat:func:`scale```                  ``scale()``
``:mat:func:`/tools/scale.m```         ``scale()``
``:mat:func:`/bad-name.m```            ``/bad-name.m()``
``:mat:class:`/+geom/Circle.m```       ``geom.Circle``
``:mat:class:`~/+geom/Circle.m```      ``Circle``
``:mat:meth:`~geom.Circle.area```      ``area()``
``:mat:folder:`/tools/```              ``/tools/``
``:mat:folder:`~/tools/```             ``tools``
``:mat:func:`Scaling <scale>```        ``Scaling``
``:mat:func:`!scale```                 ``scale()``, without a link
=====================================  ======================================

A role with a path shows the MATLAB name of the object, or the path when the
object has none. A role with a MATLAB name shows it as written.
``~`` shows the last part: of a MATLAB name what follows its last dot, of a
path the member's key, the file's name or the folder's name. ``!`` makes no link. With ``add_function_parentheses`` (the
default), the text of a function or a method ends in ``()``: a link to a
class shows none, whatever the role; ``:mat:obj:`` and ``:any:`` add none.

A text that starts with a dot and not with ``./`` or ``../``, such as
``.area``, is no reference: it warns ``mat.not_found``. Write the MATLAB
name, or a path from the current folder.

.. _class-and-namespace:

A class and a namespace of one name
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

MATLAB allows a class ``/Circle.m`` beside a namespace ``/+Circle/``, and so
does the extension. ``scmd apidoc`` lists both, and each part has its own
description and address. A name means what MATLAB runs, in a role, a directive
and "See also" alike, whichever folder of the search path comes first:

=================================  ==========================================
Object                             Written
=================================  ==========================================
the class                          ``Circle``
the namespace                      ``:mat:namespace:`Circle```
a function of the namespace        ``Circle.fit``
a class of the namespace           ``Circle.Options``
a member of the class              ``Circle.area``
a member of the class, when the    ``/Circle.m.fit``
namespace has a function or class
of its name
a static method, a constant or an  ``Circle.util``
enumeration member, when
``/+Circle/+util/`` is a
namespace too
that inner namespace               ``:mat:namespace:`Circle.util```
a function in it                   ``Circle.util.f``
=================================  ==========================================

The object type of a role or directive does not choose between a member and a
function of the namespace: ``:mat:meth:`Circle.fit``` links the function, and
``.. mat:method:: Circle.fit`` finds it too, describes nothing, and warns that
it is a function and that ``/Circle.m.fit`` names the method. Write the path of
the member, or ``fit`` in the content of the class. Only ``:mat:namespace:`` is
different, because a namespace has no path to write instead, and
``:mat:attr:`` and ``:mat:const:`` for a property beside a method file of its
name (:ref:`property-and-method-file`).

The names mean the same after ``.. mat:namespace:: Circle``, where ``fit`` and
``area`` alone work too.

.. _inherited-member-names:

A member that a class inherits
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

When ``Boiler < Tank`` inherits the method ``drain``, ``Boiler.drain`` and
``/Boiler.m.drain`` find it, and so does ``drain`` in the content of ``Boiler``. The
link goes to the first of these that a page describes:

#. the method under ``Boiler``, by a full description (:ref:`inherited-members`) or
   by hand;
#. the method under the class that declares it, ``Tank.drain``.

When no page describes either, the text is no link, as for any object without a
description. The path ``/Boiler.m.drain`` shows the name of what it links to, so
``Tank.drain()`` in the second case.

A name alone in a role that finds no members, such as ``:mat:class:`` and
``:mat:func:``, never finds a member, inherited or the class's own. In MATLAB code a
property is ``obj.Engine``, so ``Engine`` alone is never one. In the content of
``Car``, which has a property ``Engine``, ``:mat:class:`Engine``` finds the class
``Engine``, of this project or of another one (:ref:`links-into-other-projects`), or
what else has the name. When nothing has it, the role is no link, as for any name
that finds nothing. To link the property, write ``:mat:attr:`Engine``` or
``:mat:class:`Car.Engine```: a name with its class finds the member. The type of a
field that is a name alone follows the same rule: ``:type e: Engine`` finds the
class.

``.. mat:method:: Boiler.drain`` describes the method by hand under ``Boiler``, at
the path ``/Boiler.m.drain``, and links to ``Boiler.drain`` go there. A member of a
class outside the project, such as ``delete`` of ``handle``, is described in the
content of the class only (:ref:`describing-an-object`).

.. _property-and-method-file:

A property and a method file of one name
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A class ``/@Tank/Tank.m`` can have the property ``level`` beside the method file
``/@Tank/level.m``. MATLAB has both: ``t.level`` is the property and
``level(t)`` calls the method. Both are described, each with its own
description and address:

=====================================  ==============================================
Written                                Finds
=====================================  ==============================================
``:mat:attr:`Tank.level```             the property
``:mat:const:`Tank.level```            the property, which a constant is
``:mat:meth:`Tank.level```             the method
``:mat:obj:`Tank.level```              the method, as ``help Tank.level`` does
``/@Tank/Tank.m.level``                the property, in every role
``/@Tank/level.m``                     the method, in every role
=====================================  ==============================================

A directive chooses in the same way: ``.. mat:attribute:: Tank.level`` describes
the property, and ``.. mat:method:: Tank.level`` the method. When ``/+Tank/`` has
a function ``level``, all of these names find that function
(:ref:`class-and-namespace`): a directive then describes nothing and warns,
since the function is no property or method, and the warning gives the path to
write. The two paths find the members, so the paths always work.

The build warns ``mat.property_and_method``, because ``Tank.level`` alone is easy
to misread. Rename one of the two, or keep both and add
``"mat.property_and_method"`` to ``suppress_warnings``. A private property gives
no warning: outside the class, MATLAB finds the method alone.

A class can also have both by inheritance: ``Boiler < Tank`` with the property
``level`` in ``Boiler`` and the method ``level`` in ``Tank``, or both from its
superclasses. MATLAB accepts it, and the build gives no warning. ``Boiler.level``
finds the property for ``:mat:attr:`` and ``:mat:const:``, and the method for every
other role.

One path, ``/Boiler.m.level``, cannot name both. The class's own member has it, else
the property, here the property in every role. The other one is always an inherited
member. A link to it goes to the class that declares it: ``:mat:meth:`Boiler.level```
links to ``Tank.level``, also when the page of ``Boiler`` describes the method. That
description, by hand or a full one, has no anchor and no index entry.

.. _almost-right:

A name written almost right
~~~~~~~~~~~~~~~~~~~~~~~~~~~

When a text finds nothing but is close to an object, the warning is
``mat.not_found`` and says what to write: the MATLAB name where the search path
finds the object by it, and else the path.

.. code-block:: text

   index.rst:4: WARNING: [sphinxcontrib-matlabdomain] 'tools/scale.m' finds nothing: a MATLAB name holds no / and no file extension, and a path starts with /, ./ or ../; write scale [mat.not_found]

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Written
     - Write instead
   * - a path without its start: ``tools/scale.m``, ``scale.m``
     - the MATLAB name, ``scale``. For a file that its name does not find, the
       path: ``/old/scale.m``, or ``./scale.m`` when the current folder has it
   * - a folder without its last ``/``: ``/tools``, ``./tools``, ``tools``
     - ``/tools/``
   * - a class folder: ``/@Circle/``
     - its class: ``Circle``
   * - a namespace folder without its last ``/``: ``/+a/+b``
     - the namespace: ``a.b``. Where a folder is wanted, as in
       ``.. mat:folder:: /+a/+b``, the folder: ``/+a/+b/``
   * - a namespace folder where a namespace is wanted:
       ``.. mat:namespace:: /+a/+b/``
     - the namespace: ``a.b``
   * - a file with a last ``/``: ``/tools/scale.m/``
     - ``scale``
   * - the name of a :ref:`file MATLAB cannot call <files-matlab-cannot-call>`:
       ``bad-name``
     - its path: ``/bad-name.m``
   * - the name of a private file, from outside the folder that has the private
       folder
     - its path: ``/tools/private/check.m``
   * - the name of a file off the search path: ``demo``
     - its path: ``/examples/demo.m``; each one, when several files have the name
   * - the name of a :ref:`file MATLAB reads by name
       <files-matlab-reads-by-name>`: ``Contents``
     - its path: ``/tools/Contents.m``
   * - the name of a namespace where a folder is wanted:
       ``.. mat:folder:: geom``
     - its folder: ``/+geom/``

A directive looks among the files of the project, warns in every build that
reads its page, and describes nothing. A role looks among the described
objects, and warns only under ``-n``. The path of a file that
:confval:`matlab_src_exclude_patterns` leaves out, or that no listed folder
brings (:doc:`search-path`), gets a ``mat.not_found`` that says so. Any other name in a role that finds nothing gives Sphinx's own warning under
``-n``, such as ``[ref.func]``.

A role whose whole text matches a regular expression of
:confval:`matlab_external_names`, such as ``:mat:class:`handle```, and a
type in a field (``:type x: double``) give no warning. Without ``-n`` such
a role stays text without a warning.

.. _links-into-other-projects:

Links into other projects
~~~~~~~~~~~~~~~~~~~~~~~~~

With ``sphinx.ext.intersphinx`` among the extensions, a role that no
object of the project describes is looked up in the inventories that
``intersphinx_mapping`` names, by the rules of the project: by path
reference or by MATLAB name. An object of the project always wins.

.. code-block:: python

   extensions = ["sphinxcontrib.matlab", "sphinx.ext.intersphinx"]
   intersphinx_mapping = {"lib": ("https://lib.example.org/", None)}

.. code-block:: rst

   :mat:func:`scale`, :mat:func:`/util/scale.m`, :mat:folder:`/util/`
   :mat:func:`lib:/util/scale.m`
   :external:mat:class:`geom.Circle`, :external+lib:mat:func:`scale`

In another project a lookup differs from one in this project in six ways:

* There is no current folder, namespace or class: write the MATLAB name or
  the path reference from the other project's root. A text with a leading
  dot, such as ``./f.m`` or ``.area``, is not looked up there.
* The path of a method file (``/@Circle/area.m``) finds nothing there: write
  the member (``/@Circle/Circle.m.area``) or the MATLAB name. Beside a property
  of its name the path finds the method. The name finds each of the two in the
  same roles as here (:ref:`property-and-method-file`). When the other project
  describes the property and not the method, only the path finds the property.
* A name finds the file that the search path of the other project chooses. A
  file that this one shadows, a file off that search path and a private file
  are found by path reference only.
* An inherited member is found by the name of the class that inherits it only
  when a page there describes it under that class, by ``:inherited-members:`` or
  by hand. Otherwise write ``Tank.drain``, the name in the class that declares
  it.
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
* A role to an object of a 1.0 project shows what it would show in that
  project (above): ``:mat:func:`lib:/util/scale.m``` shows ``scale()``, and
  ``:mat:folder:`lib:/util/``` shows ``/util/``. A file that its name does not
  find there shows its path reference: ``/old/scale.m()``.
* A role to an object of a 0.x project shows its text, as in this project.

A namespace that the other project does not describe, but whose only
folder it does, is found by ``:mat:namespace:``. A name that the inventories of
several projects have warns ``mat.ambiguous`` and lists them as
``<inventory>:<path reference>``, which a role can name.

The inventories of 0.x projects name their objects by MATLAB name, and
roles find those names. A 0.x ``module`` stands for a folder or a namespace, and
``:mat:folder:``, ``:mat:namespace:`` and ``:mat:obj:`` find it. ``:any:`` is
left to intersphinx, which looks the text up as written: in a 1.0 inventory it
finds a path reference, such as
``/util/scale.m``. Under ``-n`` a role that no inventory answers gives
Sphinx's warning, or ``mat.not_found`` when it is almost the name of an object
of this project. An ``:external:`` role that finds nothing gives the
warning of intersphinx, also without ``-n``.
