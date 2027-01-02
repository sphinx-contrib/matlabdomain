Writing the API pages: ``scmd apidoc``
======================================

``scmd apidoc`` writes the API pages of a project: a reST page for each
namespace or folder, whose auto directives document the files, and a root page
from which a reader walks down to them. It writes the pages from templates, takes away the pages it
wrote earlier for files that are gone, and leaves every other file alone.

.. code-block:: console

   $ scmd apidoc docs
   Creating file /home/me/project/docs/api/global.rst.
   Creating file /home/me/project/docs/api/index.rst.
   Creating file /home/me/project/docs/api/geom.rst.
   3 pages: 3 created, 0 updated, 0 unchanged, 0 removed; 12 files indexed, 0 warnings, 0.02 s.

The command is installed with the package, under two names: ``scmd`` and
``sphinxcontrib-matlabdomain``. ``python -m sphinxcontrib.matlab.cli`` runs it
too. ``scmd -h`` and ``scmd -V`` show the help and the version.

Set it up
---------

The command takes the two folders that ``sphinx-build`` takes: the
:term:`Sphinx source directory`, ``docs`` above, where the pages are, and the
:term:`configuration directory`, where ``conf.py`` is. The second is the
first, unless ``--conf-dir`` names another one, as for ``sphinx-build``.

Every setting comes from that ``conf.py``; the command line sets nothing but
how one run behaves. Three settings are required:

.. code-block:: python

   matlab_src_code_project_root = "../src"
   matlab_src_search_path = ["/", "/tools/"]
   matlab_apidoc_output_dir = "api"

:confval:`matlab_src_code_project_root` names the MATLAB code,
:confval:`matlab_src_search_path` its folders (:doc:`search-path`), and
:confval:`matlab_apidoc_output_dir` the folder of the pages. The first and the
last are relative to the Sphinx source directory, as in a build, also when
``--conf-dir`` names another configuration directory. The other settings of the extension select the files
(:confval:`matlab_src_off_path_folders`,
:confval:`matlab_src_exclude_patterns`, :confval:`matlab_src_sidecar_suffixes`,
:confval:`matlab_src_fallback_encoding`, :confval:`matlab_version`), and
:confval:`matlab_apidoc_group`, :confval:`matlab_apidoc_separate`,
:confval:`matlab_apidoc_maxdepth`, :confval:`matlab_apidoc_tocfile`,
:confval:`matlab_apidoc_page_size` and :confval:`matlab_apidoc_private` shape
the pages. :doc:`../reference/configuration` lists them all.

Put the root page in a table of contents of your own, and build as usual:

.. code-block:: rst

   .. toctree::

      api/index

.. code-block:: console

   $ scmd apidoc docs
   $ sphinx-build --builder html --doctree-dir docs/_build/doctrees docs docs/_build/html

A build with a ``conf.py`` of its own for the same pages, such as
``sphinx-build --conf-dir ci/strict docs out`` with the stricter settings of
``ci/strict/conf.py``, has the command given the same two folders:

.. code-block:: console

   $ scmd apidoc docs --conf-dir ci/strict

The relative paths of the ``matlab_*`` settings of ``ci/strict/conf.py`` start
at ``docs`` for both, so the pages land where that build reads them. Sphinx's
own paths, such as ``html_static_path`` and ``templates_path``, start at
``ci/strict``, the :term:`configuration directory`.

The pages are reST files. Commit them, or write them in the build of your
pipeline, as you prefer: a second run on an unchanged project writes nothing.
:doc:`publishing` has the line that writes them on Read the Docs.
For a project with thousands of files, :doc:`large-projects` says which settings and
which theme keep the build fast.

The options of the command
--------------------------

