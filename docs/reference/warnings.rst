Warnings
========

Every warning of the extension starts with ``[sphinxcontrib-matlabdomain]``
and has the type ``mat`` and one of the subtypes below. Sphinx prints the
type at the end, as in ``[mat.not_callable]``. Hide one subtype with
``suppress_warnings = ["mat.<subtype>"]`` in ``conf.py``, or all with
``"mat"``.

A warning about a file or a folder has its absolute path, with ``/`` on
every system, and a line as its location: the line of the problem, or 1
for a whole file or folder. For example::

   /home/me/project/src/1bad.m:1: WARNING: [sphinxcontrib-matlabdomain]
   /1bad.m is not callable in MATLAB R2026b (its name '1bad' is not a valid
   MATLAB identifier); it is left out of folder listings and API pages, and
   a page can document it by its path reference. [mat.not_callable]

Sphinx prints that on one line. A file the warning is about is still in the
project, and a page can document it, unless the warning says that the file
itself is left out or not documented.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Subtype
     - When
   * - ``mat.apidoc``
     - ``scmd apidoc`` found something about the pages it writes: no
       documentable file, one title for several files, page names that are
       equal or differ only by case, a page file without its marker line, a
       page file that is a link or lies below one in the output folder, or
       a path that is too long on Windows. These warnings start with
       ``[scmd apidoc]``, have no location, and appear only in a run of the
       command (:doc:`../user-guide/apidoc`).
   * - ``mat.api_check``
     - A finding of the builder ``matlab-api-check``, at an error or a
       warning by the severity of its rule, or an entry of
       :confval:`matlab_api_check_files` that selects no file, without a
       location. Hiding them changes neither the reports nor the exit status
       (:doc:`../user-guide/api-check`).
   * - ``mat.config``
     - A wrong value of a setting that only another kind of build uses,
       such as :confval:`matlab_stable_urls` in a build that is not HTML.
       The build ignores the value. It has no location. A value of a type
       that Sphinx itself warns about gets Sphinx's warning instead.
       Also a folder of :confval:`matlab_src_search_path` or
       :confval:`matlab_src_off_path_folders`, or a folder or file of
       :confval:`matlab_src_search_path_changes`, that does not exist, and a
       folder whose name, or that of a folder above it, starts with ``.``.
   * - ``mat.encoding``
     - A ``.m`` file is not valid UTF-8 and is read as ISO-8859-1, which
       MATLAB mostly uses, or on Windows in the system's ANSI code page; or
       it holds bytes that its byte-order mark or
       :confval:`matlab_src_fallback_encoding` cannot decode, which are
       replaced; or a sidecar doc holds bytes that are not valid UTF-8,
       which are replaced. The line is the first line with such bytes. Save
       the file as UTF-8, or set :confval:`matlab_src_fallback_encoding` to
       its encoding. When curly quotes or dashes are missing on the page,
       that is ``"windows-1252"``; such a file can look right in a build on
       Windows and not on Linux.
   * - ``mat.empty_code_file``
     - A ``.m`` file holds nothing but white space. It is a script, as in
       MATLAB.
   * - ``mat.invalid_matlab``
     - The code of a ``.m`` file is not valid MATLAB: it has a syntax error;
       it is a class whose name is not the file's, also when only the letter
       case differs; it is a function file that declares a name with a dot;
       a function file has code outside its functions, one of which has the
       name of the file; a class declares one member name twice, or an event
       or an enumeration member has the name of a method file in its class
       folder, or a property has it and a ``methods`` block declares the method
       too; or the file holds NUL bytes, and may be a binary file. The file
       stays in the project, and what could be read is documented.

       It is also given for a file whose first line of code starts with
       ``function`` or ``classdef`` and declares neither, such as
       ``function = 1;``. Such a file is no function, no class and no script:
       no listing and no API page has it, and ``mat:autofunction`` or
       ``mat:autoclass`` documents it without content
       (:ref:`function-class-or-script`).
   * - ``mat.property_and_method``
     - A class folder has a property and a method file of one name, such as
       ``level`` in ``/@Tank/Tank.m`` and ``/@Tank/level.m``. MATLAB allows it,
       and each is documented as any other member. ``Tank.level`` is the
       property for ``:mat:attr:`` and ``:mat:const:`` and the method for every
       other role; a path says which one is meant
       (:ref:`property-and-method-file`). Rename one of
       the two, or add ``"mat.property_and_method"`` to ``suppress_warnings``
       to keep both. A property and a method of one name that meet by
       inheritance give no warning.
   * - ``mat.not_callable``
     - MATLAB cannot call a file by its name at :confval:`matlab_version`.
       The warning gives the reason, one of those under
       :ref:`files-matlab-cannot-call`, which also says what becomes of the
       file.
   * - ``mat.parse_error``
     - A file or a folder cannot be read; a name in a folder is not valid
       UTF-8 or holds a control character, such as a tab or a line break,
       which a page cannot write; on Windows, a name ends in ``.`` or a
       space, which Windows cannot open by an ordinary path; two names in a
       folder differ only by Unicode form; a file cannot be classified or
       named, such as a ``.mlapp`` file that is no zip container; or the
       details of an app cannot be read, and it has no help text. What
       cannot be read is left out, and so is each such name. A sidecar doc
       that cannot be read is not rendered, and its page is read again in
       the next build.
   * - ``mat.stable_url``
     - A file of the stable addresses cannot be written, or
       ``html_file_suffix`` cannot name one; see
       :doc:`/user-guide/stable-addresses`. It has no location.
   * - ``mat.link_cycle``
     - A link to its own folder or a folder above it. It is not followed.
   * - ``mat.outside_root``
     - A link below a listed folder that leads outside
       :confval:`matlab_src_code_project_root`. It is left out.
   * - ``mat.undescribed``
     - The file that MATLAB finds by a name is on no page, and a page describes
       a file of the same name that it shadows. The name stays text, because a
       link would show the wrong file. Describe the file that the warning
       names, or write the path reference of the other. A private file without
       a page gives no warning.
   * - ``mat.off_path``
     - A name in help text, or the superclass of a class, is found nowhere on
       the search path, but a file off it has the name (for a superclass, a
       class). The name stays text.
       When the code puts that folder on the path itself, add the entry that
       the warning gives to :confval:`matlab_src_search_path_changes`. The name
       then finds the file, and is a link when a page describes that file. When
       no entry would make the name find it, there is no warning.
   * - ``mat.shadowed``
     - Only with ``matlab_warn_shadowed = True``
       (:confval:`matlab_warn_shadowed`). The file that a name finds shadows
       another one. The warning names both. Write a path reference to name the
       other one.
   * - ``mat.ambiguous``
     - A name matches objects in the docs of several other projects, and none in
       this one. The role stays text. The warning lists them as
       ``<inventory>:<path reference>``, which a role can name
       (:ref:`links-into-other-projects`). A name of this project never gives
       this warning.
   * - ``mat.sidecar``
     - ``mat:autosidecar`` names no sidecar doc: its argument does not start with
       ``/``, ``./`` or ``../`` (for ``docs/notes.md`` the warning says to
       write ``/docs/notes.md``), the file does not exist,
       has no suffix of :confval:`matlab_src_sidecar_suffixes`, or lies in
       a folder with a ``conf.py``, which the warning names, or in a folder
       that neither :confval:`matlab_src_search_path` nor
       :confval:`matlab_src_off_path_folders` lists. It writes
       nothing. Also a rendered sidecar doc without a heading: its file name
       is its title; and, with no location, a project root on another drive
       than the Sphinx source directory. See :doc:`../user-guide/sidecars`.
   * - ``mat.directive``
     - A directive cannot do what it was given: a signature that cannot be
       read, such as ``f(]``; in the content of a class, a path that names no
       member of that class; an item with a ``/`` in the ``:members:`` or
       ``:exclude-members:`` of a listing; outputs given for an object that
       is no function or method, such as ``level = 1`` for a property
       or ``a = /tools/`` for a folder. The directive describes nothing. Also a
       signature with ``->``, which is no MATLAB: write ``r = f(x)``; the text
       after the arrow is left out. Arguments given to ``mat:autofolder`` or ``mat:autonamespace``: the folder or namespace
       is documented without them. A help text or
       a sidecar doc that would be shown inside itself: it is shown once. An
       auto directive given a file of another object type, or a member that its
       class only inherits: write the name in the warning, such as
       ``Tank.drain`` for ``Boiler.drain``. A hand-written directive whose
       name finds an object of another object type, such as
       ``.. mat:class:: scale`` for a function: write the directive of that
       object type, or the path that the warning gives for a member of the
       class; to describe the object under another object type all the same,
       such as a class folder without a ``classdef`` as a class, give
       ``:reference:`` with its path. And, printed with
       ``ERROR:``, an auto directive with an option it does not have or a
       value the option refuses. See :doc:`../user-guide/auto-directives`.
   * - ``mat.not_found``
     - A text names nothing of the project. A role stays text, and a directive
       does not describe what the text names. For a name written almost right, such as
       ``tools/scale.m`` or ``/tools``, the warning says what to write
       (:ref:`almost-right`). It is given for:

       * a hand-written directive with a path that names nothing, a name
         written almost right, or a member its file does not have. Describe
         such a member in the content of its class, and a field of what a
         function returns with ``:reference:``;
       * a folder argument that is no path of a folder, or the path of a folder
         without a file of the project or a sidecar doc in or below it; for
         ``mat:folder`` and ``mat:autofolder`` also a class folder, which is
         documented through its class. The current folder stays;
       * ``mat:namespace`` and ``mat:autonamespace`` with a name that is no
         namespace of the project;
       * an auto directive that names nothing, or a member its file does not
         have, or, in a listing's ``:members:``, a file the folder does not
         have;
       * a role whose text starts with a dot, such as ``.area``;
       * under ``-n``, a role with a name written almost right. That of a file
         off the search path is one: the warning gives its path.

       A file that the exclude patterns leave out or that no listed folder
       brings, and a project without :confval:`matlab_src_code_project_root`,
       are named as the reason.
   * - ``mat.duplicate``
     - An object is described twice, on one page or on two. Only the first
       description on a page gets an anchor, and links go to one of them.
       The warning names the other description; give one of them
       ``:no-index:``. It is given in every build until one is removed.
   * - ``mat.folder_name``
     - A folder is named like a ``.m`` file, such as ``tools.m``. Its
       contents are left out. This one is an error, printed with
       ``ERROR:``, and ``suppress_warnings`` does not hide it. The build
       goes on.

