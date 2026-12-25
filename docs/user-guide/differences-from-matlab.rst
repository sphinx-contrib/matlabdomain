.. _differences-from-matlab:

Where matlabdomain differs from MATLAB
======================================

Where MATLAB defines a behavior, the extension does what MATLAB does: which
files can be called and by which name, what kind of file each one is, and which
comment is its help text. This page lists every known difference, each with
its reason. Most have one of three: the extension reads files and never runs
MATLAB, a page is not code, or following MATLAB would copy a bug. A difference
that is not on this page is a defect; please report it.

"MATLAB" is release R2026b here, unless an entry says otherwise. What changed
between the supported releases follows :confval:`matlab_version`.

Finding an object by its name
-----------------------------

There is no search path yet
   Which of several files of one name MATLAB runs depends on its search path,
   which the extension does not know. So a name that several files share, such
   as ``scale`` for ``/tools/scale.m`` and ``/old/scale.m``, chooses none of them:
   it warns ``mat.ambiguous``, or links to a chooser page with
   :confval:`matlab_link_shadowed_files_to_chooser_pages`. Write the path
   reference to name one of them. This difference will be gone in 1.0.0: the
   extension will take the search path as a setting.

A role does not choose between a class and a namespace of one name
   With ``/Circle.m`` beside ``/+Circle/``, MATLAB takes ``Circle`` as the
   class, and ``Circle.fit`` as the function ``/+Circle/fit.m`` when the class
   has a member ``fit`` too. ``:mat:obj:`Circle``` and ``:mat:obj:`Circle.fit```
   warn ``mat.ambiguous`` instead, because a page describes both objects. Name
   the kind of object or write its path: :ref:`class-and-namespace`.

"See also" needs the exact name
   In help text ``See also LOW`` does not find ``low.m``, and
   ``geom.Circle/area`` does not find the method ``area``, where ``help`` links
   both. This difference will be gone in 1.0.0 too. Write the name in the
   file's letter case, and ``geom.Circle.area``.

"See also" does not link a namespace
   ``help`` finds a namespace that a "See also" line names, such as ``geom`` or
   ``geom.util``, and shows its contents. In help text the name stays text, also
   when a page describes the namespace: the lookup of help text finds files and
   their members only. On a page, write ``:mat:namespace:`geom.util```.

A path on a page starts with ``/``, ``./`` or ``../``
   ``help tools/scale`` finds ``/tools/scale.m`` in MATLAB. On a page
   ``tools/scale.m`` is read as a MATLAB name and finds nothing: the first
   characters say whether a text is a path or a name, so no text can mean both
   (:ref:`writing-a-path`). "See also" in help text reads ``tools/scale.m`` as
   ``help`` does.

A page finds the private files of its current folder
   After ``.. mat:currentfolder:: /tools/`` a name finds the files of
   ``/tools/private/`` too. MATLAB's command line does not find them with
   ``/tools/`` as its current folder: only the code of ``/tools/`` and of
   ``/tools/private/`` can call them. A page stands where the code of the folder
   stands, because that is what it documents.

A private class hides nothing
   After ``.. mat:currentfolder:: /tools/`` a name finds the public file of that
   name, also when ``/tools/private/`` holds a class or an app of the same name.
   In the code of ``/tools/`` MATLAB
   takes the private class first and stops with an error. A page is better
   served by a file that can be called.

An ordinary folder below a private folder is private too
   A page finds ``/tools/private/extra/fit.m`` by the name ``fit`` only with
   ``/tools/private/extra/`` as its current folder, and otherwise by its path.
   ``scmd apidoc`` lists the file only with :confval:`matlab_apidoc_private`. The
   same holds for the ``+`` and ``@`` folders in ``extra/``. In MATLAB
   ``extra/`` is an ordinary folder: once it is on the search path, any code can
   call ``fit``. But ``genpath`` leaves out a ``private`` folder with everything
   below it, so ``extra/`` is on the path only when someone adds it by itself,
   and the extension does not know the path yet. In 1.0.0 the setting for the
   search path will take such a folder, and a name will find its files.

A file MATLAB reads by name is found by its path alone
   ``startup`` finds no ``startup.m`` on a page, though MATLAB also runs it as
   an ordinary script (:ref:`files-matlab-reads-by-name`). Many folders can
   have such a file, and MATLAB looks for each in its place, so the name alone
   does not tell which one a page means.

Which names can be called
-------------------------

A file named like a keyword
   A script ``while.m`` in an ordinary folder is not callable here, nor is a
   function in ``end.m`` there. ``feval('while')`` runs the script in MATLAB,
   but code cannot call it by its name: MATLAB reads ``while`` as the keyword.
   In the same way ``feval('for.area')`` runs ``/+for/area.m``, though code cannot
   write ``for.area()``. No file in ``+for/`` or in its ``private`` folder is
   callable here.

   In a ``+`` or ``@`` folder a dot comes before the name, so ``/+geom/if.m`` is
   ``geom.if``. That holds here also for a file that declares ``function if``,
   which MATLAB cannot read. The code of a file never decides whether it is
   callable; ``mat.invalid_matlab`` reports the error in it. The extension may
   not find the help text of such a file, and a folder listing then leaves it
   out like any file without help text, unless ``:undoc-members:`` is given.

