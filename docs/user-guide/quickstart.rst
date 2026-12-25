Setting up documentation: ``scmd quickstart``
=============================================

``scmd quickstart`` sets up the documentation of a MATLAB project that has
none. Run it in the root of the project:

.. code-block:: console

   $ cd my-toolbox
   $ scmd quickstart

It looks at the project, asks one question for each choice with what it found
as the default, writes a docs folder and the first API pages, adds the docs
dependencies and the lines for git, and prints a report with the next steps.
Press Enter to take a default. ``-n`` shows what a run would do and writes
nothing, but for an answers file that you let it save:

.. code-block:: console

   $ scmd quickstart -n

What it writes
--------------

In the docs folder, ``docs`` unless ``-o`` names another folder of the
project:

* ``conf.py``, ``index.rst`` and ``_static/``;
* ``Makefile`` and ``make.bat``, with the targets ``apidoc``,
  ``apidoc-check``, ``livehtml`` and ``matlab-api-check`` beside those of
  Sphinx;
* ``BUILDING_DOCS.md``, a build guide for contributors, unless you decline it;
* ``API/``, the pages that :doc:`scmd apidoc <apidoc>` writes.

Outside the docs folder it adds ``<docs>/_build/`` (and ``<docs>/API/`` when
the API pages are generated before each build) to ``.gitignore``, with a ``\``
before each character of ``<docs>`` that git reads as a pattern, such as
``[``, and
``*.bat text eol=crlf`` to ``.gitattributes``. Outside a git work tree it only
prints these lines.

In a project that uses uv (it has a ``uv.lock`` or a ``[tool.uv]`` table), has
a ``pyproject.toml`` in its root and is a git work tree, it runs ``uv add
--frozen --group docs`` to put the docs dependencies into that
``pyproject.toml``. It does not lock or install them. Elsewhere it prints what
to run.

It never touches the project's MATLAB code, ``uv.lock`` or CI files, and never
commits. It stops before writing anything when ``pyproject.toml``,
``.gitignore`` or ``.gitattributes`` have uncommitted changes, so that ``git
status`` shows exactly its edits, and when the docs folder already has a
``conf.py``. To undo a run, ``git restore`` the files that git tracks and it
changed, and delete those it created, such as the docs folder or a new
``.gitattributes``: ``git restore`` leaves a file that git does not track. A docs folder that has files but no ``conf.py`` is not used:
the command asks for another one.

The search path
---------------

``conf.py`` lists the folders of the project on MATLAB's search path
(:doc:`search-path`). The command takes them from the project's ``matlab.toml``,
in its order with the root first; else from a ``.prj`` project, sorted as MATLAB
sorts them; else it writes the folders that ``genpath`` gives, in that order. The
last is a guess: a comment in ``conf.py`` says so and has the MATLAB code that
prints the real list. A folder that MATLAB does not find or that is excluded is
left out, and the report names it.

The questions
-------------

Each question has a key, by which an answers file gives its answer. The
questions come in this order, but the theme, whose default needs the number of
files, is asked after ``api_pages``.

.. list-table::
   :header-rows: 1
   :widths: 30 45 25

   * - Key
     - Question
     - Default
   * - ``project``
     - The project name.
     - The name of the folder.
   * - ``author``
     - The author names.
     - The ``user.name`` of git, else ``The <project> authors``.
   * - ``matlab_version``
     - The MATLAB release the code targets.
     - A release the project names in its CI files, ``matlab.toml`` or
       README.
   * - ``group``
     - API pages per ``namespace`` or per ``folder``.
     - ``namespace``
   * - ``theme``
     - The HTML theme.
     - ``furo``; ``shibuya`` above 1,000 files.
   * - ``exclude``
     - Folders and files not to document: patterns relative to the project
       root, separated by commas.
     - None.
   * - ``markdown``
     - Markdown pages with MyST.
     - On when MyST is installed.
   * - ``sidecars``
     - Markdown notes next to the code as API pages. Asked with MyST only.
     - On when there are such files.
   * - ``make``
     - Make files through ``uv`` or ``plain``.
     - ``uv`` in a uv project.
   * - ``guide``
     - A build guide for contributors.
     - Yes.
   * - ``api_pages``
     - API pages committed (``commit``) or written before each build
       (``generate``).
     - ``commit``
   * - ``napoleon_custom_sections``
     - Use the headings found in the help texts as sections. Asked only when
       there are such headings.
     - Yes.

Commas separate the patterns. In a name with a comma, type ``?`` for it:
``x?y/, build/``.

Without questions
-----------------

At the end of a run the command offers to save the answers to a file, by
default ``scmd-quickstart.toml`` in the project root; a dry run offers it with
yes as the default. ``--answers FILE`` reads them back and asks only what the
file leaves open. The docs folder is no answer: give ``-o`` again.

The file may also have ``search_path`` and ``off_path_folders``, the lists of
:confval:`matlab_src_search_path` and :confval:`matlab_src_off_path_folders`. The
command asks for neither. ``search_path`` takes the place of the list that the
command finds.

.. code-block:: toml

   # Answers of scmd quickstart: --answers FILE reads them back.
   project = "My toolbox"
   author = "Ada Lovelace"
   matlab_version = "R2025b"
   exclude = [
       "build/",
   ]
   search_path = ["/", "/tools/"]
   off_path_folders = ["/tests/"]

``-q`` asks nothing: each answer comes from the answers file, else it is the
default.

.. code-block:: console

   $ scmd quickstart -q -a scmd-quickstart.toml

The options of the command
--------------------------

.. code-block:: text

   scmd quickstart [-h] [-V] [-o DOCS] [-q] [-n] [-a FILE] [-f] [ROOT]

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Argument
     - Meaning
   * - ``ROOT``
     - The project root; by default the working folder.
   * - ``-o DOCS``, ``--output-dir DOCS``
     - The Sphinx source folder to write, inside ``ROOT``; by default
       ``ROOT/docs``. A relative path is relative to the working folder.
   * - ``-q``, ``--quiet``
     - Ask nothing.
   * - ``-n``, ``--dry-run``
     - Write nothing but a saved answers file; print what would be written and
       the report.
   * - ``-a FILE``, ``--answers FILE``
     - Take the answers of this TOML file.
   * - ``-f``, ``--force``
     - Write the files above again although ``conf.py`` exists. Changes you
       made to them are lost. API pages that are no longer pages are removed;
       other files of the folder stay.
   * - ``-V``, ``--version``
     - Print ``scmd quickstart`` and the version.

The exit code is 0 when the run completed, with or without warnings; 1 when
``uv add`` failed, a file could not be written or the run was interrupted; and
2 for a bad command line, a bad answer or one of the stops above, with nothing
written.
