Writing the API pages: ``scmd apidoc``
======================================

``scmd apidoc`` writes the API pages of a project: a reST page for each
namespace or folder, whose auto directives document the files, and a root page
that lists them. It writes the pages from templates, takes away the pages it
wrote earlier for files that are gone, and leaves every other file alone.

.. code-block:: console

   $ scmd apidoc -c docs
   Creating file /home/me/project/docs/api/global.rst.
   Creating file /home/me/project/docs/api/index.rst.
   Creating file /home/me/project/docs/api/geom.rst.
   3 pages: 3 created, 0 updated, 0 unchanged, 0 removed; 12 files indexed, 0 warnings, 0.02 s.

The command is installed with the package, under two names: ``scmd`` and
``sphinxcontrib-matlabdomain``. ``python -m sphinxcontrib.matlab.cli`` runs it
too. ``scmd -h`` and ``scmd -V`` show the help and the version.

Set it up
---------

Every setting comes from the ``conf.py`` of the project; the command line sets
nothing but how one run behaves. Three settings are required:

.. code-block:: python

   matlab_src_code_project_root = "../src"
   matlab_src_search_path = ["/", "/tools/"]
   matlab_apidoc_output_dir = "api"

:confval:`matlab_src_code_project_root` names the MATLAB code,
:confval:`matlab_src_search_path` its folders (:doc:`search-path`), and
:confval:`matlab_apidoc_output_dir` the folder of the pages. The first and the
last are relative to the folder of ``conf.py``, which the command takes as the
Sphinx source folder. The other settings of the extension select the files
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

   $ scmd apidoc -c docs
   $ sphinx-build -b html -d docs/_build/doctrees docs docs/_build/html

The pages are reST files. Commit them, or write them in the build of your
pipeline, as you prefer: a second run on an unchanged project writes nothing.

The options of the command
--------------------------

.. code-block:: text

   scmd apidoc [-h] [-V] [-c CONF_DIR] [-f] [-n] [-k] [-q]

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Option
     - Meaning
   * - ``-c CONF_DIR``, ``--conf-dir CONF_DIR``
     - The folder of ``conf.py``. The default is the working folder.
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

The root page, ``index.rst`` unless :confval:`matlab_apidoc_tocfile` names
another, lists the pages in one toctree, with
:confval:`matlab_apidoc_maxdepth` as its depth. In both groupings a page lists
its files in sections, by object type: Functions, Classes, Scripts and Apps.
A group with more than :confval:`matlab_apidoc_page_size` items is split in
several pages, ``geom-2.rst`` and so on, each titled with the numbers of its
first and last item. Two page names that are equal, or differ only by upper
and lower case, would be one file on some systems; the command writes the
clashing character as ``~`` and two hex digits, and warns.

``separate`` gives every file a page of its own as well, and the namespace and
folder pages then list those pages in toctrees. Each folder page also lists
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

* ``<name> is defined by several files in <where>``: the files are listed by
  their paths.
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
be written gives ``cannot write <path> (<the reason>).``; the pages written
before it stay.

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
       ``page`` and ``pages``, ``first`` and ``last``, ``sections``,
       ``sidecars``, ``sidecar_section``, ``separate`` and ``maxdepth``.
   * - ``folder.rst.jinja``
     - ``docname``, ``title``, ``page``, ``pages``, ``first``, ``last``,
       ``sections``, ``sidecars``, ``sidecar_section``, ``separate`` and
       ``maxdepth``, and ``ref`` (the folder's path reference), ``kind``
       (``"root"``, ``"namespace"`` or ``"folder"``), ``is_root`` and
       ``readme`` (the reference of its README on the first page).
   * - ``object.rst.jinja``
     - ``docname`` and the fields of one listed file: ``ref``,
       ``object_type``, ``directive``, ``options``, ``title``, ``display``,
       ``matlab_name`` and ``private``.
   * - ``sidecar.rst.jinja``
     - ``ref``, ``name`` and ``docname``.
   * - ``root.rst.jinja``
     - ``docname``, ``title``, ``pages`` (the names of the listed pages) and
       ``maxdepth``.

``sections`` is a list of pairs, a title and the listed files under it, each
with the fields above and ``docname``, which is the name of its own page with
``separate``. ``sidecars`` are the sidecar docs of the page, with ``ref``,
``name`` and ``docname``. A variable may be added in a later release; none is
renamed or removed.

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
   {% for docname in pages %}
      {{ docname }}
   {%- endfor %}

A template that cannot be loaded, compiled or rendered (a syntax error, an
undefined name, ``{{ 1 / 0 }}``, an ``include`` of a file that is missing, a
file that is not UTF-8) ends the run before a page is written, with exit code
2 and one error line. The line gives the file and the line of the template that
failed, also when it is a template that another one includes. It starts with
``matlab_apidoc_templatedir '<folder>'`` when that template is in your folder,
and with ``the package's template <name>`` when it is one of the five defaults.
A file that is not UTF-8 has no line.