.. code-block:: text

   scmd apidoc [-h] [-V] [-c CONFIGURATION_DIRECTORY] [-f] [-n] [-k] [-q]
               SPHINX_SOURCE_DIRECTORY

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Argument or option
     - Meaning
   * - ``SPHINX_SOURCE_DIRECTORY``
     - The Sphinx source directory, where the pages are; required, as for
       ``sphinx-build``. Run inside ``docs``, it is ``.``:
       ``scmd apidoc .``.
   * - ``-c CONFIGURATION_DIRECTORY``, ``--conf-dir CONFIGURATION_DIRECTORY``
     - The configuration directory, where ``conf.py`` is. The default is the
       Sphinx source directory.
   * - ``-f``, ``--force``
     - Also write over files that do not carry the marker line.
   * - ``-n``, ``--dry-run``
     - Write, rename and remove nothing; list what would change.
   * - ``-k``, ``--check``
     - A dry run that exits with 1 when a page would be created, written
       over, renamed or removed. Use it in a pipeline to see that the pages
       are current.
   * - ``-q``, ``--quiet``
     - Print nothing on stdout. Warnings and errors still go to stderr.
   * - ``-V``, ``--version``
     - Print ``scmd apidoc`` and the version.

No option can be shortened, and none sets a ``matlab_*`` value: nothing on the
command line wins over ``conf.py``.

What it writes
--------------

With ``matlab_apidoc_group = "namespace"``, the default, there is a page for
each namespace that has a file or a sidecar doc, however many ``+`` folders
the namespace is spread over, and a page titled Global for the files that are
in no namespace. The page of the namespace ``geom.shapes`` is ``geom.shapes.rst``,
and the page of the global namespace is ``global.rst``.

With ``"folder"`` there is a page for each folder that has a file or a sidecar
doc, in a folder of the same name below the output folder: ``+geom/index.rst``,
``tools/index.rst``. The page of the project root is ``root.rst``. A class
folder gets no page, and its files are on the page of the folder above. A
folder that holds a README is introduced by it.

A subfolder of a class folder starts afresh, as a MATLAB name does: with
``/tools/@Shape/helpers/`` on the search path, ``helpers/+ns/x10.m`` is
``ns.x10`` and is on the page of the namespace ``ns``, or of the folder
``+ns``, and ``helpers/@K/K.m`` is ``K`` and is on the Global page, or on that of
``helpers``.

A page lists its files in sections, by object type. A namespace page has
Functions, Classes, Scripts and Apps, in that order; a folder page has the
classes first: Classes, Functions, Scripts and Apps. A section sorts its files
by title, without case. The sidecar docs of a page come last, under "Sidecar
docs"; in folder grouping a folder's README is not among them, since it
introduces the page. Two page names that are equal, or differ
only by upper and lower case, would be one file on some systems; the command
writes the clashing character as ``~`` and two hex digits, and warns.

A directive names its file by the MATLAB name where the search path finds the
file by it: ``.. mat:autofunction:: geom.scale``. It has the path of a file that
another one shadows, of one in a folder off the path, and of one in a
``private`` folder: ``.. mat:autofunction:: /old/scale.m``. With
``matlab_apidoc_group = "folder"`` so has a file with a file of its name in the
``private`` folder beside it, since in that folder the name finds the private
file. With
:confval:`matlab_warn_shadowed` on, the name of a file that shadows another one
gives a ``mat.shadowed`` warning on its API page too, until one of the two is
renamed, excluded or off the search path. Do not set a current
folder in ``rst_prolog``: it holds on the API pages, where a name could then
find another file.

.. _how-the-api-pages-are-nested:

How the pages are nested
~~~~~~~~~~~~~~~~~~~~~~~~

The root page, ``index.rst`` unless :confval:`matlab_apidoc_tocfile` names
another, lists the global namespace or the root folder and the top namespaces
or folders. Each page lists the ones below it, under "Namespaces" or "Folders",
after its description and before its own files. For the namespaces ``geom``,
``geom.shapes``, ``io.csv`` and ``io.xml``, with no file directly in ``+io``:

.. code-block:: text

   API reference                index.rst
   ├── Global                   global.rst
   ├── namespace geom           geom.rst
   │   └── namespace geom.shapes    geom.shapes.rst
   └── namespace io             io.rst
       ├── namespace io.csv     io.csv.rst
       └── namespace io.xml     io.xml.rst

* A page is listed by the nearest namespace or folder above it that has a page.
* A namespace or folder with no file or sidecar doc of its own, such as ``io``,
  gets a page when two or more pages would stand below it. With one it gets
  none, and that page moves up: with ``io.csv`` alone, the root page lists it.
* A group with more than :confval:`matlab_apidoc_page_size` items gets an
  overview page and ranged pages. The overview page, ``geom.rst`` or
  ``+geom/index.rst``, has the description, the pages below it and, under
  "Pages", the list of the ranged pages. That of a folder also has its README.
  The ranged pages have the items and are numbered from 1: ``geom-1.rst``,
  titled "namespace geom (1-100)", ``geom-2.rst`` and so on. The page above
  lists only the overview page.
