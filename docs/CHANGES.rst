Release notes
=============

1.0.0 (Unreleased)
------------------

1.0 is built anew as a series of pull requests; until the series is merged,
the extension documents what pages describe with directives written by
hand, and functions, scripts, plain files, App Designer apps, classes with
their members, folders and namespaces, with their auto directives, and renders sidecar
docs, reST and Markdown files beside the code (:doc:`user-guide/sidecars`).
Markdown sidecar docs need the ``markdown`` extra, which installs
myst-parser 5.2 or a later 5.x release. An HTML build gives every
documented object a stable address
(:doc:`user-guide/stable-addresses`). Roles link into other projects
through the inventories of intersphinx
(:ref:`links-into-other-projects`). Breaking changes:

* Python 3.11 or later and Sphinx 8.0 or later are required.
* The 0.x modules are removed: ``sphinxcontrib.mat_directives``,
  ``sphinxcontrib.mat_documenters``, ``sphinxcontrib.mat_lexer``,
  ``sphinxcontrib.mat_tree_sitter_parser`` and ``sphinxcontrib.mat_types``.
  ``sphinxcontrib.matlab`` is now a package; the extension keeps its name.
* MATLAB code is read with tree-sitter. Its two distributions are pinned
  exactly: ``tree-sitter`` 0.27.0 and ``tree-sitter-matlab`` 1.3.6.
