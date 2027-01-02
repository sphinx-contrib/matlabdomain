Help text
=========

.. note::

   This is a pre-release. This page says how help text is read and how text
   of a project file is placed in a page. :doc:`auto-directives` show the
   help text of functions, scripts, plain files, classes and their members,
   folders and namespaces; :doc:`sidecars` place a whole file the same way.

The help text of a MATLAB file is the comment block MATLAB's ``help`` shows.
The few cases where it is not are under :ref:`differences-from-matlab`.
The extension reads it as reStructuredText: whatever you write there is
markup, as on a page, and may hold any directive a page may hold.

A script that starts with local functions and has no comment block at its top
has no help text. MATLAB's ``help`` shows the help of the first local function
there, which is about that function and not about the script. To document such a
script, write a comment block at the top of its file.

How help text is read
---------------------

* The first line loses its leading white space, and the other lines lose the
  indentation they all share. A tab counts as many columns as Sphinx's
  ``tab_width`` says, 8 by default.
* Control characters, such as a NUL byte or a carriage return, are removed.
  A tab is kept.
* The summary of an object, in a listing of its folder or its class, is the
  first line of its help text. A help text whose first line is blank has no
  summary, as in MATLAB.

Links in help text
------------------

With :confval:`matlab_auto_link`, names in help text become links, as
MATLAB's ``help`` makes them:

``"basic"``
   * A line that **starts** with ``See also``, in any case and with or
     without a colon, is a "See also" line, and so is each line after it up
     to the next blank line. "See also" in the middle of a line is text, as
     in MATLAB. Each entry, split at commas, becomes a link to the object it
     names; an entry that names nothing is shown as code. An entry with a
     backquote, such as a role, and a URL are kept as you wrote them.
   * An entry that names a namespace by a name with a dot, such as
     ``geom.util``, links to the description of the namespace, or of its
     folder when a page describes only that, as ``help`` shows the contents
     of a namespace. As in ``help``, a name without a dot, such as ``geom``,
     is text: ``See also PLOT`` means MATLAB's ``plot``, also beside a
     namespace ``plot``. A namespace entry is text, and gives no warning,
     also under ``-n``, when no folder of the namespace is on the search
     path, when no page describes the namespace or its folder, or when a page
     describes two of its folders and not the namespace. In the last two,
     ``.. mat:namespace:: geom.util`` on a page makes it a link. A
     ``:mat:namespace:`` role that you write in help text warns as on a
     page. A file or a member of its name comes first: of a class ``Circle``
     and a namespace ``Circle.util``, ``Circle.util`` is a member ``util`` of
     the class, when it has one.
   * In the help of a class, a line that ends in `` Properties:`` or
     `` Methods:``, such as ``Circle Properties:``, starts a list that ends
     at the next blank line. A line of it whose first word is followed by
     `` -`` becomes an item, and the word becomes a link when the class has
     a member of that name.

``"all"``
   Also every name of an object anywhere in the text, as a whole word:
   ``scale``, ``geom.Circle``, ``geom.Circle.area``. In the help of a class
   or a member, a method of the class links where it is written with
   ``()``, as in ``area()``.

The members of a class include those it inherits from the classes of the project,
in both modes, and a member comes before a function of its name, as in MATLAB.
When ``Boiler`` inherits ``drain`` from ``Tank``, ``See also drain`` in its help
links to that method, also when the project has a function ``drain``. The link goes
to the description of the method under ``Boiler`` when a page has one, else to that
under ``Tank`` (:ref:`inherited-member-names`).

Every kind of object links, scripts and the objects of other file types too.
A name finds what the code of the file would find
(:ref:`which-file-a-name-finds`). A "See also" line may also name a file by a path without a
leading ``/``, as in MATLAB: ``tools/scale.m``. These are never linked:

* the object's own name, in its own help text; that of a file that another one
  shadows is a link to the other one, which MATLAB runs;
* a folder, and a namespace outside "See also";
* a name in inline markup, such as ````scale````, ``*the scale*`` or
  ``|scale|``, or in a literal block after ``::``, also one whose lines
  start with ``>``;
* a line that starts with ``..`` (a directive, a comment, a target), the
  options of a directive, such as ``:alt: scale``, and the content of a
  comment or of ``code``, ``code-block``, ``sourcecode``, ``math``, ``raw``
  and ``csv-table``; the content of other directives, such as ``note``, is
  linked;
* a section title and a table, whose layout a link would break;
* a field name or an option at the start of a line, such as
  ``:param scale:`` or ``--scale``, and a URL;
* a name with one of ``` . + < @ * / |`` or a no-break space right before
  it, or one of ``` @ * / |`` or a no-break space right after it, such as
  ``level@Tank(obj)`` or an email address. A no-break space is the way to keep
  one name as text.

When several files share a name, it links the one that MATLAB would run from the
file: :ref:`which-file-a-name-finds`. When no file has the exact name, it is
tried once more without regard to letter case, as ``help`` does: ``See also
SCALE`` links ``scale.m``. Two files of one folder that differ only in case
leave such a name as text. ``geom.Circle/area`` is read as ``geom.Circle.area``.

A name that only an off-path file has stays text and warns ``mat.off_path``. The
warning gives the entry for :confval:`matlab_src_search_path_changes` with which
the name finds that file. It is then a link when a page describes the file. When
no entry can make the name find it, there is no warning: a class of the same name
in the current folder, for example, always comes first.

Paths and warnings
------------------

A relative path in help text, or in a file that help text includes, is a
path from the folder of the file it is written in, on every page that shows
it. That holds for an image or a figure, ``.. include::``,
``.. literalinclude::``, ``:download:`` and a link such as
```the guide <guide.md>`_``. So ``.. image:: img/plot.png`` in the help of
``/tools/scale.m`` shows the project's ``/tools/img/plot.png``. A path of an
image, a file or a link that starts with ``/`` is a path from the Sphinx source
directory, as on a page.

A link to a file of the project becomes a link to the page that describes
it; a link to another file that exists becomes a download. A link to a file
that does not exist stays as written, without a warning.

A warning about help text names the MATLAB file and the line in it, also in
an included file and after one: ``<src>/tools/scale.m:docstring of
/tools/scale.m:12`` for a warning of docutils or Sphinx, ``<src>/tools/scale.m:12``
for a warning of the extension.

A help text that shows itself, through a directive in it that comes round to
its own object, is shown once. The second time warns ``mat.directive``: *the
help text of /tools/scale.m is already being rendered here and cannot be
rendered inside itself*.