* The root page also links to the MATLAB Folder Index, which lists every
  folder and namespace that a page describes. The ``singlehtml`` builder and a
  build with ``html_domain_indices = False`` do not write that index, and the
  link leads nowhere; take it out with a root template of your own
  (:ref:`apidoc-templates`).

:confval:`matlab_apidoc_maxdepth` says how many levels of pages each toctree
shows. The toctrees have ``:titlesonly:``, so they show pages and not the
sections in them.

The name and the content of an API page can change when files come and go in the
project, and between releases of the package: a namespace grows and is split, or
a file moves to the next ranged page. To link to an object for good, from
another site or a mail, use its :doc:`stable address <stable-addresses>`.

``separate`` gives every file a page of its own as well, and the namespace and
folder pages, or their ranged pages, then list those pages in toctrees. Each folder page also lists
the sidecar docs of its folder, one page for each. Files below a ``private``
folder are left out unless :confval:`matlab_apidoc_private` is on, but for
those of a plain folder below it that :confval:`matlab_src_search_path` lists. A
:ref:`file MATLAB cannot call <files-matlab-cannot-call>` is on no page; document
it by its path on a page of your own.

Which files it writes over
--------------------------

Every page it writes starts with the line ``.. Generated by scmd apidoc.``,
the marker line, and is UTF-8 with LF line ends. The marker says that the
page is the command's:

* A file that carries the marker is written over, or removed when it is no
  longer a page. It is removed only when :confval:`matlab_apidoc_remove_old`
  is on, only below the output folder, and only when its name ends in
  ``.rst``. A folder whose name starts with ``.`` or ``_`` is not looked at,
  and neither is a folder that is a link.
* A file that does not carry the marker is never removed. If a page would
  take its place, the page is not written: the file is kept with a warning,
  and ``-f`` writes over it.
* A file whose name differs from a page's only by upper and lower case, and
  that carries the marker, is renamed to the page's name, a folder of the path
  with it. This matters on a system that does not tell the two apart.
* A page whose file is a link, or has a link (a symbolic link or a Windows
  junction) in a folder of its path below the output folder, is not written
  or renamed, not even with ``-f``, so that a run never writes outside the
  output folder. It is kept with a warning and counted as kept. The output
  folder itself may be a link.

A page whose text did not change is not written, so its time stamp stays and
a build reads it only when it did change. A page file whose line ends were
changed to CRLF (by a checkout that does so) counts as not changed: it is not
written again and keeps its CRLF. The command writes only below the
output folder.

What a run prints
-----------------

Each page that is created, written over, renamed or removed is a line on
stdout, with the absolute path, written with ``/`` on every system:
``Creating file``, ``Updating file``, ``Renaming`` and ``Removing file``, and
``Would create file`` and the three others with ``-n`` and ``-k``. A last line
counts the pages, the files it indexed, the warnings and the time. A page that
is kept without its marker line adds ``, 1 kept (-f overwrites)`` to it, a page
that is kept because it is behind a link ``, 1 kept (a link)``, and a folder or
file renamed ``, 1 renamed``. ``--dry-run`` and ``--check`` start
that line with ``Dry run:`` and ``Check:``.

Warnings go to stderr, as in a build, with the file and the line when they
have them, and ``suppress_warnings`` of ``conf.py`` hides the same
ones. They are the warnings of the build about the project
(:doc:`../reference/warnings`), the ``mat.config`` warning for a value only a
build uses, and the warnings of this command, of the type ``mat.apidoc``:

* ``<name> is defined by several files in <where>``: the one that the
  name finds, if any, is titled by the name, the others by their paths.
* ``no documentable files were found.``
* ``the output names of <names> in <folder> are equal or differ only by
  case``.
* ``<path> has no marker line; it is kept (-f overwrites it).``, and the same
  for a name that differs only by case.
* ``<path> is a link, or is below one in the output folder; it is kept, since
  a run writes only below the output folder.``
* ``<path> has <n> characters; Windows allows 259 unless long paths are
  enabled.``, only on Windows. The page is written.