.. _files-matlab-cannot-call:

Files MATLAB cannot call
------------------------

The name of a file, its place and whether it is a function, a class or a
script decide if MATLAB can call it. Whether its code is valid does not. These
are the reasons in a ``mat.not_callable`` warning; an app is a class here:

* The name of the file is no identifier: an ASCII letter, then ASCII letters,
  digits and ``_``, as in ``bad-name.m`` or ``1bad.m``. Or it is longer than
  MATLAB accepts at :confval:`matlab_version`.
* The name of the file is a keyword, as in ``for.m``. This is no reason for a
  function or a script directly in a ``+`` or ``@`` folder, because a dot comes
  before its name: ``/+geom/for.m`` is ``geom.for``, and ``/@Shape/end.m`` is
  ``Shape.end``. For a class it always is.
* The name of a ``+`` or ``@`` folder above it is no identifier or is too long,
  or it is a keyword and names a class folder or the first namespace, as in
  ``/+for/area.m``. ``/+geom/+for/area.m`` can be called.
* It is in a ``+`` or ``@`` folder that is inside a class folder, as in
  ``/@Shape/+geom/area.m``. A subfolder in between starts afresh:
  ``/@Shape/tools/+geom/area.m`` is ``geom.area``.
* It is a class in a class folder of another name, as in ``/@Shape/Other.m``.
* It is in a subfolder of a class folder other than its ``private`` folder, as
  in ``/@Shape/tools/area.m``. A class cannot be called there, nor in a ``+``
  folder below one, unless it has an ``@`` folder of its own. A function or a
  script directly in the subfolder, or in its ``private`` folder, can before
  R2026a.