A script in a class folder
   ``/@Shape/setup.m`` that holds a script has the name ``Shape.setup`` here.
   MATLAB lists it among the methods of the class but refuses to run it,
   whatever its name. A file with comments alone counts as a script too, and
   some toolboxes keep the help text of a method in one. Without a name that
   text would be on no API page. The file is shown as a script, not as a method
   of its class.

Files in a subfolder of a class folder
   With :confval:`matlab_version` R2026a or later, no function or script in a
   subfolder of a class folder is callable, wherever the subfolder is. MATLAB
   still runs some of them, below a namespace folder inside the class folder,
   such as ``/@C/+q/x/f.m``. Which ones was read from examples and is nowhere
   documented, so the simple rule stands.

Files that the ``what`` command lists
   ``what`` lists some files that cannot be called, such as
   ``for.m``. The extension warns ``mat.not_callable`` for each, and leaves it
   out of folder listings and of the pages of ``scmd apidoc``. A page shows
   what a reader can use.

An app whose class has another name
   MATLAB refuses to run an app when the class in it is not named like the
   file. The extension gives no warning, because it does not read the code
   of an app.

Classes and methods
-------------------

A class folder without a ``classdef``
   MATLAB takes an ``@Shape`` folder without a ``classdef`` file as a class
   written the old way. Here it is no class: its files are documented as
   functions, ``Shape`` and ``Shape.area``. What such a class holds is
   decided when its code runs, and the extension runs none.

The name of a method in a file of its own
   ``/@Shape/area.m`` has the name ``Shape.area``, like every method of the
   class. MATLAB calls it ``area(shape)`` and picks the class by the
   argument. A page has no argument to tell the class, so the name has to.

A function named like its class folder, in a namespace
   ``/+geom/@Old/Old.m`` that defines a function, not a class, is shown as
   ``geom.Old.Old``. It has no name in MATLAB. The extension names a file by
   its place, as it does the other files of that folder.

A converter to a class of a namespace
   A method whose name holds a dot, such as ``function r = geom.Circle(obj)`` in
   a ``classdef`` file, is not among the members of its class. MATLAB's
   ``methods`` lists it. A name with a dot could not be told from a member of
   something else.

A method in a P-file or a MEX file
   A method that has only a ``.p`` file or a MEX file in the class folder is not
   listed with the class. MATLAB's ``methods`` lists it. Such a file holds
   no text to document. Describe the method by hand in the class's content, or
   put a ``.m`` file with its help text beside it.

What kind of file it is
-----------------------

A help file beside a P-file
   A ``.m`` file with comments alone beside a ``.p`` file of its name is
   documented as a function, also when the P-file holds a class or a script.
   The extension cannot read P-code, so it cannot tell.

Files that MATLAB reads by name are not checked
   ``Contents.m``, ``startup.m`` and the others give no warning, not even one
   about their encoding or invalid code. They are there for MATLAB, and a page
   shows one only when it names the file.

Help text
---------

A script whose local functions come first
   Without a comment block at its top such a script has no help text.
   MATLAB's ``help`` shows that of its first local function. That is a bug:
   the text is about another function.

Syntax from ``arguments`` blocks
   For a function with an ``arguments`` block and no help text, ``help`` in
   R2026b prints lines with its syntax, made from the block. A page does not:
   the lines are no text of the file. The signature of the description shows
   the inputs.

The help of a folder
   ``help tools`` shows the text of ``/tools/Contents.m``. The description of the
   folder on a page does not, since that file is mostly a list of the files,
   which the listing gives with links. Show it with ``:members: Contents.m``
   or with ``.. mat:autoscript:: /tools/Contents.m``.

A file that starts with ``...``
   A function or a class below a line that starts with ``...`` has its help
   text. ``help`` finds none in such a file, though MATLAB runs it. The
   text is there and is the author's.

A comment beside a form feed or a vertical tab
   Where one of these two characters stands between comments, or between a
   comment and code, the help text can end at another place than in ``help``.
   A page takes the whole comment block, up to the line of the first code.
   Files with such characters in a comment are rare.

A file that is not valid UTF-8
   On Linux and macOS such a file is read as ISO-8859-1, always. MATLAB on
   Linux guesses from the bytes, by a rule that is not known, and reads some
   very short files as windows-1252: curly quotes in one show there, and are
   control characters on a page. It reads whole sentences as ISO-8859-1, as the
   extension does. Save the file as UTF-8, or set
   ``matlab_src_fallback_encoding = "windows-1252"``
   (:confval:`matlab_src_fallback_encoding`).