* A tab after the name of a command, ``x(end')``, a statement after the
  ``end`` of a function on the same line, and a Ctrl-Z, which ends the code of
  a file, are read as in MATLAB and give no warning.
* A block comment that is not closed, a ``%{`` line without its ``%}``, warns
  ``mat.invalid_matlab``, as MATLAB refuses the file; a build with ``-W``
  fails for it. A ``%{`` after code is a comment to the end of its line, as
  in MATLAB, and gives no warning.
* ``matlab_src_dir`` is removed. Set ``matlab_src_code_project_root`` (a
  relative path is relative to the Sphinx source directory) and list the folders
  of the code in :confval:`matlab_src_search_path` and
  :confval:`matlab_src_off_path_folders`.
* A build needs MATLAB's search path: with ``matlab_src_code_project_root`` set,
  ``conf.py`` must have :confval:`matlab_src_search_path`, the project's folders in
  MATLAB's order. The error for a missing list has the MATLAB code that prints
  it. A listed folder brings its files and those of its ``+``, ``@`` and
  ``private`` folders, not its other subfolders. Folders to document that are not
  on the path go into :confval:`matlab_src_off_path_folders`. See
  :doc:`user-guide/search-path`.
* ``matlab_keep_package_prefix`` is removed: objects are referenced by path,
  which keeps ``+``, and signatures show MATLAB names, without ``+``.
* ``matlab_short_links`` is removed: signatures show MATLAB names by
  default.
* A removed name in ``conf.py`` or given with ``-D`` stops the build with an
  error that says what to use instead. So does any other ``matlab_*`` name
  that is not a setting of the extension, with the closest name as a
  hint; a helper variable in ``conf.py`` must not start with ``matlab_``.
* Every ``matlab_*`` value is checked when the build starts. A wrong value
  of a setting the build uses stops it with an error that names the setting
  and what it must be. A ``True`` or ``False`` setting accepts nothing
  else: ``0`` and ``"yes"`` are errors.
* ``matlab_show_property_default_value`` and ``matlab_show_property_specs``
  are ``True`` by default.
* ``matlab_src_encoding`` is removed. Set
  :confval:`matlab_src_fallback_encoding`, the encoding of the files that are
  not valid UTF-8: a UTF-8 file is always read as UTF-8, so a project may
  hold files of both kinds. With ``None`` (the default) the others are read
  as ISO-8859-1, which MATLAB mostly uses, or on Windows in the system's ANSI
  code page, with a ``mat.encoding`` warning.
* A ``.m`` file is a function, a class or a script as MATLAB takes it
  (:ref:`function-class-or-script`). A file whose local functions come first,
  with code after them, is a script, no longer a function. Its help text is the
  comment block at its top; without one it has none, no longer the help of the
  first local function. When one of the functions has the name of the file,
  MATLAB refuses it, and it stays a function with a ``mat.invalid_matlab``
  warning. A line that starts with ``...`` above the
  declaration counts as a comment, so the file is a function or a class, no
  longer a script. A file with comments alone beside a P-file is a function, as
  it is beside a MEX file. A file that starts with ``function`` or ``classdef``
  and declares neither (``function = 1;``) is in no listing, with a
  ``mat.invalid_matlab`` warning in every build, also when no page names the
  file; a build with ``-W`` fails for it.
* The files MATLAB reads by name are found by their path alone, are listed only
  when ``:members:`` names the file (``:members: Contents.m``), and give no
  warning about their name, encoding or code. They are told by their exact
  name and their place: ``startup.m`` is one in a plain folder and an ordinary
  function in a namespace (:ref:`files-matlab-reads-by-name`).
* A file MATLAB cannot call, such as ``/bad-name.m``, is in no folder listing
  unless ``:members:`` names it, on no page of ``scmd apidoc``, also with
  :confval:`matlab_apidoc_private`, and not checked by the API check. With such
  a name of its own it is no method of its class. A page documents it by its
  path.
  ``mat.not_callable`` says why MATLAB cannot call it
  (:ref:`files-matlab-cannot-call`).
* ``mat.not_callable`` is also given for each file below a ``private`` folder
  that MATLAB cannot call: a class or an app directly in one, a file with a wrong
  name of its own, a file below a folder that keeps MATLAB from calling it, as
  in ``/+for/private/area.m``, and a file of a ``+``, ``@`` or
  ``private`` folder in a ``private`` folder, which MATLAB does not find. A
  function or a script that the code of the folder above can call gets none. A
  build with ``-W`` fails for the warning.
* A function or a script with the name of a keyword directly in a ``+`` or ``@``
  folder has its MATLAB name: ``/+pkg/while.m`` is ``pkg.while``, and
  ``/@Shape/end.m`` is ``Shape.end``.
* The code of a ``+`` or ``@`` folder in a subfolder of a class folder has its
  MATLAB name at every :confval:`matlab_version`, as MATLAB calls it with the
  subfolder on the search path: ``/tools/@Shape/helpers/+ns/x10.m`` is
  ``ns.x10``, and ``/tools/@Shape/helpers/@K2/K2.m`` is ``K2``. A class in
  such a ``+`` folder needs an ``@`` folder of its own, as in MATLAB. So
  ``scmd unlisted-folders`` prints ``/tools/@Shape/helpers/`` from R2026a too.
* The differences from MATLAB are on one page, each with its reason:
  :doc:`user-guide/differences-from-matlab`.
* ``matlab_version`` is the MATLAB release the code is for, from R2024a to
  R2026b, the default. Another release stops the build with an error that
  names the oldest or the newest supported one.
* A member with an empty access list (``Access = {}``) is private, as in
  MATLAB, so the auto directives leave it out unless ``:private-members:``
  is given.
* Help text is found where MATLAB R2026b finds it: a comment block between
  two members is the help of the member below it; a script that starts with
  a ``%{ ... %}`` block has ``{`` as its help; a comment block after code is
  no help of a script; a comment on the last line of a member written over
  several lines is not its help; and a ``%`` line after a comment on the
  declaration line ends the search for help: there is none, and the next
  comment block is not used.

* ``mat:module``, ``mat:currentmodule`` and ``:mat:mod:`` are replaced by
  ``mat:folder``, ``mat:currentfolder`` and ``:mat:folder:``; for a ``+``
  folder, by ``mat:namespace`` and ``:mat:namespace:``. The only ``+``
  folder of a namespace shows ``namespace <name>``, and a namespace and its
  only folder have entries of their own in the general index:
  ``geo (namespace)`` and ``/+geo/ (folder)``. A class folder is described
  through its class. The module index is now the folder index,
  ``mat-folderindex``.
* A text on a page that starts with ``/``, ``./`` or ``../`` is a path, and any
  other text is a MATLAB name (:ref:`writing-a-path`). ``/`` is
  :confval:`matlab_src_code_project_root`, and ``./`` and ``../`` start at the
  current folder. A path has the file's extension, and a folder ends in ``/``:
  ``/+geom/Circle.m``, the member ``/+geom/Circle.m.area``, the folder
  ``/tools/``. This holds for every directive and role, ``mat:autosidecar`` and
  ``:mat:sidecar:`` included. A name with spaces is written as it is, without
  quotes. Only "See also" in help text reads ``tools/scale.m``, as MATLAB does.
* Objects are identified by path reference, their path from the root, which the
  build prints the same way in warnings, in ``objects.inv`` and on API pages.
  Their anchors are ``mat-`` and the path reference, so deep links change. In
  an anchor, an ASCII character other than a letter, a digit and
  ``-._!$&'()*+,;=:@/`` is written as ``~`` and its two hex digits, and ``~``
  itself as ``~7E``: the file ``/my folder/f.m`` has the anchor
  ``mat-/my~20folder/f.m``. Copy a deep link from the permalink of the
  description rather than writing it.
* A MATLAB name finds the file that MATLAB finds, by its search path: the
  ``private/`` folder beside the text, then the current folder, then the folders of
  :confval:`matlab_src_search_path` in their order. Help text stands in its file,
  and :confval:`matlab_src_search_path_changes` adds folders for the code of one
  folder or file. The object type of a role or directive does not choose between two
  files of one name. A file that another one shadows, or one off the search path,
  is named by its path. See :ref:`which-file-a-name-finds`.
* A superclass and the names in help text are found the same way. A name that
  only a file off the search path has warns ``mat.off_path``. "See also" finds a
  name without regard to letter case when no file has the exact name, reads
  ``geom.Circle/area`` as ``geom.Circle.area``, and links a namespace named
  with a dot, such as ``geom.util``, as ``help`` does.
* A name whose file no page describes stays text and warns ``mat.undescribed``
  when a page describes a file that it shadows. A build with ``-W`` fails for
  ``mat.off_path`` and ``mat.undescribed``. With :confval:`matlab_warn_shadowed`
  each use of a name that several files share warns ``mat.shadowed``.
  ``mat.ambiguous`` is given only for a name that several other projects have.
* A role without a text of its own shows the MATLAB name of the object when it
  is written with a path: ``:mat:func:`/tools/scale.m``` shows ``scale()``. The
  path is shown when the object has no MATLAB name.
* A role's text with a leading dot, such as ``:mat:meth:`.area```, no
  longer finds every name that ends in ``.area``: it warns ``mat.not_found``.
  Write the MATLAB name or a path.
* A role that finds no object of its own kind still links to an object of
  another kind, but the ``()`` of the text follow the object it links to:
  ``:mat:func:`geom.Circle``` shows ``geom.Circle``, and ``:mat:class:`` to
  a function shows ``scale()``.
* An object described twice on one page warns ``mat.duplicate``, as one
  described on two pages does; the second description gets no anchor and no
  index entry.
* A name written almost right warns ``mat.not_found`` and says what to write:
  ``scale`` for ``tools/scale.m``, ``/tools/`` for ``/tools``, the class for a
  class folder, and the path of a file that MATLAB does not find by its name. A
  role gets it under ``-n`` only, also for a file that
  :confval:`matlab_src_exclude_patterns` leaves out or no listed folder brings,
  in place of Sphinx's
  ``ref.func``: a ``suppress_warnings`` entry for ``ref.func`` no longer hides
  it. See :ref:`almost-right`.
* A hand-written directive describes nothing, and warns ``mat.not_found``, for
  a path that names no file and for a member that its file does not have. A
  member that no file declares is described in the content of its class. A
  function has no members: the description of a field of the structure that it
  returns, ``.. mat:function:: parser.parse``, now needs
  ``:reference: parser.parse``. Any
  other name that finds nothing, such as ``Manual`` or ``my-tool``, is
  described as before.
* A hand-written directive describes nothing, and warns ``mat.directive``, for
  an object of another object type, as an auto directive does:
  ``.. mat:method:: Circle.fit`` for the function ``/+Circle/fit.m``, or
  ``.. mat:class:: scale`` for a function. It described the object under the
  wrong object type, without a warning; a build with ``-W`` now fails for it.
  When a MATLAB name finds such an object where its class has a member of the
  name that the directive takes, the warning says what to write, such as
  ``/Circle.m.fit``, also for ``fit`` after ``.. mat:namespace:: Circle``; a
  path names the object outright and gets no advice. ``mat:method`` and
  ``mat:staticmethod`` take each other's objects, and so do ``mat:script`` and
  ``mat:data``. To describe an object under another object type all the same,
  such as a class folder without a ``classdef`` or a class in a P-file as a
  class, give ``:reference:`` with its path: ``.. mat:class:: Shape`` with
  ``:reference: /@Shape/Shape.m``.
* A class ``/Circle.m`` and a namespace ``/+Circle/`` of one name can both be
  documented. ``Circle``, ``Circle.area`` and ``Circle.fit`` find what MATLAB
  finds, everywhere, and ``:mat:namespace:`Circle``` the namespace. See
  :ref:`class-and-namespace`.
* ``mat:folder``, ``mat:currentfolder`` and ``mat:autofolder`` take the path of
  a folder that has files or sidecar docs of the project, in it or below it. Any
  other argument
  warns ``mat.not_found`` and changes nothing, but for the ``None`` of
  ``mat:currentfolder``. A build with ``-W`` fails for this warning, where a
  mistyped ``mat:currentfolder`` gave none.
* A current folder or namespace that is set in the content of a description or in
  a sidecar doc ends with that text, but for the content of a folder or
  namespace. A ``mat:currentmodule`` there held to the end of the page. In help
  text, and in the content of the description of a file, it changes nothing for
  the names in the text. See :ref:`where-a-text-stands`.
* The signature of a file MATLAB cannot call shows its whole path
  reference, ``/bad-name.m``, and not a part of it.
* With :confval:`matlab_auto_link`, help text links every kind of object,
  scripts too, and not only classes and functions. An object's own name is
  not linked in its own help, a word of a class's member list links only
  when the class has that member, and no name is linked inside inline
  markup, in a section title or in a table. See :doc:`user-guide/help-text`.
* A relative path in help text (an image, an include, a download, a link) is
  a path from the folder of the file it is written in, also in a file it
  includes; 0.x took it from the page's folder.
* A warning in help text, or in a file it includes, names that file and the
  line in it. A warning of the extension about help text is located at
  ``<file>:<line>``.
* Control characters are removed from help text; a NUL byte no longer drops
  the character after it.
* ``mat:autofunction``, ``mat:autoscript``, ``mat:autodata``,
  ``mat:autoclass`` and the auto directives of members take a MATLAB name or a
  path, as a role does, in place
  of a dotted path below ``matlab_src_dir``; a member, its class's name and
  its own (``geom.Circle.area``), or its key alone in the content of its
  class. Each documents only objects of its own type: a script given to
  ``mat:autofunction``, or a function given to ``mat:autoclass``, warns
  ``mat.directive`` and documents nothing. See
  :doc:`user-guide/auto-directives`.
* ``mat:automodule`` is replaced by ``mat:autofolder``, whose argument is a
  path such as ``/tools/`` (``/`` for the project root), and
  ``mat:autonamespace``, whose argument is a MATLAB name such as ``geom``
  and which lists the files of every folder of the namespace. A listing
  never goes into a subfolder. A name in ``:members:`` is a file's name,
  with or without its extension, and names every file of that name in the
  folder, one for each file type; a name no file has warns
  ``missing attribute mentioned in :members:: folder /tools/, attribute
  <name>``, without ``__all__``. ``bysource`` orders a listing by path
  reference. A folder that does not exist warns ``mat.not_found`` and the
  build goes on. ``autodoc-skip-member`` gets ``folder`` or ``namespace``
  for a file of a listing, where 0.x gave ``module``. See
  :doc:`user-guide/auto-directives`.
* With :confval:`matlab_class_signature` off (the default), a class shows no
  arguments. 0.x showed those of the first line of its constructor's help when
  that line was a signature. Turn the setting on, or give
  the arguments in the directive: ``.. mat:autoclass:: Circle(r)``.
* A property's default written over several lines with ``...`` is shortened
  to its first and last lines, as one written without ``...`` was.
* An option an auto directive does not have, or a value the option refuses,
  is an error with the subtype ``mat.directive``; the directive documents
  nothing. A flag such as ``:no-index:``, ``:noindex:``, ``:undoc-members:``
  or ``:show-inheritance:`` takes no value: ``:noindex: false`` was read as
  set, and is now an error. Remove the option to turn it off.
* ``autodoc-process-signature`` and ``autodoc-process-docstring`` get the
  path reference of the object as its name, and the package's parsed object.
  A static method has the type ``method``, as in 0.x.
* A signature shows the outputs before the name, as the ``function`` line writes
  them: ``[total, count] = f(x, y)``. A directive takes the same form:
  ``.. mat:function:: [total, count] = f(x, y)``. Python's ``f(x) -> r`` is no
  longer read: the part after ``->`` is left out, and the warning
  ``mat.directive`` says what to write in its place. A comma or a bracket inside a
  MATLAB text or inside the brackets of a value does not split an argument:
  ``f(delimiter=",", x={1,2})`` has two. See :ref:`describing-an-object`.
* A signature never comes from the help text. In 0.x a first help line such as
  ``f(x, y)`` or ``f(x) -> r`` was the signature and was left out of the help.
  Now the ``function`` line gives the signature, and the help text is shown
  whole. ``autodoc_docstring_signature`` has no effect. Write the signature in
  the directive to show another one: ``.. mat:autofunction:: r = f(x, y)``.
* A property and a method file of one name, ``/@Tank/Tank.m`` with ``level`` and
  ``/@Tank/level.m``, are both documented. ``:mat:attr:`Tank.level``` and
  ``:mat:const:`Tank.level``` link the property and every other role the method;
  the warning
  ``mat.property_and_method`` gives the path of each. A property and a method of
  one name that a class has by inheritance are both shown too, without a warning.
  See :ref:`property-and-method-file`.
* ``mat:autoclass`` with ``:members:`` ends with the section "Inherited Members":
  one line for each superclass of the project, with a link to each member that the
  class inherits from it. ``:inherited-members:`` for one class, or
  :confval:`matlab_inherited_members` for all, describes them with their help text
  instead. A name such as ``Boiler.drain`` finds an inherited member, in a role, in
  a directive and in "See also". See :ref:`inherited-members`.
* An ``html`` or ``dirhtml`` build writes ``mat/``, ``404.html`` and
  ``_static/mat_urls.js`` into the output folder, and the ``mat`` items of
  ``objects.inv`` and the "¶" links of objects lead to ``mat/``. A file of
  the project at one of these paths stops the build, but for a
  ``404.html``, which stays. Set ``matlab_stable_urls = False`` to write
  none.
* In ``objects.inv`` an object has its MATLAB name only when the name finds it on
  the search path, so another project that links ``scale`` gets the file that
  MATLAB runs. A shadowed, off-path or private file has its path reference. A
  property and a method of one name both have the name when a page describes
  both, and a role of another project finds the one that it finds in this
  project.

New settings, described in :doc:`reference/configuration`:

* :confval:`matlab_src_code_project_root`,
  :confval:`matlab_src_search_path`, :confval:`matlab_src_off_path_folders`,
  :confval:`matlab_src_search_path_changes`,
  :confval:`matlab_src_exclude_patterns`,
  :confval:`matlab_src_sidecar_suffixes`, :confval:`matlab_version`,
  :confval:`matlab_add_namespace_names`, :confval:`matlab_inherited_members`,
  :confval:`matlab_external_names`,
  :confval:`matlab_warn_shadowed` and :confval:`matlab_stable_urls`.
* The settings of the API check: :confval:`matlab_api_check_rules`,
  :confval:`matlab_api_check_ignore_patterns`,
  :confval:`matlab_api_check_files`,
  :confval:`matlab_api_check_files_from`,
  :confval:`matlab_api_check_ignore_unmatched` and
  :confval:`matlab_api_check_section_labels`. Only the builder
  ``matlab-api-check`` uses them; another build warns once about a wrong
  value and goes on.

* The settings of ``scmd apidoc``:
  :confval:`matlab_apidoc_output_dir`, :confval:`matlab_apidoc_separate`,
  :confval:`matlab_apidoc_maxdepth`, :confval:`matlab_apidoc_tocfile`,
  :confval:`matlab_apidoc_templatedir`, :confval:`matlab_apidoc_remove_old`,
  :confval:`matlab_apidoc_group`, :confval:`matlab_apidoc_page_size` and
  :confval:`matlab_apidoc_private`. A build already checks them: a wrong value
  is one ``mat.config`` warning, except where Sphinx itself warns about the
  type (a ``str`` where a ``bool`` is expected), and only a
  ``matlab_apidoc_output_dir`` that is not a ``str`` or ``None`` stops an HTML
  build. With the value set, an HTML build removes the HTML of an API page
  whose source is gone.

New builder:

* ``matlab-api-check`` checks the help text of every public object and the
  sidecar docs, writes ``api-check.txt`` and ``api-check.json``, logs each
  finding and exits with status 1 when the check fails, for CI. A file that
  cannot be read or parsed, such as a damaged app, fails the check, and so
  does a folder that cannot be read; the log has an error for each, and an
  ignore pattern lets such a file pass.
  Each finding of ``api-check.json`` names its ``object_type``. See
  :doc:`user-guide/api-check`.

New commands:

* ``scmd``, installed also as ``sphinxcontrib-matlabdomain`` and run with
  ``python -m sphinxcontrib.matlab.cli``, with the command ``scmd apidoc``.
  It writes the API pages of a project from the settings of ``conf.py``,
  removes the pages it wrote earlier for files that are gone, and leaves every
  other file alone. The pages are nested: each lists the namespaces or folders
  below it, and the root page the top ones. A namespace or folder with more
  than :confval:`matlab_apidoc_page_size` items gets an overview page, which
  lists its ranged pages (``geom-1``, ``geom-2``). The directives have MATLAB
  names, and paths only for the files that a name does not find. See
  :doc:`user-guide/apidoc`, also for a template that was written for a
  development version of 1.0 and uses ``page`` or ``pages``.
* ``scmd apidoc`` and ``scmd unlisted-folders`` take the two folders of
  ``sphinx-build``, in its form: the :term:`Sphinx source directory`, where
  the relative paths of the ``matlab_*`` settings start, as a required
  argument, and the
  :term:`configuration directory`, where ``conf.py`` is, with
  ``--conf-dir``, which defaults to the first. A line of a development
  version of 1.0, such as ``scmd apidoc --conf-dir docs`` in a ``Makefile``
  that ``scmd quickstart`` wrote, ends with a usage error and writes no page;
  give the folder as the argument instead: ``scmd apidoc docs``.
* ``scmd quickstart`` sets up the docs of a project that has none: it asks
  one question for each choice, writes the docs folder, with a ``.gitignore``
  and a ``.gitattributes`` of its own, and the first API pages, adds the docs
  dependencies, and reports what it found, among it the names whose file
  depends on the order of the search path. Outside the docs folder it changes
  only ``pyproject.toml``, through ``uv add``, and an answers file that you
  save, after asking before it writes over one. The build commands it prints
  for Windows run in ``cmd.exe`` and PowerShell. Its ``make livehtml`` runs
  ``sphinx-autobuild -M html`` and does not write the API pages: run ``make
  apidoc`` first when they must change (:ref:`rebuilding-as-you-edit`). The
  ``make livehtml`` of a development version of 1.0 ran ``scmd apidoc``
  before each build; the docs dependencies now ask for
  ``sphinx-autobuild`` 2024.9.19 or later, the first that serves the HTML of
  ``-M html``. See :doc:`user-guide/quickstart`.
* ``scmd skills`` lists the agent skills that ship with the package and
  copies them into a project, for GitHub Copilot, Claude or Codex. The skill
  ``setting-up-a-project`` tells an agent how to set up the docs of a project
  with ``scmd quickstart``. See :doc:`user-guide/skills`.
* ``scmd unlisted-folders`` prints the folders of MATLAB code that are in
  neither :confval:`matlab_src_search_path` nor
  :confval:`matlab_src_off_path_folders`, as lines to paste into one of them,
  and exits with 1 when there are any, or when a folder cannot be read, for a
  check in CI. A folder of sidecar docs only is printed when
  :confval:`matlab_src_sidecar_suffixes` has their suffix. See
  :doc:`user-guide/unlisted-folders`.

New pages of the docs:

* :doc:`user-guide/large-projects`: why the HTML build of a project with
  thousands of files gets slow, and which settings and themes keep it fast,
  with times measured on two large projects.
* :doc:`user-guide/publishing`: the site on GitHub Pages with ``ghp-import``,
  and on Read the Docs.
* :doc:`developer-guide/roadmap`: what may come after 1.0.
* :doc:`getting-started/installation`: the requirements and what gets
  installed.
* :doc:`getting-started/sphinx-primer`: from an empty terminal to a first site,
  for a MATLAB user who has never used Sphinx.
* :doc:`reference/glossary`: the words of Sphinx and of the extension that
  these docs use.
* :doc:`user-guide/projects-and-versions`: several projects, links and a
  search between them, sphinx-multiproject, and several versions with
  sphinx-multiversion, with what works on Sphinx 8 and 9.
* :doc:`user-guide/faq`: ``docs/docs`` that does not exist, a wrong setting
  that looks like a crash, and a second build without warnings.
* "Making a release" in ``DEVELOPMENT.rst``: the steps of a release, a
  release candidate first.

Fixed:

* Fixed `Issue 149`_. ``scmd apidoc`` writes a page for every folder and
  namespace below the project root.
* Fixed `Issue 264`_. ``setup()`` returns the version of the package.
* Fixed `Issue 339`_. No Sphinx 11 deprecation warning; the extension does
  not use ``self.env.app``.
* Fixed `Issue 243`_ again. A function's short name links to the function
  when a folder has the same name.
* Fixed `Issue 269`_. A comment block above the ``function`` line is the
  help text.
* Fixed `Issue 271`_. Files that :confval:`matlab_src_exclude_patterns`
  leaves out are not indexed and not documented.
* Fixed `Issue 336`_. A ``%{ ... %}`` block comment after an entry of an
  ``arguments`` block parses, and the function is documented.
* Fixed `Issue 337`_. Files below a folder whose name starts with ``_`` are
  indexed and documented.
* Fixed `Issue 44`_. A method in its own file of a class folder has the
  attributes of its signature in the ``classdef`` file.
* Fixed `Issue 53`_. Events are documented: the section "Event Summary",
  ``mat:autoevent``, ``mat:event`` and ``:mat:event:``.
* Fixed `Issue 54`_. Enumeration members are documented, with their help:
  the section "Enumeration Values".
* Fixed `Issue 180`_. ``mat:autoclass`` lists the members that a class inherits
  from the classes of the project, and ``:inherited-members:`` describes them.
  Thanks to `PR 346`_, which proposed it.
* Fixed `Issue 184`_. A member's name alone links from the help text of its
  class.
* Fixed `Issue 222`_. An abstract method, declared without a body in a
  ``methods (Abstract)`` block, is documented and flagged ``abstract``.
* Fixed `Issue 246`_. A role links to the object, not to a section of the
  same name.
* Fixed `Issue 247`_. ``mat:autoclass`` of a class folder after
  ``mat:currentfolder`` builds.
* Fixed `Issue 273`_. Every line of a class's help text is rendered, fields
  included.
* Fixed `Issue 274`_ (and `PR 248`_). ``:members:`` documents the static
  method of a class in a namespace.
* Fixed `Issue 275`_. A method with a nested function is documented.
* Fixed `Issue 276`_. A block comment before a method and a local function
  no longer hang the build.
* Fixed `Issue 280`_. An unknown class attribute gives no warning.
* Fixed `Issue 281`_. Attributes with text and cell values, such as
  ``ParameterCombination="sequential"``, parse.
* Fixed `Issue 299`_. A private method in its own file is left out unless
  ``:private-members:`` is given.
* Fixed `Issue 335`_. A namespaced validator of a property, ``{a.b.v}``,
  parses. Thanks to `PR 347`_, which proposed it.

.. _Issue 149: https://github.com/sphinx-contrib/matlabdomain/issues/149
.. _Issue 264: https://github.com/sphinx-contrib/matlabdomain/issues/264
.. _Issue 339: https://github.com/sphinx-contrib/matlabdomain/issues/339
.. _Issue 269: https://github.com/sphinx-contrib/matlabdomain/issues/269
.. _Issue 271: https://github.com/sphinx-contrib/matlabdomain/issues/271
.. _Issue 336: https://github.com/sphinx-contrib/matlabdomain/issues/336
.. _Issue 337: https://github.com/sphinx-contrib/matlabdomain/issues/337
.. _Issue 53: https://github.com/sphinx-contrib/matlabdomain/issues/53
.. _Issue 54: https://github.com/sphinx-contrib/matlabdomain/issues/54
.. _Issue 180: https://github.com/sphinx-contrib/matlabdomain/issues/180
.. _Issue 184: https://github.com/sphinx-contrib/matlabdomain/issues/184
.. _Issue 222: https://github.com/sphinx-contrib/matlabdomain/issues/222
.. _Issue 246: https://github.com/sphinx-contrib/matlabdomain/issues/246
.. _Issue 247: https://github.com/sphinx-contrib/matlabdomain/issues/247
.. _Issue 273: https://github.com/sphinx-contrib/matlabdomain/issues/273
.. _Issue 274: https://github.com/sphinx-contrib/matlabdomain/issues/274
.. _Issue 275: https://github.com/sphinx-contrib/matlabdomain/issues/275
.. _Issue 276: https://github.com/sphinx-contrib/matlabdomain/issues/276
.. _Issue 280: https://github.com/sphinx-contrib/matlabdomain/issues/280
.. _Issue 281: https://github.com/sphinx-contrib/matlabdomain/issues/281
.. _Issue 299: https://github.com/sphinx-contrib/matlabdomain/issues/299
.. _Issue 335: https://github.com/sphinx-contrib/matlabdomain/issues/335
.. _PR 248: https://github.com/sphinx-contrib/matlabdomain/pull/248
.. _PR 346: https://github.com/sphinx-contrib/matlabdomain/pull/346
.. _PR 347: https://github.com/sphinx-contrib/matlabdomain/pull/347

.. _PR 232: https://github.com/sphinx-contrib/matlabdomain/pull/253

0.22.1 (2024-08-17)
-------------------

* Fixed `Issue 262`_. The API for
  ``sphinx.environment.BuildEnvironment.doc2path`` was changed to return a
  path-like object in Sphinx 8.0.2.

.. _Issue 262: https://github.com/sphinx-contrib/matlabdomain/issues/243


0.22.0 (2024-07-17)
-------------------

* Fixed `Issue 249`_. Parsing of multiline property default values.
* Fixed `Issue 252`_. Added missing class and method attributes.
* Fixed `Issue 243`_. Fixed issue with autolinking when the *short name* matches
  a module name.
* Fixed `Issue 250`_. Removed unused and undocumented
  ``MatInstanceAttributeDocumentor``, which hindered *Napoleon* to apply styling
  to inline on property comments.
* Added new configuration: ``matlab_show_property_specs``. When set to ``True``
  it will print the property specification for class properties.

  * Example

    .. image:: ./render_property_specs_0.22.0.png
      :alt: Rendering property specs in 0.22.0

.. _Issue 243: https://github.com/sphinx-contrib/matlabdomain/issues/243
.. _Issue 249: https://github.com/sphinx-contrib/matlabdomain/issues/249
.. _Issue 250: https://github.com/sphinx-contrib/matlabdomain/issues/250
.. _Issue 252: https://github.com/sphinx-contrib/matlabdomain/issues/252


0.21.5 (2024-02-10)
-------------------

* Fixed `Issue 240`_, where links in literal blocks where not detected
  correctly.

.. _Issue 240: https://github.com/sphinx-contrib/matlabdomain/issues/240


0.21.4 (2024-01-04)
-------------------

* Fixed issue with warning if there is a mismatch between filename and
  classname, if the classname is a reserved word (like arguments).
* Fixed a problem with `PR 230`_ introduced in solving `Issue 204`_: when more
  than one (sub)directory in the project had the same name, a dict was added to
  ``entities_table`` that broke autolinking (see also `Issue 235`_).

.. _PR 230: https://github.com/sphinx-contrib/matlabdomain/pull/230
.. _Issue 235: https://github.com/sphinx-contrib/matlabdomain/issues/235


0.21.3 (2024-01-02)
-------------------

* Fix issue with parsing of MATLAB files, where keywords were used in ``struct``
  fieldnames. E.g. ``a = pkg.arguments``. These were mistaken as ``keyword``
  tokens and could result in warnings with ``Check if valid MATLAB code.``.
* Bump copyright to 2024.


0.21.2 (2023-12-17)
-------------------

* Interpret ``matlab_src_dir`` relative to the Sphinx source directory to be
  compatible with `sphinx-multiversion`_.

.. _sphinx-multiversion: https://pypi.org/project/sphinx-multiversion/


0.21.1 (2023-12-16)
-------------------

* Fixed `Issue 204`_, that caused an ``AttributeError`` to be thrown if a module
  was named the same as the short name for a class.

.. _Issue 204: https://github.com/sphinx-contrib/matlabdomain/issues/204


0.21.0 (2023-12-16)
-------------------

* Allow ``matlab_src_dir`` to be a relative path of the ``conf.py`` file. See
  `PR 224`_ and `PR 225`_.
* Fixed `Issue 220`_. Parsing of property docstring could throw warning if there
  were blank lines between comments.
* Fixed `Issue 221`_. Using builtin's in class folder definition for methods
  defined in other files, threw a parsing warning.
* Fixed `Issue 225`_. Empty ``@classfolder`` would throw an assertion error.

.. _Issue 220: https://github.com/sphinx-contrib/matlabdomain/issues/220
.. _Issue 221: https://github.com/sphinx-contrib/matlabdomain/issues/221
.. _Issue 225: https://github.com/sphinx-contrib/matlabdomain/issues/225
.. _PR 224: https://github.com/sphinx-contrib/matlabdomain/pull/224
.. _PR 225: https://github.com/sphinx-contrib/matlabdomain/pull/225


0.20.2 (2023-09-15)
-------------------

* Fixed `Issue 214`_ again. Any folder below a ``@classfolder`` must be ignored.


0.20.1 (2023-09-14)
-------------------

* Fixed `Issue 214`_. After fixing `Issue 56`_, we introduced a bug parsing
  ``private`` folders incorrectly.

.. _Issue 214: https://github.com/sphinx-contrib/matlabdomain/issues/214


0.20.0 (2023-09-13)
-------------------

* Fixed `Issue 188`_ and `Issue 189`_, which caused the extension to crash if
  the documentation contained ``:exclude-members:``.
* Added a new configuration: ``matlab_auto_links``. It will automatically
  convert the names of known entities (e.g. classes, functions, properties,
  methods) to links! This means that we can write class documentation as `MATLAB
  Class Help`_ suggests. Including property and methods lists in the class
  docstring.
* Fixed `Issue 56`_. `MATLAB Folder Class definitions`_, i.e. prefixed with
  ``@``, are now treated as normal classes. All methods defined in the class
  definition and in files in the ``@``-folder are available. Further, it can
  referenced by a shortened name. Before you had to explicitly write out the
  "module", class and methods. Now you can just write the class name. Only
  caveat is that `Issue 44`_ still applies.

.. _Issue 44: https://github.com/sphinx-contrib/matlabdomain/issues/44
.. _Issue 56: https://github.com/sphinx-contrib/matlabdomain/issues/56
.. _Issue 188: https://github.com/sphinx-contrib/matlabdomain/issues/188
.. _Issue 189: https://github.com/sphinx-contrib/matlabdomain/issues/189
.. _MATLAB Class Help:  https://mathworks.com/help/matlab/matlab_prog/create-help-for-classes.html
.. _MATLAB Folder Class definitions: https://mathworks.com/help/matlab/matlab_oop/organizing-classes-in-folders.html


0.19.1 (2023-05-17)
-------------------

* Fix parsing of classes with trailing ``;`` after ``end``
* Fix bug if extension is included, but ``matlab_src_dir`` is not set.


0.19.0 (2023-05-16)
-------------------

* Added new configuration: ``matlab_short_links``. Finally, we are getting
  closer to render documentation closer to how MathWorks does it. The parsing of
  MATLAB functions, clasess, etc. was rewritten. We now parse all MATLAB files
  in ``matlab_src_dir``. Further, you can now generate docs for files in the
  root folder (something that only worked for packages before).
* We also updated the class rendering to be closer to that of MathWorks. Instead
  of putting both properties and methods together, they are now grouped by:
  *Constructor Summary*, *Property Summary* and *Method Summary*. Below is an
  example of how the ``ClassBar`` from
  ``tests/roots/test_autodoc/target/+package/ClassBar.m`` was rendered before
  and after.

  Before

    .. image:: ./render_classes_0.18.0.png
      :alt: Rendering of default ``ClassBar.m`` in 0.18.0

  After

    .. image:: ./render_classes_0.19.0.png
      :alt: Rendering of default ``ClassBar.m`` in 0.19.0


0.18.0 (2023-04-14)
-------------------

* Improved rendering of class property default values when
  ``matlab_show_property_default_value = True``. Multiline default values are
  now truncated to one line. Excessive spacing is removed and values are just
  shown verbatim as they were parsed instead of in string.

  * Before

    .. image:: ./render_default_values_0.17.1.png
      :alt: Rendering default property values in 0.17.1

  * After

    .. image:: ./render_default_values_0.18.0.png
      :alt: Rendering default property values in 0.18.0


0.17.1 (2023-04-12)
-------------------

* Fix issue with incorrect parsing of baseclasses with trailing comments.
  Reported in `Issue 172 <https://github.com/sphinx-contrib/matlabdomain/issues/172>`_.


0.17.0 (2023-03-24)
-------------------

* Replace ``directive.warn`` (deprecated) with ``logger.warning``. Reported in
  `Issue 166 <https://github.com/sphinx-contrib/matlabdomain/issues/166>`_.
* Fix property validation parsing reported in
  `Issue 167 <https://github.com/sphinx-contrib/matlabdomain/issues/167>`_.
* Updated Author to Jørgen Cederberg as agreed in
  `Issue 164 <https://github.com/sphinx-contrib/matlabdomain/issues/164>`_.


0.16.0 (2023-03-15)
-------------------

* Add new option, ``matlab_show_property_default_value``. Default is now to not
  show property values. If a property value is ``None``, is not shown anymore.


0.15.2 (2023-03-14)
-------------------

* Fix issue with not parsing property docstrings correctly with Pygments 2.13.
  `Issue 152 <https://github.com/sphinx-contrib/matlabdomain/issues/152>`_.


0.15.1 (2023-02-06)
-------------------

* Fix being unable to document methods with name ``get``.
  `Issue 151 <https://github.com/sphinx-contrib/matlabdomain/issues/151>`_.


0.15.0 (2023-01-02)
-------------------

* Pygments >= 2.14.0 is now supported. Pygments tokenization changed to return
  ``Token.Text.WhiteSpace`` for newline characters. This resulted in a infinite
  loop when parsing MATLAB files.


0.14.1 (2022-09-02)
-------------------

* Fix parsing of overloaded class parameters with validation functions.
  `Issue 145 <https://github.com/sphinx-contrib/matlabdomain/issues/145>`_.
* Fix link in readme file.


0.14.0 (2022-06-01)
-------------------

* Sphinx >= 5.0.0 is now supported. Fixed errors due to `deprecated Sphinx API`_.
* Fixed `<https://github.com/sphinx-contrib/matlabdomain/issues/134>`_.
  JupyterBook complains if a domain doesn't support resolve_any_ref_.

.. _`resolve_any_ref`: https://www.sphinx-doc.org/en/master/extdev/domainapi.html?highlight=resolve_any_xref#sphinx.domains.Domain.resolve_any_xref


0.13.0 (2022-02-13)
-------------------

* Explicit set ``parallel_read_safe`` to ``False`` to avoid error in parallel
  builds.
* Fixed `Issue 125 <https://github.com/sphinx-contrib/matlabdomain/issues/125>`_.
  Finally, we are able to support *long* docstrings for properties. It works as
  the same as MATLAB. Comment lines above a ``property`` are now treated as
  docstrings.


0.12.0 (2021-06-12)
-------------------

* Only Sphinx >= 4.0.0 is now supported.
* Only Python >= 3.6 is supported.
* Fixed numerous warnings due to `deprecated Sphinx API`_.

  * Use ``sphinx.ext.autodoc.directive.DocumenterBridge.record_dependencies``
    instead of ``sphinx.ext.autodoc.directive.DocumenterBridge.filename_set``.
  * Use ``str.rpartition()`` instead of ``sphinx.util.rpartition()``
  * Remove use of ``sphinx.util.force_decode()``.
  * Use ``inspect.getmembers()`` instead of ``sphinx.util.inspect.safe_getmembers()``.
  * Remove use of encoding argument in ``autodoc.Documenter.get_doc()``.
* Fixed `Issue 101 <https://github.com/sphinx-contrib/matlabdomain/issues/101>`_.
* CI now tests on Python 3.6, 3.7, 3.8 and 3.9.


0.11.8 (2021-05-12)
-------------------

*  Limit to Sphinx < 4.0.0, due to too many breaking changes.
*  Last version to support Python 2.7


0.11.7 (2021-02-24)
-------------------

* Fixed `Issue 117 <https://github.com/sphinx-contrib/matlabdomain/issues/117>`_.
  Parsing errors due to ``"..."``.  Fix ``MatObject::_remove_line_continuations``
  to take MATLAB strings into account.


0.11.6 (2021-02-23)
-------------------

* Fixed `Issue 116 <https://github.com/sphinx-contrib/matlabdomain/issues/116>`_.
  Failure on parfor statements in class methods. Fix ``MatFunction`` class to
  also take ``parfor`` into account when counting ``end``.


0.11.5 (2021-01-05)
-------------------

* Fixed `Issue 114 <https://github.com/sphinx-contrib/matlabdomain/issues/114>`_.
  NoneType AttributeError in import_object. It was caused by a bug when parsing
  method names with trailing spaces.


0.11.4 (2020-11-30)
-------------------

* Remove import of ``six``.


0.11.3 (2020-10-10)
-------------------

* Fixed `Issue 108 <https://github.com/sphinx-contrib/matlabdomain/issues/108>`_.
  Quote is not recognized as transpose after a closing curly brace.

* Fixed `Issue 109 <https://github.com/sphinx-contrib/matlabdomain/issues/109>`_.
  Sphinx 3.1.1 changed API causing tests to fail.

* Fixed `Issue 111 <https://github.com/sphinx-contrib/matlabdomain/issues/111>`_.
  fnable Function Arguments Support.



0.11.2 (2020-05-18)
-------------------

* Fixed `Issue 103 <https://github.com/sphinx-contrib/matlabdomain/issues/103>`_.
  If a double quoted string was followed by a single quoted string, the lexer
  would produce incorrect token, causing the a parser warning. Fixed by merging
  parts from pygments.


0.11.1 (2020-01-07)
-------------------

* Fixed bug when Python and MATLAB sources are in the same base folder. Reported
  by Alec Weiss. Historically we stored parsed MATLAB objects in
  ``sys.modules``. However, this conflicts with Python modules.


0.11.0 (2019-10-29)
-------------------

* Fixed `Issue 93 <https://github.com/sphinx-contrib/matlabdomain/issues/93>`_.
  If a package class inherited from another package class, the link to the base
  class was incorrect. This is fixed now.
* Merged `PR #96 <https://github.com/sphinx-contrib/matlabdomain/pull/96>`_,
  which adds the option ``matlab_keep_package_prefix``. Setting this option,
  strips the ``+`` from package names. This gives far better rendering of
  documentation, as now closer resembles the actual usage for the end user.
* Merged `PR #97 <https://github.com/sphinx-contrib/matlabdomain/pull/97>`_,
  which adds support for documenting MATLAB application files with a new
  directive ``application``. They are referenced with ``app``


0.10.0 (2019-10-23)
-------------------

* Fixed `Issue 63 <https://github.com/sphinx-contrib/matlabdomain/issues/63>`_.
  Finally, documents can have Python and MATLAB sources auto-documented
  together. Before, the MATLAB autodoc directives shadowed the Python
  directives, making it impossible for them to co-exist. The MATLAB modules now
  have their own module index generated.


0.9.0 (2019-05-29)
------------------

* Merge `PR #92 <https://github.com/sphinx-contrib/matlabdomain/pull/92>`_
  Fix autodoc parsing error when source matlab file is not encoded as UTF-8.
  This adds the option ``matlab_src_encoding``, where one can define a different
  source file encoding. Default is to use utf-8, where unknown characters are
  replaced with �. This fixes a long time issue with the parser failing with
  non utf-8 files.


0.8.0 (2019-05-11)
------------------

* Fixed `Issue 91 <https://github.com/sphinx-contrib/matlabdomain/issues/91>`_.
  Static methods in folder based classes.
* Replaced Pygments MATLAB lexer with own. Removes issues with functions being
  incorrectly parsed, handles double quoted string correctly.


0.7.1 (2019-04-03)
------------------

* Fixed `Issue 90 <https://github.com/sphinx-contrib/matlabdomain/issues/90>`_.
  Wrong function name parsed when method escapes first argument with ~.


0.7.0 (2019-03-29)
------------------
* Support for Sphinx >=2.0.0. Fixes
  `Issue 89 <https://github.com/sphinx-contrib/matlabdomain/issues/84>`_.


0.6.0 (2019-03-29)
------------------
* Limit to Sphinx <2.0.0 as a temporary fix, until support for Sphinx 2.0.0 is fixed.


0.5.0 (2019-02-02)
------------------

* Fixed `Issue 84 <https://github.com/sphinx-contrib/matlabdomain/issues/84>`_.
  Undocumented members are always included regardless of :undoc-members:.
* Fixed `Issue 85 <https://github.com/sphinx-contrib/matlabdomain/issues/65>`_.
  Matlab parsing "seems" to hang if code contains a bunch of "%" consecutively.
  Thanks to GulyasGergelyR for reporting and providing a much better solution.
* Fixed `Issue 86 <https://github.com/sphinx-contrib/matlabdomain/issues/86>`_.
  Handles the ``DeprecationWarning: formatargspec is deprecated since Python
  3.5. Use signature and the Signature object directly.``
* Fixed `Issue 87 <https://github.com/sphinx-contrib/matlabdomain/issues/87>`_.
  Strings in double quotes are not parsed correctly by pygments.
* Closed `Issue 82 <https://github.com/sphinx-contrib/matlabdomain/issues/82>`_.
  Instead of renaming getter and setter functions to ``get_whatever``, they are
  not documented anymore. This is in line with MATLAB documentation
  https://se.mathworks.com/help/matlab/matlab_oop/property-access-methods.html,
  as these functions cannot be called directly.


0.4.0 (2018-10-05)
------------------

* Fixed `Issue 69 <https://github.com/sphinx-contrib/matlabdomain/issues/69>`_.
  Autodoc for script header. Thanks to Hugo Leblanc for this contribution.


0.3.5 (2018-09-28)
------------------

* Fixed `Issue 79 <https://github.com/sphinx-contrib/matlabdomain/issues/79>`_.
  Enumerations and events cause premature end of m-file parsing.


0.3.4 (2018-09-13)
------------------

* Adapt to Sphinx 1.8.


0.3.3 (2018-07-13)
------------------

* Fixed bug where a line continuation (...) in a string could cause the parser
  to fail.

* Fixed bug introduced in 0.3.2. The word 'function' was also replaced in
  docstrings.


0.3.2 (2018-07-12)
------------------

* Fixed bug where a MATLAB class method containing a variable starting with
  'function' would cause the parser to fail.


0.3.1 (2018-07-12)
------------------

* Fixed bug where a MATLAB script with only comments would cause an error.


0.3.0 (2018-04-10)
------------------

* Fixed `Issue 66 <https://github.com/sphinx-contrib/matlabdomain/issues/66>`_.
  Sphinx 1.7 broke autodoc :members: functionality.
* Changed the requirement to Sphinx >= 1.7.2!


0.2.17 (2018-04-09)
-------------------

* Fixed `Issue 66 <https://github.com/sphinx-contrib/matlabdomain/issues/66>`_.
  Sphinx 1.7 broke autodoc :members: functionality.
* In this release Sphinx is locked to versions below 1.7, the next release will
  require Sphinx > 1.7.
* Added tests of autodoc capabilities.


0.2.16 (2018-03-05)
-------------------

* Fixed `Issue 13 <https://github.com/sphinx-contrib/matlabdomain/issues/13>`_.
  crashes if filename and classname are different.
* Fixed `Issue 19 <https://github.com/sphinx-contrib/matlabdomain/issues/19>`_.
  crashes if classdef docstring is not indented
* Fixed `Issue #41 <https://github.com/sphinx-contrib/matlabdomain/issues/41>`_.
  Problem with non ascii characters.


0.2.15 (2018-02-25)
-------------------

* Fixed `Issue #30 <https://github.com/sphinx-contrib/matlabdomain/issues/30>`_.
  Some definition of attributes for the "properties" or "methods" blocks causes
  Sphinx to crash.
* Fixed `Issue #57 <https://github.com/sphinx-contrib/matlabdomain/issues/57>`_.
  Parser fails while parsing new syntax extensions for the class properties.


0.2.14 (2018-02-23)
-------------------

* Merge `PR #60 <https://github.com/sphinx-contrib/matlabdomain/pull/60>`_
  Dependency fix for Sphinx 1.7.
* Added cleobis to as contributor


0.2.13 (2018-01-12)
-------------------

* Fix bug when parsing a function without output and no parentheses.
* Better error messages during parsing of functions.


0.2.12 (2018-01-10)
-------------------

* Fixed `Issue #27 <https://github.com/sphinx-contrib/matlabdomain/issues/27>`_.
  An "events" block in a class causes Sphinx to hang.
* Fixed `Issue #52 <https://github.com/sphinx-contrib/matlabdomain/issues/52>`_.
  An "enumeration" block in a class causes Sphinx to hang
* Merge `PR #51 <https://github.com/sphinx-contrib/matlabdomain/pull/51>`_
  better exception, when input args contains "..."
* Added Christoph Boeddeker as author.


0.2.11 (2017-11-28)
-------------------

* Fixed `Issue #42 <https://github.com/sphinx-contrib/matlabdomain/issues/42>`_.
  Comment strings after a function docstring are not included in the docstring
  anymore.
* Fixed `Issue #50 <https://github.com/sphinx-contrib/matlabdomain/issues/50>`_.
  Added Lukas Drude as author.


0.2.10 (2017-11-27)
-------------------

* Add Jørgen Cederberg as maintainer.
* Change bitbucket links to github ditto.


0.2.9 (2017-11-23)
------------------

Development migrated to https://github.com/sphinx-contrib/matlabdomain

* Merge `PR #1 <https://github.com/sphinx-contrib/matlabdomain/pull/1>`_


0.2.8 (2016-12-15)
------------------

* merge PR #2 nested functions


0.2.6 (2014-11-10)
------------------

* fix issues #30


0.2.5 (2014-10-02)
------------------

* fix issues #21
* changeset 8f18a8f adds [+@]? to regular expression for matlab signatures
* add Octave to sphinx-contrib README and link to sphinxcontrib-matlabdomain on
  PyPI
* update and include CHANGES in README so they're in PyPI documentation


0.2.4 (2014-02-21)
------------------

* fix issues #17, #18
* vastly simplify regex used to remove ellipsis from function signatures
* save parsed mat_types in modules that are saved in sys.modules, and
  retrieve them instead of re-parsing mfiles every time!


0.2.3 (2014-02-20)
------------------

* fix critical bug in class properties, arrays and expressions with ellipsis
  were incorrectly handled


0.2.2 (2014-01-26)
------------------

* fix ellipsis in function in output arg
* fix bases getter method had no default, so crashing build
* add catchall warning if getter fails and no default in MatObject.getter()
* fix local path used to index sys.module, instead of full path, oops!
* fix left-strip dot if in basedir, root_mod is '', so join yields ".test_data"


0.2.1 (2014-01-24)
------------------

* allow property defaults to span multiple lines, even w/o ellipsis, and ignore
  ellipsis comments
* correct Pygments ellipsis not allowed in function signature error
* allow builtin names to be used as property names
* fix keyword-end counter bugs, add group incrementer counter, incl curly-braces
* fix module has no docstring attr bug in MatModuleAnalyzer
* allow empty property block
* allow no function return or empty input args


0.2 (2014-01-23)
----------------

* add autodoc capabilities for MATLAB domain


0.1 (2013-04-25)
----------------

* create a Sphinx domain for MATLAB
* override standard domain to remove py modules index

.. _`deprecated Sphinx API`: https://www.sphinx-doc.org/en/master/extdev/deprecated.html