* It is a class directly in a ``private`` folder: MATLAB allows none there.
* It is in a ``+`` or ``@`` folder that is in a ``private`` folder, such as
  ``/private/+geom/area.m`` or ``/private/@Shape/area.m``, or in a ``private``
  folder that is in one, as in ``/private/private/area.m``. MATLAB finds none of
  these folders.

An ordinary folder outside every class folder starts afresh: the folders above
it do not matter, so ``/+for/examples/area.m`` and
``/private/examples/+geom/area.m`` can be called.

The files of a ``private`` folder follow the folder above it. Code cannot write
the name of a function in ``+for/``, so ``/+for/private/area.m``, which only such
a function calls, gets the warning too. A function or a script that the code of
the folder above can call gets no warning for being private. A file that MATLAB
reads by its name, such as ``Contents.m``, gets none either
(:ref:`files-matlab-reads-by-name`).

A file with this warning stays in the project, and a page documents it by its
path: ``.. mat:autofunction:: /tools/bad-name.m``. Nothing else shows it: no
folder listing, unless ``:members:`` names the file, no page of
``scmd apidoc``, and no finding of the
:doc:`API check <../user-guide/api-check>`. A method file whose own name is
wrong, such as ``/@Shape/bad-name.m``, is not among the methods of its class.
Rename or move the file, or leave it out of the project with
:confval:`matlab_src_exclude_patterns`. No setting keeps the file and hides the
warning for it alone.