A warning never changes the exit code.

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Exit code
     - When
   * - 0
     - The run completed, with or without warnings; ``--check`` found nothing
       to change.
   * - 1
     - ``--check`` found a page to change, or a page could not be written.
   * - 2
     - A bad command line, an error of ``conf.py`` or of a setting the
       command uses, or a template that cannot be rendered.

An error is one line on stderr, ``scmd apidoc: error: ...``. A page that cannot
be written gives ``cannot write <path> (<the reason>).``, with the path of the
page, also when another program holds it open and locked; the pages written
before it stay.

.. _apidoc-templates:

Templates
---------

The text of each page comes from a jinja2 template. There are five, and a
folder named by :confval:`matlab_apidoc_templatedir` replaces any of them by a
file of the same name; the others stay the defaults.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Template
     - Page
   * - ``namespace.rst.jinja``
     - A page of a namespace, in namespace grouping.
   * - ``folder.rst.jinja``
     - A page of a folder, in folder grouping.
   * - ``object.rst.jinja``
     - The page of one file, with ``separate``.
   * - ``sidecar.rst.jinja``
     - The page of one sidecar doc, in folder grouping.
   * - ``root.rst.jinja``
     - The root page.

The marker line is added to the text outside the template, so a template
never writes it. The variables of the templates are:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Template
     - Variables
   * - ``namespace.rst.jinja``
     - ``docname``, ``title``, ``namespace`` (the MATLAB name, ``None`` for
       the global namespace), ``kind`` (``"namespace"`` or ``"global"``),
       ``children``, ``parts``, ``part``, ``first``, ``last``, ``sections``,
       ``sidecars``, ``sidecar_section``, ``separate`` and ``maxdepth``.
   * - ``folder.rst.jinja``
     - ``docname``, ``title``, ``children``, ``parts``, ``part``, ``first``,
       ``last``, ``sections``, ``sidecars``, ``sidecar_section``, ``separate``
       and ``maxdepth``, and ``ref`` (the folder's path reference), ``kind``
       (``"root"``, ``"namespace"`` or ``"folder"``), ``is_root`` and
       ``readme`` (the reference of its README, on the folder's own page).
   * - ``object.rst.jinja``
     - ``docname`` and the fields of one listed file: ``ref``,
       ``object_type``, ``directive``, ``options``, ``title``, ``display``,
       ``matlab_name`` and ``private``.
   * - ``sidecar.rst.jinja``
     - ``ref``, ``name`` and ``docname``.
   * - ``root.rst.jinja``
     - ``docname``, ``title``, ``pages`` (the names of the top pages),
       ``folder_index`` (whether a page describes a folder or a namespace, so
       that the MATLAB Folder Index has an entry) and ``maxdepth``.

An overview page and its ranged pages come from the template of their group.
These variables tell them apart:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Variable
     - Value
   * - ``children``
     - The names of the pages below this one, for a toctree. Empty on a ranged
       page.
   * - ``parts``
     - The names of the ranged pages, on every page of the group. Empty when
       the group is not split.
   * - ``part``
     - The number of a ranged page. ``None`` on the group's own page, which has
       the description.
   * - ``first``, ``last``
     - The numbers of the first and the last item on the page. Both are 0 on a
       page without items, such as an overview page.

``sections`` is a list of pairs, a title and the listed files under it. A
listed file has these fields, which ``object.rst.jinja`` gets as variables of
its own:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Field
     - Value
   * - ``ref``
     - What the directive takes: the MATLAB name where the search path finds
       the file by it, ``geom.scale``, else its path reference,
       ``/old/scale.m``. In folder grouping, a file with a file of its name in
       the ``private`` folder beside it takes its path reference too, as
       `What it writes`_ says.
   * - ``object_type``
     - The name of its object type: ``function``, ``class``, ``script`` or
       ``application``.
   * - ``directive``
     - The whole name of the directive: ``mat:auto`` and the object type, such
       as ``mat:autofunction``. Write ``.. {{ directive }}::``, with no
       ``mat:`` in front.
   * - ``options``
     - The options of the directive, a mapping from the name of each to its
       value, which is ``""``. A class has ``members``, ``undoc-members`` and
       ``show-inheritance``; a function, a script and an app have none.
   * - ``title``, ``display``
     - Both hold the same text: the MATLAB name, or the path reference of a
       file without one. Of the files of one name on a page in namespace
       grouping, each has its ``ref``: the one that the name finds, if any,
       is titled by the name, the others by their paths.
   * - ``matlab_name``
     - The MATLAB name, ``None`` for a file without one.
   * - ``private``
     - Whether the file is private, as MATLAB takes it: a folder above it is a
       ``private`` folder, unless the folder that brings the file is one that
       :confval:`matlab_src_search_path` lists, below every ``private`` folder
       above the file. The folder that brings a file is its own folder without
       the namespace, class and ``private`` folders at its end. So a listed
       plain folder below a ``private`` folder is an ordinary folder, and a
       folder that only :confval:`matlab_src_off_path_folders` lists keeps its
       files private, wherever it is.
   * - ``docname``
     - The name of the file's own page with ``separate``, as a toctree of
       the page that lists the file reads it: ``+geom/Shape.m`` in
       ``object.rst.jinja`` and on a namespace page, ``Shape.m`` on the page
       of the folder ``+geom``. ``None`` without ``separate``.

``object.rst.jinja`` writes one listed file with these lines. A namespace or
folder template writes the directive of each file of ``sections`` with the
same lines, as ``entry.directive``, ``entry.ref`` and so on, under a title of
level 3; with ``separate`` it lists the ``entry.docname`` of each in a toctree
instead:

.. code-block:: jinja

   {{ title | e | heading }}

   .. {{ directive }}:: {{ ref }}
   {%- for name, value in options.items() %}
      :{{ name }}:{% if value %} {{ value }}{% endif %}
   {%- endfor %}

``sidecars`` are the sidecar docs of the page, with ``ref`` (the text of the
path reference), ``name`` (the file name) and ``docname``. In folder grouping
``docname`` is the name of the sidecar doc's own page as the toctree of the
folder page reads it: ``getting-started-md`` on the page of the folder
``+demo``, whose page is ``+demo/getting-started-md``, the ``docname`` that
``sidecar.rst.jinja`` gets. In namespace grouping it is ``None``, since the
namespace page renders the sidecar doc. A variable or a field may be added in a later release; none is renamed or removed.

The default templates are in the folder ``apidoc/templates/`` of the installed
package ``sphinxcontrib.matlab``. Copy the one to change from there into the
folder of :confval:`matlab_apidoc_templatedir`. This line prints where that
folder is, for the Python of your project. In a uv project, such as the one
that :doc:`quickstart` sets up, put ``uv run --group docs`` in front, as for
every command of these docs:

.. code-block:: console

   $ python -I -c "import os, sphinxcontrib.matlab.apidoc as a; print(os.path.join(os.path.dirname(a.__file__), 'templates'))"

Two filters write reST text safely. ``e`` (or ``escape``) puts a backslash
before each ASCII punctuation mark, and before a ``.`` that starts the text;
``heading(level)`` writes the text, a line break and an underline of ``=``,
``-`` or ``~`` for the levels 1, 2 and 3, as wide as the text. A template is
one of your own files, and is trusted. This one replaces the root page with a
title of your own:

.. code-block:: jinja

   {{ "My project, API" | e | heading }}

   .. toctree::
      :maxdepth: {{ maxdepth }}
      :titlesonly:
   {% for docname in pages %}
      {{ docname }}
   {%- endfor %}

Every page must be in a toctree, or a build warns: a template for a namespace or
a folder lists ``children``, ``parts`` where ``part`` is ``None``, and with
``separate`` the ``docname`` of each file. One for a folder also lists the
``docname`` of each of ``sidecars``. A template written for a development
version of 1.0 with ``page`` and ``pages`` ends the run with ``'page' is
undefined``: write ``part is none`` for ``page == 1``, ``parts`` for ``pages >
1``, and add the toctrees of ``children`` and ``parts``.

A template that cannot be loaded, compiled or rendered (a syntax error, an
undefined name, ``{{ 1 / 0 }}``, an ``include`` of a file that is missing, a
file that is not UTF-8) ends the run before a page is written, with exit code
2 and one error line. The line gives the file and the line of the template that
failed, also when it is a template that another one includes. It starts with
``matlab_apidoc_templatedir '<folder>'`` when that template is in your folder,
and with ``the package's template <name>`` when it is one of the five defaults.
A file that is not UTF-8 has no line.
