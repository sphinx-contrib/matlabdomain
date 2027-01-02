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

One search path holds for a whole docs build
   MATLAB's path changes while code runs. Here :confval:`matlab_src_search_path`
   is one list for every page. :confval:`matlab_src_search_path_changes` adds
   folders for the code of one folder or file, as ``addpath`` does, but no entry
   removes a folder, as ``rmpath`` does. A project whose documentation needs
   two paths needs two docs builds.

A file that calls ``addpath`` halfway through has one path
   In MATLAB a name before the ``addpath`` can find another file than the same
   name after it. The help text of a file has one search path, the one that
   its entry in :confval:`matlab_src_search_path_changes` gives.

A change of the path does not carry over to called files
   After ``addpath("/lib")`` in ``run_all.m``, the functions that it calls see
   ``/lib/`` too. Here an entry holds for the files it names and no others,
   because who calls a file is only known when the code runs. Give each such
   file or its folder an entry.

A file that is not documented can be the one MATLAB runs
   A ``.p``, ``.mlx``, MEX or Simulink file in an earlier folder is what MATLAB
   runs for its name. The extension documents none of them, so the name finds
   the next file of the path that it does document.

Before R2026a MATLAB preferred a class folder
   With ``/tools/f.m``, a function, and ``/lib/@f/f.m``, a class, the first folder
   of the search path decides here. That is MATLAB since R2026a. Earlier
   releases took the class in the ``@f`` folder, whatever the order of the
   path. The lookup is the same for every :confval:`matlab_version`.

A page in a ``+`` or ``@`` folder finds what the folder above has
   After ``.. mat:currentfolder:: /tools/+geom/`` a name finds the files of
   ``/tools/``, but not those of ``/tools/private/``. With such a folder as its
   current folder, MATLAB finds nothing in it and nothing in ``/tools/``. A page
   that sets it is about the code there, which MATLAB runs from ``/tools/``.

A namespace off the search path is found by its name
   ``:mat:namespace:`geom``` links the description of a namespace whose
   folders all lie off the search path, and so does ``:mat:obj:`geom```. MATLAB
   does not know that name. A namespace has no path that a page could write
   instead. In help text it stays text, as in ``help``: "See also" links a
   namespace only when the search path brings one of its folders.

"See also" does not choose between two names that differ in letter case
   ``help`` finds a name without regard to letter case, and so does "See also"
   when no file has the exact name. When one folder has both ``Low.m`` and
   ``low.m``, ``LOW`` stays text, where ``help`` links one of the two. Nothing in
   the text says which one its author meant.

"See also" does not link a plain folder
   ``help`` links a plain folder on the search path that a "See also" line
   names, ``tools`` or ``tools/``, and shows its contents. In help text it
   stays text: a folder has no MATLAB name, and a description of the folder is
   not what ``help`` shows. On a page, write ``:mat:folder:`/tools/```.

"See also" does not link a namespace by its folder or from inside it
   ``help`` links ``+geom`` and ``+geom/+util`` to the namespace that the
   folder holds, and in the help of ``geom.area`` it links ``tools`` to the
   namespace ``geom.tools``. In help text all three stay text: "See also"
   links a namespace only by its full name, with a dot. Write
   ``geom.util`` or ``geom.tools``. A name without a dot, such as ``geom``,
   is text in ``help`` too; on a page, write ``:mat:namespace:`geom```.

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

A folder below a private folder that is not on the search path counts as private
   In MATLAB ``/tools/private/extra/`` is an ordinary folder. With it in
   :confval:`matlab_src_search_path`, it is one here too: a name finds
   ``/tools/private/extra/fit.m``, and ``scmd apidoc`` lists the file. In
   :confval:`matlab_src_off_path_folders` it differs from other off-path
   folders: ``scmd apidoc`` lists its files only with
   :confval:`matlab_apidoc_private`. ``genpath`` leaves out a ``private`` folder
   with everything below it, so someone who puts such a folder on the path does
   it on purpose, and in any other case its files are meant for the code around
   it.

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
   With :confval:`matlab_version` R2026a or later, no function or script
   directly in a subfolder of a class folder is callable, wherever the
   subfolder is. MATLAB still runs some of them, below a namespace folder
   inside the class folder, such as ``/@C/+q/x/f.m``. Which ones was read from
   examples and is nowhere documented, so the simple rule stands. The code of
   a ``+`` or ``@`` folder in such a subfolder is callable at every release, as
   in MATLAB: ``/@C/x/+ns/f.m`` is ``ns.f``, with ``/@C/x/`` on the search
   path. A class there needs an ``@`` folder of its own, as ``/@C/x/@K/K.m``;
   MATLAB refuses ``/@C/x/+ns/K.m``.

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
   decided when its code runs, and the extension runs none. To describe it as
   a class by hand, write ``.. mat:class:: Shape`` with
   ``:reference: /@Shape/Shape.m``, and its methods in the content.

   Below a subfolder of a class folder, as ``/@C/x/@Shape/`` with ``/@C/x/``
   on the search path, MATLAB takes no such folder as a class: ``which``
   calls its files methods of ``C``, and none of them can be called. Here they
   are ``Shape`` and ``Shape.area`` all the same, as they are above: the name
   of a file does not depend on what the other files of its folder hold.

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

.. _constant-property-and-method-file:

A constant property and a method file of one name
   With the constant ``level`` in ``/@Tank/Tank.m`` and the method file
   ``/@Tank/level.m``, ``Tank.level`` is the constant in MATLAB code and the method
   for ``help``. On a page ``:mat:const:`Tank.level``` and
   ``:mat:attr:`Tank.level``` link to the constant, as does its path,
   ``/@Tank/Tank.m.level``. Every other role links to the method, since a page is
   read as help (:ref:`property-and-method-file`).

A member of a superclass outside the project
   A class that is derived from ``handle``, ``matlab.mixin.Copyable`` or a class of
   another toolbox inherits the members of that class, and ``methods`` lists them.
   A page names such a superclass in the ``Bases:`` line and lists none of its
   members. Where MATLAB would take a member from such a class, and a class of the
   project declares it too, the page shows the project's. The extension does not
   read the code of other projects.

A class that MATLAB refuses for its superclasses
   With an ordinary method ``run`` in both ``Pump`` and ``Valve``, MATLAB refuses
   ``classdef Unit < Pump & Valve``. The extension documents ``Unit``, with the
   ``run`` of ``Pump``, the first after the ``<``, and gives no warning. MATLAB
   reports the error itself, and a wrong guess here would accuse valid code.

A method in a P-file or a MEX file
   A method that has only a ``.p`` file or a MEX file in the class folder is not
   listed with the class. MATLAB's ``methods`` lists it. Such a file holds
   no text to document. Put a help-only file beside it, a ``.m`` file with help text
   and no code (:ref:`describing-an-object`). When you cannot, describe the
   method by hand in the class's content.

What kind of file it is
-----------------------

A help-only file beside a P-file
   A ``.m`` file with comments alone beside a ``.p`` file of its name is
   documented as a function, also when the P-file holds a class or a script.
   The extension cannot read P-code, so it cannot tell. To describe a class
   by hand, write ``.. mat:class:: Secret`` with ``:reference: /Secret.m``.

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
   the outputs and the inputs of the ``function`` line.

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
